"""
Day-8 Team Graph: Shared TeamState contract, Supervisor pattern with Pydantic
Structured Output + hard safety guardrails, SQLite checkpointer, and GraphRecursionError protection.

TeamState Field Ownership Contract:
- message  : Caller input (read by supervisor, sales, marketing)
- is_owner : Authenticated caller identity (read by supervisor, marketing, sales; never set from message text)
- reply    : Written by active terminal responder (sales, marketing, operations, decline, fallback)
- order    : Written by sales (collected order) and updated with order_id/status by operations
- approved : Written ONLY by owner_approval via human-in-the-loop interrupt()
- invoice  : Written ONLY by operations (None when declined or Q&A)
- post     : Written ONLY by marketing (promotional draft for owner review)
- done     : Accumulated unique list of completed agent names (prevents repeat loops)
- next     : Written ONLY by supervisor to route the next graph edge
"""

import operator
import sqlite3
from typing import Annotated, Any, Callable, Dict, List, Literal, Optional, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from pydantic import BaseModel, Field

try:
    from langgraph.checkpoint.sqlite import SqliteSaver
except ImportError:  # pragma: no cover
    SqliteSaver = None

try:
    from .agents import (
        decline_agent,
        marketing_agent,
        operations_agent,
        owner_approval_agent,
        sales_agent,
    )
    from .config import load_config
    from .tools import LOGGER, call_llm_structured, missing_order_fields
except ImportError:
    from agents import (
        decline_agent,
        marketing_agent,
        operations_agent,
        owner_approval_agent,
        sales_agent,
    )
    from config import load_config
    from tools import LOGGER, call_llm_structured, missing_order_fields


VALID_NEXT_CHOICES = Literal[
    "marketing",
    "sales",
    "owner_approval",
    "operations",
    "decline",
    "FINISH",
]


class SupervisorDecision(BaseModel):
    """Structured output schema used when the LLM assists Supervisor routing."""

    next_agent: VALID_NEXT_CHOICES
    reason: str = Field(min_length=3, max_length=200)


def _merge_unique(existing: List[str], new_items: List[str]) -> List[str]:
    """
    Reducer that keeps executed agent names unique and ordered within a turn.
    Passing ['__RESET__'] clears prior turn history when a new user message starts.
    """
    if new_items and new_items[0] == "__RESET__":
        return [item for item in new_items[1:] if item]
    merged = list(existing or [])
    for item in new_items or []:
        if item and item != "__RESET__" and item not in merged:
            merged.append(item)
    return merged


class TeamState(TypedDict, total=False):
    message: str
    is_owner: bool
    reply: str
    order: Optional[Dict[str, Any]]
    approved: Optional[bool]
    invoice: Optional[str]
    post: Optional[str]
    done: Annotated[List[str], _merge_unique]
    next: str


def decide_next_step(
    state: TeamState,
    llm_router: Optional[Callable[[str, str], Optional[SupervisorDecision]]] = None,
) -> SupervisorDecision:
    """
    Supervisor decision engine:
    1. Enforce mandatory deterministic safety & workflow rules FIRST.
    2. Use LLM structured judgment only for ambiguous initial intent when needed.
    """
    done = set(state.get("done") or [])
    order = state.get("order")
    approved = state.get("approved")
    is_owner = bool(state.get("is_owner", False))
    message = str(state.get("message", "")).strip()
    lower = message.lower()

    # Security rule: customers cannot impersonate the owner by typing "Owner:"
    if not is_owner and ("owner:" in lower or "owner :" in lower):
        LOGGER.warning("Supervisor blocked owner impersonation text from unauthenticated customer.")

    # Terminal completion guardrails
    if any(agent in done for agent in ("marketing", "operations", "decline")):
        return SupervisorDecision(next_agent="FINISH", reason="Terminal agent already completed task.")

    # Post-approval deterministic routing
    if approved is True:
        if isinstance(order, dict) and not missing_order_fields(order) and "operations" not in done:
            return SupervisorDecision(next_agent="operations", reason="Order approved by owner; routing to Operations.")
        return SupervisorDecision(next_agent="FINISH", reason="No valid approved order to process.")

    if approved is False:
        if "decline" not in done:
            return SupervisorDecision(next_agent="decline", reason="Order declined by owner; routing to DeclineAgent.")
        return SupervisorDecision(next_agent="FINISH", reason="Decline already handled.")

    # Complete order collected -> mandatory owner approval interrupt
    if isinstance(order, dict) and not missing_order_fields(order) and approved is None:
        if "owner_approval" not in done:
            return SupervisorDecision(
                next_agent="owner_approval",
                reason="Complete order collected; requesting owner approval.",
            )
        return SupervisorDecision(next_agent="FINISH", reason="Approval step already ran.")

    # Once Sales finishes a Q&A or incomplete order reply, stop and wait for user
    if "sales" in done:
        return SupervisorDecision(next_agent="FINISH", reason="Sales answered inquiry or requested missing fields.")

    # Initial routing: Marketing (owner-only) vs Sales
    if not is_owner:
        return SupervisorDecision(next_agent="sales", reason="Authenticated as customer; routing to Sales.")

    promo_keywords = ("instagram", "post", "promo", "promotion", "offer", "campaign", "festival", "marketing")
    if any(kw in lower for kw in promo_keywords):
        if "marketing" not in done:
            return SupervisorDecision(next_agent="marketing", reason="Owner requested promotional content.")

    # Use LLM structured routing only when owner intent is ambiguous
    router_fn = llm_router or (
        lambda sys_p, usr_p: call_llm_structured(sys_p, usr_p, SupervisorDecision)
    )
    decision = router_fn(
        "Route this Sweet Crumbs owner message to 'marketing' (promotional post/offer) or 'sales' (menu/order/FAQ). "
        "Choose 'FINISH' only if no action is needed.",
        f"Message: {message}\nAlready executed: {sorted(done)}",
    )
    if decision is not None:
        chosen = decision.next_agent
        if chosen in {"marketing", "sales", "FINISH"} and chosen not in done:
            return decision
        LOGGER.warning("Supervisor rejected invalid/repeated LLM choice '%s'; falling back safely.", chosen)

    return SupervisorDecision(next_agent="sales", reason="Defaulting ambiguous request to Sales.")


def make_supervisor_node(
    llm_router: Optional[Callable[[str, str], Optional[SupervisorDecision]]] = None,
) -> Callable[[TeamState], Dict[str, Any]]:
    """Create the LangGraph supervisor node."""

    def supervisor_node(state: TeamState) -> Dict[str, Any]:
        decision = decide_next_step(state, llm_router=llm_router)
        LOGGER.info("Supervisor -> %s (%s)", decision.next_agent, decision.reason)
        return {"next": decision.next_agent}

    return supervisor_node


def _route_from_supervisor(state: TeamState) -> str:
    """Map state['next'] to a valid graph node or END."""
    nxt = state.get("next", "FINISH")
    if nxt in {"marketing", "sales", "owner_approval", "operations", "decline"}:
        return nxt
    return END


def create_checkpointer(db_path=None):
    """Create a persistent SQLite checkpointer when available, else InMemorySaver."""
    cfg = load_config()
    target_db = db_path or cfg.checkpoint_db
    if SqliteSaver is not None:
        target_db.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(target_db), check_same_thread=False)
        return SqliteSaver(conn)
    LOGGER.warning("langgraph-checkpoint-sqlite unavailable; using InMemorySaver.")
    return InMemorySaver()


def build_team_graph(
    operations_node: Callable[[Dict[str, Any]], Dict[str, Any]] = operations_agent,
    checkpointer=None,
    llm_router: Optional[Callable[[str, str], Optional[SupervisorDecision]]] = None,
):
    """Compile the Sweet Crumbs Supervisor multi-agent LangGraph workflow."""
    graph = StateGraph(TeamState)

    graph.add_node("supervisor", make_supervisor_node(llm_router=llm_router))
    graph.add_node("marketing", marketing_agent)
    graph.add_node("sales", sales_agent)
    graph.add_node("owner_approval", owner_approval_agent)
    graph.add_node("operations", operations_node)
    graph.add_node("decline", decline_agent)

    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges(
        "supervisor",
        _route_from_supervisor,
        {
            "marketing": "marketing",
            "sales": "sales",
            "owner_approval": "owner_approval",
            "operations": "operations",
            "decline": "decline",
            END: END,
        },
    )

    for worker in ("marketing", "sales", "owner_approval", "operations", "decline"):
        graph.add_edge(worker, "supervisor")

    saver = checkpointer if checkpointer is not None else create_checkpointer()
    return graph.compile(checkpointer=saver)


def run_team_turn(
    graph,
    thread_id: str,
    message: Optional[str] = None,
    is_owner: bool = False,
    resume_decision: Optional[bool] = None,
    recursion_limit: int = 15,
) -> Dict[str, Any]:
    """
    Execute or resume one workflow turn with recursion_limit=15 and GraphRecursionError handling.
    Returns {'interrupted': bool, 'interrupt_data': ..., 'state': dict}.
    """
    config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": recursion_limit,
    }

    try:
        if resume_decision is not None:
            result = graph.invoke(Command(resume=resume_decision), config=config)
        else:
            # Clear stale post/invoice and reset per-turn 'done' list for the new message;
            # also clear completed order/approval if a prior order finished on this thread.
            prior_state = {}
            try:
                snap = graph.get_state(config)
                prior_state = getattr(snap, "values", {}) or {}
            except Exception:
                prior_state = {}

            payload: TeamState = {
                "message": str(message or ""),
                "is_owner": bool(is_owner),
                "done": ["__RESET__"],
                "post": None,
                "invoice": None,
            }
            if prior_state.get("approved") is not None:
                payload["order"] = None
                payload["approved"] = None
            result = graph.invoke(payload, config=config)
    except GraphRecursionError:
        LOGGER.error("GraphRecursionError reached (limit=%s) on thread %s", recursion_limit, thread_id)
        return {
            "interrupted": False,
            "interrupt_data": None,
            "state": {
                "reply": (
                    "Sorry, our team hit a processing loop limit while handling that request. "
                    "Please rephrase your message or contact the Sweet Crumbs owner directly."
                ),
                "done": [],
            },
        }

    interrupts = result.get("__interrupt__")
    if interrupts:
        first = interrupts[0]
        interrupt_val = getattr(first, "value", first)
        return {"interrupted": True, "interrupt_data": interrupt_val, "state": result}

    return {"interrupted": False, "interrupt_data": None, "state": result}
