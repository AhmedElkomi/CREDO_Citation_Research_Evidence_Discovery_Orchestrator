# CREDO
### Citation & Research Evidence Discovery Orchestrator

**An Agentic AI Research & Evidence Verification Platform**

CREDO is a Python-based multi-agent research system that turns a research question into a structured, evidence-backed report. It decomposes the question into focused sub-questions, retrieves and evaluates sources, generates a cited answer, and runs an independent critique of the report's claims and citations.

Rather than treating an LLM response as inherently reliable, CREDO separates research, evidence selection, report generation, and verification into specialized stages.

---

## Key Features

- **Multi-agent research pipeline** with dedicated Planner, Researcher, Filter, Writer, and Critic components.
- **Research question decomposition** into focused sub-questions.
- **Targeted web research** powered by Tavily.
- **Source classification** across academic, official, vendor, technical, and general web sources.
- **Research-entity deduplication** using identifiers and normalized URLs/titles, including DOI, arXiv, ACL Anthology, and OpenReview identifiers.
- **Evidence-aware source ranking** using quality, relevance, support, and retrieval signals.
- **Cited report generation** with numbered source references.
- **Claim-level critique** to identify unsupported, partially supported, unverifiable, or incorrectly cited claims.
- **Citation provenance validation** to check whether citations are actually associated with and support the relevant report claims.

## Architecture

```mermaid
flowchart TD
    A[Research Question] --> B[Planner Agent]
    B --> C[Researcher Agent]
    C --> D[Filter Agent]
    D --> E[Writer Agent]
    E --> F[Critic Agent]
    F --> G{Review Assessment}
    G -->|Approved| H[Evidence-backed Report]
    G -->|Needs Revision| I[Revision Required]
    G -->|Insufficient Evidence| J[Evidence Gap]
```

## Agent Workflow

### 1. Planner Agent — `agents/planner.py`

Converts the user's research question into a structured research plan.

- Generates approximately 3–5 targeted sub-questions.
- Breaks a broad topic into searchable research dimensions.
- Returns structured planning output.

### 2. Researcher Agent — `agents/researcher.py`

Retrieves sources for the generated sub-questions using the search utilities.

- Builds targeted queries based on the information need.
- Collects candidate web and research sources.
- Classifies sources by type and role.
- Deduplicates sources that represent the same research entity.
- Preserves useful evidence and alternate source URLs when merging duplicates.

### 3. Filter Agent — `agents/filter.py`

Selects the most useful sources for report generation.

The current evidence-scoring approach considers:

| Evaluation signal | Weight |
|---|---:|
| Source quality | 0.25 |
| Relevance | 0.25 |
| Evidence support | 0.40 |
| Retrieval quality | 0.10 |

A strong-source bonus may also be applied. The filter is designed to prioritize evidence that directly supports the research task, rather than relying on source authority or topical similarity alone.

### 4. Writer Agent — `agents/writer.py`

Synthesizes the selected evidence into a structured research report.

- Produces a readable answer to the original question.
- Uses the selected sources as the evidence base.
- Adds numbered citations to the generated report.

### 5. Critic Agent — `agents/critic.py`

Reviews the generated report as a separate verification stage.

- Evaluates factual claims against the available sources.
- Checks claim-to-citation relationships.
- Flags missing citations and citation mismatches.
- Identifies claims that are only partially supported or cannot be verified.
- Returns structured critique results.

**Claim verdicts**

| Verdict | Meaning |
|---|---|
| `supported` | The available evidence supports the claim. |
| `partially_supported` | The evidence supports only part of the claim. |
| `unsupported` | The available evidence does not support the claim. |
| `citation_mismatch` | The citation does not substantiate the associated claim. |
| `unverifiable` | The claim cannot be verified from the available evidence. |

**Overall assessment outcomes**

- `approved`
- `needs_revision`
- `insufficient_evidence`

The Critic is an automated review layer, not a guarantee that every generated statement is true.

---

## Technology Stack

| Category | Technology | Role |
|---|---|---|
| Language | Python | Core implementation |
| LLM inference | Groq SDK | Access to the configured language model |
| Language model | OpenAI GPT-OSS 20B | Main configured model (`openai/gpt-oss-20b`) |
| Web search | Tavily Python SDK | Search and source retrieval |
| Data validation | Pydantic | Typed data models and validation |
| Configuration | python-dotenv | Load environment variables |
| HTTP / utilities | Requests, HTTPX | HTTP communication and supporting utilities |
| Tokenization | tiktoken | Token counting / text-processing support |
| Testing | pytest | Automated tests |
| Version control | Git & GitHub | Source control and collaboration |

**Note:** The current public repository uses a Python-based modular agent pipeline. LangChain and LangGraph are not listed as implemented dependencies in the current `requirements.txt`; graph-based orchestration is a roadmap direction.

## Repository Structure

```text
CREDO/
├── agents/
│   ├── planner.py
│   ├── researcher.py
│   ├── filter.py
│   ├── writer.py
│   └── critic.py
├── tools/
│   └── search.py
├── research.py
├── run_credo.py
├── requirements.txt
├── .env.example
├── .gitignore
├── test_filter.py
├── test_llm.py
├── test_planner.py
├── test_researcher.py
├── test_search.py
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10 or newer.
- A [Groq API key](https://console.groq.com/).
- A [Tavily API key](https://app.tavily.com/).

### 1. Clone the repository

```bash
git clone https://github.com/AhmedElkomi/CREDO_Citation_Research_Evidence_Discovery_Orchestrator.git
cd CREDO_Citation_Research_Evidence_Discovery_Orchestrator
```

### 2. Create and activate a virtual environment

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root. Add the API keys required by the current search and LLM configuration:

```env
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
```

Keep `.env` private. Never commit API keys or other credentials.

### 5. Run CREDO

```bash
python run_credo.py
```

Enter a research question when prompted. The pipeline runs planning, research, evidence filtering, report generation, and critic review, then prints the selected sources.

## Testing

Install the project dependencies, then run the available tests:

```bash
pytest
```

The repository currently includes tests for the planner, researcher, search utilities, filtering, and LLM integration. Additional local development tests may exist outside the public repository.

## Example Research Question

> What are the main limitations of current LLM factuality evaluation benchmarks, and how can retrieval-augmented generation and automated evaluation improve their reliability?

CREDO processes the question by:

1. Generating focused research sub-questions.
2. Searching for relevant sources.
3. Deduplicating and classifying retrieved sources.
4. Scoring and selecting evidence.
5. Generating a cited research report.
6. Auditing claims and citations through the Critic Agent.

## Roadmap

Potential next steps include:

- [ ] LangGraph-based orchestration and explicit workflow state management.
- [ ] Stable claim identifiers and more granular claim-level validation.
- [ ] Selective retries for failed claim checks.
- [ ] Expanded evaluation datasets and repeatable quality metrics.
- [ ] Improved retrieval and search-provider fallback strategies.
- [ ] LLM observability, tracing, and monitoring.
- [ ] A user-facing research interface and deployment.

Roadmap items are planned directions and are not represented as completed features.

## Limitations

- Research quality depends on search coverage and the reliability of retrieved sources.
- Automated claim critique can make mistakes; an `approved` assessment is not a formal guarantee of factual correctness.
- Some sources may be inaccessible, incomplete, outdated, or difficult to verify.
- LLM and search-provider availability, rate limits, and model behavior can affect results.

CREDO is intended to improve research traceability and evidence checking. It does not replace expert judgment or review of primary sources.

## Author

**Ahmed Ashraf**  
AI Engineer | Agentic AI | Generative AI | Machine Learning

- **GitHub:** [AhmedElkomi](https://github.com/AhmedElkomi)
- **LinkedIn:** [Ahmed Ashraf](https://linkedin.com/in/ahmed-ashraf-aam)
- **Portfolio:** [ahmedashraf-ai-engineer.vercel.app](https://ahmedashraf-ai-engineer.vercel.app)

## License

See the repository for current licensing information.
