"""LangGraph pipeline: analyze each deduction -> verify citations -> draft grievance."""
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from agent.nodes import analyze_deduction, build_policy_context, draft_grievance
from agent.verifier import verify_verdict


class AnalysisState(TypedDict):
    case: dict
    as_of: str | None
    verdicts: list
    grievance: str


def _analyze(state: AnalysisState) -> dict:
    case, as_of = state["case"], state.get("as_of")
    context = build_policy_context(case, as_of)
    deductions = case.get("rejection", {}).get("deductions", [])
    return {"verdicts": [analyze_deduction(d, as_of, context) for d in deductions]}


def _verify(state: AnalysisState) -> dict:
    return {"verdicts": [verify_verdict(v, v.get("_sources", [])) for v in state["verdicts"]]}


def _draft(state: AnalysisState) -> dict:
    return {"grievance": draft_grievance(state["case"], state["verdicts"])}


def build_graph():
    g = StateGraph(AnalysisState)
    g.add_node("analyze", _analyze)
    g.add_node("verify", _verify)
    g.add_node("draft", _draft)
    g.add_edge(START, "analyze")
    g.add_edge("analyze", "verify")
    g.add_edge("verify", "draft")
    g.add_edge("draft", END)
    return g.compile()


def run_analysis(case: dict, as_of: str | None = None) -> dict:
    result = build_graph().invoke({"case": case, "as_of": as_of, "verdicts": [], "grievance": ""})
    verdicts = [{k: v for k, v in vd.items() if not k.startswith("_")} for vd in result["verdicts"]]
    return {"verdicts": verdicts, "grievance": result["grievance"]}
