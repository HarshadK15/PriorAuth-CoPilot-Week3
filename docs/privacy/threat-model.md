# Privacy and security threat model (v0, lightweight)

Living document. Updated when a new component or vendor enters the data path.

## Assets
- Chart content (synthetic now; PHI in a real deployment)
- Payer policies (public)
- Decisions and the audit trail
- API keys and credentials

## Data flow (target)
FHIR sandbox → intake (identifier stripping, minimum-necessary fields) → LLM gateway → model provider → rules engine → decisions + audit log → human approval

## Threats and mitigations

| # | Threat | Now (week 1) | Later |
|---|---|---|---|
| T1 | Identifiers sent to a model provider | Gateway masks identifiers by default and audits every redaction (D-007) | Presidio/NER detection at intake; minimum-necessary FHIR queries |
| T2 | Provider retains or trains on prompts | Every request enforces no data collection + zero data retention (D-008) | Vendor matrix sign-off per tool |
| T3 | PHI leaks into logs and traces | Audit log stores pointers only, rejects long or identifier-like values | Trace redaction before any observability tool; self-hosted tracing if needed |
| T4 | Prompt injection via chart notes or faxes | Notes are data, not instructions (by design) | Red-team suite; tool allowlist; no tool with outbound side effects except via human approval |
| T5 | Fabricated evidence or policy citations | Type-level citation requirement; verbatim grounding check | Model-as-judge grounding; rule-ID validation against compiled policy |
| T6 | Secrets committed to git | `.gitignore`, gitleaks in pre-commit and CI | Rotate on any leak; per-person keys for group members |
| T7 | Real data enters the repo | Synthetic-only gate; only `data/synthetic/` tracked | Pre-commit check on data files |
| T8 | Decision history altered after the fact | Hash-chained audit log | Write-once storage for a real deployment |

## Explicitly out of scope
Real PHI, BAAs, HIPAA security risk assessment, production infrastructure. See ADR 0001.
