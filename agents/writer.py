
import os
import re

from dotenv import load_dotenv
from groq import Groq


MODEL = "openai/gpt-oss-20b"


def _get_source_evidence(source: dict) -> str:
    """Extract the most relevant evidence available for a source."""

    evidence_parts = []

    for item in source.get("evidence", []) or []:

        if isinstance(item, dict):
            quote = item.get("quote", "")
        else:
            quote = item

        quote = str(quote or "").strip()

        if quote and quote not in evidence_parts:
            evidence_parts.append(quote)

    evidence_span = str(
        source.get("evidence_span") or ""
    ).strip()

    if evidence_span and evidence_span not in evidence_parts:
        evidence_parts.append(evidence_span)

    if not evidence_parts:
        snippet = str(source.get("snippet") or "").strip()

        if snippet:
            evidence_parts.append(snippet)

    return "\n".join(evidence_parts)


def _get_valid_citation_ids(sources: list[dict]) -> set[int]:
    """Validate and collect source citation IDs."""

    valid_ids = set()

    for index, source in enumerate(sources, start=1):

        citation_id = source.get("citation_id", index)

        if (
            not isinstance(citation_id, int)
            or isinstance(citation_id, bool)
            or citation_id <= 0
        ):
            raise ValueError(
                f"Invalid source citation ID: {citation_id}"
            )

        if citation_id in valid_ids:
            raise ValueError(
                f"Duplicate source citation ID: {citation_id}"
            )

        valid_ids.add(citation_id)

    return valid_ids


def _format_sources(sources: list[dict]) -> str:
    """Format filtered sources while preserving citation IDs."""

    formatted_sources = []

    for index, source in enumerate(sources, start=1):

        citation_id = source.get("citation_id", index)

        title = source.get("title", "Untitled source")
        url = source.get("url", "URL unavailable")

        source_type = source.get("source_type", "unknown")
        source_role = source.get("source_role", "unknown")
        published_year = source.get("published_year", "unknown")

        evidence = _get_source_evidence(source)

        formatted_sources.append(
            f"[{citation_id}] {title}\n"
            f"URL: {url}\n"
            f"Source type: {source_type}\n"
            f"Source role: {source_role}\n"
            f"Publication year: {published_year}\n"
            f"Evidence:\n"
            f"{evidence or 'No evidence excerpt available.'}"
        )

    return "\n\n".join(formatted_sources)


def _validate_report_citations(
    report: str,
    valid_citation_ids: set[int],
) -> None:
    """Detect malformed or unknown numbered citation references."""

    citation_pattern = r"\[(\d+(?:\s*,\s*\d+)*)\]"

    matches = re.findall(citation_pattern, report)

    if not matches:
        raise ValueError(
            "Writer generated no recognizable numbered citations."
        )

    referenced_ids = set()

    for match in matches:

        citation_ids = [
            int(value.strip())
            for value in match.split(",")
        ]

        for citation_id in citation_ids:

            if citation_id not in valid_citation_ids:
                raise ValueError(
                    f"Writer referenced unknown citation ID: "
                    f"[{citation_id}]"
                )

            referenced_ids.add(citation_id)

    print("\n========== CITATION VALIDATION ==========\n")

    print("Valid source IDs:", sorted(valid_citation_ids))
    print("Referenced IDs:", sorted(referenced_ids))

    unused_ids = valid_citation_ids - referenced_ids

    print("Unused source IDs:", sorted(unused_ids))


def generate_answer(query: str, sources: list[dict]) -> str:
    """Generate a research report using selected evidence."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Research question cannot be empty.")

    if not isinstance(sources, list) or not sources:
        raise ValueError("No sources were provided to the Writer.")

    valid_citation_ids = _get_valid_citation_ids(sources)

    load_dotenv()

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing. Check your .env file."
        )

    client = Groq(api_key=api_key)

    source_text = _format_sources(sources)

    system_prompt = """
You are CREDO, an evidence-based AI research assistant.

Your task is to produce a rigorous research report using ONLY
the evidence and sources provided to you.

CITATION RULES:

1. Every factual claim must have an appropriate citation.
2. Place citations immediately after the claims they support.
3. Use the exact citation IDs provided with each source.
4. Never renumber sources or invent citation IDs.
5. Use multiple citations when multiple sources support a claim.
6. Cite only sources that genuinely support the associated claim.
7. Never invent facts, statistics, papers, benchmarks, or results.
8. Do not treat a source title or URL as evidence.
9. Distinguish established findings from interpretation
   and recommendations.
10. If evidence is insufficient, explicitly acknowledge limitations.
11. Do not imply that an evidence excerpt is a verbatim quotation
    unless its metadata explicitly confirms this.
12. Do not claim that a source proves something beyond its evidence.

SOURCE QUALITY:

- Give appropriate weight to primary research and official sources.
- Distinguish research findings from reviews and commentary.
- A high source-quality score does not automatically establish
  that evidence supports every claim.
- Identify conflicting findings when supplied evidence shows them.

REPORT STRUCTURE:

1. Introduction
2. Main findings
3. Comparison and analysis
4. Limitations and evidence gaps
5. Conclusion

Write a clear, structured, sufficiently detailed research report.
Avoid unnecessary repetition.

Return a complete Markdown research report.
Do not return JSON.
"""

    user_prompt = f"""
RESEARCH QUESTION:

{query}

SELECTED RESEARCH EVIDENCE:

{source_text}

VALID CITATION IDS:

{sorted(valid_citation_ids)}

TASK:

Produce a rigorous evidence-based research report.

Use the supplied citation IDs exactly as provided.

Ensure each important factual claim is directly supported
by its cited evidence.

If the available evidence cannot answer part of the question,
explain what is missing instead of guessing.

Do not omit the conclusion or limitations section.
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        temperature=0.2,
        max_tokens=6000,
    )

    choice = response.choices[0]

    print("\n========== WRITER DIAGNOSTICS ==========\n")

    print("Finish reason:", choice.finish_reason)
    print("Token usage:", response.usage)

    if choice.finish_reason == "length":
        raise RuntimeError(
            "Writer response was truncated. "
            "Increase the token limit or reduce the input size."
        )

    answer = choice.message.content

    if not answer or not answer.strip():
        raise RuntimeError(
            "The Writer returned an empty response."
        )

    _validate_report_citations(
        answer,
        valid_citation_ids,
    )

    print("\nWriter completed successfully.")
    print("Report characters:", len(answer))
    print("Report words:", len(answer.split()))

    return answer
