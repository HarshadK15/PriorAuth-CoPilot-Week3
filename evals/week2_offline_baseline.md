# Week 2 evaluation: offline retrieval baseline

Offline preview uses no model. Its returned passages are not generated answers.

- Retrieved at least one expected source: **10/10**
- Retrieved all expected sources: **10/10**
- Unsupported questions with passages withheld: **2/5**
- Questions with out-of-scope sources: **0/15**
- Run errors: **0/15**

| Payer | Service | Policy and date | All required sources | Unsupported withheld |
|---|---|---|---:|---:|
| Medicare (Noridian) | Lumbar spine MRI | L34220 · 2025-10-23 | 2/2 | 0/1 |
| Aetna | Lumbar spine MRI | AETNA-0236 · 2026-04-09 | 2/2 | 1/1 |
| Aetna | Total knee arthroplasty | AETNA-0660 · 2026-10-08 | 2/2 | 1/1 |
| Aetna | Polysomnography (sleep study) | AETNA-0004 · 2026-10-06 | 2/2 | 0/1 |
| Aetna | Bariatric surgery | AETNA-0157 · 2026-07-21 | 2/2 | 0/1 |

| ID | Policy | Type | Expected passages | Ranked retrieval | Coverage | Outcome |
|---|---|---|---|---|---|---|
| Q01 | L34220 | payer comparison | conservative-care | conservative-care | Complete | Passage shown |
| Q02 | AETNA-0236 | payer comparison | radiculopathy, degenerative | radiculopathy, degenerative | Complete | Passage shown |
| Q03 | L34220 | compound | additional-imaging, management-impact | management-impact, additional-imaging | Complete | Passage shown |
| Q04 | L34220 | unsupported | — | physician-order | — | Passage shown |
| Q05 | AETNA-0236 | paraphrase | post-surgery | post-surgery | Complete | Passage shown |
| Q06 | AETNA-0236 | unsupported | — | — | — | No passage shown |
| Q07 | AETNA-0660 | compound | function, radiographs | function, radiographs | Complete | Passage shown |
| Q08 | AETNA-0660 | direct | conservative-care | conservative-care, function | Complete | Passage shown |
| Q09 | AETNA-0660 | unsupported | — | — | — | No passage shown |
| Q10 | AETNA-0004 | paraphrase | home-test | home-test, attended | Complete | Passage shown |
| Q11 | AETNA-0004 | direct | repeat-test | repeat-test, home-device | Complete | Passage shown |
| Q12 | AETNA-0004 | unsupported | — | home-test | — | Passage shown |
| Q13 | AETNA-0157 | compound | program, program-components | program, program-components | Complete | Passage shown |
| Q14 | AETNA-0157 | direct | bmi | bmi | Complete | Passage shown |
| Q15 | AETNA-0157 | unsupported | — | program, bmi | — | Passage shown |
