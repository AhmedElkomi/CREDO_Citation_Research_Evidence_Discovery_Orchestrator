# CREDO
### Citation & Research Evidence Discovery Orchestrator

**An Agentic AI Research & Evidence Verification Platform**

CREDO is an AI-powered research platform designed to transform complex research questions into structured, evidence-based answers through a multi-agent workflow.

Instead of relying on a single LLM response, CREDO decomposes research questions, retrieves relevant sources, evaluates evidence quality, generates cited answers, and independently audits factual claims.

Its goal is to make AI-assisted research more transparent, traceable, and evidence-driven.

---

## Key Features

- **Multi-Agent Research Workflow:** Specialized agents collaborate throughout the research process.
- **Research Planning:** Breaks complex research questions into smaller, targeted sub-questions.
- **Automated Research:** Searches for relevant academic, official, and other credible sources.
- **Source Deduplication:** Identifies duplicate sources using paper IDs, canonical URLs, and entity-based identifiers.
- **Evidence-Based Filtering:** Evaluates sources based on quality, relevance, supporting evidence, and retrieval signals.
- **Context-Aware Answer Generation:** Produces structured research reports supported by numbered citations.
- **Independent Critic Agent:** Audits factual claims against retrieved source evidence.
- **Citation Verification:** Identifies unsupported claims, partially supported claims, citation mismatches, and unverifiable statements.
- **Evidence Traceability:** Maintains references to sources and supporting evidence throughout the research workflow.

---

## Architecture

CREDO follows a multi-agent research pipeline in which each component performs a specialized task.

```text
             Research Question
                    |
                    v
             Research Planner
                    |
                    v
             Researcher Agent
                    |
                    v
              Source Filtering
                    |
                    v
               Writer Agent
                    |
                    v
               Critic Agent
                    |
                    v
          Evidence-Based Research
                  Report
```

### 1. Research Planner — `agents/planner.py`

Transforms the user's research question into a structured research plan.

Responsibilities:
- Generates approximately 3–5 research sub-questions.
- Identifies different research dimensions.
- Produces structured JSON planning output.

### 2. Researcher Agent — `agents/researcher.py`

Conducts research using the generated sub-questions.

Responsibilities:
- Searches for relevant sources.
- Uses targeted search strategies.
- Retrieves multiple sources for each research question.
- Deduplicates retrieved sources.
- Classifies sources according to their roles and types.
- Collects supporting evidence.

### 3. Source Filtering — `agents/filter.py`

Evaluates and selects the most useful research sources.

Responsibilities:
- Evaluates source quality and relevance.
- Analyzes supporting evidence.
- Applies semantic evidence scoring.
- Uses fallback mechanisms when evidence is insufficient.
- Prioritizes stronger sources for answer generation.

The current scoring approach considers:

| Evaluation factor | Weight |
|---|---:|
| Source Quality | 25% |
| Relevance | 25% |
| Evidence Support | 40% |
| Retrieval Score | 10% |

Additional bonuses are applied to strong sources.

### 4. Writer Agent — `agents/writer.py`

Generates the final research report using the selected sources.

Responsibilities:
- Synthesizes information from retrieved evidence.
- Produces structured research answers.
- Includes numbered citations.
- Grounds generated content in the selected research sources.

### 5. Critic Agent — `agents/critic.py`

Acts as an independent verification layer.

Rather than simply generating another answer, the Critic Agent evaluates the factual claims in the generated report against the available source evidence.

Responsibilities:
- Audits factual claims across the report.
- Checks whether citations support their associated claims.
- Identifies unsupported or partially supported statements.
- Detects citation mismatches.
- Identifies claims that cannot be verified.
- Produces structured JSON review results.

Supported verdict categories:

| Verdict | Meaning |
|---|---|
| `supported` | Evidence supports the claim. |
| `partially_supported` | Evidence supports only part of the claim. |
| `unsupported` | Available evidence does not support the claim. |
| `citation_mismatch` | The cited source does not match the claim. |
| `unverifiable` | The claim cannot be verified using available evidence. |

Overall review outcomes:

- `approved`
- `needs_revision`
- `insufficient_evidence`

---

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| LLM Provider | Groq |
| Language Model | OpenAI GPT-OSS 20B |
| AI Architecture | Multi-Agent AI Workflow |
| Research | Automated Search and Source Retrieval |
| Evidence Evaluation | Semantic Scoring and Evidence Analysis |
| Structured Outputs | JSON |
| Environment Management | Python Virtual Environment |
| Configuration | Python-dotenv |

---

## Project Structure

```text
CREDO/
│
├── agents/
│   ├── planner.py
│   ├── researcher.py
│   ├── filter.py
│   ├── writer.py
│   └── critic.py
│
├── tools/
│   └── search.py
│
├── research.py
├── run_credo.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/AhmedElkomi/credo-agentic-research.git

cd credo-agentic-research
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Never upload your `.env` file or expose your API credentials.

### 5. Run CREDO

```bash
python run_credo.py
```

---

## Example Research Question

```text
What are the main limitations of current LLM factuality
evaluation benchmarks, and how can retrieval-augmented
generation and automated evaluation improve their reliability?
```

CREDO processes the question through its research pipeline:

1. Generates targeted research sub-questions.
2. Retrieves relevant research sources.
3. Evaluates and filters retrieved evidence.
4. Generates a cited research report.
5. Audits factual claims through the Critic Agent.
6. Produces a structured verification review.

---

## Project Objectives

CREDO aims to address important challenges in AI-assisted research:

- Reducing unsupported AI-generated claims.
- Improving research source reliability.
- Increasing citation accuracy.
- Making evidence traceable.
- Separating answer generation from independent verification.
- Building a more reliable foundation for agentic research systems.

---

## Development Roadmap

Future development directions include:

- [ ] LangGraph-based agent orchestration.
- [ ] Claim-level verification and selective retries.
- [ ] Automated research evaluation and benchmarking.
- [ ] Retrieval-Augmented Generation (RAG).
- [ ] Improved evidence retrieval and ranking.
- [ ] Research workflow observability and tracing.
- [ ] Interactive research interface using Streamlit.
- [ ] Deployment and API integration.

---

## Author

**Ahmed Ashraf**

AI Engineer | Agentic AI | Generative AI | Machine Learning

- GitHub: https://github.com/AhmedElkomi
- LinkedIn: https://linkedin.com/in/ahmed-ashraf-aam
- Portfolio: https://ahmedashraf-ai-engineer.netlify.app

---

## License

This project is currently under development.

See the repository for licensing information.
