from typing import Any, TypedDict


class CredoState(TypedDict, total=False):
    query: str
    sub_questions: list[str]
    research_results: dict[str, Any]
    final_sources: list[dict[str, Any]]
    evidence_status: str
    report: str
    critique: dict[str, Any]
    workflow_status: str
