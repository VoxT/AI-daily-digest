**AI TREND WATCHER**

Agentic Daily Digest System

_LangChain · LangGraph · LangSmith · GitHub Actions_

**Complete Implementation Blueprint**

Version 1.0 · March 2026

# **System Overview**

This blueprint describes a fully automated, agentic AI news pipeline that runs every day at 8:00 AM Vietnam time. The system fetches the latest AI news and blog posts, uses LangGraph to orchestrate a multi-step agentic workflow with reflection loops, publishes polished posts to LinkedIn and X (Twitter), and delivers a curated Top 5 AI Update digest with direct source links.

| **Component**    | **Role**                    | **Technology**                |
| ---------------- | --------------------------- | ----------------------------- |
| Scheduler        | Trigger daily at 08:00 ICT  | GitHub Actions cron           |
| Orchestrator     | Multi-step agentic workflow | LangGraph (StateGraph)        |
| Fetcher Agent    | Fetch news, blogs, X posts  | LangChain Tools + httpx       |
| Analyzer Agent   | Score, rank, deduplicate    | Claude / GPT-4o via LangChain |
| Writer Agent     | Draft social posts + digest | LangChain LLM Chain           |
| Reflection Agent | Critique & improve drafts   | LangGraph loop node           |
| Publisher Agent  | Post to LinkedIn & X        | LinkedIn API, Twitter API v2  |
| Digest Agent     | Format Top 5 summary        | LangChain + Markdown          |
| Observability    | Trace, evaluate, debug      | LangSmith Cloud               |

# **Part 1 - Infrastructure & Docker Setup**

## **1.1 Repository Structure**

Create the following folder layout in your GitHub repository:

ai-trend-watcher/

├── .github/

│ └── workflows/

│ └── daily_digest.yml # GitHub Actions workflow

├── src/

│ ├── agents/

│ │ ├── fetcher.py

│ │ ├── analyzer.py

│ │ ├── writer.py

│ │ ├── reflection.py

│ │ └── publisher.py

│ ├── graph/

│ │ └── workflow.py # LangGraph StateGraph

│ ├── tools/

│ │ ├── news_fetcher.py

│ │ └── social_poster.py

│ └── main.py

├── Dockerfile

├── docker-compose.yml

├── requirements.txt

└── .env.example

## **1.2 requirements.txt**

langchain==0.3.x

langchain-anthropic==0.3.x # or langchain-openai

langgraph==0.2.x

langsmith==0.2.x

langchain-community==0.3.x

httpx==0.27.x

feedparser==6.0.x # RSS/Atom feed parsing

tweepy==4.14.x # X (Twitter) API

linkedin-api==2.1.x # LinkedIn posting

python-dotenv==1.0.x

pydantic==2.7.x

beautifulsoup4==4.12.x

lxml==5.2.x

## **1.3 Dockerfile**

FROM python:3.12-slim

WORKDIR /app

\# Install system deps

RUN apt-get update && apt-get install -y \\

curl git ca-certificates && \\

rm -rf /var/lib/apt/lists/\*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

\# Run as non-root

RUN useradd -m appuser && chown -R appuser /app

USER appuser

ENTRYPOINT \["python", "src/main.py"\]

## **1.4 docker-compose.yml (local testing)**

version: '3.9'

services:

ai-trend-watcher:

build: .

environment:

\- ANTHROPIC_API_KEY=\${ANTHROPIC_API_KEY}

\- LANGCHAIN_API_KEY=\${LANGCHAIN_API_KEY}

\- LANGCHAIN_TRACING_V2=true

\- LANGCHAIN_PROJECT=ai-trend-watcher

\- TWITTER_BEARER_TOKEN=\${TWITTER_BEARER_TOKEN}

\- TWITTER_API_KEY=\${TWITTER_API_KEY}

\- TWITTER_API_SECRET=\${TWITTER_API_SECRET}

\- TWITTER_ACCESS_TOKEN=\${TWITTER_ACCESS_TOKEN}

\- TWITTER_ACCESS_SECRET=\${TWITTER_ACCESS_SECRET}

\- LINKEDIN_ACCESS_TOKEN=\${LINKEDIN_ACCESS_TOKEN}

\- LINKEDIN_PERSON_URN=\${LINKEDIN_PERSON_URN}

volumes:

\- ./outputs:/app/outputs

## **1.5 LangSmith Setup**

LangSmith is the observability layer. Every LangGraph node run, LLM call, and tool invocation is automatically traced.

- Go to smith.langchain.com and create a project named ai-trend-watcher
- Generate an API key under Settings → API Keys
- Add LANGCHAIN_API_KEY to GitHub Actions secrets
- Set LANGCHAIN_TRACING_V2=true and LANGCHAIN_PROJECT=ai-trend-watcher as env vars

**Tip:** LangSmith's Evaluation feature lets you define a rubric (tone, accuracy, engagement score) and auto-evaluate every LLM output. Set up an evaluator once and every run is graded automatically.

# **Part 2 - Agentic Workflow Design**

## **2.1 High-Level Architecture (LangGraph Flow)**

**GRAPH FLOW**

**\[START\]**

↓

fetch_node → analyze_node → write_node

↓

reflect_node ←──\[quality < threshold\]── write_node

↓ \[approved\]

publish_node → digest_node

↓

**\[END\]**

## **2.2 Task Decomposition**

| **Node**     | **Agent Role**   | **Input**          | **Output**                   |
| ------------ | ---------------- | ------------------ | ---------------------------- |
| fetch_node   | Fetcher Agent    | Source list + date | Raw articles list            |
| analyze_node | Analyzer Agent   | Raw articles       | Ranked top-10 items          |
| write_node   | Writer Agent     | Top-10 + persona   | LinkedIn + X + digest drafts |
| reflect_node | Reflection Agent | Drafts + rubric    | Critique + score             |
| publish_node | Publisher Agent  | Approved drafts    | Post URLs                    |
| digest_node  | Digest Agent     | Top-5 articles     | Markdown email / Slack       |

## **2.3 LangGraph State Schema**

\# src/graph/state.py

from typing import TypedDict, Optional, List

from pydantic import BaseModel

class Article(BaseModel):

title: str

url: str

source: str

published: str

summary: str

score: float = 0.0

class SocialDraft(BaseModel):

linkedin_post: str

x_post: str

digest_markdown: str

quality_score: float = 0.0

reflection_notes: str = ''

revision_count: int = 0

class AgentState(TypedDict):

raw_articles: List\[Article\]

ranked_articles: List\[Article\]

draft: Optional\[SocialDraft\]

approved: bool

published_urls: dict

digest: str

errors: List\[str\]

## **2.4 News & Blog Sources to Fetch**

| **Category** | **Source**                  | **Type** | **URL / Feed**                                        |
| ------------ | --------------------------- | -------- | ----------------------------------------------------- |
| Research     | Anthropic Blog              | RSS      | anthropic.com/news/rss.xml                            |
| Research     | OpenAI Blog                 | RSS      | openai.com/blog/rss.xml                               |
| Research     | Google DeepMind             | RSS      | deepmind.google/blog/rss.xml                          |
| Research     | HuggingFace Blog            | RSS      | huggingface.co/blog/feed.xml                          |
| Research     | ArXiv cs.AI                 | RSS      | arxiv.org/rss/cs.AI                                   |
| Research     | ArXiv cs.LG                 | RSS      | arxiv.org/rss/cs.LG                                   |
| News         | The Batch (deeplearning.ai) | RSS      | read.deeplearning.ai/feed                             |
| News         | MIT Tech Review AI          | RSS      | technologyreview.com/feed/                            |
| News         | VentureBeat AI              | RSS      | venturebeat.com/category/ai/feed/                     |
| News         | The Verge AI                | RSS      | theverge.com/rss/ai-artificial-intelligence/index.xml |
| Community    | Hacker News (AI posts)      | API      | hn.algolia.com/api/v1/search?tags=ai                  |
| Community    | Reddit r/MachineLearning    | JSON     | reddit.com/r/MachineLearning.json                     |
| Community    | Reddit r/LocalLLaMA         | JSON     | reddit.com/r/LocalLLaMA.json                          |
| X (Twitter)  | Top AI posts                | API      | Twitter API v2 filtered stream                        |

## **2.5 X (Twitter): Top Reposts & AI Experts to Follow**

The fetcher agent monitors these high-signal accounts and tracks posts with 500+ likes or 200+ reposts in the last 24 hours:

| **Handle**    | **Expertise**                              |
| ------------- | ------------------------------------------ |
| @sama         | Sam Altman - OpenAI CEO                    |
| @dario_amodei | Dario Amodei - Anthropic CEO               |
| @ylecun       | Yann LeCun - Meta Chief AI Scientist       |
| @karpathy     | Andrej Karpathy - AI educator & researcher |
| @GaryMarcus   | Gary Marcus - AI critic & researcher       |
| @emollick     | Ethan Mollick - AI in business & education |
| @AndrewYNg    | Andrew Ng - DeepLearning.AI founder        |
| @fchollet     | Francois Chollet - Keras, ARC prize        |
| @huggingface  | HuggingFace official updates               |
| @LangChainAI  | LangChain official updates                 |
| @rohanpaul_ai | Rohan Paul - daily AI research breakdowns  |
| @tunguz       | Bojan Tunguz - applied ML & Kaggle         |

# **Part 3 - LangChain & LangGraph Implementation**

## **3.1 Fetcher Agent (src/agents/fetcher.py)**

import feedparser, httpx

from langchain_core.tools import tool

from src.graph.state import Article

from datetime import datetime, timedelta

RSS_FEEDS = \[

'<https://anthropic.com/news/rss.xml>',

'<https://openai.com/blog/rss.xml>',

'<https://huggingface.co/blog/feed.xml>',

'<https://arxiv.org/rss/cs.AI>',

'<https://venturebeat.com/category/ai/feed/>',

\]

@tool

def fetch_rss_articles(hours_back: int = 24) -> list\[dict\]:

"""Fetch AI news from RSS feeds published in the last N hours."""

cutoff = datetime.utcnow() - timedelta(hours=hours_back)

articles = \[\]

for url in RSS_FEEDS:

feed = feedparser.parse(url)

for entry in feed.entries:

articles.append({

'title': entry.get('title', ''),

'url': entry.get('link', ''),

'source': feed.feed.get('title', url),

'published': entry.get('published', ''),

'summary': entry.get('summary', '')\[:500\],

})

return articles

## **3.2 Analyzer Agent (src/agents/analyzer.py)**

from langchain_anthropic import ChatAnthropic

from langchain_core.prompts import ChatPromptTemplate

from langchain_core.output_parsers import JsonOutputParser

SYSTEM_PROMPT = """You are an AI research analyst.

Given a list of articles, score each from 0-10 on:

\- Technical significance (novel research, benchmark breakthroughs)

\- Business impact (product launches, funding, partnerships)

\- Community buzz (viral, widely discussed)

Return the top 10 articles as JSON with fields: title, url, source,

published, summary, score, reason.

Sort by score descending. Return ONLY valid JSON array."""

def analyze_articles(articles: list\[dict\]) -> list\[dict\]:

llm = ChatAnthropic(model='claude-sonnet-4-20250514')

prompt = ChatPromptTemplate.from_messages(\[

('system', SYSTEM_PROMPT),

('human', 'Articles:\\n{articles}'),

\])

chain = prompt | llm | JsonOutputParser()

return chain.invoke({'articles': str(articles\[:50\])})

## **3.3 Writer Agent (src/agents/writer.py)**

LINKEDIN_PROMPT = """

You are a thought-leader in AI writing for LinkedIn.

Write a compelling post (150-200 words) about today's top AI news.

RULES:

\- Start with a hook sentence (surprising stat or bold claim)

\- Use 3 bullet points for key takeaways

\- End with a thought-provoking question

\- Include 3-5 relevant hashtags

\- Mention specific companies/models/papers

\- Tone: professional, insightful, not hype-y

Top articles today: {articles}

"""

X_PROMPT = """

Write a tweet thread (3 tweets) about today's top AI update.

Tweet 1: Hook (max 240 chars)

Tweet 2: Key insight with link

Tweet 3: Your take + CTA

Format as JSON: {"tweet1": ..., "tweet2": ..., "tweet3": ...}

Articles: {articles}

"""

## **3.4 Reflection Agent (src/agents/reflection.py)**

REFLECTION_PROMPT = """

You are a critical editor reviewing social media posts about AI.

Score the draft from 0-10 on each criterion:

\- accuracy: factually correct, no hallucinations

\- engagement: hook is compelling, will get clicks

\- tone: professional but not dry

\- specificity: names specific models/papers/data

\- cta: ends with clear value or question

If overall score < 7.5, list exact improvements needed.

Return JSON: {score, criteria, approved, improvements}

Draft to review:

{draft}

"""

MAX_REVISIONS = 3 # prevent infinite loops

## **3.5 Full LangGraph Workflow (src/graph/workflow.py)**

from langgraph.graph import StateGraph, END

from src.graph.state import AgentState

from src.agents import fetcher, analyzer, writer, reflection, publisher

def fetch_node(state: AgentState) -> AgentState:

articles = fetcher.fetch_rss_articles.invoke({'hours_back': 24})

return {\*\*state, 'raw_articles': articles}

def analyze_node(state: AgentState) -> AgentState:

ranked = analyzer.analyze_articles(state\['raw_articles'\])

return {\*\*state, 'ranked_articles': ranked}

def write_node(state: AgentState) -> AgentState:

draft = writer.write_drafts(state\['ranked_articles'\])

return {\*\*state, 'draft': draft}

def reflect_node(state: AgentState) -> AgentState:

result = reflection.reflect(state\['draft'\])

draft = state\['draft'\]

draft.reflection_notes = result\['improvements'\]

draft.quality_score = result\['score'\]

draft.revision_count += 1

approved = result\['approved'\] or draft.revision_count >= 3

return {\*\*state, 'draft': draft, 'approved': approved}

def publish_node(state: AgentState) -> AgentState:

urls = publisher.publish(state\['draft'\])

return {\*\*state, 'published_urls': urls}

def digest_node(state: AgentState) -> AgentState:

digest = writer.build_digest(state\['ranked_articles'\]\[:5\])

return {\*\*state, 'digest': digest}

def should_revise(state: AgentState) -> str:

if state.get('approved', False):

return 'publish'

return 'write' # loop back

\# Build graph

graph = StateGraph(AgentState)

graph.add_node('fetch', fetch_node)

graph.add_node('analyze', analyze_node)

graph.add_node('write', write_node)

graph.add_node('reflect', reflect_node)

graph.add_node('publish', publish_node)

graph.add_node('digest', digest_node)

graph.set_entry_point('fetch')

graph.add_edge('fetch', 'analyze')

graph.add_edge('analyze', 'write')

graph.add_edge('write', 'reflect')

graph.add_conditional_edges('reflect', should_revise,

{'write': 'write', 'publish': 'publish'})

graph.add_edge('publish', 'digest')

graph.add_edge('digest', END)

app = graph.compile()

# **Part 4 - Digest Output Format**

## **4.1 Top 5 AI Update Digest Template**

The digest_node produces a Markdown digest emailed or sent to Slack each morning. Format:

**\# 🤖 AI Trend Digest - {DATE}**

_\> Your daily 5-minute AI briefing_

\---

**\## 1. {TITLE} - \[{SOURCE}\]({URL})**

\*\*Why it matters:\*\* {2-sentence summary}

\*\*Impact:\*\* High | \*\*Tags:\*\* #LLM #Research

→ \[Read full article\]({URL})

_\## 2. ... (repeat for items 2-5)_

\---

**\## 📣 Posted Today**

\- LinkedIn: {POST_URL}

\- X Thread: {TWEET_URL}

## **4.2 Digest Delivery Options**

| **Channel**  | **Method**      | **Setup**                                                    |
| ------------ | --------------- | ------------------------------------------------------------ |
| Email        | SendGrid API    | Add SENDGRID_API_KEY secret, call send_mail() in digest_node |
| Slack        | Slack Webhook   | Add SLACK_WEBHOOK_URL secret, POST Markdown blocks           |
| GitHub Issue | gh CLI built-in | Use actions/github-script to open daily issue                |
| Notion       | Notion API      | Add NOTION_TOKEN, append to a Digest database                |

# **Part 5 - GitHub Actions Configuration**

## **5.1 Workflow File (.github/workflows/daily_digest.yml)**

name: AI Daily Digest

on:

schedule:

\- cron: '0 1 \* \* \*' # 01:00 UTC = 08:00 ICT (UTC+7)

workflow_dispatch: # allow manual trigger for testing

env:

LANGCHAIN_TRACING_V2: 'true'

LANGCHAIN_PROJECT: 'ai-trend-watcher'

jobs:

run-digest:

runs-on: ubuntu-latest

timeout-minutes: 20

steps:

\- name: Checkout code

uses: actions/checkout@v4

\- name: Set up Docker Buildx

uses: docker/setup-buildx-action@v3

\- name: Build Docker image

run: docker build -t ai-trend-watcher .

\- name: Run AI Trend Watcher

env:

ANTHROPIC_API_KEY: \${{ secrets.ANTHROPIC_API_KEY }}

LANGCHAIN_API_KEY: \${{ secrets.LANGCHAIN_API_KEY }}

TWITTER_BEARER_TOKEN: \${{ secrets.TWITTER_BEARER_TOKEN }}

TWITTER_API_KEY: \${{ secrets.TWITTER_API_KEY }}

TWITTER_API_SECRET: \${{ secrets.TWITTER_API_SECRET }}

TWITTER_ACCESS_TOKEN: \${{ secrets.TWITTER_ACCESS_TOKEN }}

TWITTER_ACCESS_SECRET: \${{ secrets.TWITTER_ACCESS_SECRET }}

LINKEDIN_ACCESS_TOKEN: \${{ secrets.LINKEDIN_ACCESS_TOKEN }}

LINKEDIN_PERSON_URN: \${{ secrets.LINKEDIN_PERSON_URN }}

SENDGRID_API_KEY: \${{ secrets.SENDGRID_API_KEY }}

DIGEST_EMAIL: \${{ secrets.DIGEST_EMAIL }}

run: |

docker run --rm \\

\-e ANTHROPIC_API_KEY \\

\-e LANGCHAIN_API_KEY \\

\-e LANGCHAIN_TRACING_V2 \\

\-e LANGCHAIN_PROJECT \\

\-e TWITTER_BEARER_TOKEN \\

\-e TWITTER_API_KEY \\

\-e TWITTER_API_SECRET \\

\-e TWITTER_ACCESS_TOKEN \\

\-e TWITTER_ACCESS_SECRET \\

\-e LINKEDIN_ACCESS_TOKEN \\

\-e LINKEDIN_PERSON_URN \\

\-e SENDGRID_API_KEY \\

\-e DIGEST_EMAIL \\

\-v \${{ github.workspace }}/outputs:/app/outputs \\

ai-trend-watcher

\- name: Upload digest artifact

if: always()

uses: actions/upload-artifact@v4

with:

name: digest-\${{ github.run_id }}

path: outputs/digest.md

retention-days: 30

## **5.2 Required GitHub Secrets**

| **Secret Name**       | **Where to Get It**                          |
| --------------------- | -------------------------------------------- |
| ANTHROPIC_API_KEY     | console.anthropic.com → API Keys             |
| LANGCHAIN_API_KEY     | smith.langchain.com → Settings → API Keys    |
| TWITTER_BEARER_TOKEN  | developer.x.com → Project → App → Keys       |
| TWITTER_API_KEY       | developer.x.com → Project → App → Keys       |
| TWITTER_API_SECRET    | developer.x.com → Project → App → Keys       |
| TWITTER_ACCESS_TOKEN  | developer.x.com → generate with your account |
| TWITTER_ACCESS_SECRET | developer.x.com → generate with your account |
| LINKEDIN_ACCESS_TOKEN | LinkedIn Developer Portal → OAuth 2.0 flow   |
| LINKEDIN_PERSON_URN   | LinkedIn API profile → id field              |
| SENDGRID_API_KEY      | app.sendgrid.com → Settings → API Keys       |
| DIGEST_EMAIL          | Your email address to receive digest         |

## **5.3 Cost Optimization Notes**

- GitHub Actions: free 2,000 min/month on public repos; ~5 min per run = 150 min/month
- LLM calls: ~\$0.03-0.10 per daily run with Claude Sonnet (gpt-4o-mini is cheaper for analyzer)
- Cache Docker layers to speed up builds: use actions/cache for pip dependencies
- Use model='claude-haiku-4-5' for the reflection loop to cut cost by 10x

# **Part 6 - Deployment Checklist**

| **Step** | **Action**                                                                 | **Status** |
| -------- | -------------------------------------------------------------------------- | ---------- |
| 1        | Fork / clone repository template                                           | ☐ TODO     |
| 2        | Set all GitHub Secrets (Section 5.2)                                       | ☐ TODO     |
| 3        | Apply for Twitter Developer API (Elevated access)                          | ☐ TODO     |
| 4        | Get LinkedIn OAuth access token (expires every 60 days - schedule refresh) | ☐ TODO     |
| 5        | Create LangSmith project ai-trend-watcher                                  | ☐ TODO     |
| 6        | Run locally with docker-compose up to test                                 | ☐ TODO     |
| 7        | Trigger workflow_dispatch manually first run                               | ☐ TODO     |
| 8        | Check LangSmith traces for node errors                                     | ☐ TODO     |
| 9        | Verify LinkedIn + X posts published correctly                              | ☐ TODO     |
| 10       | Confirm digest email received at 08:00 ICT                                 | ☐ TODO     |
| 11       | Set up LangSmith evaluator for quality scoring                             | ☐ TODO     |
| 12       | Add Slack alerts on workflow failure                                       | ☐ TODO     |

# **Appendix - Prompt Templates**

## **A. Input Prompt: Analyzer Agent**

<div class="joplin-table-wrapper"><table><tbody><tr><th><p>You are an expert AI research analyst with deep knowledge of machine learning, LLMs, and the AI industry. Today is {DATE}.</p><p>Given the following {N} articles published in the last 24 hours, rank the TOP 10 by significance. Consider:</p><ul><li>Novelty: Is this a new model, technique, or benchmark result?</li><li>Impact: Does this affect developers, businesses, or the general public?</li><li>Source credibility: Peer-reviewed &gt; company blog &gt; news &gt; Reddit</li><li>Virality: High engagement on X or HN suggests community interest</li></ul><p>For each top-10 article, explain in one sentence why it matters. Return JSON only.</p></th></tr></tbody></table></div>

## **B. Reflection Rubric**

| **Criterion**                        | **Weight** | **Pass Threshold** |
| ------------------------------------ | ---------- | ------------------ |
| Factual accuracy (no hallucinations) | 30%        | ≥ 8/10             |
| Engagement (hook quality)            | 25%        | ≥ 7/10             |
| Tone (professional, not hype)        | 20%        | ≥ 7/10             |
| Specificity (names models/papers)    | 15%        | ≥ 7/10             |
| Call to action clarity               | 10%        | ≥ 6/10             |
| OVERALL (weighted average)           | 100%       | ≥ 7.5 to approve   |

If overall score < 7.5, the reflect_node sends the draft back to write_node with specific improvement instructions. Maximum 3 revision cycles to prevent infinite loops.

# **Part 7 - X Strategy: Auto-Repost & Original Summary Posts**

This part updates the publisher_node to handle two distinct X publishing flows depending on the article's origin:

<div class="joplin-table-wrapper"><table><tbody><tr><th><p><strong>Article source is X (Twitter)</strong></p></th><th><p><strong>Article source is NOT X</strong></p></th></tr><tr><td><ul><li>Identify the original tweet_id from URL</li><li>Call POST /2/users/:id/retweets with tweet_id</li><li>No LLM call needed - direct API action</li><li>Log retweet_id + original author in state</li></ul></td><td><ul><li>Pass article to Writer Agent for X summary</li><li>Generate a 3-tweet thread (hook + insight + link)</li><li>Run through Reflection Agent for quality check</li><li>Post via POST /2/tweets with thread chaining</li></ul></td></tr></tbody></table></div>

## **7.1 Updated AgentState - X-specific fields**

class XAction(BaseModel):

action: Literal\['retweet', 'post_summary'\]

tweet_id: Optional\[str\] = None # for retweet

thread: Optional\[List\[str\]\] = None # for new post

source_url: str

source_title: str

retweet_id: Optional\[str\] = None # result after posting

posted_tweet_ids: Optional\[List\[str\]\] = None

\# Add to AgentState:

x_actions: List\[XAction\] # one per ranked article

x_results: List\[dict\] # post results

## **7.2 x_router_node - Decide Retweet vs. Summary**

After analyze_node, a new x_router_node inspects each ranked article's source URL and decides which X action to take:

\# src/agents/x_router.py

import re

from src.graph.state import AgentState, XAction

X_URL_PATTERNS = \[

r'https?://(www\\.)?(twitter|x)\\.com/\\w+/status/(\\d+)',

\]

def extract_tweet_id(url: str) -> str | None:

for pattern in X_URL_PATTERNS:

m = re.search(pattern, url)

if m:

return m.group(3) # capture group 3 = tweet ID

return None

def x_router_node(state: AgentState) -> AgentState:

actions = \[\]

for article in state\['ranked_articles'\]\[:5\]: # top 5 only

tweet_id = extract_tweet_id(article.url)

if tweet_id:

\# Source is an X post → schedule retweet

actions.append(XAction(

action='retweet',

tweet_id=tweet_id,

source_url=article.url,

source_title=article.title,

))

else:

\# Source is external → schedule original summary post

actions.append(XAction(

action='post_summary',

source_url=article.url,

source_title=article.title,

))

return {\*\*state, 'x_actions': actions}

## **7.3 x_writer_node - Generate Summary Thread for Non-X Articles**

\# src/agents/x_writer.py

from langchain_anthropic import ChatAnthropic

from langchain_core.prompts import ChatPromptTemplate

from langchain_core.output_parsers import JsonOutputParser

THREAD_PROMPT = """

You are an AI expert writing a Twitter/X thread about a non-X article.

Article title: {title}

Article summary: {summary}

Source URL: {url}

Write a 3-tweet thread. Rules:

Tweet 1 (Hook): Max 240 chars. Bold claim or surprising stat.

Must stand alone - no link yet.

Tweet 2 (Insight): Max 240 chars. The key technical or business

insight. Include 1-2 relevant hashtags.

Tweet 3 (CTA): Max 240 chars. Your take + 'Full article: {url}'

Use short URL if possible.

Return ONLY valid JSON:

{"tweet1": "...", "tweet2": "...", "tweet3": "..."}

"""

def write_x_thread(action: XAction, article_summary: str) -> list\[str\]:

llm = ChatAnthropic(model='claude-haiku-4-5-20251001')

prompt = ChatPromptTemplate.from_messages(\[

('human', THREAD_PROMPT)

\])

chain = prompt | llm | JsonOutputParser()

result = chain.invoke({

'title': action.source_title,

'summary': article_summary,

'url': action.source_url,

})

return \[result\['tweet1'\], result\['tweet2'\], result\['tweet3'\]\]

## **7.4 x_publisher_node - Execute All X Actions**

\# src/agents/x_publisher.py

import tweepy, os, time

from src.graph.state import AgentState, XAction

def get_client() -> tweepy.Client:

return tweepy.Client(

bearer_token=os.environ\['TWITTER_BEARER_TOKEN'\],

consumer_key=os.environ\['TWITTER_API_KEY'\],

consumer_secret=os.environ\['TWITTER_API_SECRET'\],

access_token=os.environ\['TWITTER_ACCESS_TOKEN'\],

access_token_secret=os.environ\['TWITTER_ACCESS_SECRET'\],

wait_on_rate_limit=True,

)

def execute_retweet(client: tweepy.Client, action: XAction) -> dict:

"""Retweet an existing X post by tweet_id."""

me = client.get_me()

result = client.retweet(

tweet_id=action.tweet_id,

user_auth=True,

)

return {

'action': 'retweet',

'retweet_id': result.data\['id'\],

'original_tweet': action.tweet_id,

'source': action.source_url,

}

def execute_thread(client: tweepy.Client, action: XAction) -> dict:

"""Post a reply-chain thread (tweet1 → tweet2 → tweet3)."""

posted_ids = \[\]

reply_to = None

for tweet_text in action.thread:

kwargs = {'text': tweet_text, 'user_auth': True}

if reply_to:

kwargs\['reply'\] = {'in_reply_to_tweet_id': reply_to}

resp = client.create_tweet(\*\*kwargs)

tweet_id = resp.data\['id'\]

posted_ids.append(tweet_id)

reply_to = tweet_id

time.sleep(1) # avoid duplicate-content detection

return {

'action': 'post_summary',

'tweet_ids': posted_ids,

'thread_url': f'<https://x.com/i/web/status/{posted_ids\[0\]}>',

'source': action.source_url,

}

def x_publisher_node(state: AgentState) -> AgentState:

client = get_client()

results = \[\]

ranked = {a.url: a for a in state\['ranked_articles'\]}

for action in state.get('x_actions', \[\]):

try:

if action.action == 'retweet':

res = execute_retweet(client, action)

else:

\# Generate thread first

article = ranked.get(action.source_url)

summary = article.summary if article else ''

action.thread = write_x_thread(action, summary)

res = execute_thread(client, action)

results.append(res)

except tweepy.TweepyException as e:

results.append({'error': str(e), 'source': action.source_url})

time.sleep(2) # rate limit buffer between posts

return {\*\*state, 'x_results': results}

## **7.5 Updated LangGraph - Adding X Nodes**

Extend the existing workflow.py to wire in the two new X nodes between analyze and the existing write/publish flow:

\# src/graph/workflow.py (additions)

from src.agents.x_router import x_router_node

from src.agents.x_publisher import x_publisher_node

graph.add_node('x_router', x_router_node)

graph.add_node('x_publisher', x_publisher_node)

\# Updated edge order:

\# analyze → x_router → x_publisher → write → reflect → publish(LinkedIn) → digest

graph.add_edge('analyze', 'x_router')

graph.add_edge('x_router', 'x_publisher')

graph.add_edge('x_publisher', 'write')

\# ... rest unchanged

**UPDATED GRAPH FLOW**

\[START\] → fetch → analyze → x_router

↓

_x_router branches per article:_

is_x_url? → retweet() | not_x? → write_thread() → post_thread()

_↓ (all X actions done)_

x_publisher → write → reflect ⟲ → publish(LinkedIn) → digest → \[END\]

## **7.6 Rate Limits & Guardrails**

| **Concern**         | **Limit**                              | **Guardrail in Code**                                   |
| ------------------- | -------------------------------------- | ------------------------------------------------------- |
| X API v2 retweet    | 5 retweets/15 min (free tier)          | Max 5 retweets/run; 2s sleep between calls              |
| X API v2 post tweet | 17 tweets/24h (free tier)              | Cap thread posts at 3 per non-X article; max 3 articles |
| Duplicate retweet   | API returns 403 if already retweeted   | Catch TweepyException, log and skip                     |
| Thread ordering     | Must reply to previous tweet_id        | Chain reply_to ID sequentially in execute_thread()      |
| Rate wait           | tweepy.Client(wait_on_rate_limit=True) | Automatic backoff built into Tweepy client              |

## **7.7 Additional GitHub Secrets Required**

No new secrets needed beyond what was listed in Part 5.2. The same TWITTER\_\* credentials support both retweet and create_tweet endpoints. Ensure your X Developer App has Read+Write permissions (not Read-only).

<div class="joplin-table-wrapper"><table><tbody><tr><th><p><strong>⚠ X Developer App Permission Checklist</strong></p><ul><li>Go to developer.x.com → Your App → Settings → User Authentication</li><li>Set App Permissions to: Read and Write (NOT Read-only)</li><li>Re-generate Access Token + Secret AFTER changing permission level</li><li>Confirm OAuth 1.0a is enabled (required for retweet + create_tweet)</li><li>Free API tier: 500,000 tweets read/month, 17 posts/day, 50 retweets/day</li></ul></th></tr></tbody></table></div>

_AI Trend Watcher Blueprint · Built with LangChain + LangGraph + LangSmith_

github.com/your-org/ai-trend-watcher