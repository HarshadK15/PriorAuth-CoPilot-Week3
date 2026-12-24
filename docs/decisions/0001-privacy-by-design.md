# ADR 0001: Privacy by design, enforced in code

- Status: accepted
- Date: 2026-10-03

## Context
Prior authorization runs on PHI. This project uses synthetic data only, but the point is to show a design that could survive contact with real data. Policies that live only in a README get skipped under deadline pressure, especially with ten contributors.

## Decision
Privacy rules are enforced by code and CI, not by convention:

1. **Synthetic-only data gate.** `data_mode` accepts only `"synthetic"`. Cases load only from `data/synthetic/` and must declare `"synthetic": true`. Only that folder is tracked by git.
2. **Single egress point.** All model calls go through `LLMGateway`. It scans outgoing text for identifiers and masks them by default, recording every redaction in the audit log (amended by D-007; blocking remains available as a stricter setting). Provider SDKs are imported nowhere else.
3. **Treat synthetic identifiers as real.** The tripwire does not whitelist fake SSNs or phone numbers. The fix is to keep identifiers out of prompts (minimum necessary), which is what a production system must do anyway.
4. **Pointers, not payloads.** The audit log stores IDs, hashes, model names and token counts. It rejects long strings and identifier-like values. Entries are hash-chained so tampering is detectable.
5. **Citations enforced by type.** `met` and `not_met` decisions without evidence fail validation; quotes are checked verbatim against the source note.
6. **Secrets never in git.** `.env` is ignored; pre-commit and CI run gitleaks.

## Alternatives considered
- *Policy docs only:* cheapest, but unenforceable across a group build.
- *Full de-identification pipeline now (Presidio, NER models):* right eventually, premature in week 1. The regex tripwire is the floor; model-based detection layers on in week 6.

## Consequences
- Redaction keeps runs moving, but anything the patterns miss passes through. Mitigation: redaction counts are tracked, and any non-zero count is treated as an intake defect to fix.
- Any new vendor in the data path must be added to `docs/privacy/vendor-data-matrix.md` before use.
- Moving to real PHI would be a different product: BAAs with every vendor in the data path, a HIPAA security program, access controls and audited infrastructure. Out of scope.
