from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import List

from src.graph.state import AgentState, Article, SocialDraft


logger = logging.getLogger(__name__)


def digest_node(state: AgentState) -> AgentState:
    draft: SocialDraft | None = state.get("draft")
    ranked: List[Article] = state.get("ranked_articles", []) or []

    if draft is not None and draft.digest_markdown:
        digest_md = draft.digest_markdown
        logger.info("digest_node: using digest from draft")
    else:
        top = ranked
        logger.info("digest_node: building digest from top %d articles", len(top))
        lines = [""]
        for art in top:
            lines.append(f"- [{art.title}]({art.url}) — {art.summary}")
        digest_md = "\n".join(lines)

    outputs_dir = Path("outputs")
    outputs_dir.mkdir(parents=True, exist_ok=True)
    filename = outputs_dir / f"digest-{datetime.utcnow().date().isoformat()}.md"
    filename.write_text(digest_md, encoding="utf-8")

    logger.info("digest_node: wrote digest to %s", filename)

    state["digest"] = digest_md
    return state


