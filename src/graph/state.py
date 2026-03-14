from __future__ import annotations

from typing import Dict, List, Optional, TypedDict

from pydantic import BaseModel, Field


class Article(BaseModel):
    title: str
    url: str
    source: str
    published: str = ""
    summary: str = ""
    score: float = 0.0
    reason: str | None = None


class SocialDraft(BaseModel):
    linkedin_post: str
    digest_markdown: str
    quality_score: float = 0.0
    reflection_notes: str = ""
    revision_count: int = 0


class AgentState(TypedDict, total=False):
    since: str
    raw_articles: List[Article]
    ranked_articles: List[Article]
    draft: Optional[SocialDraft]
    approved: bool
    published_urls: Dict[str, str]
    digest: str
    errors: List[str]


