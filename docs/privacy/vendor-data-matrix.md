# Vendor data matrix

Every third-party service that could see project data gets a row **before** it is used. "Verify" means not yet confirmed from the vendor's current docs or terms.

| Vendor | Role | What it would see | Retention / training controls | BAA available? | Allowed in data path? |
|---|---|---|---|---|---|
| OpenRouter | Model routing | Synthetic prompts or, in optional Policy Explorer model mode, general policy questions and public excerpts | Every request: data collection denied + zero data retention (D-008); also enable ZDR account-wide | Verify | Yes, synthetic case data and public policy only |
| Underlying model providers (via OpenRouter) | Inference | Same allowed inputs as OpenRouter | Per-provider; governed by routing settings | Verify per provider | Yes, synthetic case data and public policy only |
| Hugging Face | Fine-tuning, hosting, datasets | Training data, eval data | Use private repos and Spaces until go-public | Verify | Yes, synthetic only |
| Arena | Model comparison | Anything pasted into it is effectively public | Public platform | n/a | **No.** Manual, illustrative prompts only |
| GitHub | Code hosting | Code, synthetic data, docs | Private repo | n/a | Yes |
| Observability tool (TBD) | Traces | Prompts and outputs unless redacted | Verify | Verify | Pending decision |

Rule of thumb: if a real deployment would need a BAA with a vendor, design the integration as if we had to prove we don't send it identifiers.
