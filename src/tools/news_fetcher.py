from __future__ import annotations

import logging
import os
from datetime import datetime, timedelta, timezone
from typing import List, Optional

import feedparser
import httpx

from src.config import AppSettings, SourceConfigs, load_source_configs
from src.graph.state import Article


logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def fetch_rss_articles(sources: SourceConfigs, hours_back: int = 24) -> List[Article]:
    cutoff = _utc_now() - timedelta(hours=hours_back)
    articles: List[Article] = []

    for src in sources.rss_feeds:
        feed = feedparser.parse(src.url)
        for entry in feed.entries:
            title = entry.get("title", "")
            url = entry.get("link", "")
            summary = entry.get("summary", "") or ""
            published = entry.get("published", "") or ""

            # Best-effort published time filtering (last 24h only).
            published_dt: Optional[datetime] = None
            published_parsed = getattr(entry, "published_parsed", None) or entry.get("published_parsed")
            if published_parsed:
                try:
                    published_dt = datetime(
                        year=published_parsed.tm_year,
                        month=published_parsed.tm_mon,
                        day=published_parsed.tm_mday,
                        hour=published_parsed.tm_hour,
                        minute=published_parsed.tm_min,
                        second=published_parsed.tm_sec,
                        tzinfo=timezone.utc,
                    )
                except Exception:
                    published_dt = None

            if published_dt and published_dt < cutoff:
                continue

            article = Article(
                title=title,
                url=url,
                source=src.name or feed.feed.get("title", src.url),
                published=published,
                summary=summary[:200],
            )
            articles.append(article)

    logger.info("fetch_rss_articles: fetched %d items from %d feeds", len(articles), len(sources.rss_feeds))
    return articles


# Reddit requires a descriptive User-Agent; generic ones get 403.
# Reddit also blocks many data-center IPs (e.g. GitHub Actions); skip Reddit in CI.
def fetch_json_sources(sources: SourceConfigs) -> List[Article]:
    json_sources = list(sources.json_sources)
    if os.environ.get("CI") == "true":
        reddit = [s for s in json_sources if "reddit.com" in s.url]
        json_sources = [s for s in json_sources if "reddit.com" not in s.url]
        if reddit:
            logger.info("fetch_json_sources: skipping %d Reddit source(s) in CI (Reddit blocks data-center IPs)", len(reddit))

    by_part = os.environ.get("REDDIT_USER_AGENT_BY", "u/Unlucky_Garden_321")
    user_agent = f"python:ai-news-watcher:1.0 (by /{by_part})"
    client = httpx.Client(timeout=10.0, follow_redirects=True)
    articles: List[Article] = []

    try:
        for src in json_sources:
            try:
                resp = client.get(src.url, headers={"User-Agent": user_agent})
                resp.raise_for_status()
            except httpx.HTTPStatusError as exc:
                logger.warning("fetch_json_sources: %s returned %s, skipping", src.url, exc.response.status_code)
                continue
            except Exception as exc:
                logger.warning("fetch_json_sources: error fetching %s: %s", src.url, exc)
                continue

            data = resp.json()

            cutoff = _utc_now() - timedelta(hours=24)

            if "hits" in data:  # Hacker News Algolia API
                for item in data.get("hits", []):
                    title = item.get("title") or item.get("story_title") or ""
                    url = item.get("url") or item.get("story_url") or ""
                    if not title or not url:
                        continue

                    created_ts = item.get("created_at_i")
                    if isinstance(created_ts, (int, float)):
                        created_dt = datetime.fromtimestamp(created_ts, tz=timezone.utc)
                        if created_dt < cutoff:
                            continue

                    articles.append(
                        Article(
                            title=title,
                            url=url,
                            source=src.name,
                            summary=(item.get("story_text") or "")[:200],
                        )
                    )
            elif "data" in data:  # Reddit style API
                children = data.get("data", {}).get("children", [])
                for child in children:
                    post = child.get("data", {})
                    title = post.get("title", "")
                    url = post.get("url", "")
                    if not title or not url:
                        continue

                    created_ts = post.get("created_utc")
                    if isinstance(created_ts, (int, float)):
                        created_dt = datetime.fromtimestamp(created_ts, tz=timezone.utc)
                        if created_dt < cutoff:
                            continue

                    articles.append(
                        Article(
                            title=title,
                            url=url,
                            source=src.name,
                            summary=(post.get("selftext") or "")[:200],
                        )
                    )
    finally:
        client.close()

    logger.info("fetch_json_sources: fetched %d items from %d json sources", len(articles), len(json_sources))
    return articles


def fetch_all_news(settings: AppSettings, since: Optional[datetime]) -> List[Article]:
    source_cfgs: SourceConfigs = load_source_configs(settings)

    # Always restrict to the last 24 hours of content.
    hours_back = 24
    logger.info("fetch_all_news: hours_back=%d (last 24h window)", hours_back)

    rss_articles = fetch_rss_articles(source_cfgs, hours_back=hours_back)
    json_articles = fetch_json_sources(source_cfgs)

    all_articles = rss_articles + json_articles

    seen_urls: set[str] = set()
    deduped: List[Article] = []
    for art in all_articles:
        if art.url in seen_urls:
            continue
        seen_urls.add(art.url)
        deduped.append(art)

    logger.info(
        "fetch_all_news: combined=%d deduped=%d (rss=%d json=%d)",
        len(all_articles),
        len(deduped),
        len(rss_articles),
        len(json_articles),
    )
    return deduped


