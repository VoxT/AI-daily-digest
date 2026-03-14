from __future__ import annotations

import logging
from pathlib import Path
from typing import List
import json

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.config import AppSettings, build_chat_model
from src.graph.state import AgentState, Article


logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are an AI research analyst.

Given a list of AI-related articles, score each from 0-10 on:
- Community buzz (viral, widely discussed)
- Technical significance (novel research, benchmark breakthroughs)
- Business impact (product launches, funding, partnerships)

Return the top 10 articles as JSON with fields:
title, url, source, published, summary, score, reason.

Sort by score descending. Return ONLY a valid JSON array."""


def analyze_node(state: AgentState, settings: AppSettings) -> AgentState:
    raw_articles: List[Article] = state.get("raw_articles", []) or []
    if not raw_articles:
        logger.info("analyze_node: no raw articles to analyze")
        state["ranked_articles"] = []
        return state

    # Prefer X sources, then top recent blogs, cap total to keep token usage low.
    x_articles = [a for a in raw_articles if a.source.startswith("X @")]
    other_articles = [a for a in raw_articles if not a.source.startswith("X @")]

    selected: List[Article] = x_articles[:20] + other_articles[:50]

    logger.info(
        "analyze_node: analyzing %d articles (x=%d, others=%d)",
        len(selected),
        min(len(x_articles), 20),
        min(len(other_articles), 50),
    )
    llm = build_chat_model(settings)

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            ("human", "Articles:\n{articles}"),
        ]
    )

    chain = prompt | llm | JsonOutputParser()

    articles_payload = [
        {
            "title": art.title,
            "url": art.url,
            "source": art.source,
            "published": art.published,
            # Short highlight only, not full content, to reduce token usage.
            "summary": art.summary,
        }
        for art in selected
    ]

    # Persist raw input sent to the LLM for audit.
    try:
        audit_dir = Path("outputs/audit")
        audit_dir.mkdir(parents=True, exist_ok=True)
        audit_file = audit_dir / "analyzer_input.json"
        audit_file.write_text(json.dumps(articles_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info("analyze_node: wrote LLM input payload to %s", audit_file)
    except Exception as exc:
        logger.warning("analyze_node: failed to write audit payload: %s", exc)

    result = chain.invoke({"articles": articles_payload})

    ranked: List[Article] = []
    for item in result:
        ranked.append(
            Article(
                title=item.get("title", ""),
                url=item.get("url", ""),
                source=item.get("source", ""),
                published=item.get("published", ""),
                summary=item.get("summary", ""),
                score=float(item.get("score", 0.0) or 0.0),
                reason=item.get("reason"),
            )
        )

    state["ranked_articles"] = ranked
    logger.info("analyze_node: produced %d ranked articles", len(ranked))
    return state


