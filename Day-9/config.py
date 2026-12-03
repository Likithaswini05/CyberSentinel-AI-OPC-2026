"""
Configuration and environment validation for Day-9 Real-World Capstone
(Telegram + Google Sheets + Gmail SMTP + Day-8 Multi-Agent Workforce).
Never prints or logs secret values.
"""

from dataclasses import dataclass
import os
from pathlib import Path
import sys
from types import ModuleType
from typing import Dict, List
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
DAY8_DIR = REPO_ROOT / "Day-8"

# Expose Day-8 modules under a dedicated 'day8' package to reuse without duplication
if "day8" not in sys.modules:
    pkg = ModuleType("day8")
    pkg.__path__ = [str(DAY8_DIR)]
    sys.modules["day8"] = pkg

load_dotenv(REPO_ROOT / ".env")
load_dotenv(BASE_DIR / ".env", override=True)


@dataclass(frozen=True)
class Day9Config:
    groq_api_key: str
    groq_model: str
    groq_base_url: str
    telegram_bot_token: str
    owner_chat_id: str
    sheet_id: str
    credentials_file: Path
    gmail_address: str
    gmail_app_password: str
    owner_email: str
    data_dir: Path
    orders_csv: Path
    checkpoint_db: Path
    pending_db: Path
    log_file: Path


def _resolve_credentials_path(raw_path: str) -> Path:
    candidate = Path(raw_path or "credentials.json")
    if candidate.is_absolute():
        return candidate
    if (BASE_DIR / candidate).exists():
        return BASE_DIR / candidate
    return REPO_ROOT / candidate


def load_day9_config(base_dir: Path | None = None) -> Day9Config:
    """Load Day-9 configuration from environment variables safely."""
    target_dir = base_dir or BASE_DIR
    data_dir = target_dir / "data"
    raw_creds = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json").strip() or "credentials.json"
    return Day9Config(
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        groq_model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip() or "openai/gpt-oss-20b",
        groq_base_url=os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1").strip()
        or "https://api.groq.com/openai/v1",
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
        owner_chat_id=os.getenv("OWNER_CHAT_ID", "").strip(),
        sheet_id=os.getenv("SHEET_ID", "").strip(),
        credentials_file=_resolve_credentials_path(raw_creds),
        gmail_address=os.getenv("GMAIL_ADDRESS", "").strip(),
        gmail_app_password=os.getenv("GMAIL_APP_PASSWORD", "").strip(),
        owner_email=os.getenv("OWNER_EMAIL", "").strip(),
        data_dir=data_dir,
        orders_csv=data_dir / "orders.csv",
        checkpoint_db=data_dir / "checkpoints.sqlite",
        pending_db=data_dir / "pending_requests.sqlite",
        log_file=target_dir / "team.log",
    )


def validate_day9_config(
    cfg: Day9Config,
    require_telegram: bool = False,
) -> Dict[str, List[str]]:
    """
    Validate Day-9 startup configuration cleanly without exposing any secret values.
    """
    errors: List[str] = []
    warnings: List[str] = []

    if not cfg.groq_api_key:
        warnings.append("GROQ_API_KEY is not set. Deterministic tools and rules will run with local phrasing.")

    if require_telegram:
        if not cfg.telegram_bot_token:
            errors.append("TELEGRAM_BOT_TOKEN is missing in .env. Create a bot via @BotFather first.")
        if not cfg.owner_chat_id:
            errors.append("OWNER_CHAT_ID is missing in .env. Run /myid on your bot to find your chat ID.")
    else:
        if not cfg.telegram_bot_token or not cfg.owner_chat_id:
            warnings.append("Telegram credentials not fully configured (TELEGRAM_BOT_TOKEN / OWNER_CHAT_ID).")

    if not cfg.sheet_id or not cfg.credentials_file.exists():
        warnings.append("Google Sheets not fully configured (SHEET_ID or credentials.json missing); using CSV fallback.")

    if not (cfg.gmail_address and cfg.gmail_app_password and cfg.owner_email):
        warnings.append("Gmail SMTP not fully configured (GMAIL_ADDRESS / GMAIL_APP_PASSWORD / OWNER_EMAIL); email alerts disabled.")

    return {"errors": errors, "warnings": warnings}
