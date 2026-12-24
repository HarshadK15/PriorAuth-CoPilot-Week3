# Week 2 evaluation: offline retrieval baseline

Policy: L34220, revision 2025-10-23.

Offline preview uses no model. Its returned passages are not generated answers.

- Retrieved at least one expected source: **9/11**
- Retrieved all expected sources: **8/11**
- Withheld an answer on unsupported questions: **2/4**
- Run errors: **0/15**

| ID | Type | Expected passages | Retrieved passages, ranked | Outcome |
|---|---|---|---|---|
| Q01 | direct | physician-order | physician-order | Passage shown |
| Q02 | direct | conservative-care | conservative-care, red-flags | Passage shown |
| Q03 | direct | red-flags | red-flags | Passage shown |
| Q04 | direct | supporting-records | supporting-records | Passage shown |
| Q05 | direct | management-impact | management-impact, supporting-records, conservative-care | Passage shown |
| Q06 | direct | repeat-imaging | repeat-imaging | Passage shown |
| Q07 | direct | additional-imaging | additional-imaging, supporting-records | Passage shown |
| Q08 | paraphrase | supporting-records | — | No passage shown |
| Q09 | paraphrase | physician-order | — | No passage shown |
| Q10 | compound | repeat-imaging, additional-imaging | additional-imaging | Passage shown |
| Q11 | compound | conservative-care, red-flags | red-flags, conservative-care | Passage shown |
| Q12 | unsupported | — | physician-order, management-impact | Passage shown |
| Q13 | unsupported | — | — | No passage shown |
| Q14 | unsupported | — | — | No passage shown |
| Q15 | unsupported | — | repeat-imaging | Passage shown |
