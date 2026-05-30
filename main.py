"""
AI Appointment Setter Agent
----------------------------
Reads leads from Google Sheets, sends personalized cold emails via Gmail,
handles follow-ups, detects replies with interest, and sends Calendly links.
"""

import base64
import logging
import os
import re
import time
from datetime import datetime, timedelta
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from groq import Groq

import config
from prompts import (
    booking_reply_prompt,
    followup_1_prompt,
    followup_2_prompt,
    get_subject,
    initial_email_prompt,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
]
SHEETS_SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

# ──────────────────────────────────────────────
# Auth helpers
# ──────────────────────────────────────────────

def _get_creds(scopes: list[str], token_file: str) -> Credentials:
    creds = None
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, scopes)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                config.GMAIL_CREDENTIALS_FILE, scopes
            )
            creds = flow.run_local_server(port=0)
        with open(token_file, "w") as f:
            f.write(creds.to_json())
    return creds


def get_gmail_service():
    creds = _get_creds(GMAIL_SCOPES, config.GMAIL_TOKEN_FILE)
    return build("gmail", "v1", credentials=creds)


def get_sheets_service():
    creds = _get_creds(SHEETS_SCOPES, "sheets_token.json")
    return build("sheets", "v4", credentials=creds)


# ──────────────────────────────────────────────
# Groq email generation
# ──────────────────────────────────────────────

def generate_email_body(prompt: str, sender_name: str = "") -> str:
    client = Groq(api_key=config.GROQ_API_KEY)
    response = client.chat.completions.create(
        model=config.GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.85,
        max_tokens=300,
    )
    body = response.choices[0].message.content.strip()
    if sender_name:
        body = f"{body}\n{sender_name}"
    return body


# ──────────────────────────────────────────────
# Gmail helpers
# ──────────────────────────────────────────────

def _build_message(to: str, subject: str, body: str) -> dict:
    msg = MIMEText(body)
    msg["to"] = to
    msg["from"] = config.GMAIL_SENDER
    msg["subject"] = subject
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    return {"raw": raw}


def send_email(gmail, to: str, subject: str, body: str) -> str:
    message = _build_message(to, subject, body)
    sent = gmail.users().messages().send(userId="me", body=message).execute()
    log.info("Email sent → %s  (id: %s)", to, sent["id"])
    return sent["id"]


def check_for_reply(gmail, lead_email: str, subject_keyword: str) -> bool:
    """
    Check inbox for any message from lead_email that mentions subject_keyword.
    Returns True if a reply with potential interest is found.
    """
    query = f"from:{lead_email} subject:{subject_keyword}"
    result = gmail.users().messages().list(userId="me", q=query).execute()
    messages = result.get("messages", [])
    if not messages:
        return False

    interest_signals = [
        "interested", "yes", "sure", "let's talk", "let's chat",
        "sounds good", "book", "schedule", "calendly", "call",
        "tell me more", "love to", "would love", "happy to",
    ]
    for msg_meta in messages[:5]:
        msg = gmail.users().messages().get(
            userId="me", id=msg_meta["id"], format="full"
        ).execute()
        snippet = msg.get("snippet", "").lower()
        if any(signal in snippet for signal in interest_signals):
            return True
    return False


# ──────────────────────────────────────────────
# Google Sheets helpers
# ──────────────────────────────────────────────

def read_leads(sheets) -> list[dict]:
    range_name = f"{config.SHEET_NAME}!A2:I"
    result = (
        sheets.spreadsheets()
        .values()
        .get(spreadsheetId=config.SPREADSHEET_ID, range=range_name)
        .execute()
    )
    rows = result.get("values", [])
    leads = []
    for i, row in enumerate(rows):
        # Pad row to 9 columns
        row += [""] * (9 - len(row))
        leads.append(
            {
                "row_index": i + 2,  # 1-based, accounting for header row
                "first_name": row[config.COL_FIRST_NAME],
                "last_name": row[config.COL_LAST_NAME],
                "email": row[config.COL_EMAIL],
                "company": row[config.COL_COMPANY],
                "status": row[config.COL_STATUS] or config.STATUS_NEW,
                "date_contacted": row[config.COL_DATE_CONTACTED],
                "followup1_date": row[config.COL_FOLLOWUP1_DATE],
                "followup2_date": row[config.COL_FOLLOWUP2_DATE],
                "notes": row[config.COL_NOTES],
            }
        )
    return leads


def update_lead_row(sheets, row_index: int, updates: dict) -> None:
    """
    updates: dict of column_index → value (0-based column index)
    """
    col_letters = "ABCDEFGHI"
    data = []
    for col_idx, value in updates.items():
        cell = f"{config.SHEET_NAME}!{col_letters[col_idx]}{row_index}"
        data.append({"range": cell, "values": [[value]]})
    body = {"valueInputOption": "USER_ENTERED", "data": data}
    sheets.spreadsheets().values().batchUpdate(
        spreadsheetId=config.SPREADSHEET_ID, body=body
    ).execute()


def today_str() -> str:
    return datetime.today().strftime("%Y-%m-%d")


def days_since(date_str: str) -> int:
    if not date_str:
        return 9999
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d")
        return (datetime.today() - d).days
    except ValueError:
        return 9999


# ──────────────────────────────────────────────
# Core agent logic
# ──────────────────────────────────────────────

def process_lead(lead: dict, gmail, sheets) -> None:
    name = lead["first_name"]
    company = lead["company"]
    email = lead["email"]
    status = lead["status"]
    row = lead["row_index"]

    if not email or status in (config.STATUS_BOOKED, config.STATUS_UNSUBSCRIBED):
        return

    sender_name = config.GMAIL_SENDER.split("@")[0].replace(".", " ").title()

    # ── Check for a reply with interest (for Contacted / Follow-up leads) ──
    if status in (
        config.STATUS_CONTACTED,
        config.STATUS_FOLLOWUP1,
        config.STATUS_FOLLOWUP2,
    ):
        replied = check_for_reply(gmail, email, company)
        if replied:
            log.info("Reply detected from %s — sending Calendly link", email)
            body = generate_email_body(
                booking_reply_prompt(name, config.CALENDLY_LINK), sender_name
            )
            subject = get_subject("booking", company)
            send_email(gmail, email, subject, body)
            update_lead_row(
                sheets,
                row,
                {
                    config.COL_STATUS: config.STATUS_REPLIED,
                    config.COL_NOTES: f"Replied {today_str()} — Calendly sent",
                },
            )
            return

    # ── New lead: send initial email ──
    if status == config.STATUS_NEW:
        log.info("Sending initial email → %s at %s", name, company)
        prompt = initial_email_prompt(name, company)
        body = generate_email_body(prompt, sender_name)
        subject = get_subject("initial", company)
        send_email(gmail, email, subject, body)
        update_lead_row(
            sheets,
            row,
            {
                config.COL_STATUS: config.STATUS_CONTACTED,
                config.COL_DATE_CONTACTED: today_str(),
            },
        )
        return

    # ── Follow-up 1 (after FOLLOWUP_1_DAYS) ──
    if status == config.STATUS_CONTACTED:
        if days_since(lead["date_contacted"]) >= config.FOLLOWUP_1_DAYS:
            log.info("Sending follow-up 1 → %s at %s", name, company)
            prompt = followup_1_prompt(name, company)
            body = generate_email_body(prompt, sender_name)
            subject = get_subject("followup1", company)
            send_email(gmail, email, subject, body)
            update_lead_row(
                sheets,
                row,
                {
                    config.COL_STATUS: config.STATUS_FOLLOWUP1,
                    config.COL_FOLLOWUP1_DATE: today_str(),
                },
            )
        return

    # ── Follow-up 2 (after FOLLOWUP_2_DAYS from initial contact) ──
    if status == config.STATUS_FOLLOWUP1:
        if days_since(lead["date_contacted"]) >= config.FOLLOWUP_2_DAYS:
            log.info("Sending follow-up 2 → %s at %s", name, company)
            prompt = followup_2_prompt(name, company)
            body = generate_email_body(prompt, sender_name)
            subject = get_subject("followup2", company)
            send_email(gmail, email, subject, body)
            update_lead_row(
                sheets,
                row,
                {
                    config.COL_STATUS: config.STATUS_FOLLOWUP2,
                    config.COL_FOLLOWUP2_DATE: today_str(),
                },
            )
        return


def run_agent() -> None:
    log.info("=== AI Appointment Setter Agent starting ===")

    gmail = get_gmail_service()
    sheets = get_sheets_service()

    leads = read_leads(sheets)
    log.info("Loaded %d leads from sheet", len(leads))

    for lead in leads:
        try:
            process_lead(lead, gmail, sheets)
            time.sleep(2)  # polite rate limiting between leads
        except Exception as exc:
            log.error("Error processing %s: %s", lead.get("email"), exc)

    log.info("=== Agent run complete ===")


if __name__ == "__main__":
    run_agent()
