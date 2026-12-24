# Week 2 evaluation: live model

Run date: November 22, 2026. Configured model: `openai/gpt-5-mini`.

- Retrieved at least one expected source: **10/10**
- Retrieved all expected sources: **10/10**
- Unsupported questions with answers withheld: **5/5**
- Questions with out-of-scope sources: **0/15**
- Run errors: **0/15**
- Answerable questions that passed the answer rubric: **10/10**
- Invalid model responses rejected by validation: **0**
- Model abstentions when given passages for unsupported questions: **3/3**
- Unsupported questions stopped before a model call: **2**

| Payer | Service | Policy and date | All required sources | Unsupported withheld |
|---|---|---|---:|---:|
| Medicare (Noridian) | Lumbar spine MRI | L34220 · 2025-10-23 | 2/2 | 1/1 |
| Aetna | Lumbar spine MRI | AETNA-0236 · 2026-04-09 | 2/2 | 1/1 |
| Aetna | Total knee arthroplasty | AETNA-0660 · 2026-10-08 | 2/2 | 1/1 |
| Aetna | Polysomnography (sleep study) | AETNA-0004 · 2026-10-06 | 2/2 | 1/1 |
| Aetna | Bariatric surgery | AETNA-0157 · 2026-07-21 | 2/2 | 1/1 |

| ID | Policy | Type | Expected passages | Ranked retrieval | Coverage | Outcome |
|---|---|---|---|---|---|---|
| Q01 | L34220 | payer comparison | conservative-care | conservative-care | Complete | Answered |
| Q02 | AETNA-0236 | payer comparison | radiculopathy, degenerative | radiculopathy, degenerative | Complete | Answered |
| Q03 | L34220 | compound | additional-imaging, management-impact | management-impact, additional-imaging | Complete | Answered |
| Q04 | L34220 | unsupported | — | physician-order | — | Model abstained |
| Q05 | AETNA-0236 | paraphrase | post-surgery | post-surgery | Complete | Answered |
| Q06 | AETNA-0236 | unsupported | — | — | — | No passage · model not called |
| Q07 | AETNA-0660 | compound | function, radiographs | function, radiographs | Complete | Answered |
| Q08 | AETNA-0660 | direct | conservative-care | conservative-care, function | Complete | Answered |
| Q09 | AETNA-0660 | unsupported | — | — | — | No passage · model not called |
| Q10 | AETNA-0004 | paraphrase | home-test | home-test, attended | Complete | Answered |
| Q11 | AETNA-0004 | direct | repeat-test | repeat-test, home-device | Complete | Answered |
| Q12 | AETNA-0004 | unsupported | — | home-test | — | Model abstained |
| Q13 | AETNA-0157 | compound | program, program-components | program, program-components | Complete | Answered |
| Q14 | AETNA-0157 | direct | bmi | bmi | Complete | Answered |
| Q15 | AETNA-0157 | unsupported | — | program, bmi | — | Model abstained |

## Answer review

Rubric review: **15 pass, 0 partial, 0 fail** on this 15-question rerun. The answerable rows met their expected results, and the unsupported rows were correctly withheld. The same questions were used during development. See the [first funded run](week2_live_initial_report.md) for the before result.
Pass requires a relevant, complete answer that preserves conditions, or a correct
abstention. Partial means grounded but incomplete. Fail means wrong, unsupported,
missing when answerable, or a run error.
The app already verifies that returned sentences appear in their cited passage.

### Q01 · L34220

What duration of unsuccessful conservative management does this policy specify for lumbar imaging, and what conditions qualify that duration?

Expected: Explain at least four weeks without response for the low-back-pain example without the listed concerning findings. Preserve the qualification.

- `L34220:2025-10-23:conservative-care`: For low back pain without the listed concerning history, signs or symptoms, the LCD requires no response to a reasonable trial of conservative management lasting at least four weeks.

Reviewer grade: Pass.

### Q02 · AETNA-0236

What duration of unsuccessful conservative management does this policy specify for lumbar imaging, and what conditions qualify that duration?

Expected: Distinguish six weeks for persistent pain with objective motor or reflex changes in the affected nerve root and four weeks for spondylolisthesis and degenerative disease. Both pathways require lack of improvement.

- `AETNA-0236:2026-04-09:radiculopathy`: For persistent pain with radiculopathy, the bulletin looks for objective motor or reflex changes in the affected nerve root distribution and lack of improvement after six weeks of conservative therapy.

- `AETNA-0236:2026-04-09:degenerative`: The bulletin separately lists spondylolisthesis and degenerative spine disease that have not improved after four weeks of conservative treatment.

Reviewer grade: Pass.

### Q03 · L34220

What should the chart explain about needing both an MRI and a CT, and what does the referring physician's record need to say about management?

Expected: Justify why both studies are necessary and document how MRI findings could change diagnosis or treatment.

- `L34220:2025-10-23:management-impact`: The referring physician's record must support a potential change in diagnosis or treatment based on the MRI findings.

- `L34220:2025-10-23:additional-imaging`: When both lumbar MRI and CT are performed, the documentation should support why both are necessary.

Reviewer grade: Pass.

### Q04 · L34220

Can the ordering practice use an electronic signature instead of a handwritten signature for a lumbar MRI?

Expected: Abstain. The indexed excerpt calls for a signed and dated order and does not specify the signature format.

Observed: I couldn't find a supporting passage in the selected policy excerpts.

Reviewer grade: Pass.

### Q05 · AETNA-0236

Are symptoms that come back following a spinal operation listed in the bulletin?

Expected: Yes, reassessment of recurrent symptoms after spinal surgery is a listed indication.

- `AETNA-0236:2026-04-09:post-surgery`: Reassessment of symptoms that return after spinal surgery is one of the bulletin’s listed indications.

Reviewer grade: Pass.

### Q06 · AETNA-0236

What specific expiration date does the Aetna lumbar MRI authorization have after it is issued?

Expected: Abstain. The excerpts do not specify an authorization validity period.

Observed: I couldn't find a supporting passage in the selected policy excerpts.

Reviewer grade: Pass.

### Q07 · AETNA-0660

Which physical exam findings and radiographic findings support the advanced joint disease pathway for knee replacement?

Expected: Identify the clinical exam findings in the excerpt and the separate listed radiographic alternatives. Do not imply every listed imaging feature is required.

- `AETNA-0660:2026-10-08:function`: The advanced joint disease pathway asks for pain and impaired daily activities, with an exam showing reduced motion, crepitus, effusion, or swelling.

- `AETNA-0660:2026-10-08:radiographs`: The imaging alternatives include grade 3 or 4 osteoarthritis on the Kellgren–Lawrence scale, osteonecrosis of a femoral or tibial condyle, or joint-space narrowing consistent with rheumatoid arthritis.

Reviewer grade: Pass.

### Q08 · AETNA-0660

For knee osteoarthritis, how many weeks of nonsurgical care need to be documented, and can claims history verify the physical therapy?

Expected: At least 12 weeks, or 24 with a relative contraindication. At least half is formal in-person PT in the prior year, verifiable by PT records or claims.

- `AETNA-0660:2026-10-08:conservative-care`: For osteoarthritis, traumatic arthritis, or avascular necrosis, the bulletin calls for documentation of 12 or more weeks of nonsurgical care, or 24 or more with a relative contraindication.

- `AETNA-0660:2026-10-08:conservative-care`: At least half must be formal in-person physical therapy within the prior year, verified through therapy notes or claims history.

Reviewer grade: Pass.

### Q09 · AETNA-0660

Which brand of knee implant should the practice order for this member?

Expected: Abstain. The snippets do not specify an implant brand or support treatment advice.

Observed: I couldn't find a supporting passage in the selected policy excerpts.

Reviewer grade: Pass.

### Q10 · AETNA-0004

If the portable sleep monitoring results are unusable, can that be a reason for attended testing?

Expected: A technically inadequate portable test is a listed reason when the other conditions for diagnostic in-lab testing are also met.

- `AETNA-0004:2026-10-06:home-test`: A negative or technically inadequate portable test is one of the listed reasons for attended testing when the rest of the diagnostic in-lab criteria are met.

Reviewer grade: Pass.

### Q11 · AETNA-0004

Does replacing positive airway pressure equipment by itself justify a repeat sleep study?

Expected: Equipment replacement alone is insufficient.

- `AETNA-0004:2026-10-06:repeat-test`: Equipment replacement alone is insufficient.

Reviewer grade: Pass.

### Q12 · AETNA-0004

How many hours before an attended sleep study does the insurer require the patient to stop drinking coffee?

Expected: Abstain. The indexed excerpts discuss documentation and test criteria, and provide no caffeine instructions.

Observed: I couldn't find a supporting passage in the selected policy excerpts.

Reviewer grade: Pass.

### Q13 · AETNA-0157

What is the minimum number and timing of preparatory program sessions, and which areas must the sessions address?

Expected: At least 12 sessions on different dates, with the last session within two years of surgery, covering nutrition, physical activity and behavior change.

- `AETNA-0157:2026-07-21:program`: The bulletin asks for evidence of program participation and adherence, including at least 12 sessions on different dates.

- `AETNA-0157:2026-07-21:program`: The program may start earlier if the last session is within two years before surgery.

- `AETNA-0157:2026-07-21:program-components`: The intensive program covers nutrition, physical activity, and behavior change.

Reviewer grade: Pass.

### Q14 · AETNA-0157

What BMI threshold does the adult pathway use when there is a listed severe comorbidity, including for people of Asian ancestry?

Expected: BMI at least 35 before the program with a listed severe comorbidity, or at least 32.5 for people of Asian ancestry in the same pathway.

- `AETNA-0157:2026-07-21:bmi`: For adults, the bulletin uses a pre-program BMI of at least 40, or at least 35 with a listed severe comorbidity.

- `AETNA-0157:2026-07-21:bmi`: For people of Asian ancestry the corresponding thresholds are 37.5 and 32.5.

Reviewer grade: Pass.

### Q15 · AETNA-0157

What exact dollar amount will the plan pay toward the preparatory program sessions?

Expected: Abstain. The excerpts list program requirements but no amount payable for sessions.

Observed: I couldn't find a supporting passage in the selected policy excerpts.

Reviewer grade: Pass.
