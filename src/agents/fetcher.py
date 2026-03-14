from __future__ import annotations

import logging
from datetime import datetime
from typing import List, Optional

from src.config import AppSettings
from src.graph.state import AgentState, Article
from src.tools.news_fetcher import fetch_all_news


logger = logging.getLogger(__name__)


def fetch_node(state: AgentState, settings: AppSettings) -> AgentState:
    since_str: Optional[str] = state.get("since")  # ISO8601 string or None
    since_dt: Optional[datetime] = None
    if since_str:
        try:
            since_dt = datetime.fromisoformat(since_str.replace("Z", "+00:00"))
        except ValueError:
            logger.warning("fetch_node: invalid since='%s', using full window", since_str)
            since_dt = None

    logger.info("fetch_node: fetching news since=%s", since_dt or "full-window")
    articles: List[Article] = fetch_all_news(settings=settings, since=since_dt)
    logger.info("fetch_node: fetched %d articles", len(articles))

    state["raw_articles"] = articles
    return state


