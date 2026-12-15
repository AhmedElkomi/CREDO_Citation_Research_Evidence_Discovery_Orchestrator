
from agents.planner import create_research_plan
from agents.researcher import research_sub_questions
from agents.filter import filter_sources
from agents.writer import generate_answer
from agents.critic import critique_report
import json

def main():
    query = input("\nCREDO — Research Question\n> ").strip()

    if not query:
        raise ValueError("Research question cannot be empty.")

    # ==========================================
    # 1. PLANNING
    # ==========================================

    print("\n========== PLANNING ==========\n")

    sub_questions = create_research_plan(query)

    if not sub_questions:
        print("Planner could not generate research questions.")
        return

    for i, question in enumerate(sub_questions, start=1):
        print(f"{i}. {question}")

    # ==========================================
    # 2. RESEARCH
    # ==========================================

    print("\n========== RESEARCHING ==========\n")

    research_results = research_sub_questions(
        sub_questions
    )

    if not research_results:
        print("Researcher found no sources.")
        return

    total_sources = sum(
        len(sources)
        for sources in research_results.values()
    )

    print(f"\nResearch completed.")
    print(f"Sub-questions: {len(sub_questions)}")
    print(f"Source occurrences: {total_sources}")

    # ==========================================
    # 3. EVIDENCE FILTERING
    # ==========================================

    print("\n========== EVIDENCE FILTERING ==========\n")

    final_sources, evidence_status = filter_sources(
        research_results,
        max_sources=10,
        research_question=query,
    )

    print("Evidence assessment:\n")
    print(evidence_status)

    if not final_sources:
        print("\nNo usable evidence was selected.")
        return

    print(
        f"\nSelected {len(final_sources)} sources "
        "for report generation."
    )

    for source in final_sources:
        citation_id = source.get("citation_id", "?")

        print(
            f"[{citation_id}] "
            f"{source.get('title', 'Untitled source')}"
        )

    # ==========================================
    # 4. WRITING
    # ==========================================

    print("\n========== GENERATING REPORT ==========\n")

    answer = generate_answer(
        query,
        final_sources,
    )

    print("\n========== CREDO RESEARCH REPORT ==========\n")
    print(answer)
    
    print("\n========== CRITIC REVIEW ==========\n")

    critique = critique_report(
        query=query,
        report=answer,
        sources=final_sources,
    )

    print(
        json.dumps(
            critique,
            indent=4,
            ensure_ascii=False,
        )
    )

    # ==========================================
    # 5. FINAL SOURCES
    # ==========================================

    print("\n========== SOURCES ==========\n")

    for source in final_sources:
        citation_id = source.get("citation_id", "?")

        print(
            f"[{citation_id}] "
            f"{source.get('title', 'Untitled source')}"
        )
        print(source.get("url", "URL unavailable"))
        print()


if __name__ == "__main__":
    main()
