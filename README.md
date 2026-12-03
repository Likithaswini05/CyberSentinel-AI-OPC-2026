# AI Agents Workshop & OPC 2026 Portfolio (`24P31A12E3_DriveReady_OPC_2026`)

**Aditya University | Drive Ready – AI Agents OPC Initiative & Workshop 2026**  
**Roll Number:** `24P31A12E3`

---

## 1. Project Title
**CyberSentinel AI (Days 1–7) & Sweet Crumbs Multi-Agent Workforce Capstone (Days 8–9)**

## 2. Project Overview
This repository contains the complete progression from foundational Python cybersecurity agents (**Days 1–7: CyberSentinel AI**) through a production-style LangGraph Supervisor multi-agent system (**Day 8**) and its real-world integrations with **Telegram**, **Google Sheets**, and **Gmail SMTP** (**Day 9**).

- **Days 1–7 (Preserved Intact):** [Day-1](./Day-1/README.md), [Day-2](./Day-2/README.md), [Day-3](./Day-3/README.md), [Day-4](./Day-4/README.md), [Day-5](./Day-5/README.md), [Day-6](./Day-6/README.md), [Day-7](./Day-7/README.md)
- **Day 8:** [Day-8/README.md](./Day-8/README.md) — Sweet Crumbs Multi-Agent Workforce with LangGraph Supervisor
- **Day 9:** [Day-9/README.md](./Day-9/README.md) — Telegram Bot, Google Sheets Adapter & Gmail SMTP Capstone

## 3. Day 8 Features
- **Three Specialized Role Cards**: Marketing Agent, Sales & Support Agent, Operations Agent (plus Owner Approval & Decline Agents).
- **Shared `TeamState` Contract**: Strict field ownership (`message`, `is_owner`, `reply`, `order`, `approved`, `invoice`, `post`, `done`, `next`).
- **Supervisor Pattern**: Deterministic safety guardrails enforced before optional structured Pydantic/Groq LLM judgment (`SupervisorDecision`).
- **Human-in-the-Loop Approval**: LangGraph `interrupt()` + `Command(resume=...)` pauses order fulfillment until the owner approves or declines.
- **Anti-Impersonation Guard**: Customers typing `"Owner:"` are blocked from owner-only actions.
- **Recursion & Loop Protection**: `recursion_limit=15`, `GraphRecursionError` fallback, and a `done` list preventing repeated agent execution.
- **Privacy-Safe Logging**: Logs supervisor/agent actions to terminal and `team.log` while masking phone numbers and API secrets.

## 4. Day 9 Features
- **Telegram Bot (`Day-9/bot.py`)**: Async `python-telegram-bot` handlers (`/start`, `/myid`, text messages, polling) running LangGraph safely via `await asyncio.to_thread(...)`.
- **Owner Approval Buttons**: Inline `Approve` / `Decline` buttons authenticated strictly via `OWNER_CHAT_ID`, with duplicate-click and expiry protection backed by SQLite `PendingRequestStore`.
- **Persistent Checkpointing**: LangGraph `SqliteSaver` (`Day-9/data/checkpoints.sqlite`) survives restarts.
- **Google Sheets + CSV Fallback Adapter (`Day-9/tools.py`)**: Keeps `save_order(order)` unchanged; appends confirmed orders to Google Sheets via `gspread` Service Account and automatically falls back to CSV on missing credentials or API errors.
- **Gmail SMTP_SSL Notification**: Sends confirmed invoice copies via `smtp.gmail.com:465` using `GMAIL_APP_PASSWORD` without losing orders if email fails.

## 5. Multi-Agent Architecture

```mermaid
flowchart TD
    User["Customer / Owner (CLI or Telegram)"] --> Sup["Supervisor Node (Guardrails + Structured LLM)"]
    Sup -->|"Q&A or Order Collection"| Sales["Sales & Support Agent (get_price, is_open, search_faq)"]
    Sup -->|"Owner Promo Request"| Mkt["Marketing Agent (Draft Only - Owner Review)"]
    Sup -->|"Complete Order Collected"| App["Owner Approval Agent (LangGraph interrupt)"]
    App -->|"Resumed Decision"| Sup
    Sup -->|"approved == True"| Ops["Operations Agent (save_order + generate_invoice + Gmail)"]
    Sup -->|"approved == False"| Dec["Decline Agent (Polite Decline, No Save)"]
    Sales --> Sup
    Mkt --> Sup
    Ops --> Sup
    Dec --> Sup
    Sup -->|"FINISH"| End(["Return Reply to User"])
```

## 6. Supervisor Workflow
1. Receives `TeamState` and enforces deterministic rules first (customer impersonation check, terminal `done` check, `approved` routing, complete-order `owner_approval` interrupt).
2. Uses Groq structured output (`SupervisorDecision` with `Literal` choices) only when owner intent is ambiguous.
3. Routes to the selected agent (`sales`, `marketing`, `owner_approval`, `operations`, or `decline`), records completion in `done`, and finishes cleanly.

## 7. Project Folder Structure

```text
24P31A12E3_DriveReady_OPC_2026/
├── Day-1/ ... Day-7/          # CyberSentinel AI (Days 1-7 preserved intact)
├── Day-8/
│   ├── app.py                 # Local terminal interface
│   ├── agents.py              # Marketing, Sales, Operations, Approval, Decline agents
│   ├── team.py                # TeamState, Supervisor, LangGraph + SqliteSaver
│   ├── tools.py               # Groq LLM, menu tools, CSV storage, invoice, logging
│   ├── config.py              # Environment config & validation
│   └── README.md
├── Day-9/
│   ├── app.py                 # Day-9 local terminal interface
│   ├── bot.py                 # Async Telegram bot + inline Approve/Decline buttons
│   ├── agents.py              # Operations adapter injection (Sheets/CSV + Gmail)
│   ├── team.py                # Day-9 graph builder + persistent checkpointer
│   ├── tools.py               # Google Sheets + CSV fallback adapter, Gmail SMTP, SQLite PendingRequestStore
│   ├── config.py              # Day-9 environment config & validation
│   └── README.md
├── tests/
│   └── test_day8_day9.py      # 14 automated pytest unit & integration tests
├── .env.example
├── .gitignore
├── requirements.txt
├── DAY8_DAY9_COMPLETION.md
└── README.md
```

## 8. Technology Stack
- **Python 3.11**
- **LangGraph (`langgraph`, `langgraph-checkpoint-sqlite`)** & **Pydantic v2**
- **Groq OpenAI-compatible API (`openai`)** (`openai/gpt-oss-20b`)
- **Telegram (`python-telegram-bot`)**
- **Google Sheets (`gspread`, `google-auth`)** & **Gmail (`smtplib.SMTP_SSL`)**
- **Testing (`pytest`)**

## 9. Installation Instructions (Windows PowerShell)
```powershell
git clone https://github.com/Likithaswini05/CyberSentinel-AI-OPC-2026.git
cd CyberSentinel-AI-OPC-2026
```

## 10. Virtual Environment Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` once.)*

## 11. Dependency Installation
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 12. `.env` Configuration
Copy `.env.example` to `.env` and fill in your local values:
```powershell
Copy-Item .env.example .env
```
Variables: `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_BASE_URL`, `TELEGRAM_BOT_TOKEN`, `OWNER_CHAT_ID`, `SHEET_ID`, `GOOGLE_CREDENTIALS_FILE`, `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD`, `OWNER_EMAIL`.

## 13. Telegram BotFather Setup
1. Open Telegram and message `@BotFather` → `/newbot`.
2. Copy the bot token into `TELEGRAM_BOT_TOKEN=` in `.env`.
3. Start `Day-9/bot.py`, message your bot `/myid`, and paste your numeric chat ID into `OWNER_CHAT_ID=` in `.env`.

## 14. Google Sheets Service-Account Setup
1. In Google Cloud Console, enable the **Google Sheets API** and **Google Drive API**.
2. Create a Service Account, download its JSON key as `credentials.json` in the project root (gitignored).
3. Share your Google Sheet (Editor access) with the Service Account's `client_email`, and set `SHEET_ID=` in `.env`.

## 15. Gmail App Password Setup
1. Enable **2-Step Verification** on your Google Account.
2. Create a **16-character App Password** under Google Account → Security → App Passwords.
3. Put your email in `GMAIL_ADDRESS=`, the 16-character app password in `GMAIL_APP_PASSWORD=`, and recipient address in `OWNER_EMAIL=`. *(Never use your regular Gmail password.)*

## 16. How to Run `app.py`
```powershell
# Day 8 local terminal
.\.venv\Scripts\python.exe Day-8/app.py

# Day 9 local terminal (with Sheets/CSV adapter & Gmail)
.\.venv\Scripts\python.exe Day-9/app.py
```

## 17. How to Run `bot.py`
```powershell
.\.venv\Scripts\python.exe Day-9/bot.py
```

## 18. How to Run Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v tests/test_day8_day9.py
```

## 19. Example Customer Conversations
- **Question:** `"Do you deliver?"` → Sales replies with the 8 km / ₹400+ delivery policy (no approval needed).
- **Price Check:** `"What is the price of a plum cake?"` → Sales calls `get_price` → `Rich Plum Cake (500g) costs ₹850.`
- **Order Flow:** `"Order 1 plum cake, name: Asha, pickup, contact: asha@example.com"` → Sales collects complete order → Owner approves → Operations saves order & generates invoice.
- **Owner Promo:** `/owner Draft a weekend Instagram post` → Marketing creates a draft tagged `[OWNER REVIEW REQUIRED — Not Published]`.

## 20. Security Practices
- Secrets live only in `.env` and `credentials.json` (excluded via `.gitignore`).
- Customer `"Owner:"` impersonation attempts are rejected; owner privileges depend solely on authenticated session / `OWNER_CHAT_ID`.
- Full customer phone numbers and secret tokens are masked before logging to terminal or `team.log`.
- Duplicate Telegram approvals and expired requests are blocked atomically in SQLite.

## 21. Known Limitations
- Live Telegram polling, Google Sheets row append, and Gmail SMTP email delivery require your own external credentials in `.env` / `credentials.json`.
- `Day-9/bot.py` uses single-instance local SQLite files (`checkpoints.sqlite` and `pending_requests.sqlite`), suitable for local/single-server deployment.

## 22. Future Improvements
- Add webhook support and Docker deployment for `bot.py`.
- Add inventory stock tracking and automated daily sales summary reports.
- Add Day-10 unified CyberSentinel AI orchestration if continuing the security track.
