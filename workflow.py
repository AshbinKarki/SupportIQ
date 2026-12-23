"""Bounded, read-only support workflow. All diagnostics are fictional fixtures."""
import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from providers import EvidenceProvider

SERVICES = {"vpn": "degraded", "email": "operational", "wireless": "operational"}


class Turn(TypedDict, total=False):
    question: str
    previous_topic: str
    awaiting_service: bool
    route: str
    topic: str
    answer: str
    citations: list[str]
    tool: str
    provider: str
    provider_status: str
    usage: dict


def build_workflow(lookup):
    provider = EvidenceProvider()

    def route(state):
        words = set(re.findall(r"[a-z]+", state["question"].casefold()))
        named = [name for name in SERVICES if name in words]
        topic = named[0] if len(named) == 1 else ""
        follow_up_words = {"what", "is", "its", "the", "service", "status", "now", "still",
                           "it", "down", "operational", "and", "how", "about", "that"}
        if not named and words <= follow_up_words:
            topic = state.get("previous_topic", "")
        diagnostic = bool(words & {"status", "outage", "down", "operational"}) and "ticket" not in words
        if state.get("awaiting_service") and named and words <= SERVICES.keys() | {"the", "service", "please", "and", "or"}:
            diagnostic = True
        return {"topic": topic, "route": "diagnose" if diagnostic else "retrieve"}

    def diagnose(state):
        topic = state["topic"]
        if topic not in SERVICES:
            return {"answer": "Which simulated service: VPN, email, or wireless?",
                    "tool": "none", "citations": []}
        return {"answer": f"Simulated {topic} service status: {SERVICES[topic]}.",
                "tool": "check_service_status", "citations": []}

    def retrieve(state):
        results = lookup(state["question"])
        if not results:
            return {"answer": "No matching evidence. Add a symptom or open a ticket.",
                    "citations": [], "tool": "search_knowledge_base"}
        first = results[0]
        return {**provider.answer(state["question"], first), "tool": "search_knowledge_base"}

    graph = StateGraph(Turn)
    graph.add_node("route", route)
    graph.add_node("diagnose", diagnose)
    graph.add_node("retrieve", retrieve)
    graph.add_edge(START, "route")
    graph.add_conditional_edges("route", lambda state: state["route"],
                                {"diagnose": "diagnose", "retrieve": "retrieve"})
    graph.add_edge("diagnose", END)
    graph.add_edge("retrieve", END)
    return graph.compile()
