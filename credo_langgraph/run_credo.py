from credo_langgraph.graph import build_credo_graph


def main() -> None:
    query = input("\\nCREDO v2 (LangGraph) — Research Question\\n> ").strip()
    if not query:
        raise ValueError("Research question cannot be empty.")

    graph = build_credo_graph()
    result = graph.invoke({"query": query})

    print("\\n========== CREDO v2 RESULT ==========" )
    print("Workflow status:", result.get("workflow_status", "stopped_early"))
    if result.get("report"):
        print("\\n", result["report"])
    if result.get("critique"):
        print("\\n========== CRITIC REVIEW ==========" )
        print(result["critique"])
    if result.get("evidence_status"):
        print("\\nEvidence assessment:", result["evidence_status"])


if __name__ == "__main__":
    main()
