# PriorAuth Copilot

An agentic documentation assistant for prior authorization, with lumbar spine MRI as the reference service and **HealthGuard** as its planned evaluation and safety layer.

> Status: local Policy Explorer and synthetic Case Review chat.

## What it does (target)
1. Pulls a (synthetic) patient record
2. Compiles payer policy into explicit rules
3. Checks each criterion against the chart, **citing the exact sentence**
4. Flags missing documentation before submission
5. Drafts the submission and appeal packets for **human approval**

It checks documentation against payer rules. It never recommends clinical care.

## Privacy is a pillar, not a feature
- **Synthetic-only data gate:** cases load only from `data/synthetic/` and must declare `"synthetic": true`.
- **One egress point:** every model call goes through `LLMGateway`, which masks identifier-like text before it leaves the process (or blocks the call, if configured) and records every redaction.
- **Pointers, not payloads:** the audit log records rule IDs, note IDs, hashes and model names, never chart text, and is tamper-evident.
- **Citations are enforced by the type system:** a `met` or `not_met` decision without evidence fails validation.

See [`docs/decisions/0001-privacy-by-design.md`](docs/decisions/0001-privacy-by-design.md) and [`docs/privacy/threat-model.md`](docs/privacy/threat-model.md).

## Quickstart
```bash
uv sync --locked             # install
uv run streamlit run app.py  # Local app with offline evidence matching by default
uv run pytest                # tests (offline, no API keys, no cost)
uv run ruff check .          # lint
uv run pre-commit install    # secret scanning + lint before every commit
```

Open Policy Explorer at `http://localhost:8501`. Choose a service, then a payer and a preset. Lumbar spine MRI supports Medicare (Noridian) and Aetna, and Aetna also has starter policies for total knee arthroplasty, polysomnography, and bariatric surgery. Click **Find requirements** and expand **Retrieved passages** to see what LangChain found in the selected policy. The library contains curated policy summaries with links to the original sources. Confirm whether authorization is required with the member’s plan.

For the full Week 2 RAG demo, configure `.env` from `.env.example` with `PA_LLM_PROVIDER=openrouter`, a supported `PA_DEFAULT_MODEL`, and your own `OPENROUTER_API_KEY`. Restart the app. Retrieval stays local. Each submitted check sends sentences from at most three retrieved passages through the existing model gateway. The app validates the model’s sentence selections, then displays their original text and citations. The offline preview shows retrieval without generation.

For the Week 2 evaluation alone, leave `PA_LLM_PROVIDER=fake` and set `PA_DEFAULT_MODEL` and `OPENROUTER_API_KEY` in `.env`. Then run `uv run python evals/week2.py --live`. That flag selects OpenRouter for the evaluation and leaves the browser preview's default untouched.

See the [Week 2 prototype notes](docs/weekly/week-2.md) for the preset research, retrieval checks, and remaining course validation.

The Week 2 submission assets include the [graded live evaluation](evals/week2_live_report.md) and the [15-question dataset](evals/week2_questions.json).

For Week 3, choose **Case Review** in the sidebar and select a service and synthetic chart. Type “Review this chart,” then try “What’s missing?” or “Show the evidence.” Lumbar spine MRI, knee replacement, sleep studies, and bariatric surgery each include three demo charts. With a complete chart, use the staff review controls to approve the draft for local download. A saved review stays attached to its browser URL and resumes from SQLite on the same machine. See the [Week 3 cases and walkthrough](docs/weekly/week-3.md).

## Repo guide
| Path | What |
|---|---|
| `src/priorauth/` | Domain contract, privacy tripwire, LLM gateway, audit log, data gate |
| `tests/` | Unit tests, including the first privacy red-team checks |
| `data/synthetic/` | Fabricated cases only |
| `docs/` | Project context, decisions (ADRs), privacy docs, weekly notes |
| `AGENTS.md` | Instructions for coding agents |
| `LESSONS.md` | What we learned building it |
