"""Bounded offline tool investigation over an already authorized case snapshot."""

from time import monotonic
from types import SimpleNamespace
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from procureiq.reconciliation import reconcile


class State(TypedDict, total=False):
    result: dict
    evidence: list[str]
    selected_tools: list[str]
    tool_trace: list[dict]
    tool_results: dict
    recommendation: dict
    classification: str


def investigate(result, documents=None, policies=None):
    documents = documents or []
    started = monotonic()
    registry = {
        "invoice_records": lambda: [d for d in documents if d["extracted"]["kind"] == "invoice"],
        "purchase_order_records": lambda: [
            d for d in documents if d["extracted"]["kind"] == "purchase_order"
        ],
        "receipt_records": lambda: [d for d in documents if d["extracted"]["kind"] == "receipt"],
        "source_evidence": lambda: [
            {"document_id": d["id"], "field_evidence": d["extracted"]["field_evidence"]}
            for d in documents
        ],
        "policy_records": lambda: policies or [],
        "duplicate_candidates": lambda: [
            f for f in result["findings"] if f["code"] == "DUPLICATE_INVOICE"
        ],
        "recalculate_discrepancies": lambda: (
            reconcile([SimpleNamespace(**d) for d in documents]) if documents else result
        ),
    }

    def load(state):
        return {"result": result}

    def classify(state):
        return {"classification": "review_required" if result["findings"] else "no_discrepancy"}

    def select_tools(state):
        return {"selected_tools": list(registry) if documents else []}

    def execute(state):
        trace = []
        values = {}
        for name in state["selected_tools"]:
            if len(trace) >= 7 or monotonic() - started > 5:
                raise ValueError("Investigation budget exceeded")
            if name not in registry:
                raise ValueError("Unauthorized tool")
            values[name] = registry[name]()
            trace.append({"tool": name, "status": "completed", "scope": "authorized_case_snapshot"})
        return {"tool_results": values, "tool_trace": trace}

    def gather(state):
        return {
            "evidence": sorted({d for f in state["result"]["findings"] for d in f["document_ids"]})
        }

    def sufficient(state):
        if documents and not set(state["evidence"]) <= {d["id"] for d in documents}:
            raise ValueError("Evidence outside authorized snapshot")
        return {}

    def recommend(state):
        return {
            "recommendation": {
                "mode": "deterministic_offline",
                "llm_used": False,
                "requires_human_review": bool(result["findings"]),
                "summary": "Request supporting delivery evidence and verify price/quantity findings with the supplier."
                if result["findings"]
                else "No rule discrepancies detected. Human approval remains separate.",
                "evidence_document_ids": state["evidence"],
                "financial_approval": False,
                "exception_classification": state["classification"],
                "tool_trace": state["tool_trace"],
                "evidence_depth": "authorized_document_snapshot"
                if documents
                else "references_only",
            }
        }

    def validate(state):
        if result["findings"] and not state["recommendation"]["evidence_document_ids"]:
            raise ValueError("Recommendation lacks evidence")
        return {}

    graph = StateGraph(State)
    for name, fn in [
        ("load_case", load),
        ("classify_exception", classify),
        ("select_tools", select_tools),
        ("execute_tools", execute),
        ("gather_evidence", gather),
        ("check_sufficiency", sufficient),
        ("recommend", recommend),
        ("validate", validate),
        ("human_review", lambda state: {}),
    ]:
        graph.add_node(name, fn)
    previous = START
    for name in [
        "load_case",
        "classify_exception",
        "select_tools",
        "execute_tools",
        "gather_evidence",
        "check_sufficiency",
        "recommend",
        "validate",
    ]:
        graph.add_edge(previous, name)
        previous = name
    graph.add_conditional_edges(
        "validate",
        lambda state: "human_review" if state["recommendation"]["requires_human_review"] else END,
    )
    graph.add_edge("human_review", END)
    return graph.compile().invoke({"result": result}, {"recursion_limit": 16})["recommendation"]
