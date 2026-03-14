from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional

from pydantic import BaseModel, Field
from pydantic import ValidationError
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
import yaml

from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
from langchain_core.language_models.chat_models import BaseChatModel


class FeedSource(BaseModel):
    name: str
    category: str
    url: str


class JsonSource(BaseModel):
    name: str
    category: str
    url: str


class TwitterAccount(BaseModel):
    handle: str
    note: Optional[str] = None


class TwitterConfig(BaseModel):
    accounts: List[TwitterAccount] = Field(default_factory=list)
    min_likes: int = 500
    min_retweets: int = 200
    window_hours: int = 24


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    anthropic_api_key: Optional[str] = Field(default=None, alias="ANTHROPIC_API_KEY")
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")

    llm_provider: str = Field(default="openai", alias="LLM_PROVIDER")
    anthropic_model: str = Field(
        default="claude-3-5-sonnet-20241022",
        alias="ANTHROPIC_MODEL",
    )
    openai_model: str = Field(
        default="gpt-4.1-mini",
        alias="OPENAI_MODEL",
    )

    langchain_api_key: Optional[str] = Field(default=None, alias="LANGCHAIN_API_KEY")
    langchain_tracing_v2: bool = Field(default=False, alias="LANGCHAIN_TRACING_V2")
    langchain_project: str = Field(default="ai-news-watcher", alias="LANGCHAIN_PROJECT")

    twitter_bearer_token: Optional[str] = Field(default=None, alias="TWITTER_BEARER_TOKEN")
    twitter_api_key: Optional[str] = Field(default=None, alias="TWITTER_API_KEY")
    twitter_api_secret: Optional[str] = Field(default=None, alias="TWITTER_API_SECRET")
    twitter_access_token: Optional[str] = Field(default=None, alias="TWITTER_ACCESS_TOKEN")
    twitter_access_token_secret: Optional[str] = Field(default=None, alias="TWITTER_ACCESS_TOKEN_SECRET")

    linkedin_access_token: Optional[str] = Field(default=None, alias="LINKEDIN_ACCESS_TOKEN")
    linkedin_org_id: Optional[str] = Field(default=None, alias="LINKEDIN_ORG_ID")

    telegram_bot_token: Optional[str] = Field(default=None, alias="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: Optional[str] = Field(default=None, alias="TELEGRAM_CHAT_ID")

    publish_enabled: bool = Field(default=True, alias="PUBLISH_ENABLED")
    min_quality_for_publish: float = Field(default=0.8, alias="MIN_QUALITY_FOR_PUBLISH")
    max_revisions: int = Field(default=3, alias="MAX_REVISIONS")

    feeds_config_path: Path = Field(default=Path("config/feeds.yml"))
    twitter_config_path: Path = Field(default=Path("config/twitter.yml"))

    @field_validator("min_quality_for_publish")
    @classmethod
    def _clamp_quality(cls, value: float) -> float:
        return max(0.0, min(1.0, value))


class SourceConfigs(BaseModel):
    rss_feeds: List[FeedSource] = Field(default_factory=list)
    json_sources: List[JsonSource] = Field(default_factory=list)
    twitter: TwitterConfig = Field(default_factory=TwitterConfig)


def load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping at root of {path}, got {type(data).__name__}")
    return data


def load_source_configs(settings: AppSettings) -> SourceConfigs:
    feeds_raw = load_yaml(settings.feeds_config_path)
    twitter_raw = load_yaml(settings.twitter_config_path)

    rss_configs = [FeedSource(**item) for item in feeds_raw.get("rss_feeds", [])]
    json_configs = [JsonSource(**item) for item in feeds_raw.get("json_sources", [])]

    twitter_cfg: TwitterConfig
    if twitter_raw:
        try:
            twitter_cfg = TwitterConfig(**twitter_raw)
        except ValidationError as exc:
            raise ValueError(f"Invalid twitter.yml configuration: {exc}") from exc
    else:
        twitter_cfg = TwitterConfig()

    return SourceConfigs(rss_feeds=rss_configs, json_sources=json_configs, twitter=twitter_cfg)


def build_chat_model(settings: AppSettings) -> BaseChatModel:
    provider = (settings.llm_provider or "openai").lower()

    if provider == "openai":
        if not settings.openai_api_key:
            raise ValueError(
                "OPENAI_API_KEY is not configured but LLM_PROVIDER is 'openai'. "
                "Set OPENAI_API_KEY in your environment or .env file."
            )
        return ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key)

    if provider == "anthropic":
        if not settings.anthropic_api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY is not configured but LLM_PROVIDER is 'anthropic'. "
                "Set ANTHROPIC_API_KEY in your environment or .env file."
            )
        return ChatAnthropic(model=settings.anthropic_model, api_key=settings.anthropic_api_key)

    raise ValueError(
        f"Unsupported LLM_PROVIDER='{settings.llm_provider}'. "
        "Use 'openai' or 'anthropic'."
    )


