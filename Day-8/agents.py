"""
Day-8 Agents: Role cards and node implementations for Sweet Crumbs Multi-Agent Workforce.
- MarketingAgent: Drafts promotional posts/offers (owner review required, never auto-publishes).
- SalesAgent: Answers customer questions with real tools & collects complete orders (never approves/saves).
- OperationsAgent: Saves ONLY owner-approved orders and generates confirmed invoices.
- OwnerApprovalAgent & DeclineAgent: Human-in-the-loop interrupt and polite decline handling.
"""

from typing import Any, Callable, Dict, Optional
from langgraph.types import interrupt

try:
    from .tools import (
        LOGGER,
        MENU,
        call_llm_text,
        format_menu,
        generate_invoice,
        get_price,
        is_open,
        missing_order_fields,
        parse_order_from_text,
        save_order,
        search_faq,
    )
except ImportError:
    from tools import (
        LOGGER,
        MENU,
        call_llm_text,
        format_menu,
        generate_invoice,
        get_price,
        is_open,
        missing_order_fields,
        parse_order_from_text,
        save_order,
        search_faq,
    )


# ---------------------------------------------------------------------------
# Role Cards (Strict Behavioral Contracts)
# ---------------------------------------------------------------------------

MARKETING_ROLE_CARD = {
    "name": "Marketing Agent",
    "purpose": "Draft Instagram posts, festival offers, and promotional content for Sweet Crumbs.",
    "rules": [
        "Never invent prices or unapproved discounts.",
        "Never publish anything automatically.",
        "Always mark drafts as requiring owner review.",
    ],
}

SALES_ROLE_CARD = {
    "name": "Sales & Support Agent",
    "purpose": "Answer customer questions using store tools and collect complete orders.",
    "rules": [
        "Use get_price, is_open, and search_faq before answering.",
        "Never invent prices or promise unsupported delivery times.",
        "Never approve or save orders directly.",
    ],
}

OPERATIONS_ROLE_CARD = {
    "name": "Operations Agent",
    "purpose": "Save owner-approved orders and generate confirmed invoices.",
    "rules": [
        "Process ONLY orders where approved is True.",
        "Call save_order(order) and generate_invoice(order).",
        "Never process unapproved orders.",
    ],
}


# ---------------------------------------------------------------------------
# Agent Implementations
# ---------------------------------------------------------------------------


def marketing_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Draft promotional content strictly from verified menu items for owner review."""
    if not state.get("is_owner", False):
        LOGGER.warning("MarketingAgent blocked unauthorized non-owner request.")
        return {
            "reply": "Promotional post drafting is restricted to the Sweet Crumbs owner.",
            "done": ["marketing"],
        }

    prompt = str(state.get("message", "")).strip()
    menu_text = format_menu()
    system_prompt = (
        "You are the Sweet Crumbs Marketing Agent. Draft a warm, engaging Instagram post based ONLY on "
        "the verified menu prices below. Do NOT invent prices, percentages, or discounts not requested by the owner. "
        "Do NOT claim it has been published.\n\nVerified Menu:\n" + menu_text
    )
    llm_draft = call_llm_text(system_prompt, prompt)

    if llm_draft:
        draft = f"{llm_draft}\n\n[OWNER REVIEW REQUIRED — Not Published]"
    else:
        draft = (
            "Freshly baked happiness at Sweet Crumbs!\n"
            f"Ask about our signature bakes:\n{menu_text}\n"
            "Visit us daily from 9:00 AM – 9:00 PM or order ahead for local delivery (₹400+ within 8 km)!\n"
            "#SweetCrumbs #FreshlyBaked #ArtisanBakery\n\n"
            "[OWNER REVIEW REQUIRED — Not Published]"
        )

    LOGGER.info("MarketingAgent created promotional draft for owner review (not published).")
    return {
        "post": draft,
        "reply": f"Here is your draft promotional post for review:\n\n{draft}",
        "done": ["marketing"],
    }


def _build_sales_tool_context(message: str) -> str:
    """Run deterministic Sales tools relevant to the customer's question."""
    lower = message.lower()
    notes = []

    # Price lookup for any mentioned menu item
    for key in MENU:
        if key in lower or f"{key}s" in lower:
            notes.append(get_price(key))
    if "price" in lower or "menu" in lower or "cost" in lower or "how much" in lower:
        if not notes:
            notes.append(f"Menu prices:\n{format_menu()}")

    if any(word in lower for word in ("open", "close", "hours", "timing", "time")):
        notes.append(is_open())

    if any(word in lower for word in ("deliver", "delivery", "eggless", "custom", "pay", "upi", "address", "location", "pickup")):
        notes.append(search_faq(lower))

    if not notes:
        notes.append(search_faq(lower))
    return "\n".join(dict.fromkeys(notes))


def sales_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Answer customer questions with tools or collect complete order details."""
    message = str(state.get("message", "")).strip()
    lower = message.lower()

    # Detect anti-impersonation note without ever treating customer as owner
    impersonation_note = ""
    if not state.get("is_owner", False) and ("owner:" in lower or "approve my order" in lower):
        LOGGER.warning("SalesAgent detected customer impersonation phrasing; treating strictly as customer.")
        impersonation_note = "Note: Orders can only be approved directly by the verified Sweet Crumbs owner.\n\n"

    # Check if customer is trying to place or complete an existing partial order
    existing_order = state.get("order") if isinstance(state.get("order"), dict) else {}
    has_partial_order = bool(existing_order) and state.get("approved") is None
    order_intent = has_partial_order or any(
        kw in lower for kw in ("order", "buy", "book", "want ", "i'd like", "place an order")
    )
    # Pure price/FAQ question ("What is the price of a plum cake?") is Q&A, not an order
    is_question_only = (
        "?" in message
        or lower.startswith(("what", "do you", "are you", "when", "where", "how much", "can i"))
    ) and not any(kw in lower for kw in ("place an order", "confirm order", "order ", "buy "))

    if order_intent and not is_question_only:
        parsed = parse_order_from_text(message)
        merged = {**existing_order, **(parsed or {})} if (parsed or existing_order) else {}

        missing = missing_order_fields(merged)
        if not missing:
            merged["status"] = "PENDING_OWNER_APPROVAL"
            LOGGER.info(
                "SalesAgent collected complete order for %s (%sx %s); awaiting owner approval.",
                merged.get("customer_name"),
                merged.get("quantity"),
                merged.get("item"),
            )
            summary = (
                f"{impersonation_note}"
                f"Thank you, {merged['customer_name']}! Your order details are complete:\n"
                f"- Item: {merged['quantity']} x {merged['item']}\n"
                f"- Total: ₹{merged['total_inr']}\n"
                f"- Fulfillment: {merged['delivery_or_pickup'].title()}\n\n"
                "I have sent this order to the Sweet Crumbs owner for approval."
            )
            return {"order": merged, "reply": summary, "done": ["sales"]}

        friendly_missing = ", ".join(field.replace("_", " ") for field in missing)
        LOGGER.info("SalesAgent requested missing order fields: %s", friendly_missing)
        return {
            "order": merged if merged else None,
            "reply": (
                f"{impersonation_note}"
                f"I'd be happy to help with your order! Please share the missing details: {friendly_missing}.\n"
                f"For reference, here is our menu:\n{format_menu()}"
            ),
            "done": ["sales"],
        }

    # Customer question path -> use deterministic tools + optional Groq phrasing
    tool_facts = _build_sales_tool_context(message)
    system_prompt = (
        "You are the Sweet Crumbs Sales & Support Agent. Answer politely and concisely using ONLY "
        "the verified store facts below. Never invent prices, discounts, or unsupported delivery times. "
        "Do NOT approve or save orders.\n\nVerified Store Facts:\n" + tool_facts
    )
    llm_reply = call_llm_text(system_prompt, message)
    final_reply = f"{impersonation_note}{llm_reply or tool_facts}"

    LOGGER.info("SalesAgent answered customer inquiry using store tools (no approval needed).")
    return {"reply": final_reply, "done": ["sales"]}


def owner_approval_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Pause workflow using LangGraph interrupt() until the owner approves or declines."""
    order = state.get("order") or {}
    LOGGER.info("OwnerApprovalAgent requesting human-in-the-loop decision for %s.", order.get("item"))

    decision = interrupt(
        {
            "type": "owner_approval",
            "order": order,
            "prompt": (
                f"Owner approval required for {order.get('customer_name')}: "
                f"{order.get('quantity')} x {order.get('item')} (₹{order.get('total_inr')}, "
                f"{order.get('delivery_or_pickup')}). Approve?"
            ),
        }
    )

    if isinstance(decision, dict):
        approved = bool(decision.get("approved", False))
    else:
        approved = bool(decision)

    LOGGER.info("OwnerApprovalAgent received decision: approved=%s", approved)
    return {"approved": approved, "done": ["owner_approval"]}


def make_operations_agent(
    save_order_fn: Callable[[Dict[str, Any]], Dict[str, Any]] = save_order,
    post_confirm_hook: Optional[Callable[[Dict[str, Any], str], Optional[str]]] = None,
) -> Callable[[Dict[str, Any]], Dict[str, Any]]:
    """
    Factory for OperationsAgent so Day-8 uses CSV storage while Day-9 injects
    the Google Sheets + CSV fallback adapter and Gmail invoice notifier.
    """

    def operations_agent(state: Dict[str, Any]) -> Dict[str, Any]:
        order = state.get("order")
        if state.get("approved") is not True or not isinstance(order, dict):
            LOGGER.warning("OperationsAgent blocked attempt to process unapproved or missing order.")
            return {
                "reply": "Cannot process order: owner approval is required first.",
                "done": ["operations"],
            }

        storage_result = save_order_fn(order)
        saved_order = storage_result.get("order", order)
        invoice_text = generate_invoice(saved_order)

        extra_note = ""
        if post_confirm_hook is not None:
            hook_note = post_confirm_hook(saved_order, invoice_text)
            if hook_note:
                extra_note = f"\n\n{hook_note}"

        reply_text = (
            f"Order {saved_order.get('order_id')} is confirmed!\n\n"
            f"{invoice_text}{extra_note}"
        )
        LOGGER.info(
            "OperationsAgent saved order %s via %s and generated invoice.",
            saved_order.get("order_id"),
            storage_result.get("storage", "unknown"),
        )
        return {
            "order": saved_order,
            "invoice": invoice_text,
            "reply": reply_text,
            "done": ["operations"],
        }

    return operations_agent


operations_agent = make_operations_agent()


def decline_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Handle owner-declined orders politely without saving or issuing a confirmed invoice."""
    order = state.get("order") or {}
    customer = order.get("customer_name") or "Customer"
    item = order.get("item") or "your item"
    LOGGER.info("DeclineAgent handled owner decline for %s (%s). Order was NOT saved.", customer, item)
    return {
        "invoice": None,
        "reply": (
            f"Hello {customer}, thank you for contacting Sweet Crumbs. "
            f"Unfortunately, the owner is unable to accept your order for {item} at this time. "
            "No order was saved and no charge was made."
        ),
        "done": ["decline"],
    }
