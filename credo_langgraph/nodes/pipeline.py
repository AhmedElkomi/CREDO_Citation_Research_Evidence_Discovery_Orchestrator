from typing import Any

from agents.planner import create_research_plan
from agents.researcher import research_sub_questions
from agents.filter import filter_sources
from agents.writer import generate_answer
from agents.critic import critique_report

from credo_langgraph.state import CredoState


def planner_node(state: CredoState) -> dict[str, Any]:
    questions = create_research_plan(state["query"])
    return {"sub_questions": questions or []}


def researcher_node(state: CredoState) -> dict[str, Any]:
    results = research_sub_questions(state["sub_questions"])
    return {"research_results": results or {}}


def filter_node(state: CredoState) -> dict[str, Any]:
    sources, evidence_status = filter_sources(
        state["research_results"],
        max_sources=10,
        research_question=state["query"],
    )
    return {
        "final_sources": sources or [],
        "evidence_status": str(evidence_status),
    }


def writer_node(state: CredoState) -> dict[str, Any]:
    report = generate_answer(state["query"], state["final_sources"])
    return {"report": report}


def critic_node(state: CredoState) -> dict[str, Any]:
    critique = critique_report(
        query=state["query"],
        report=state["report"],
        sources=state["final_sources"],
    )
    return {
        "critique": critique,
        "workflow_status": critique.get("overall_assessment", "unknown"),
    }


def route_after_planning(state: CredoState) -> str:
    return "continue" if state.get("sub_questions") else "stop"


def route_after_research(state: CredoState) -> str:
    return "continue" if state.get("research_results") else "stop"


def route_after_filtering(state: CredoState) -> str:
    return "continue" if state.get("final_sources") else "stop"
