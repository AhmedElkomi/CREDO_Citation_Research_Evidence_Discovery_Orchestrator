import json
import os
import re

from dotenv import load_dotenv
from groq import Groq


MODEL = "openai/gpt-oss-20b"

VALID_VERDICTS = {
    "supported",
    "partially_supported",
    "unsupported",
    "citation_mismatch",
    "unverifiable",
}

VALID_ASSESSMENTS = {
    "approved",
    "needs_revision",
    "insufficient_evidence",
}

VALID_ISSUE_TYPES = {
    "missing_citation",
    "unsupported_claim",
    "overgeneralization",
    "citation_mismatch",
    "insufficient_evidence",
    "misleading_wording",
    "factual_inconsistency",
}

PROBLEMATIC_VERDICTS = {
    "partially_supported",
    "unsupported",
    "citation_mismatch",
    "unverifiable",
}


def _clean_json_response(content: str) -> str:
    """Extract JSON from the model response."""

    content = content.strip()

    content = re.sub(
        r"^```(?:json)?\s*",
        "",
        content,
        flags=re.IGNORECASE,
    )

    content = re.sub(r"\s*```$", "", content)

    start = content.find("{")
    end = content.rfind("}")

    if start == -1 or end == -1:
        raise ValueError(
            "Critic did not return a valid JSON object."
        )

    return content[start:end + 1]


def _get_source_evidence(source: dict) -> list[str]:
    """Extract available evidence for a source."""

    evidence_items = []

    for item in source.get("evidence", []):
        if isinstance(item, dict):
            quote = item.get("quote")

            if quote:
                evidence_items.append(str(quote))

        elif isinstance(item, str):
            evidence_items.append(item)

    evidence_span = source.get("evidence_span")

    if evidence_span:
        evidence_span = str(evidence_span)

        if evidence_span not in evidence_items:
            evidence_items.append(evidence_span)

    if not evidence_items:
        snippet = source.get("snippet")

        if snippet:
            evidence_items.append(str(snippet))

    return list(dict.fromkeys(evidence_items))


def _format_sources(sources: list[dict]) -> str:
    """Format the exact sources supplied to the Writer."""

    formatted_sources = []

    for index, source in enumerate(sources, start=1):
        citation_id = source.get("citation_id", index)

        evidence = _get_source_evidence(source)

        evidence_text = "\n".join(
            f"- {item}" for item in evidence
        )

        if not evidence_text:
            evidence_text = "No evidence excerpt available."

        formatted_sources.append(
            f"""
SOURCE [{citation_id}]
Title: {source.get("title", "Unknown title")}
URL: {source.get("url", "No URL available")}
Source type: {source.get("source_type", "Unknown")}
Source role: {source.get("source_role", "Unknown")}

Available evidence:
{evidence_text}
"""
        )

    return "\n".join(formatted_sources)


def _get_valid_citation_ids(sources: list[dict]) -> set[int]:
    """Get the citation IDs available to the Critic."""

    valid_ids = set()

    for index, source in enumerate(sources, start=1):
        citation_id = source.get("citation_id", index)

        if (
            isinstance(citation_id, int)
            and not isinstance(citation_id, bool)
        ):
            valid_ids.add(citation_id)
        else:
            raise ValueError(
                f"Invalid source citation ID: {citation_id}"
            )

    if len(valid_ids) != len(sources):
        raise ValueError(
            "Duplicate citation IDs were found."
        )

    return valid_ids


def _extract_report_citations(report: str) -> set[int]:
    """Extract citation IDs explicitly present in the report."""

    citation_ids = set()

    matches = re.findall(r"\[(\d+)\]", report)

    for match in matches:
        citation_ids.add(int(match))

    return citation_ids


def _normalize_claim_text(text: str) -> str:
    """Normalize claim text for matching against the original report."""

    text = re.sub(r"\[\d+\]", "", text)
    text = re.sub(r"[^\w\s]", "", text)

    return " ".join(text.lower().split())





def _get_report_citations_for_claim(claim: str, report: str) -> list[int]:
    """Return citations from the clause containing the exact claim text."""

    normalized_claim = _normalize_claim_text(claim)

    if not normalized_claim:
        return []

    # Move citations appearing after punctuation before that punctuation.
    normalized_report = re.sub(
        r"([.!?])\s*((?:\[\d+\]\s*)+)",
        r" \2\1",
        report,
    )

    sentences = re.split(
        r"(?<=[.!?])\s+",
        normalized_report.strip(),
    )

    for sentence in sentences:

        # First separate independent clauses at semicolons.
        semicolon_clauses = re.split(r";\s*", sentence)

        for semicolon_clause in semicolon_clauses:

            # Split clauses at commas followed by conjunctions.
            clauses = re.split(
                r",\s*(?=(?:while|whereas|but|although|though|because|"
                r"since|unless|where|and|or|yet|so)\b)",
                semicolon_clause,
                flags=re.IGNORECASE,
            )

            refined_clauses = []

            for clause in clauses:
                # Also split conjunctions without commas when a citation
                # immediately precedes the conjunction.
                parts = re.split(
                    r"(?<=\])\s+(?=(?:and|or|but|while|whereas)\s+[A-Z])",
                    clause,
                )
                refined_clauses.extend(parts)

            for clause in refined_clauses:
                normalized_clause = _normalize_claim_text(clause)

                if (
                    normalized_claim == normalized_clause
                    or re.search(
                        rf"\b{re.escape(normalized_claim)}\b",
                        normalized_clause,
                    )
                ):
                    citation_ids = re.findall(r"\[(\d+)\]", clause)

                    return list(
                        dict.fromkeys(int(cid) for cid in citation_ids)
                    )

    return []


def _validate_claim_citation_provenance(
    data: dict,
    report: str,
) -> dict:
    """
    Ensure claims and issues use only citations
    explicitly present in the original report.
    """

    claim_citations = {}

    for claim_data in data.get("claims", []):
        claim_text = claim_data.get("claim", "")

        actual_citations = _get_report_citations_for_claim(
            claim=claim_text,
            report=report,
        )

        # Replace model-generated citations with actual report citations.
        claim_data["citations"] = actual_citations

        normalized_claim = _normalize_claim_text(claim_text)

        claim_citations[normalized_claim] = actual_citations

    # Synchronize issue citations with their corresponding claims.
    for issue in data.get("issues", []):
        issue_claim = issue.get("claim", "")

        normalized_claim = _normalize_claim_text(issue_claim)

        if normalized_claim in claim_citations:
            issue["citation_ids"] = claim_citations[
                normalized_claim
            ]

    return data


def _deduplicate_issues(issues: list[dict]) -> list[dict]:
    """Remove duplicate issues."""

    unique_issues = []
    seen = set()

    for issue in issues:
        if not isinstance(issue, dict):
            continue

        issue_type = issue["type"]

        claim = re.sub(
            r"\s+",
            " ",
            issue.get("claim", "").strip().lower(),
        )

        description = re.sub(
            r"\s+",
            " ",
            issue.get("description", "").strip().lower(),
        )

        key = (
            issue_type,
            claim if claim else description,
        )

        if key not in seen:
            seen.add(key)
            unique_issues.append(issue)

    return unique_issues


def _validate_citation_ids(
    data: dict,
    valid_citation_ids: set[int],
) -> None:
    """Ensure the Critic does not invent citation IDs."""

    for claim in data["claims"]:
        for citation_id in claim["citations"]:

            if (
                not isinstance(citation_id, int)
                or isinstance(citation_id, bool)
            ):
                raise ValueError(
                    f"Invalid claim citation ID: {citation_id}"
                )

            if citation_id not in valid_citation_ids:
                raise ValueError(
                    f"Unknown citation ID: {citation_id}"
                )

    for issue in data["issues"]:
        for citation_id in issue["citation_ids"]:

            if (
                not isinstance(citation_id, int)
                or isinstance(citation_id, bool)
            ):
                raise ValueError(
                    f"Invalid issue citation ID: {citation_id}"
                )

            if citation_id not in valid_citation_ids:
                raise ValueError(
                    f"Unknown issue citation ID: {citation_id}"
                )


def _generate_missing_issues(data: dict) -> None:
    """
    Deterministically ensure every problematic factual claim
    has an associated issue.

    Claims without citations are always unverifiable,
    regardless of the LLM's original verdict.
    """

    issue_mapping = {
        "partially_supported": (
            "misleading_wording",
            "The claim contains details that are not fully "
            "established by the cited evidence.",
        ),
        "unsupported": (
            "unsupported_claim",
            "The supplied evidence does not support this claim.",
        ),
        "citation_mismatch": (
            "citation_mismatch",
            "The cited evidence does not match the claim.",
        ),
        "unverifiable": (
            "insufficient_evidence",
            "The claim could not be verified using the supplied evidence.",
        ),
    }

    existing_claim_issues = {
        re.sub(
            r"\s+",
            " ",
            issue.get("claim", "").strip().lower(),
        )
        for issue in data["issues"]
        if issue.get("claim")
    }

    for claim in data["claims"]:

        claim_text = claim["claim"].strip()

        normalized_claim = re.sub(
            r"\s+",
            " ",
            claim_text.lower(),
        )

        # Rule 1: Missing citations override the LLM verdict.
        if not claim["citations"]:

            claim["verdict"] = "unverifiable"

            claim["reason"] = (
                "This factual claim has no citation and "
                "cannot be verified against the supplied sources."
            )

            if normalized_claim not in existing_claim_issues:

                data["issues"].append({
                    "type": "missing_citation",
                    "description": (
                        "This factual claim has no citation."
                    ),
                    "claim": claim_text,
                    "citation_ids": [],
                })

                existing_claim_issues.add(normalized_claim)

            continue

        # Rule 2: Avoid duplicate issues.
        if normalized_claim in existing_claim_issues:
            continue

        verdict = claim["verdict"]

        if verdict not in PROBLEMATIC_VERDICTS:
            continue

        issue_type, description = issue_mapping[verdict]

        data["issues"].append({
            "type": issue_type,
            "description": description,
            "claim": claim_text,
            "citation_ids": claim["citations"],
        })

        existing_claim_issues.add(normalized_claim)


def _validate_critique(
    data: dict,
    valid_citation_ids: set[int],
    report: str | None = None,
) -> dict:
    """Validate and normalize the Critic response."""

    if not isinstance(data, dict):
        raise ValueError(
            "Critic response must be a JSON object."
        )

    required_fields = {
        "overall_assessment",
        "claims",
        "issues",
        "revision_instructions",
    }

    missing_fields = required_fields - data.keys()

    if "revision_instructions" in missing_fields:
        data["revision_instructions"] = []
        missing_fields.remove("revision_instructions")

    if missing_fields:
        raise ValueError(
            f"Missing fields: {sorted(missing_fields)}"
        )

    if data["overall_assessment"] not in VALID_ASSESSMENTS:
        raise ValueError("Invalid overall assessment.")

    if not isinstance(data["claims"], list):
        raise ValueError("'claims' must be a list.")

    if not isinstance(data["issues"], list):
        raise ValueError("'issues' must be a list.")

    if not isinstance(data["revision_instructions"], list):
        raise ValueError(
            "'revision_instructions' must be a list."
        )

    for claim in data["claims"]:

        if not isinstance(claim, dict):
            raise ValueError("Each claim must be an object.")

        required = {
            "claim",
            "citations",
            "verdict",
            "reason",
        }

        if not required.issubset(claim):
            raise ValueError(
                "A claim is missing required fields."
            )

        if not isinstance(claim["claim"], str):
            raise ValueError("Claim must be a string.")

        if not claim["claim"].strip():
            raise ValueError("Claim cannot be empty.")

        if not isinstance(claim["reason"], str):
            raise ValueError("Reason must be a string.")

        if claim["verdict"] not in VALID_VERDICTS:
            raise ValueError(
                f"Invalid verdict: {claim['verdict']}"
            )

        if not isinstance(claim["citations"], list):
            raise ValueError(
                "Claim citations must be a list."
            )

    for issue in data["issues"]:

        if not isinstance(issue, dict):
            raise ValueError("Each issue must be an object.")

        required = {
            "type",
            "description",
            "claim",
            "citation_ids",
        }

        if not required.issubset(issue):
            raise ValueError(
                "An issue is missing required fields."
            )

        if issue["type"] not in VALID_ISSUE_TYPES:
            raise ValueError(
                f"Invalid issue type: {issue['type']}"
            )

        if not isinstance(issue["description"], str):
            raise ValueError(
                "Issue description must be a string."
            )

        if not isinstance(issue["claim"], str):
            raise ValueError(
                "Issue claim must be a string."
            )

        if not isinstance(issue["citation_ids"], list):
            raise ValueError(
                "Issue citation_ids must be a list."
            )

    for instruction in data["revision_instructions"]:
        if not isinstance(instruction, str):
            raise ValueError(
                "Revision instructions must contain strings."
            )

    # Enforce citation provenance against the original report.
    if report is not None:
        data = _validate_claim_citation_provenance(
            data,
            report,
        )

    # Validate all remaining citation references.
    _validate_citation_ids(
        data,
        valid_citation_ids,
    )

    # Ensure problematic claims have corresponding issues.
    _generate_missing_issues(data)

    # Remove duplicate issues.
    data["issues"] = _deduplicate_issues(
        data["issues"]
    )

    # Determine whether evidence is sufficient to audit.
    verdicts = [
        claim["verdict"]
        for claim in data["claims"]
    ]

    has_revision_problems = any(
        verdict in {
            "partially_supported",
            "unsupported",
            "citation_mismatch",
        }
        for verdict in verdicts
    )

    has_unverifiable_claims = (
        "unverifiable" in verdicts
    )

    has_missing_citations = any(
        issue["type"] == "missing_citation"
        for issue in data["issues"]
    )

    if has_revision_problems or has_missing_citations:
        data["overall_assessment"] = "needs_revision"

    elif has_unverifiable_claims:

        if verdicts and all(
            verdict == "unverifiable"
            for verdict in verdicts
        ):
            data["overall_assessment"] = "insufficient_evidence"

        else:
            data["overall_assessment"] = "needs_revision"

    elif data["issues"]:
        data["overall_assessment"] = "needs_revision"

    else:
        data["overall_assessment"] = "approved"

    if data["overall_assessment"] == "needs_revision":

        if not data["revision_instructions"]:
            data["revision_instructions"] = [
                "Review and correct the claims identified "
                "in the Critic's issues."
            ]

    elif data["overall_assessment"] == "approved":
        data["revision_instructions"] = []

    elif data["overall_assessment"] == "insufficient_evidence":

        if not data["revision_instructions"]:
            data["revision_instructions"] = [
                "Improve the available evidence before "
                "making definitive factual conclusions."
            ]

    data["revision_instructions"] = (
        data["revision_instructions"][:5]
    )

    return data


def critique_report(
    query: str,
    report: str,
    sources: list[dict],
) -> dict:
    """
    Independently evaluate factual claims and citations
    in a generated CREDO report.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError(
            "Research question cannot be empty."
        )

    if not isinstance(report, str) or not report.strip():
        raise ValueError("Report cannot be empty.")

    if not isinstance(sources, list) or not sources:
        raise ValueError("Sources cannot be empty.")

    valid_citation_ids = _get_valid_citation_ids(sources)

    load_dotenv()

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY was not found.")

    client = Groq(api_key=api_key)

    formatted_sources = _format_sources(sources)

    # Input diagnostics.
    print("\n========== CRITIC INPUT DIAGNOSTICS ==========\n")

    print("Report characters:", len(report))
    print("Report words:", len(report.split()))

    print(
        "Formatted sources characters:",
        len(formatted_sources),
    )

    for index, source in enumerate(sources, start=1):
        evidence = _get_source_evidence(source)

        print(
            f"\nSource [{source.get('citation_id', index)}]"
        )

        print("Title:", source.get("title"))
        print("Evidence items:", len(evidence))

        print(
            "Evidence characters:",
            sum(len(item) for item in evidence),
        )

        print(
            "Snippet available:",
            bool(source.get("snippet")),
        )

    system_prompt = """
You are CREDO's independent evidence and citation critic.

Your job is to audit a research report against the exact
sources and evidence excerpts supplied to you.

Do not use external searches or general knowledge to
fill evidence gaps.

CLAIM EXTRACTION:

Identify every meaningful factual assertion in the report.

Include:
- Empirical findings
- Statistical and numerical claims
- Definitions and technical explanations
- Claims about research limitations
- Comparisons between methods
- Claims about cause and effect
- Conclusions that assert something about the evidence

Do NOT classify these as factual claims merely because
they appear in the report:
- Recommendations
- Suggestions for future work
- Research proposals
- Clearly subjective opinions
- Ordinary transitions
- Statements expressing what the report will discuss

However, if a recommendation contains a factual premise,
evaluate that factual premise separately.

Do not combine several independently verifiable claims
into one claim.

Do not split one simple assertion into multiple artificial
claims.

EVIDENCE VERIFICATION:

1. A claim is supported only if the supplied evidence
   directly establishes its meaning.

2. Keyword overlap is not evidence of support.

3. A citation appearing beside a claim does not
   automatically support it.

4. Evaluate all cited sources collectively when multiple
   citations are provided.

5. If a source discusses the topic but does not establish
   the claim, do not mark it supported.

6. If evidence supports only part of a claim, use
   partially_supported.

7. If evidence contradicts the claim or is irrelevant
   to it, use citation_mismatch where appropriate.

8. Use unsupported when the available evidence clearly
   fails to establish the claim.

9. Use unverifiable when the supplied excerpts do not
   provide enough information to judge the claim.

10. Never use your general knowledge to turn an
    unverifiable claim into a supported claim.

11. Do not assume that academic sources are automatically
    reliable or that their titles prove their findings.

12. Evidence excerpts may be incomplete and may not be
    verbatim. Do not treat them as full representations
    of the original papers.

OVERGENERALIZATION:

Pay special attention to the scope of claims.

A finding from one experiment does not establish what
is true across an entire research field.

A result from one dataset does not automatically
generalize to other datasets.

A result from one model does not automatically apply
to all LLMs.

A claim using words such as "all", "most", "few",
"always", "never", "significantly", or "outperforms"
requires evidence that supports that scope.

For example:

Evidence:
One study conducted ten experimental runs.

Claim:
"Few studies report repeated experimental runs."

This evidence does NOT establish the claim. It only
establishes that the particular study used repeated runs.

Mark overgeneralized claims as partially_supported
or unsupported, depending on the evidence.

NUMERICAL VERIFICATION:

Verify exact numbers, percentages, dates, thresholds,
and comparisons.

Do not accept a numerical claim simply because the
source discusses the same general topic.

Check whether the numbers refer to the same:
- Dataset
- Metric
- Experimental setting
- Model
- Comparison
- Measurement period

CITATIONS:

A factual claim without a citation must be marked
unverifiable and reported as missing_citation.

A recommendation without a factual assertion does not
require a citation.

Do not invent citation IDs.

CITATION PROVENANCE:

- The claim text must reproduce the original report
  sentence, excluding its inline citation markers.
- Never assign a citation merely because its source is
  available in the supplied sources.
- A claim may only use citation IDs explicitly attached
  to its corresponding sentence in the original report.
- If the original sentence has no citation, return
  an empty citations list.
- Do not paraphrase claim text in the JSON output.

OVERALL ASSESSMENT:

approved:
All identified factual claims are supported and there
are no significant citation problems.

needs_revision:
At least one factual claim is unsupported,
partially supported, unverifiable due to missing
citation, or has a citation mismatch.

insufficient_evidence:
The supplied evidence is too limited to meaningfully
audit the report as a whole.

Do not use insufficient_evidence simply because one
or two claims cannot be verified.

OUTPUT:

Return ONLY one valid JSON object.

Every meaningful factual claim must appear exactly once.

Each claim must contain:
- claim
- citations
- verdict
- reason

Generate no more than one issue per affected claim.

Use these verdicts:
- supported
- partially_supported
- unsupported
- citation_mismatch
- unverifiable

Use these issue types:
- missing_citation
- unsupported_claim
- overgeneralization
- citation_mismatch
- insufficient_evidence
- misleading_wording
- factual_inconsistency

Keep reasons and issue descriptions concise.

Provide no more than five specific revision instructions.

If a claim is supported, explain what evidence supports it.

If a claim is partially supported, explain exactly
which part is supported and which part is not.

If a claim is overgeneralized, explain the gap between
the evidence scope and the claim scope.

If a factual claim has no citation, flag it.

Do not flag recommendations as missing citations unless
they contain factual assertions.

Required JSON structure:

{
    "overall_assessment": "needs_revision",
    "claims": [
        {
            "claim": "The factual claim from the report.",
            "citations": [1],
            "verdict": "supported",
            "reason": "Concise evidence-based explanation."
        }
    ],
    "issues": [
        {
            "type": "missing_citation",
            "description": "Concise explanation.",
            "claim": "The affected claim.",
            "citation_ids": []
        }
    ],
    "revision_instructions": [
        "Specific instruction for the Writer."
    ]
}

Do not return additional text outside the JSON object.
"""

    user_prompt = f"""
RESEARCH QUESTION:
{query}

GENERATED REPORT:
{report}

AVAILABLE SOURCES AND EVIDENCE:
{formatted_sources}

VALID CITATION IDS:
{sorted(valid_citation_ids)}

Audit the report carefully.

First identify the factual assertions.
Then verify each one against the supplied evidence.

Pay particular attention to:
- Generalizations about entire research fields.
- Numerical and comparative claims.
- Claims supported by only one study.
- Recommendations that should not be treated as factual claims.
- Conclusions that go beyond the cited evidence.

Return the required JSON object only.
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
        temperature=0.1,
        reasoning_effort="low",
        max_completion_tokens=4000,
        response_format={"type": "json_object"},
        include_reasoning=False,
    )

    choice = response.choices[0]
    message = choice.message

    print("\n========== CRITIC DIAGNOSTICS ==========\n")

    print("Finish reason:", choice.finish_reason)
    print("Token usage:", response.usage)

    if choice.finish_reason == "length":
        raise ValueError(
            "Critic response was truncated. "
            "Increase the completion-token limit or "
            "review the report in smaller sections."
        )

    content = message.content

    if not content:
        raise ValueError(
            "Critic returned an empty response."
        )

    cleaned_content = _clean_json_response(content)

    try:
        critique = json.loads(cleaned_content)

    except json.JSONDecodeError as error:
        print("\n========== INVALID JSON ==========\n")
        print(cleaned_content)

        raise ValueError(
            "Critic returned invalid JSON."
        ) from error

    if len(report.strip()) > 300 and not critique.get("claims"):
        raise ValueError(
            "Critic returned no claims for a non-empty report. "
            "Claim extraction failed."
        )

    # Validate the Critic output against the original report.
    critique = _validate_critique(
        critique,
        valid_citation_ids,
        report=report,
    )

    print("\n========== CRITIC RESULT SUMMARY ==========\n")

    print("Overall:", critique["overall_assessment"])
    print("Claims:", len(critique["claims"]))
    print("Issues:", len(critique["issues"]))

    for verdict in sorted(VALID_VERDICTS):
        count = sum(
            claim["verdict"] == verdict
            for claim in critique["claims"]
        )

        print(f"{verdict}: {count}")

    print(
        "Revision instructions:",
        len(critique["revision_instructions"]),
    )

    return critique