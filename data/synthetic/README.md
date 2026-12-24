# Synthetic data

Everything in this folder is fabricated. Nothing here describes a real person.

Rules:
- Every case file must declare `"synthetic": true`. The loader rejects anything else.
- Only files under `data/synthetic/` can be loaded, and only this folder is tracked by git.
- Sources: hand-written cases, Synthea-generated patients, and LLM-generated notes reviewed by a human.
- Treat identifiers in synthetic data (names, phone numbers, synthetic SSNs) as if they were real. They must not reach a model. Strip them at intake.
