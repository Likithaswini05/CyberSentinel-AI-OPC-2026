# Day-9: Real-World Capstone (Telegram, Google Sheets & Gmail)

## Overview
Day-9 connects the Day-8 Sweet Crumbs multi-agent workforce to real-world channels while keeping the business logic decoupled via the **Adapter Pattern**:
- **Telegram Bot (`bot.py`)**: Async `python-telegram-bot` interface with `/start`, `/myid`, non-blocking `await asyncio.to_thread(...)` execution, and inline **Approve / Decline** buttons authenticated strictly by `OWNER_CHAT_ID`.
- **Durable State**: Persistent `SqliteSaver` checkpointer (`Day-9/data/checkpoints.sqlite`) and SQLite `PendingRequestStore` (`Day-9/data/pending_requests.sqlite`) to prevent duplicate approvals and survive restarts.
- **Google Sheets + CSV Fallback Adapter (`tools.py`)**: Keeps `save_order(order)` unchanged; appends confirmed orders to Google Sheets via `gspread` Service Account and falls back to `Day-9/data/orders.csv` automatically if credentials or permissions fail.
- **Gmail SMTP_SSL (`tools.py`)**: Sends confirmed invoice copies via `smtp.gmail.com:465` using `GMAIL_APP_PASSWORD` without crashing or losing the saved order if email delivery fails.

## Run Locally (Windows PowerShell)
```powershell
# Local terminal mode (with Day-9 Sheets/CSV adapter & Gmail)
.\.venv\Scripts\python.exe Day-9/app.py

# Live Telegram bot polling (requires TELEGRAM_BOT_TOKEN & OWNER_CHAT_ID in .env)
.\.venv\Scripts\python.exe Day-9/bot.py
```
