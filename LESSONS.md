# Lessons Learned

Running log of what I tried, what broke, and what it means for the product.

## 2026-10-03: The .gitignore that ignored nothing
- Context: Set up the repo, with a `.gitignore` meant to keep `.env` (API keys) and OS junk out of git.
- What happened: The pasted lines started with spaces, which git treats as part of the pattern. Nothing matched. `.DS_Store` got committed, and `.env` would have been next.
- Lesson: Never trust a safety control you haven't tested. Verify with `git check-ignore -v .env`, and back it up with a scanner (gitleaks) that fails loudly.
- Product implication: Privacy controls must be enforced and tested, not just declared. Same reason the LLM gateway has tests proving identifiers never reach the provider.

## 2026-10-03: Privacy as code, not as a policy doc
- Context: Building the skeleton for a prior auth agent that would handle PHI in a real deployment.
- What happened: Instead of folders for every pipeline stage, built only the cross-cutting core: one egress gateway, a synthetic-only data gate, a pointers-only audit log, and a type rule that rejects uncited decisions.
- Lesson: With ten contributors and weekly deadlines, any rule not enforced by code or CI will be broken. Enforce it once, centrally.
- Product implication: For a buyer, "we never send identifiers to the model, and here's the test that proves it" is a stronger answer than a policy PDF.
