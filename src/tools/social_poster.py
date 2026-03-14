from __future__ import annotations

import logging
from typing import Dict

import httpx

from src.config import AppSettings


logger = logging.getLogger(__name__)


def post_to_x(settings: AppSettings, text: str) -> str:  # kept for backwards compatibility, now a no-op
    logger.info("post_to_x: X integration disabled, skipping")
    return ""


def post_to_linkedin(settings: AppSettings, text: str) -> str:
    if not settings.linkedin_access_token:
        return ""

    api_url = "https://api.linkedin.com/v2/ugcPosts"
    headers = {
        "Authorization": f"Bearer {settings.linkedin_access_token}",
        "X-Restli-Protocol-Version": "2.0.0",
        "Content-Type": "application/json",
    }

    author = settings.linkedin_org_id or "urn:li:person:me"
    payload: Dict[str, object] = {
        "author": author,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": text},
                "shareMediaCategory": "NONE",
            }
        },
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
    }

    with httpx.Client(timeout=10.0) as client:
        resp = client.post(api_url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    urn = data.get("id") or data.get("urn")
    if not urn:
        return ""

    return str(urn)


