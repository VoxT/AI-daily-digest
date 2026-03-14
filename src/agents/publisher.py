from __future__ import annotations

import logging
from typing import Dict

from src.config import AppSettings
from src.graph.state import AgentState, SocialDraft
from src.tools.social_poster import post_to_linkedin
from src.tools.telegram_client import send_digest_via_telegram


logger = logging.getLogger(__name__)


def publish_node(state: AgentState, settings: AppSettings) -> AgentState:
    draft: SocialDraft | None = state.get("draft")
    if draft is None:
        logger.info("publish_node: no draft to publish")
        return state

    if not settings.publish_enabled:
        logger.info("publish_node: publishing disabled via PUBLISH_ENABLED=false")
        state["approved"] = False
        state["published_urls"] = {}
        return state

    if draft.quality_score < settings.min_quality_for_publish:
        logger.info(
            "publish_node: draft quality_score=%.3f below threshold=%.3f",
            draft.quality_score,
            settings.min_quality_for_publish,
        )
        state["approved"] = False
        state["published_urls"] = {}
        return state

    urls: Dict[str, str] = {}

    linkedin_url = post_to_linkedin(settings, draft.linkedin_post)
    if linkedin_url:
        urls["linkedin"] = linkedin_url

    state["approved"] = bool(urls)
    state["published_urls"] = urls

    logger.info("publish_node: published_urls=%s", urls or "{}")

    # Optionally send the digest to Telegram using the current draft.
    if draft.digest_markdown and settings.telegram_bot_token:
        logger.info("publish_node: sending digest to Telegram")
        send_digest_via_telegram(settings, draft.digest_markdown)

    return state


