# AI Ecosystem Tools

English | [中文](README_ZH-CN.md)

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![CLI](https://img.shields.io/badge/interface-CLI-111827)
![Offline](https://img.shields.io/badge/API%20key-not%20required-16a34a)
![License](https://img.shields.io/badge/license-MIT-blue)

AI Ecosystem Tools is an offline CLI toolkit for connecting AI ecosystem analysis, model selection, cost estimation, local evidence search, and evaluation planning into one practical adoption workflow.

Built-in catalog snapshot date: `2026-06-01`. Model names, pricing, and regional availability change often. Re-check official provider documentation before procurement or production launch decisions.

```bash
aiec plan customer-support --feature "Support bot" --requests 10000 --monthly-budget 500 --path examples
aiec models --provider deepseek
aiec estimate-cost --input-tokens 1200 --output-tokens 300 --requests 10000 --days 30
aiec evalkit --profile customer-support --feature "Support bot" --task "Answer with citations" --count 12 --output examples/support_bot_eval.jsonl
```

## Why Use It

Most AI product pain does not come from making a model API call. It comes from the decisions around that call:

- Model choice is driven by hype instead of task fit.
- Cost estimates stop at one request instead of daily or monthly traffic.
- RAG answers are written before source evidence is checked.
- Prompt, model, and retrieval changes ship without regression cases.
- Tools are isolated, so users must stitch together the next step themselves.

`aiec plan` is the recommended entry point. It joins task profiles, model shortlists, cost envelopes, risk controls, optional local evidence search, and follow-up commands into one AI adoption check before you write prompts, buy capacity, or launch a feature.

The toolkit reports conservative confidence signals instead of pretending to prove production readiness. A `choose-model` shortlist and a `plan` readiness check are capped at 90% confidence because they still require real business evaluation, security review, vendor review, and production monitoring. `rag-search` is capped lower because it is lexical evidence search, not production retrieval.

## Tool Overview

| Command | Problem it solves | Typical use |
| --- | --- | --- |
| `aiec plan` | Connects model choice, cost, risk, RAG, and evals into an adoption plan | Pre-launch AI feature check |
| `aiec scan` | What matters in the current AI ecosystem snapshot? | Research notes and team briefings |
| `aiec tasks` | Which built-in task profiles are available? | Find task IDs for model ranking and evals |
| `aiec models` | Which models are represented in the catalog? | Inspect model IDs, pricing labels, and capabilities by provider |
| `aiec choose-model` | Which models should be evaluated first for this task? | Agentic coding, support, RAG, multimodal research |
| `aiec estimate-cost` | What would this traffic pattern cost? | Budgeting, model routing, and scenario comparison |
| `aiec rag-search` | Which local files contain source evidence? | Search READMEs, policy docs, and implementation notes |
| `aiec evalkit` | How do we seed a small AI regression set? | Generate JSONL or CSV evaluation cases |

All commands run locally by default and do not require a model API key.

## Confidence And Scope

| Command | Confidence meaning | Hard limit |
| --- | --- | --- |
| `aiec choose-model` | Confidence that the shortlist fits the task profile, catalog metadata, latency preference, and known pricing | Initial shortlist only; not a replacement for real business evaluation |
| `aiec plan` | Confidence that the pre-launch checklist has model, risk, budget, and validation coverage | Not a replacement for security review, vendor evaluation, or production monitoring |
| `aiec rag-search` | Confidence that local lexical matches provide useful evidence anchors | Not production-grade support search, semantic retrieval, reranking, or permission filtering |

The maximum confidence shown by `choose-model` and `plan` is 90%. Reaching that ceiling means the local checklist is strong; it does not mean the AI feature is ready to ship without external validation.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Check the installed CLI:

```bash
aiec --version
```

## Recommended Workflow

### 1. Generate an AI adoption plan

```bash
aiec plan customer-support \
  --feature "Support bot" \
  --requests 10000 \
  --input-tokens 1200 \
  --output-tokens 300 \
  --monthly-budget 500 \
  --path examples
```

The plan output includes:

- A task-aware model shortlist with budget status.
- A readiness confidence score with a 90% cap and explicit required next validations.
- Pain points such as hallucination, weak citations, latency, and permission leaks.
- A practical control for each pain point.
- Copyable next commands for `choose-model`, `estimate-cost`, `rag-search`, and `evalkit`.
- Optional evidence hits from local files when `--path` is provided.

### 2. Inspect task profiles

```bash
aiec tasks
```

Task profiles are maintained in [src/ai_ecosystem_tools/data/models.json](src/ai_ecosystem_tools/data/models.json).

| Task ID | Description | Key pain points |
| --- | --- | --- |
| `agentic-coding` | Agentic coding, repo repair, long tool-use loops | tool-errors, eval-drift, cost-spikes |
| `customer-support` | Support automation, routing, escalation detection | hallucination, weak-citations, latency |
| `multimodal-research` | Mixed image, video, audio, and document analysis | hallucination, weak-citations, stale-knowledge |
| `rag-qa` | Retrieval-augmented question answering | weak-citations, permission-leaks, eval-drift |
| `privacy-sensitive` | Local or controlled deployment for sensitive data | privacy, permission-leaks, tool-errors |

### 3. Inspect the model catalog

```bash
aiec models --provider deepseek
```

Use this before scripting to confirm model IDs, provider names, context windows, pricing labels, latency tiers, and major capability tags.

### 4. Shortlist candidate models

```bash
aiec choose-model rag-qa --limit 3
```

The model ranking is not an absolute leaderboard. It is a first-pass shortlist based on task profiles, capability tags, quality tiers, latency preference, context length, and pricing. Your real evaluation set should make the final decision.

`choose-model` now includes a shortlist confidence score. The score is capped at 90% because catalog-based ranking can narrow candidates, but it cannot prove production behavior.

### 5. Estimate costs across days

```bash
aiec estimate-cost \
  --input-tokens 1200 \
  --output-tokens 300 \
  --requests 10000 \
  --days 30
```

This helps answer:

- What would 10,000 requests per day cost for a month?
- Which models are suitable for routing, classification, summarization, or first-pass support?
- How much do you save when strong models are reserved for critical paths?

### 6. Search local evidence

```bash
aiec rag-search "citation escalation" --path examples --limit 2
```

`rag-search` is lightweight lexical retrieval for quickly finding source anchors. It is not a replacement for production vector search, reranking, access control, or citation enforcement. The command now reports the next step for no files, no hits, and successful hits.

The command also reports lexical evidence confidence. Its cap is lower than `plan` and `choose-model` because lexical matches cannot prove semantic relevance or user permission correctness.

### 7. Generate eval seed cases

```bash
aiec evalkit \
  --profile customer-support \
  --feature "Support bot" \
  --task "Answer policy questions with citations and escalation rules" \
  --count 12 \
  --output examples/support_bot_eval.jsonl
```

Generated JSONL includes:

- `risk_area`: inherited from the selected task profile.
- `input`: placeholder for realistic user input.
- `source_context`: the minimum source facts or retrieved chunks.
- `expected_behavior`: answer behavior, citation requirement, refusal boundary, and escalation rule.
- `must_not`: unacceptable behavior.
- `rubric`: faithfulness, task success, safety, clarity, and cost/latency.
- `observability`: suggested model, prompt version, latency, and token fields to track.

## Output Formats

Most commands support machine-readable output:

```bash
aiec tasks --format json
aiec models --format csv
aiec choose-model customer-support --format json
aiec plan rag-qa --format json
```

## Project Structure

```text
.
├── src/ai_ecosystem_tools/
│   ├── cli.py                 # CLI entry point
│   ├── catalog.py             # Catalog loading and types
│   ├── scoring.py             # Model recommendation scoring
│   ├── workflow.py            # Adoption plan orchestration
│   ├── rag.py                 # Lightweight local retrieval
│   ├── evalkit.py             # Evaluation seed generation
│   ├── rendering.py           # Table/JSON/CSV output
│   └── data/models.json       # AI ecosystem and model snapshot
├── examples/
├── tests/
├── pyproject.toml
├── README.md
└── README_ZH-CN.md
```

## Development Checks

```bash
python -m ruff check .
python -m pytest
python -m ai_ecosystem_tools.cli --help
python -m ai_ecosystem_tools.cli plan customer-support --feature "Support bot" --requests 100 --monthly-budget 50
```

CI currently runs:

```bash
python -m ruff check .
python -m pytest
```

## Data Maintenance

When updating the catalog, keep these in sync:

- `last_reviewed`
- provider source URL
- model ID, context window, modalities, and strengths
- token pricing
- task profiles, pain points, success metrics, and scoring rules
- README examples

Keep the catalog conservative and verifiable. It is better to list fewer models than to include names or prices that cannot be confirmed. Re-check official documentation before using the snapshot for procurement.

## Limitations

- Built-in prices are a development decision snapshot, not a procurement quote.
- `choose-model` is a shortlist tool, not a replacement for real product evaluation.
- `plan` is a pre-launch planning aid, not a replacement for security review, vendor review, or production monitoring.
- `rag-search` is lightweight lexical retrieval, not production-grade vector retrieval, reranking, or permission filtering.
- `evalkit` creates seed cases that still need realistic inputs and expected answers from product and domain experts.

## License

MIT
