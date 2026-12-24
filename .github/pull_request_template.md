## What and why

## Privacy checklist
- [ ] Only synthetic data added (under `data/synthetic/`, `"synthetic": true`)
- [ ] All model calls go through `LLMGateway`; no provider SDK imported elsewhere
- [ ] Logs, traces and audit entries hold pointers, not chart text
- [ ] No secrets, keys or `.env` content
- [ ] No references to employers, clients or real organizations' private material
- [ ] New third-party service? Added to `docs/privacy/vendor-data-matrix.md`

## Tests
- [ ] `uv run pytest` and `uv run ruff check .` pass
