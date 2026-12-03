"""
Day-9 Team Graph: Wires Day-8 Supervisor & LangGraph architecture with Day-9's
persistent SQLite checkpointer, Google Sheets/CSV adapter, and Gmail invoice notifier.
"""

from typing import Optional

try:
    from .agents import make_day9_operations_agent
    from .config import Day9Config, load_day9_config
except ImportError:
    from agents import make_day9_operations_agent
    from config import Day9Config, load_day9_config

from day8.team import (
    SupervisorDecision,
    TeamState,
    build_team_graph,
    create_checkpointer,
    run_team_turn,
)


def build_day9_graph(
    cfg: Day9Config | None = None,
    checkpointer=None,
    save_order_fn=None,
    email_fn=None,
    llm_router=None,
):
    """Build the compiled LangGraph workflow for Day-9 capstone."""
    config = cfg or load_day9_config()
    ops_node = make_day9_operations_agent(
        cfg=config,
        save_order_fn=save_order_fn,
        email_fn=email_fn,
    )
    saver = checkpointer if checkpointer is not None else create_checkpointer(db_path=config.checkpoint_db)
    return build_team_graph(
        operations_node=ops_node,
        checkpointer=saver,
        llm_router=llm_router,
    )


__all__ = [
    "TeamState",
    "SupervisorDecision",
    "build_day9_graph",
    "run_team_turn",
]
