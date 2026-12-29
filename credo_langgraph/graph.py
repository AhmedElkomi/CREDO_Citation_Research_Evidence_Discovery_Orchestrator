from langgraph.graph import END, START, StateGraph

from credo_langgraph.state import CredoState
from credo_langgraph.nodes.pipeline import (
    planner_node,
    researcher_node,
    filter_node,
    writer_node,
    critic_node,
    route_after_planning,
    route_after_research,
    route_after_filtering,
)


def build_credo_graph():
    """Build the first LangGraph orchestration of the existing CREDO agents."""
    workflow = StateGraph(CredoState)

    workflow.add_node("planner", planner_node)
    workflow.add_node("researcher", researcher_node)
    workflow.add_node("filter", filter_node)
    workflow.add_node("writer", writer_node)
    workflow.add_node("critic", critic_node)

    workflow.add_edge(START, "planner")
    workflow.add_conditional_edges(
        "planner",
        route_after_planning,
        {"continue": "researcher", "stop": END},
    )
    workflow.add_conditional_edges(
        "researcher",
        route_after_research,
        {"continue": "filter", "stop": END},
    )
    workflow.add_conditional_edges(
        "filter",
        route_after_filtering,
        {"continue": "writer", "stop": END},
    )
    workflow.add_edge("writer", "critic")
    workflow.add_edge("critic", END)

    return workflow.compile()
