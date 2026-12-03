"""
Day-9 Local Terminal Interface for Sweet Crumbs Real-World Capstone
(Google Sheets + CSV Fallback Adapter + Gmail SMTP Invoice Notification).
Run: python Day-9/app.py
"""

from uuid import uuid4

try:
    from .config import load_day9_config, validate_day9_config
    from .team import build_day9_graph, run_team_turn
except ImportError:
    from config import load_day9_config, validate_day9_config
    from team import build_day9_graph, run_team_turn


def main() -> None:
    cfg = load_day9_config()
    validation = validate_day9_config(cfg, require_telegram=False)
    for warn in validation["warnings"]:
        print(f"[WARN] {warn}")

    graph = build_day9_graph(cfg=cfg)
    print("=" * 65)
    print("   Sweet Crumbs Real-World Capstone (Day 9 Terminal)")
    print("=" * 65)
    print("Commands:")
    print("  - Type normally to chat as a Customer")
    print("  - Prefix with '/owner ' to simulate authenticated Owner session")
    print("  - Type 'exit' to quit\n")

    thread_id = f"d9-cli-{uuid4().hex[:8]}"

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
            thread_id = f"d9-cli-{uuid4().hex[:8]}"

        state = outcome["state"]
        print(f"\nAssistant:\n{state.get('reply', '')}\n")


if __name__ == "__main__":
    main()
