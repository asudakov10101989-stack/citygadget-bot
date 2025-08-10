
# CityGadget Telegram Bot (Railway-ready)

## Quick start (local)
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

export BOT_TOKEN="YOUR_TOKEN"
# optional
export FORWARD_CHAT_ID="123456789"
export ADMIN_IDS="12345,67890"

python bot.py
```

## Deploy to Railway
1. Connect GitHub repo to Railway → **New Project → Deploy from GitHub**.
2. In Railway: **Settings → Variables** add:
   - `BOT_TOKEN` — token from @BotFather
   - `FORWARD_CHAT_ID` — chat/user ID to forward all leads (e.g., manager)
   - `ADMIN_IDS` — comma-separated admin IDs (optional)
3. Click **Deploy**. Long polling is used, no domain required.

## What it does
- Answers common questions (FAQ) about CityGadget.
- Collects leads (name → phone) with contact button.
- Forwards uncertain messages to manager (`FORWARD_CHAT_ID`).
- Anti-spam rate limiting.

## Next steps
- Hook CRM/1C for `/status` and lead storage.
- Redis for sessions/rate limits.
- Analytics export to Google Sheets.
