from __future__ import annotations

import logging

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.config import AppSettings, build_chat_model
from src.graph.state import AgentState, SocialDraft


logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are a critical editor for AI news digests.

Given a LinkedIn post, an X post, and a markdown digest:
- Evaluate tone, clarity, factual accuracy, and engagement.
- Assign an overall quality_score between 0.0 and 1.0.
- Provide concise reflection_notes on how to improve.
- Indicate whether the posts should be rewritten (true/false).

Return ONLY valid JSON with fields: quality_score, reflection_notes, should_rewrite."""


def reflect_node(state: AgentState, settings: AppSettings) -> AgentState:
    draft: SocialDraft | None = state.get("draft")
    if draft is None:
        logger.info("reflect_node: no draft available, skipping reflection")
        return state

    llm = build_chat_model(settings)

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            (
                "human",
                "LinkedIn post:\n{linkedin}\n\n"
                "X post:\n{x_post}\n\n"
                "Digest markdown:\n{digest}\n",
            ),
        ]
    )

    chain = prompt | llm | JsonOutputParser()

    result = chain.invoke(
        {
            "linkedin": draft.linkedin_post,
            "x_post": draft.x_post,
            "digest": draft.digest_markdown,
        }
    )

    quality = float(result.get("quality_score", draft.quality_score) or draft.quality_score)
    notes = str(result.get("reflection_notes", "") or "")
    should_rewrite = bool(result.get("should_rewrite", False))

    draft.quality_score = quality
    draft.reflection_notes = notes
    draft.revision_count += 1

    state["draft"] = draft
    state["approved"] = not should_rewrite

    logger.info(
        "reflect_node: quality_score=%.3f should_rewrite=%s revision_count=%d",
        quality,
        should_rewrite,
        draft.revision_count,
    )
    return state


