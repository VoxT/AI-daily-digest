from __future__ import annotations

import asyncio
import logging

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

from src.config import AppSettings
from src.graph.state import AgentState
from src.graph.workflow import build_app
from src.run_state import load_last_run, save_run


logger = logging.getLogger(__name__)


async def digest_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings = AppSettings()
    app = build_app(settings)

    last_run = load_last_run()
    since_iso = ""
    if last_run is not None:
        since_iso = last_run.isoformat().replace("+00:00", "Z")

    initial_state: AgentState = {
        "since": since_iso,
        "raw_articles": [],
        "ranked_articles": [],
        "draft": None,
        "approved": False,
        "published_urls": {},
        "digest": "",
        "errors": [],
    }

    logger.info(
        "telegram_bot: /digest from chat_id=%s since=%s",
        update.effective_chat.id if update.effective_chat else "unknown",
        since_iso or "full-window",
    )

    await context.bot.send_message(chat_id=update.effective_chat.id, text="Generating AI news digest…")

    loop = asyncio.get_running_loop()
    final_state: AgentState = await loop.run_in_executor(None, app.invoke, initial_state)

    save_run()

    digest = final_state.get("digest") or ""
    if not digest:
        logger.info("telegram_bot: no digest generated")
        await context.bot.send_message(chat_id=update.effective_chat.id, text="No digest was generated.")
        return

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=digest,
        parse_mode=ParseMode.MARKDOWN,
        disable_web_page_preview=False,
    )
    logger.info("telegram_bot: digest sent to chat_id=%s", update.effective_chat.id)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    settings = AppSettings()
    if not settings.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")

    logger.info("Starting Telegram bot")
    application = ApplicationBuilder().token(settings.telegram_bot_token).build()
    application.add_handler(CommandHandler("digest", digest_command))

    application.run_polling()


if __name__ == "__main__":
    main()


