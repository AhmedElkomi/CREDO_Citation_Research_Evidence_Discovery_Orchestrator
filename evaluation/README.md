# CREDO Architecture Evaluation

This directory contains the shared research-question dataset and the protocol for comparing the original custom-Python pipeline (v1) with the LangGraph implementation (v2).

## Fair-comparison rules

1. Use the same six questions in `research_questions.json` for both versions.
2. Keep the LLM provider, model identifier, search provider, search depth, source limits, and agent prompts identical wherever possible.
3. Run each question at least three times per implementation to account for model and retrieval variability.
4. Run paired v1/v2 trials close together in time. Web search is live, so retrieved pages can change; record the timestamp and retrieved source URLs for every run.
5. Do not silently change prompts, scoring weights, or critic rules between paired runs. Record any unavoidable differences.
6. Evaluate report quality blind to implementation where practical.
7. Report averages and run-to-run variation. Do not claim an architecture improvement from one successful example.

## Metrics

- Research completion rate
- End-to-end latency
- LLM calls and token usage (when provider usage is available)
- Number and quality of selected sources
- Citation precision: proportion of sampled citations that support their associated claims
- Claim verification precision and recall against a manually reviewed claim set
- Answer completeness and factual correctness, using a documented human rubric
- Failure and recovery behavior

## Important distinction

The initial v2 graph intentionally reuses the existing v1 agent functions. This isolates the effect of orchestration as much as possible. New agent behavior, prompt changes, retry policies, or retrieval changes should be introduced only after the first paired baseline is recorded, and should be evaluated as separate changes.
