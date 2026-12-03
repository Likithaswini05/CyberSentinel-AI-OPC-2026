"""
Day-9 Agents: Reuses Day-8 Marketing, Sales, OwnerApproval, and Decline agents,
and injects Day-9's Google Sheets + CSV fallback save_order adapter and Gmail
SMTP invoice notifier into OperationsAgent.
"""

from typing import Any, Callable, Dict, Optional

try:
    from .config import Day9Config, load_day9_config
    from .tools import save_order, send_invoice_email
except ImportError:
    from config import Day9Config, load_day9_config
    from tools import save_order, send_invoice_email

from day8.agents import (
    decline_agent,
    make_operations_agent,
    marketing_agent,
    owner_approval_agent,
    sales_agent,
)


def make_day9_operations_agent(
    cfg: Day9Config | None = None,
    save_order_fn: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None,
    email_fn: Optional[Callable[[Dict[str, Any], str], Dict[str, Any]]] = None,
):
    """Build OperationsAgent configured with Day-9 storage adapter and Gmail notifier."""
    config = cfg or load_day9_config()
    storage_fn = save_order_fn or (lambda order: save_order(order, cfg=config))
    notifier_fn = email_fn or (lambda order, inv: send_invoice_email(order, inv, cfg=config))

    def _notify_after_save(saved_order: Dict[str, Any], invoice_text: str) -> str:
        email_res = notifier_fn(saved_order, invoice_text)
        if email_res.get("sent"):
            return "Invoice email copy was sent via Gmail SMTP."
        reason = email_res.get("error") or email_res.get("reason") or "Email not sent"
        return f"Note: Order was saved, but invoice email was not sent ({reason})."

    return make_operations_agent(
        save_order_fn=storage_fn,
        post_confirm_hook=_notify_after_save,
    )


day9_operations_agent = make_day9_operations_agent()

__all__ = [
    "marketing_agent",
    "sales_agent",
    "owner_approval_agent",
    "decline_agent",
    "day9_operations_agent",
    "make_day9_operations_agent",
]
