from __future__ import annotations

import logging
from typing import List

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.config import AppSettings, build_chat_model
from src.graph.state import AgentState, Article, SocialDraft


logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are an expert AI news curator and social media copywriter.

Given a ranked list of AI-related articles, write:
- A LinkedIn post summarizing the most important updates in a professional, engaging tone.
- A markdown digest formatted for Telegram with this shape:
  🧠 AI Trend Digest – [YYYY-MM-DD]
  > Your daily 5-minute AI briefing
  1. TITLE embeded link
  1-2 sentence plain-language summary
  Bold Impact Level + approx minutes to read + hashtags #AI #Research (etc.)
- Use Telegram-friendly Markdown (no HTML), and keep lines short enough to read comfortably on mobile.

Also self-assess the overall quality of your output from 0.0 to 1.0.

Return ONLY valid JSON with fields:
linkedin_post, digest_markdown, quality_score."""


def write_node(state: AgentState, settings: AppSettings) -> AgentState:
    ranked: List[Article] = state.get("ranked_articles", []) or []
    if not ranked:
        logger.info("write_node: no ranked articles, skipping draft generation")
        return state

    previous_draft = state.get("draft")
    revision_count = previous_draft.revision_count + 1 if previous_draft else 0
    reflection_notes = getattr(previous_draft, "reflection_notes", "") if previous_draft else ""

    logger.info("write_node: generating draft (revision=%d)", revision_count)
    llm = build_chat_model(settings)

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            (
                "human",
                "Here is the ranked article list:\n{articles}\n\n"
                "Previous feedback (may be empty): {reflection_notes}",
            ),
        ]
    )

    chain = prompt | llm | JsonOutputParser()

    articles_payload = [
        {
            "title": art.title,
            "url": art.url,
            "source": art.source,
            "summary": art.summary,
            "score": art.score,
        }
        for art in ranked
    ]

    result = chain.invoke({"articles": articles_payload, "reflection_notes": reflection_notes})

    draft = SocialDraft(
        linkedin_post=result.get("linkedin_post", ""),
        x_post="",
        digest_markdown=result.get("digest_markdown", ""),
        quality_score=float(result.get("quality_score", 0.0) or 0.0),
        reflection_notes=reflection_notes,
        revision_count=revision_count,
    )

    state["draft"] = draft
    logger.info(
        "write_node: generated draft (quality_score=%.3f, has_digest=%s)",
        draft.quality_score,
        bool(draft.digest_markdown),
    )
    return state


