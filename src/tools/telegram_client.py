from __future__ import annotations

import asyncio
from typing import Optional

from telegram import Bot
from telegram.constants import ParseMode

from src.config import AppSettings


def build_bot(settings: AppSettings) -> Optional[Bot]:
    if not settings.telegram_bot_token:
        return None
    return Bot(token=settings.telegram_bot_token)


async def _send_chunks_async(bot: Bot, chat_id: str, markdown_text: str) -> None:
    max_len = 3500
    chunks = [markdown_text[i : i + max_len] for i in range(0, len(markdown_text), max_len)] or [markdown_text]

    for chunk in chunks:
        await bot.send_message(chat_id=chat_id, text=chunk, parse_mode=ParseMode.MARKDOWN)


def send_digest_via_telegram(
    settings: AppSettings,
    markdown_text: str,
    chat_id: Optional[str] = None,
) -> None:
    bot = build_bot(settings)
    if bot is None:
        return

    target_chat_id = chat_id or settings.telegram_chat_id
    if not target_chat_id:
        return

    # Run the async send in a fresh event loop (batch context).
    asyncio.run(_send_chunks_async(bot, target_chat_id, markdown_text))


