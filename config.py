import os
from dotenv import load_dotenv

load_dotenv()

# Groq
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = "llama-3.3-70b-versatile"

# Gmail
GMAIL_SENDER = os.getenv("GMAIL_SENDER")          # your Gmail address
GMAIL_CREDENTIALS_FILE = os.getenv("GMAIL_CREDENTIALS_FILE", "credentials.json")
GMAIL_TOKEN_FILE = os.getenv("GMAIL_TOKEN_FILE", "token.json")

# Google Sheets
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
SHEET_NAME = os.getenv("SHEET_NAME", "Leads")

# Calendly
CALENDLY_LINK = os.getenv("CALENDLY_LINK", "https://calendly.com/your-username/30min")

# Follow-up timing (days)
FOLLOWUP_1_DAYS = int(os.getenv("FOLLOWUP_1_DAYS", "3"))
FOLLOWUP_2_DAYS = int(os.getenv("FOLLOWUP_2_DAYS", "7"))

# Column indices (0-based) in the sheet
COL_FIRST_NAME   = 0
COL_LAST_NAME    = 1
COL_EMAIL        = 2
COL_COMPANY      = 3
COL_STATUS       = 4
COL_DATE_CONTACTED = 5
COL_FOLLOWUP1_DATE = 6
COL_FOLLOWUP2_DATE = 7
COL_NOTES        = 8

# Status labels
STATUS_NEW        = "New"
STATUS_CONTACTED  = "Contacted"
STATUS_FOLLOWUP1  = "Follow-up 1 Sent"
STATUS_FOLLOWUP2  = "Follow-up 2 Sent"
STATUS_REPLIED    = "Replied"
STATUS_BOOKED     = "Booked"
STATUS_UNSUBSCRIBED = "Unsubscribed"
