"""Bounded LangGraph investigation using deterministic offline evidence rules."""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict, total=False):
    result: dict
    evidence: list[str]
    recommendation: dict


def investigate(result):
    def gather(state):
        return {
            "evidence": sorted({d for f in state["result"]["findings"] for d in f["document_ids"]})
        }

    def recommend(state):
        return {
            "recommendation": {
                "mode": "deterministic_offline",
                "llm_used": False,
                "requires_human_review": bool(state["result"]["findings"]),
                "summary": "Request supporting delivery evidence and verify price/quantity findings with the supplier."
                if state["result"]["findings"]
                else "No rule discrepancies detected. Human approval remains separate.",
                "evidence_document_ids": state["evidence"],
                "financial_approval": False,
            }
        }

    def validate(state):
        if not state["recommendation"]["evidence_document_ids"] and state["result"]["findings"]:
            raise ValueError("Recommendation lacks evidence")
        return {}

    graph = StateGraph(State)
    graph.add_node("gather_evidence", gather)
    graph.add_node("recommend", recommend)
    graph.add_node("validate", validate)
    graph.add_node("human_review", lambda state: {})
    graph.add_edge(START, "gather_evidence")
    graph.add_edge("gather_evidence", "recommend")
    graph.add_edge("recommend", "validate")
    graph.add_conditional_edges(
        "validate",
        lambda state: "human_review" if state["recommendation"]["requires_human_review"] else END,
    )
    graph.add_edge("human_review", END)
    return graph.compile().invoke({"result": result}, {"recursion_limit": 8})["recommendation"]
