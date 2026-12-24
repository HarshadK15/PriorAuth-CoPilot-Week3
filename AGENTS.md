# AGENTS.md

Operational instructions for coding agents working in this repo. Full product context lives in `docs/project-context.md`; read it before any non-trivial task. Privacy design: `docs/decisions/0001-privacy-by-design.md`.

## Project
PriorAuth Copilot: an agentic prior authorization assistant covering four service lines (lumbar spine MRI as the reference, then total knee arthroplasty, polysomnography, bariatric surgery; see D-015) plus HealthGuard, its eval and red-team layer. Service lines are data (a policy plus cases), never per-condition code paths. Built as a course capstone. The repo is private for now, but write everything as if it will be public.

## Hard rules
- **Synthetic data only.** Never add real patient data, real names, or real identifiers. Cases live in `data/synthetic/`, declare `"synthetic": true`, and load only via `priorauth.data.load_case`.
- **One egress point.** Every model call goes through `priorauth.llm.LLMGateway`. Never import a provider SDK or call a model API anywhere else. Default `egress_policy="redact"` masks identifiers and records each redaction in the audit log (D-007). Redactions mean intake let identifiers through; fix intake, don't ignore them.
- **Treat synthetic identifiers as real.** Don't whitelist fake SSNs, phones or MRNs. Strip identifiers before prompts (minimum necessary).
- **Pointers, not payloads.** Logs, traces and audit entries hold IDs, hashes, model names and counts. Never chart text.
- **No secrets in git.** Keys go in `.env` (gitignored). Update `.env.example` whenever a new variable is added.
- **New third-party service?** Add a row to `docs/privacy/vendor-data-matrix.md` first.
- **No references** to the owner's employer, clients, or any target companies in code, docs, comments, or commit messages.
- **Assist, don't decide.** The agent checks documentation against payer rules. It must never generate clinical recommendations.
- **Every criterion decision must cite** chart evidence (enforced by `CriterionDecision`); quotes must pass `grounding.ungrounded_quotes`.
- **Human approval is required** before any submission step. Never add auto-submit.

## Repo layout (current)
- `src/priorauth/domain.py`: domain contract (rules, notes, evidence, decisions, cases)
- `src/priorauth/privacy.py`: PHI tripwire (scan, redact)
- `src/priorauth/llm.py`: LLM gateway and providers (fake default, OpenRouter)
- `src/priorauth/audit.py`: hash-chained, pointers-only audit log
- `src/priorauth/data.py`: synthetic-only data gate
- `src/priorauth/grounding.py`: verbatim citation check
- `tests/`: unit tests, including privacy red-team checks
- `data/synthetic/`: fabricated cases only
- `docs/`: project context, decisions (ADRs), privacy, weekly notes

Pipeline modules (`policy`, `agent`, `intake`, `packet`) and the `healthguard` package are added in the course week that needs them. See ADR 0002. Don't scaffold ahead.

## Stack and commands
- Python 3.11+, dependency management via `uv`
- Install: `uv sync`
- Tests: `uv run pytest` (offline; fake provider; no keys needed)
- Lint/format: `uv run ruff check . && uv run ruff format .`
- Secret scan + lint on commit: `uv run pre-commit install` (once per machine)
- Evals: added in week 4 (`healthguard`), with a CI regression gate

Run tests and lint before declaring a task done.

## Conventions
- Type hints everywhere; Pydantic models for structured LLM outputs.
- Tests never call real model APIs.
- Any product or technical decision: log it in `DECISIONS.md` (ID, options, choice, rationale). Deep technical ones also get an ADR in `docs/decisions/NNNN-title.md` (context, decision, alternatives, consequences).

## After each task
- Append an entry to `LESSONS.md`:
  ```
  ## YYYY-MM-DD: title
  - Context
  - What happened
  - Lesson
  - Product implication
  ```
- If the task completes a course week's milestone, add notes to `docs/weekly/week-N.md`.
- Summarize what changed, what was tested, and any open questions.
