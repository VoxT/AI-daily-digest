## Overview

Agentic daily AI news and trends digest powered by LangChain, LangGraph, and LangSmith. The system fetches AI news and research, ranks it, writes social posts and a markdown digest, and can be triggered either on a schedule (GitHub Actions) or via a Telegram bot.

- **Scheduler**: GitHub Actions cron at 08:00 ICT (01:00 UTC)
- **Orchestrator**: LangGraph `StateGraph` (fetch → analyze → write → reflect ↔ write → publish → digest)
- **Outputs**: LinkedIn + X posts, markdown digest in `outputs/`, optional Telegram on-demand digest

## Tech stack & structure

- **Language**: Python 3.12
- **Frameworks**: LangChain, LangGraph, LangSmith
- **LLM**: Anthropic Claude (or OpenAI, configurable)
- **Messaging**: Telegram bot (on-demand digest)
- **CI/CD**: GitHub Actions + Docker

Key layout:

- `src/config.py` – `AppSettings`, feed/X configuration loaders
- `src/graph/state.py` – `Article`, `SocialDraft`, `AgentState`
- `src/graph/workflow.py` – LangGraph `StateGraph` wiring
- `src/tools/news_fetcher.py` – RSS/JSON/Twitter fetch
- `src/tools/social_poster.py` – LinkedIn + X posting
- `src/tools/telegram_client.py` – helper for sending digests
- `src/agents/*.py` – fetch, analyze, write, reflect, publish, digest agents
- `src/main.py` – one-off digest run (used by Docker / CI)
- `src/telegram_bot.py` – Telegram bot entrypoint
- `config/feeds.yml` / `config/twitter.yml` – configurable sources
- `outputs/` – generated markdown digests

## Prerequisites (macOS)

- **Docker Desktop** installed and running.
- **Git** for cloning and managing the repo.
- **Python 3.12+** (optional) if you want to run without Docker.
- Accounts and API keys:
  - Anthropic or OpenAI
  - LangSmith (optional but recommended)
  - Twitter / X API access
  - LinkedIn access token (user or org)
  - Telegram Bot token + a chat ID

## Environment configuration

1. Copy the example env file:

   ```bash
   cp .env.example .env
   ```

2. Fill in:

   - **LLM**: `ANTHROPIC_API_KEY` or `OPENAI_API_KEY`
   - **LangSmith** (optional): `LANGCHAIN_API_KEY`, `LANGCHAIN_TRACING_V2`, `LANGCHAIN_PROJECT`
   - **LinkedIn**: `LINKEDIN_ACCESS_TOKEN`, optional `LINKEDIN_ORG_ID`
   - **Telegram**: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
   - **Runtime flags**: `PUBLISH_ENABLED`, `MIN_QUALITY_FOR_PUBLISH`, `MAX_REVISIONS`

## Configurable sources (adding more sites)

- Edit `config/feeds.yml` to manage **RSS/JSON sources**:
  - Add new entries under `rss_feeds` or `json_sources` with `name`, `category`, `url`.

No code changes are required to add/remove feeds; the fetcher reads these configs at runtime.

## Running locally with Python

1. (Optional) Create a virtualenv:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. Run a single digest:

   ```bash
   python -m src.main
   ```

   This will:

   - Fetch and rank AI news.
   - Generate a LinkedIn draft and a markdown digest.
   - Optionally publish to LinkedIn (if `PUBLISH_ENABLED=true`).
   - Write the digest into `outputs/digest-YYYY-MM-DD.md`.

## Running locally with Docker / Docker Compose

- **Single run via Docker:**

  ```bash
  docker build -t ai-news-watcher .
  docker run --env-file .env -v "$(pwd)/outputs:/app/outputs" ai-news-watcher
  ```

- **Using Docker Compose (runner + Telegram bot):**

  ```bash
  docker compose up --build
  ```

  - `ai-news-runner` runs `src.main` and writes digests to `outputs/`.
  - `ai-news-telegram-bot` starts the Telegram bot and listens for commands.

## Telegram bot usage

1. Ensure `TELEGRAM_BOT_TOKEN` is set in `.env`.
2. Start the bot (locally or via Docker Compose).
3. From a chat with the bot, send:

   ```text
   /digest
   ```

   The bot will:

   - Run the full LangGraph workflow.
   - Generate a fresh digest.
   - Reply in the same chat with the markdown digest.

## GitHub Actions: daily automation

- Workflow: `.github/workflows/daily_digest.yml`
- Triggers:
  - **Scheduled**: every day at 08:00 ICT (01:00 UTC).
  - **Manual**: `workflow_dispatch` from the GitHub UI.
- The job:
  - Checks out the repo.
  - Builds the Docker image.
  - Runs the container with environment variables sourced from **repository secrets**.

Required repository secrets (mirror `.env` where appropriate):

- `ANTHROPIC_API_KEY` / `OPENAI_API_KEY`
- `LANGCHAIN_API_KEY`
- `LINKEDIN_ACCESS_TOKEN`, `LINKEDIN_ORG_ID`
- `PUBLISH_ENABLED`, `MIN_QUALITY_FOR_PUBLISH`, `MAX_REVISIONS`

## Development notes

- The LangGraph flow is defined in `src/graph/workflow.py` and uses:
  - `fetch` → `analyze` → `write` → `publish` → `digest`
- To tweak behavior:
  - Adjust prompts in `src/agents/analyzer.py`, `src/agents/writer.py`.
  - Tune thresholds in `.env` or `config/*.yml`.

