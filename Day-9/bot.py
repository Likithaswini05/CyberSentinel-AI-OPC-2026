"""
Day-9 Telegram Bot Interface for Sweet Crumbs Multi-Agent Capstone.
Run: python Day-9/bot.py

Features:
- Async handlers with non-blocking asyncio.to_thread(...) LangGraph execution.
- /start and /myid commands + normal text-message handling + polling.
- Inline Approve / Decline buttons strictly authenticated by OWNER_CHAT_ID.
- Durable SQLite PendingRequestStore & persistent LangGraph checkpointer.
"""

import asyncio
from typing import Any, Dict, Optional
from uuid import uuid4

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

try:
    from .config import Day9Config, load_day9_config, validate_day9_config
    from .team import build_day9_graph, run_team_turn
    from .tools import PendingRequestStore
except ImportError:
    from config import Day9Config, load_day9_config, validate_day9_config
    from team import build_day9_graph, run_team_turn
    from tools import PendingRequestStore

from day8.tools import LOGGER


class BotController:
    """Encapsulates Telegram handlers cleanly for both live polling and pytest unit tests."""

    def __init__(
        self,
        cfg: Day9Config,
        graph: Any,
        pending_store: PendingRequestStore,
    ) -> None:
        self.cfg = cfg
        self.graph = graph
        self.pending_store = pending_store
        self._active_threads: Dict[str, str] = {}

    def _is_authenticated_owner(self, chat_id: int | str) -> bool:
        """Authenticate owner strictly by Telegram chat ID, never by message text."""
        return bool(self.cfg.owner_chat_id) and str(chat_id) == self.cfg.owner_chat_id

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if update.effective_message is None:
            return
        await update.effective_message.reply_text(
            "Welcome to Sweet Crumbs Bakery AI!\n"
            "Ask about menu prices, store hours, delivery, or send your order "
            "(item, quantity, name, delivery/pickup, and phone or email).\n\n"
            "Use /myid to view your Telegram chat ID."
        )

    async def myid_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if update.effective_message is None or update.effective_chat is None:
            return
        await update.effective_message.reply_text(
            f"Your Telegram Chat ID is: {update.effective_chat.id}"
        )

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if update.effective_message is None or update.effective_chat is None:
            return
        text = (update.effective_message.text or "").strip()
        if not text:
            await update.effective_message.reply_text("Please send a text message so our team can help you.")
            return

        chat_id = str(update.effective_chat.id)
        is_owner = self._is_authenticated_owner(chat_id)
        thread_id = self._active_threads.get(chat_id) or f"tg-{chat_id}-{uuid4().hex[:6]}"

        try:
            outcome = await asyncio.to_thread(
                run_team_turn,
                self.graph,
                thread_id=thread_id,
                message=text,
                is_owner=is_owner,
            )
        except Exception as exc:
            LOGGER.error("Telegram workflow failure (%s)", type(exc).__name__)
            await update.effective_message.reply_text(
                "Sorry, something went wrong while processing your request. Please try again shortly."
            )
            return

        if outcome["interrupted"]:
            info = outcome["interrupt_data"] or {}
            order = info.get("order") or {}
            self.pending_store.create_pending(thread_id=thread_id, customer_chat_id=chat_id, order=order)
            # Clear active thread so customer's next independent chat starts fresh
            self._active_threads.pop(chat_id, None)

            await update.effective_message.reply_text(
                "Thank you! Your order details are complete and have been sent to the Sweet Crumbs owner for approval."
            )

            keyboard = InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton("Approve", callback_data=f"approve:{thread_id}"),
                        InlineKeyboardButton("Decline", callback_data=f"decline:{thread_id}"),
                    ]
                ]
            )
            owner_prompt = (
                "New Order Awaiting Approval:\n"
                f"- Customer: {order.get('customer_name')}\n"
                f"- Item: {order.get('quantity')} x {order.get('item')}\n"
                f"- Total: ₹{order.get('total_inr')}\n"
                f"- Fulfillment: {order.get('delivery_or_pickup')}\n"
                f"- Request ID: {thread_id}"
            )
            await context.bot.send_message(
                chat_id=int(self.cfg.owner_chat_id) if self.cfg.owner_chat_id.lstrip("-").isdigit() else self.cfg.owner_chat_id,
                text=owner_prompt,
                reply_markup=keyboard,
            )
            return

        state = outcome["state"]
        # Keep thread alive only if Sales collected a partial order waiting for missing fields
        if state.get("order") and state.get("approved") is None:
            self._active_threads[chat_id] = thread_id
        else:
            self._active_threads.pop(chat_id, None)

        await update.effective_message.reply_text(
            state.get("reply") or "I'm sorry, I couldn't generate a response. Please try again."
        )

    async def handle_approval_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        if query is None or update.effective_chat is None:
            return

        caller_chat_id = str(update.effective_chat.id)
        if not self._is_authenticated_owner(caller_chat_id):
            LOGGER.warning("Unauthorized Telegram approval callback rejected (chat=%s).", caller_chat_id)
            await query.answer(
                "Unauthorized: only the Sweet Crumbs owner can approve or decline orders.",
                show_alert=True,
            )
            return

        data = str(query.data or "")
        if ":" not in data:
            await query.answer("Invalid approval action.", show_alert=True)
            return

        action, thread_id = data.split(":", 1)
        if action not in {"approve", "decline"}:
            await query.answer("Unsupported approval action.", show_alert=True)
            return

        approved = action == "approve"
        claim = self.pending_store.claim_decision(thread_id, approved=approved)

        if not claim["ok"]:
            reason = claim["reason"]
            if reason == "missing":
                await query.answer("This approval request was not found.", show_alert=True)
            elif reason == "expired":
                await query.answer("This approval request has expired.", show_alert=True)
                await query.edit_message_text("This order request expired before review.")
            else:
                await query.answer("This order was already processed (duplicate click blocked).", show_alert=True)
            return

        record = claim["record"]
        customer_chat_id = record["customer_chat_id"]

        try:
            outcome = await asyncio.to_thread(
                run_team_turn,
                self.graph,
                thread_id=thread_id,
                resume_decision=approved,
            )
        except Exception as exc:
            LOGGER.error("Failed resuming thread %s (%s)", thread_id, type(exc).__name__)
            await query.answer("Error processing decision.", show_alert=True)
            return

        reply_text = outcome["state"].get("reply", "Order status updated.")
        status_label = "APPROVED" if approved else "DECLINED"
        await query.answer(f"Order {status_label.lower()}.")
        await query.edit_message_text(f"Order {status_label} ({thread_id}).\n\n{reply_text}")

        customer_target = (
            int(customer_chat_id) if str(customer_chat_id).lstrip("-").isdigit() else customer_chat_id
        )
        await context.bot.send_message(chat_id=customer_target, text=reply_text)


def build_telegram_application(
    cfg: Optional[Day9Config] = None,
    graph: Any = None,
    pending_store: Optional[PendingRequestStore] = None,
) -> tuple[Application, BotController]:
    """Build configured Telegram Application and controller."""
    config = cfg or load_day9_config()
    active_graph = graph or build_day9_graph(cfg=config)
    store = pending_store or PendingRequestStore(db_path=config.pending_db)
    controller = BotController(cfg=config, graph=active_graph, pending_store=store)

    app = ApplicationBuilder().token(config.telegram_bot_token).build()
    app.add_handler(CommandHandler("start", controller.start_command))
    app.add_handler(CommandHandler("myid", controller.myid_command))
    app.add_handler(CallbackQueryHandler(controller.handle_approval_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, controller.handle_message))
    return app, controller


def main() -> None:
    cfg = load_day9_config()
    validation = validate_day9_config(cfg, require_telegram=True)
    for warn in validation["warnings"]:
        print(f"[WARN] {warn}")
    if validation["errors"]:
        for err in validation["errors"]:
            print(f"[ERROR] {err}")
        raise SystemExit(1)

    app, _ = build_telegram_application(cfg=cfg)
    print("Sweet Crumbs Telegram Bot is running (polling)... Press Ctrl+C to stop.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
