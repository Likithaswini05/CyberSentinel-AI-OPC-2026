"""
Day-8 Local Terminal Interface for Sweet Crumbs Multi-Agent Workforce.
Run: python Day-8/app.py
"""

from uuid import uuid4

try:
    from .config import load_config, validate_config
    from .team import build_team_graph, run_team_turn
except ImportError:
    from config import load_config, validate_config
    from team import build_team_graph, run_team_turn


def main() -> None:
    cfg = load_config()
    validation = validate_config(cfg, require_groq=False)
    for warn in validation["warnings"]:
        print(f"[WARN] {warn}")

    graph = build_team_graph()
    print("=" * 65)
    print("   Sweet Crumbs Multi-Agent Workforce (Day 8 Terminal)")
    print("=" * 65)
    print("Commands:")
    print("  - Type normally to chat as a Customer")
    print("  - Prefix with '/owner ' to simulate authenticated Owner session")
    print("  - Type 'exit' to quit\n")

    thread_id = f"cli-{uuid4().hex[:8]}"

    while True:
        try:
            raw = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not raw:
            continue
        if raw.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break

        is_owner = False
        user_msg = raw
        if raw.lower().startswith("/owner "):
            is_owner = True
            user_msg = raw[7:].strip()

        outcome = run_team_turn(graph, thread_id=thread_id, message=user_msg, is_owner=is_owner)

        if outcome["interrupted"]:
            info = outcome["interrupt_data"] or {}
            print(f"\n[OWNER APPROVAL REQUIRED]\n{info.get('prompt', 'Approve order?')}")
            choice = input("Owner decision (approve/decline): ").strip().lower()
            approved = choice in {"y", "yes", "approve", "approved"}
            outcome = run_team_turn(graph, thread_id=thread_id, resume_decision=approved)
            # Start a fresh thread after completing an order flow
            thread_id = f"cli-{uuid4().hex[:8]}"

        state = outcome["state"]
        print(f"\nAssistant:\n{state.get('reply', '')}\n")


if __name__ == "__main__":
    main()
