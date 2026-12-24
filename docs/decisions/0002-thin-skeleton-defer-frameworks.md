# ADR 0002: Thin skeleton; defer frameworks until the week that needs them

- Status: accepted
- Date: 2026-10-03

## Context
The target architecture has eight pipeline stages and a full eval suite. Scaffolding all of it on day one produces empty folders, early framework lock-in and code nobody understands yet.

## Decision
- Build only the cross-cutting core now:
  - domain contract
  - privacy tripwire
  - LLM gateway
  - audit log
  - data gate
  - CI
- Pipeline modules (`policy`, `agent`, `intake`, `packet`) are added in the course week that teaches them.
- **No LangGraph until week 3.** Weeks 1 and 2 are plain Python functions over the domain models, which makes the later move to a graph straightforward and keeps early debugging simple.
- Python 3.11+, `uv`, `pytest`, `ruff` (with security rules on).
- Model access through OpenRouter behind the gateway, with an offline fake provider as the default so tests cost nothing and need no keys.

## Consequences
- The repo looks small early. That is intentional; each module arrives with tests and a reason.
- Swapping providers (as partner credits become known) touches one file.
