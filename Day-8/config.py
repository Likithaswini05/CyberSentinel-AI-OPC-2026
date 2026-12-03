"""
Configuration and environment validation for Day-8 Sweet Crumbs Multi-Agent System.
Never prints or logs actual secret values.
"""

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Dict, List
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent

# Load root .env first, then allow Day-8/.env overrides if present
load_dotenv(REPO_ROOT / ".env")
load_dotenv(BASE_DIR / ".env", override=True)


@dataclass(frozen=True)
class Day8Config:
    groq_api_key: str
    groq_model: str
    groq_base_url: str
    data_dir: Path
    orders_csv: Path
    checkpoint_db: Path
    log_file: Path


def load_config(base_dir: Path | None = None) -> Day8Config:
    """Load Day-8 configuration from environment variables."""
    target_dir = base_dir or BASE_DIR
    data_dir = target_dir / "data"
    return Day8Config(
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        groq_model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip() or "openai/gpt-oss-20b",
        groq_base_url=os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1").strip()
        or "https://api.groq.com/openai/v1",
        data_dir=data_dir,
        orders_csv=data_dir / "orders.csv",
        checkpoint_db=data_dir / "checkpoints.sqlite",
        log_file=target_dir / "team.log",
    )


def validate_config(cfg: Day8Config, require_groq: bool = False) -> Dict[str, List[str]]:
    """
    Validate startup configuration safely without exposing secret values.
    Returns {'errors': [...], 'warnings': [...]}.
    """
    errors: List[str] = []
    warnings: List[str] = []

    if not cfg.groq_api_key:
        msg = "GROQ_API_KEY is not set. Deterministic tools will still run, but LLM phrasing uses safe local fallback."
        if require_groq:
            errors.append(msg)
        else:
            warnings.append(msg)

    return {"errors": errors, "warnings": warnings}
