# AI Appointment Setter Agent

Reads leads from Google Sheets, generates personalized cold emails using Groq's Llama 3 model, sends them via Gmail, handles follow-ups at day 3 and day 7, detects replies with interest, and automatically sends a Calendly booking link.

---

## File Structure

```
ai-appointment-setter/
├── main.py          # Core agent logic
├── prompts.py       # All LLM prompts (initial, follow-up 1, follow-up 2, booking reply)
├── config.py        # Settings loaded from .env
├── .env.example     # Template — copy to .env and fill in
├── requirements.txt
└── README.md
```

---

## Prerequisites

- Python 3.10+
- A Gmail account (personal or workspace)
- A Google Cloud project with Gmail API + Sheets API enabled
- A free Groq API key
- A Calendly account with a booking link

---

## Step 1 — Get a free Groq API key

1. Go to **https://console.groq.com**
2. Sign up (free tier is generous — no credit card needed)
3. Click **API Keys → Create API Key**
4. Copy the key starting with `gsk_...`

---

## Step 2 — Set up Google Cloud credentials

You need OAuth2 credentials that allow the script to send Gmail and read/write Sheets on your behalf.

1. Go to **https://console.cloud.google.com**
2. Create a new project (or use an existing one)
3. Go to **APIs & Services → Enable APIs** and enable:
   - Gmail API
   - Google Sheets API
4. Go to **APIs & Services → Credentials → Create Credentials → OAuth client ID**
   - Application type: **Desktop app**
   - Download the JSON file and save it as `credentials.json` in the project folder
5. Go to **OAuth consent screen** and add your Gmail address as a test user

---

## Step 3 — Set up the Google Sheet

Create a sheet with these columns in row 1 (exact order):

| A | B | C | D | E | F | G | H | I |
|---|---|---|---|---|---|---|---|---|
| First Name | Last Name | Email | Company | Status | Date Contacted | Follow-up 1 Date | Follow-up 2 Date | Notes |

- Leave **Status** blank or set it to `New` for fresh leads
- The script fills in columns E–I automatically

---

## Step 4 — Install and configure

```bash
# Clone / copy the project folder, then:
cd ai-appointment-setter

python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Open .env and fill in all values
```

---

## Step 5 — Run the agent

```bash
python main.py
```

On the **first run** your browser will open twice — once for Gmail auth and once for Sheets auth. Approve both. Tokens are saved locally so you won't be prompted again.

After that, each run:
1. Reads all leads from the sheet
2. Sends initial emails to `New` leads
3. Sends follow-up 1 to `Contacted` leads after 3 days
4. Sends follow-up 2 to `Follow-up 1 Sent` leads after 7 days
5. Detects replies with interest and sends the Calendly link
6. Updates status and dates back in the sheet

---

## Automating with cron (optional)

Run the agent once a day automatically:

```bash
# Edit crontab
crontab -e

# Run every day at 9 AM
0 9 * * * /path/to/venv/bin/python /path/to/ai-appointment-setter/main.py >> /tmp/appointment-setter.log 2>&1
```

---

## Status flow

```
New → Contacted → Follow-up 1 Sent → Follow-up 2 Sent
                       ↓ (reply detected at any stage)
                    Replied  →  (Calendly link sent)  →  Booked (update manually)
```

Update a lead's status to `Booked` manually once they've completed the Calendly booking.

---

## Customization tips

- **Email tone**: Edit the prompts in `prompts.py`. The temperature is set to `0.85` in `main.py` — lower it for more consistent output, raise it for more variation.
- **Follow-up timing**: Change `FOLLOWUP_1_DAYS` and `FOLLOWUP_2_DAYS` in `.env`.
- **Sender name**: Derived automatically from your Gmail address. Override by changing the `sender_name` line in `main.py`.
- **Reply detection**: The interest keywords list is in `check_for_reply()` in `main.py` — add or remove phrases to tune sensitivity.
