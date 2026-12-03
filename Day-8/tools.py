"""
Day-8 Tools: Logging, Groq LLM wrapper, Sweet Crumbs menu/business tools,
order validation, CSV order storage, and invoice generation.
"""

import csv
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple, Type
from uuid import uuid4

from openai import OpenAI
from pydantic import BaseModel

try:
    from .config import BASE_DIR, Day8Config, load_config
except ImportError:
    from config import BASE_DIR, Day8Config, load_config


# ---------------------------------------------------------------------------
# Privacy-Safe Logging (Terminal + team.log)
# ---------------------------------------------------------------------------

_PHONE_PATTERN = re.compile(r"(?<!\d)(\+?\d[\d\-\s]{7,}\d)(?!\d)")


def mask_phone(text: str) -> str:
    """Mask phone numbers so full customer phone numbers are never logged."""
    def _repl(match: re.Match[str]) -> str:
        digits = re.sub(r"\D", "", match.group(1))
        if len(digits) < 7:
            return match.group(0)
        return f"{'*' * max(4, len(digits) - 2)}{digits[-2:]}"

    return _PHONE_PATTERN.sub(_repl, str(text))


class SensitiveDataFilter(logging.Filter):
    """Sanitize logs to prevent leaking phone numbers, API keys, or passwords."""

    _SECRET_PATTERN = re.compile(
        r"(gsk_[A-Za-z0-9_]+|AIza[A-Za-z0-9_\-]+|\d{9,10}:[A-Za-z0-9_\-]{20,})"
    )

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        sanitized = self._SECRET_PATTERN.sub("[REDACTED_SECRET]", msg)
        sanitized = mask_phone(sanitized)
        record.msg = sanitized
        record.args = ()
        return True


def setup_logging(log_path: Path | None = None) -> logging.Logger:
    """Configure logger writing to both terminal and team.log."""
    target_log = log_path or (BASE_DIR / "team.log")
    target_log.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("sweet_crumbs")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    # Avoid adding duplicate handlers when imported across tests/modules
    existing_paths = {
        getattr(h, "baseFilename", None)
        for h in logger.handlers
        if isinstance(h, logging.FileHandler)
    }
    target_resolved = str(target_log.resolve())

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    privacy_filter = SensitiveDataFilter()

    if not any(isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler) for h in logger.handlers):
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        stream_handler.addFilter(privacy_filter)
        logger.addHandler(stream_handler)

    if target_resolved not in existing_paths:
        file_handler = logging.FileHandler(target_log, encoding="utf-8")
        file_handler.setFormatter(formatter)
        file_handler.addFilter(privacy_filter)
        logger.addHandler(file_handler)

    return logger


LOGGER = setup_logging()


# ---------------------------------------------------------------------------
# Authoritative Sweet Crumbs Menu, Store Hours & FAQ
# ---------------------------------------------------------------------------

MENU: Dict[str, Dict[str, Any]] = {
    "plum cake": {
        "display_name": "Rich Plum Cake (500g)",
        "price_inr": 850,
        "category": "Festive Cakes",
    },
    "chocolate truffle cake": {
        "display_name": "Chocolate Truffle Cake (500g)",
        "price_inr": 750,
        "category": "Cakes",
    },
    "red velvet cupcake": {
        "display_name": "Red Velvet Cupcake",
        "price_inr": 110,
        "category": "Cupcakes",
    },
    "butter croissant": {
        "display_name": "Butter Croissant",
        "price_inr": 120,
        "category": "Pastries",
    },
    "blueberry muffin": {
        "display_name": "Blueberry Muffin",
        "price_inr": 140,
        "category": "Muffins",
    },
    "cinnamon roll": {
        "display_name": "Glazed Cinnamon Roll",
        "price_inr": 130,
        "category": "Pastries",
    },
}

STORE_HOURS = {"open_hour": 9, "close_hour": 21}

FAQ_ENTRIES: List[Tuple[Tuple[str, ...], str]] = [
    (
        ("deliver", "delivery", "shipping", "home"),
        "Yes! Sweet Crumbs offers local delivery within 8 km for orders of ₹400 or more "
        "(standard delivery window: 45–90 minutes). Store pickup is also available.",
    ),
    (
        ("eggless", "vegan", "vegetarian"),
        "Eggless options are available for Chocolate Truffle Cake, Plum Cake, and Red Velvet Cupcakes upon request.",
    ),
    (
        ("custom", "birthday", "wedding", "advance"),
        "Custom celebration cakes require at least 24 hours advance notice.",
    ),
    (
        ("payment", "upi", "cash", "pay", "card"),
        "We accept UPI and Cash on Pickup/Delivery once the owner confirms your order.",
    ),
    (
        ("address", "location", "where", "pickup"),
        "Sweet Crumbs Bakery is located at 24 Bakery Lane, Main Market (open 9:00 AM – 9:00 PM daily).",
    ),
]


def _normalize_item_key(item_name: str) -> Optional[str]:
    """Match user-supplied item text to a canonical MENU key."""
    text = str(item_name or "").lower().strip()
    if not text:
        return None
    if text in MENU:
        return text
    for key in MENU:
        if key in text or text in key:
            return key
    # Handle plural forms like "plum cakes" or "cupcakes"
    singular = text.rstrip("s")
    for key in MENU:
        if key in singular or singular in key:
            return key
    return None


def get_price(item_name: str) -> str:
    """Return authoritative price information for a bakery item."""
    key = _normalize_item_key(item_name)
    if not key:
        available = ", ".join(item["display_name"] for item in MENU.values())
        return f"'{item_name}' is not on our menu. Available items: {available}."
    info = MENU[key]
    return f"{info['display_name']} costs ₹{info['price_inr']}."


def is_open(hour: Optional[int] = None) -> str:
    """Report whether Sweet Crumbs is currently open (9:00 AM - 9:00 PM)."""
    check_hour = datetime.now().hour if hour is None else hour
    if STORE_HOURS["open_hour"] <= check_hour < STORE_HOURS["close_hour"]:
        return "Yes, Sweet Crumbs is currently OPEN (daily hours: 9:00 AM – 9:00 PM)."
    return "Sweet Crumbs is currently CLOSED (daily hours: 9:00 AM – 9:00 PM). You can still leave an order request for owner review."


def search_faq(query: str) -> str:
    """Search Sweet Crumbs FAQ entries by keyword."""
    q = str(query or "").lower()
    matches = [answer for keywords, answer in FAQ_ENTRIES if any(kw in q for kw in keywords)]
    if matches:
        return " ".join(matches)
    return (
        "Sweet Crumbs is open 9:00 AM – 9:00 PM daily, offers local delivery within 8 km on orders ≥ ₹400, "
        "and accepts UPI or Cash on Pickup/Delivery."
    )


def format_menu() -> str:
    """Return a clean menu summary string."""
    lines = [f"- {v['display_name']}: ₹{v['price_inr']}" for v in MENU.values()]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Order Validation, CSV Storage & Invoice Generation
# ---------------------------------------------------------------------------

CSV_HEADERS = [
    "order_id",
    "created_at",
    "customer_name",
    "item",
    "quantity",
    "unit_price_inr",
    "total_inr",
    "delivery_or_pickup",
    "contact",
    "status",
]


def parse_order_from_text(message: str) -> Optional[Dict[str, Any]]:
    """
    Deterministically extract structured order details from a customer message.
    Also extracts follow-up customer_name / mode / contact when item was provided earlier.
    """
    text = str(message or "").strip()
    if not text:
        return None

    item_key = None
    for key in MENU:
        if key in text.lower() or f"{key}s" in text.lower():
            item_key = key
            break

    # Detect quantity before the item or explicit "qty/quantity"
    qty = None
    qty_match = re.search(r"(?:qty|quantity|order)\s*[:=]?\s*(\d+)", text, re.IGNORECASE)
    if not qty_match and item_key:
        qty_match = re.search(rf"\b(\d+)\s+(?:x\s+)?{re.escape(item_key)}s?\b", text, re.IGNORECASE)
    if qty_match:
        qty = max(1, int(qty_match.group(1)))

    # Extract customer name
    name_match = re.search(
        r"(?:name\s*[:=]\s*|for\s+|i am\s+|my name is\s+)([A-Za-z][A-Za-z\s]{1,40}?)(?=,|\.|;|\bphone\b|\bcontact\b|\bemail\b|\bdelivery\b|\bpickup\b|$)",
        text,
        re.IGNORECASE,
    )
    customer_name = name_match.group(1).strip() if name_match else ""

    # Extract contact (email or phone)
    email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    phone_match = re.search(r"(?<!\d)(\+?\d[\d\-\s]{7,}\d)(?!\d)", text)
    contact = ""
    if email_match:
        contact = email_match.group(0).strip()
    elif phone_match:
        contact = phone_match.group(1).strip()

    # Extract delivery or pickup
    lower = text.lower()
    if "delivery" in lower or "deliver" in lower:
        mode = "delivery"
    elif "pickup" in lower or "pick up" in lower or "pick-up" in lower:
        mode = "pickup"
    else:
        mode = ""

    if not item_key and not any((customer_name, contact, mode)):
        return None

    result: Dict[str, Any] = {}
    if item_key:
        final_qty = qty if qty is not None else 1
        result.update(
            {
                "item": MENU[item_key]["display_name"],
                "item_key": item_key,
                "quantity": final_qty,
                "unit_price_inr": MENU[item_key]["price_inr"],
                "total_inr": MENU[item_key]["price_inr"] * final_qty,
            }
        )
    if customer_name:
        result["customer_name"] = customer_name
    if mode:
        result["delivery_or_pickup"] = mode
    if contact:
        result["contact"] = contact
    return result


def missing_order_fields(order: Optional[Dict[str, Any]]) -> List[str]:
    """Return list of missing required order fields."""
    if not isinstance(order, dict):
        return ["item", "quantity", "customer_name", "delivery_or_pickup", "contact"]
    required = ["item", "quantity", "customer_name", "delivery_or_pickup", "contact"]
    missing = []
    for field_name in required:
        val = order.get(field_name)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field_name)
    return missing


def save_order_csv(order: Dict[str, Any], csv_path: Path | None = None) -> Dict[str, Any]:
    """Persist an approved order to a local CSV file."""
    cfg = load_config()
    target_path = csv_path or cfg.orders_csv
    target_path.parent.mkdir(parents=True, exist_ok=True)

    order_id = str(order.get("order_id") or f"SC-{uuid4().hex[:6].upper()}")
    created_at = str(order.get("created_at") or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"))
    unit_price = int(order.get("unit_price_inr", 0))
    quantity = int(order.get("quantity", 1))
    total = int(order.get("total_inr", unit_price * quantity))

    enriched = {
        **order,
        "order_id": order_id,
        "created_at": created_at,
        "unit_price_inr": unit_price,
        "quantity": quantity,
        "total_inr": total,
        "status": "CONFIRMED",
    }

    file_exists = target_path.exists() and target_path.stat().st_size > 0
    with target_path.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_HEADERS)
        if not file_exists:
            writer.writeheader()
        writer.writerow({k: enriched.get(k, "") for k in CSV_HEADERS})

    LOGGER.info("Order %s saved to CSV storage (%s)", order_id, target_path.name)
    return {
        "saved": True,
        "storage": "csv",
        "order_id": order_id,
        "path": str(target_path),
        "order": enriched,
    }


def save_order(order: Dict[str, Any], csv_path: Path | None = None) -> Dict[str, Any]:
    """
    Day-8 storage entry point. Day-9 wraps this same signature via Adapter Pattern
    to support Google Sheets + CSV fallback.
    """
    return save_order_csv(order, csv_path=csv_path)


def generate_invoice(order: Dict[str, Any]) -> str:
    """Generate a formatted invoice for an owner-approved order."""
    order_id = order.get("order_id", "PENDING")
    created_at = order.get("created_at", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"))
    unit_price = int(order.get("unit_price_inr", 0))
    quantity = int(order.get("quantity", 1))
    total = int(order.get("total_inr", unit_price * quantity))

    return (
        "========================================\n"
        "         SWEET CRUMBS BAKERY\n"
        "           TAX INVOICE (CONFIRMED)\n"
        "========================================\n"
        f"Order ID     : {order_id}\n"
        f"Date (UTC)   : {created_at}\n"
        f"Customer     : {order.get('customer_name', 'Customer')}\n"
        f"Fulfillment  : {str(order.get('delivery_or_pickup', 'pickup')).title()}\n"
        "----------------------------------------\n"
        f"Item         : {order.get('item', 'Bakery Item')}\n"
        f"Quantity     : {quantity}\n"
        f"Unit Price   : ₹{unit_price}\n"
        f"Total Due    : ₹{total}\n"
        "========================================"
    )


# ---------------------------------------------------------------------------
# Groq LLM Helper (Optional Live LLM, Safe Offline Fallback)
# ---------------------------------------------------------------------------


def get_groq_client(cfg: Day8Config | None = None) -> Optional[OpenAI]:
    """Create a Groq-backed OpenAI client if GROQ_API_KEY is available."""
    config = cfg or load_config()
    if not config.groq_api_key:
        return None
    return OpenAI(api_key=config.groq_api_key, base_url=config.groq_base_url)


def call_llm_text(system_prompt: str, user_prompt: str, cfg: Day8Config | None = None) -> Optional[str]:
    """Call Groq chat completions safely; returns None if unconfigured or unreachable."""
    config = cfg or load_config()
    client = get_groq_client(config)
    if client is None:
        return None
    try:
        response = client.chat.completions.create(
            model=config.groq_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            max_tokens=450,
        )
        content = response.choices[0].message.content
        return content.strip() if content else None
    except Exception as exc:
        LOGGER.warning("LLM call failed; using deterministic fallback (%s)", type(exc).__name__)
        return None


def call_llm_structured(
    system_prompt: str,
    user_prompt: str,
    schema_cls: Type[BaseModel],
    cfg: Day8Config | None = None,
) -> Optional[BaseModel]:
    """
    Request JSON matching a Pydantic schema from Groq and validate it strictly.
    Returns None on failure so caller can fall back safely.
    """
    config = cfg or load_config()
    client = get_groq_client(config)
    if client is None:
        return None
    schema_hint = json.dumps(schema_cls.model_json_schema(), indent=2)
    full_system = (
        f"{system_prompt}\n\nRespond ONLY with valid JSON matching this schema:\n{schema_hint}"
    )
    try:
        response = client.chat.completions.create(
            model=config.groq_model,
            messages=[
                {"role": "system", "content": full_system},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.0,
            max_tokens=250,
            response_format={"type": "json_object"},
        )
        raw = response.choices[0].message.content or ""
        return schema_cls.model_validate_json(raw)
    except Exception as exc:
        LOGGER.warning("Structured LLM routing failed (%s); falling back to rules.", type(exc).__name__)
        return None
