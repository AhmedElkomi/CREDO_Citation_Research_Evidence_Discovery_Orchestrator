# CREDO
### Citation & Research Evidence Discovery Orchestrator

**An Agentic AI Research & Evidence Verification Platform**

CREDO is an evidence-focused multi-agent research system. It decomposes research questions, retrieves and ranks sources, generates cited reports, and audits claims against the retrieved evidence.

This repository now maintains two implementations so their architecture and performance can be compared:

- **CREDO v1 — Custom Python:** the original sequential pipeline, preserved as the baseline.
- **CREDO v2 — LangGraph:** a graph-based orchestration layer that initially reuses the existing v1 agent functions.

The goal of v2 is to evaluate the benefits of explicit workflow state, conditional routing, and future recovery/retry capabilities—not to claim that a framework automatically improves answer quality.

---

## Implementations

| Version | Orchestration | Entry point | Status |
|---|---|---|---|
| v1 — Custom Python | Direct Python function calls | `python run_credo.py` | Baseline; preserve behavior |
| v2 — LangGraph | LangGraph StateGraph | `python -m credo_langgraph.run_credo` | Initial orchestration scaffold |

The v2 implementation deliberately reuses the same Planner, Researcher, Filter, Writer, and Critic functions. This helps isolate orchestration differences during the first comparison.

## Agent pipeline

1. **Planner** — decomposes the research question into focused sub-questions.
2. **Researcher** — searches for sources, classifies them, and deduplicates research entities.
3. **Filter** — ranks evidence using quality, relevance, support, and retrieval signals.
4. **Writer** — synthesizes a cited report.
5. **Critic** — checks factual claims, citation relationships, and evidence support.

The current pipeline uses Groq for LLM inference and Tavily for web search. The configured model is `openai/gpt-oss-20b`.

## Repository structure

```text
CREDO/
├── agents/                         # Shared v1 agent logic
├── tools/                          # Shared search utilities
├── credo_langgraph/                # v2 graph orchestration
│   ├── state.py
│   ├── graph.py
│   ├── run_credo.py
│   └── nodes/
│       └── pipeline.py
├── evaluation/
│   ├── research_questions.json     # Shared evaluation dataset
│   └── README.md                   # Comparison protocol and metrics
├── run_credo.py                    # v1 entry point
├── requirements.txt                # v1 dependencies
├── requirements-langgraph.txt      # v1 dependencies + LangGraph
└── README.md
```

## Setup

Python 3.10 or newer is recommended.

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

For v1:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

For v2:

```bash
python -m pip install --upgrade pip
pip install -r requirements-langgraph.txt
```

### 3. Configure API keys

Create a private `.env` file in the repository root:

```env
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
```

Never commit API keys or other credentials.

## Run CREDO

### v1 — Custom Python

```bash
python run_credo.py
```

### v2 — LangGraph

```bash
python -m credo_langgraph.run_credo
```

The initial v2 graph runs Planner → Researcher → Filter → Writer → Critic. It has conditional early exits when planning, research, or filtering produces no usable output. Critic-based revision loops, checkpoint persistence, and human approval are not implemented yet.

## Evaluation: v1 vs v2

The shared dataset is in `evaluation/research_questions.json`. Both implementations must be run against the same questions and, as far as possible, the same model, search provider, prompts, source limits, and configuration.

Evaluation guidance and metrics are documented in [evaluation/README.md](evaluation/README.md).

Do not claim that LangGraph improves factual accuracy merely because it changes orchestration. Measure answer quality, citation support, verification performance, completion rate, latency, and token usage. Repeat runs because model output and live web search can vary.

## Technology stack

**Implemented in the shared agent logic:** Python, Groq SDK, configured OpenAI GPT-OSS 20B model, Tavily Python SDK, and python-dotenv.

**Added for v2:** LangGraph.

The repository also contains transitive or supporting packages in its pinned dependency set. Their presence in `requirements.txt` should not be interpreted as proof that each is directly used by application code.

LangChain and CrewAI are not used by either implementation at this stage.

## Limitations

- Search coverage and source quality affect research results.
- Automated claim critique can make mistakes; an approved assessment is not a guarantee of factual correctness.
- Live search results can change between evaluation runs.
- v2 currently provides graph orchestration, not yet persistent checkpoints, automatic claim-level retries, or human-in-the-loop review.

## Author

**Ahmed Ashraf** — AI Engineer | Agentic AI | Generative AI | Machine Learning

- GitHub: [AhmedElkomi](https://github.com/AhmedElkomi)
- LinkedIn: [Ahmed Ashraf](https://linkedin.com/in/ahmed-ashraf-aam)
- Portfolio: [ahmedashraf-ai-engineer.vercel.app](https://ahmedashraf-ai-engineer.vercel.app)

## License

See the repository for current licensing information.
