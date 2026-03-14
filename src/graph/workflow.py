from __future__ import annotations

from langgraph.graph import END, StateGraph

from src.config import AppSettings
from src.graph.state import AgentState
from src.agents.fetcher import fetch_node
from src.agents.analyzer import analyze_node
from src.agents.writer import write_node
from src.agents.publisher import publish_node
from src.agents.digest import digest_node


def _wrap(fn, settings: AppSettings):
    def node(state: AgentState) -> AgentState:
        return fn(state, settings)

    return node


def build_app(settings: AppSettings):
    graph = StateGraph(AgentState)

    graph.add_node("fetch", _wrap(fetch_node, settings))
    graph.add_node("analyze", _wrap(analyze_node, settings))
    graph.add_node("write", _wrap(write_node, settings))
    graph.add_node("publish", _wrap(publish_node, settings))
    graph.add_node("digest", digest_node)

    graph.set_entry_point("fetch")

    graph.add_edge("fetch", "analyze")
    graph.add_edge("analyze", "write")
    graph.add_edge("write", "publish")
    graph.add_edge("publish", "digest")
    graph.add_edge("digest", END)

    return graph.compile()


