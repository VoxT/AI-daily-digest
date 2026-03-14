from __future__ import annotations

import logging

from src.config import AppSettings
from src.graph.state import AgentState
from src.graph.workflow import build_app
from src.run_state import load_last_run, save_run


logger = logging.getLogger(__name__)


def run_once() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    settings = AppSettings()
    logger.info("Starting AI news watcher run with provider=%s", settings.llm_provider)
    app = build_app(settings)

    last_run = load_last_run()
    since_iso = ""
    if last_run is not None:
        since_iso = last_run.isoformat().replace("+00:00", "Z")
        logger.info("Using incremental fetch since last_run=%s", since_iso)
    else:
        logger.info("No previous run found, fetching full window.")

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

    final_state: AgentState = app.invoke(initial_state)

    raw = final_state.get("raw_articles") or []
    ranked = final_state.get("ranked_articles") or []
    published_urls = final_state.get("published_urls") or {}

    logger.info("Run finished. raw_articles=%d ranked=%d", len(raw), len(ranked))
    if published_urls:
        logger.info("Published posts: %s", published_urls)
    else:
        logger.info("No posts were published (either disabled or below quality threshold).")

    save_run()
    logger.info("Recorded run timestamp and exiting.")


if __name__ == "__main__":
    run_once()


