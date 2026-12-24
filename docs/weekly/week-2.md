# Week 2 Policy Explorer prototype

The coordinator flow runs in Streamlit. Choose a service, then a payer and a preset policy check. Click **Find requirements**, expand **Retrieved passages** to see the search results, and inspect the citations beside the answer. Launch instructions are in the [README](../../README.md#quickstart).

## Policy library

| Service | Available sources |
|---|---|
| Lumbar spine MRI | [Medicare (Noridian) L34220](https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdId=34220&ver=40), [Aetna 0236](https://www.aetna.com/cpb/medical/data/200_299/0236.html) |
| Total knee arthroplasty | [Aetna 0660](https://www.aetna.com/cpb/medical/data/600_699/0660.html) |
| Polysomnography (sleep study) | [Aetna 0004](https://www.aetna.com/cpb/medical/data/1_99/0004.html) |
| Bariatric surgery | [Aetna 0157](https://www.aetna.com/cpb/medical/data/100_199/0157.html) |

The four Aetna sources are selected paraphrases of each bulletin. The displayed Aetna date is the published last review date. Each service and payer combination has its own presets, sources and retrieval index. The app uses these selections to locate documentation guidance. Plan applicability and precertification are separate checks.

Offline checks found the expected passage first for all 16 new presets. A simulated provider test verified that switching payers on lumbar MRI changes the passages sent to the model and clears the previous answer. The expanded 15-question baseline below probes the same library with separately authored questions.

## Coordinator policy checks

The initial user is an authorization coordinator at an independent orthopedic or spine practice. The presets are informed by public provider workflows and policy documents. Their relative frequency and usefulness still need coordinator validation.

Carelon's order worksheet asks staff to have the exam and indication, ordering provider, facility, recent evaluation, symptoms, prior treatment, and prior imaging available as applicable. Its spine guideline also illustrates why neurologic findings and conservative care are distinct checks. These sources inform question selection. The prototype answers come solely from the selected Noridian revision. [Carelon order worksheet](https://providers.carelonmedicalbenefitsmanagement.com/nextgen/wp-content/uploads/sites/14/2019/10/SpineandExtremitiesOrderRequestworksheetwithExamDetails.pdf) · [Carelon spine guideline](https://guidelines.carelonmedicalbenefitsmanagement.com/pdf-imaging-of-the-spine-2026-09-19/) · [Noridian LCD L34220](https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdId=34220&ver=40)

| Preset | What it helps the coordinator find |
|---|---|
| Who signs and dates the imaging order? | The ordering and signature requirement |
| What clinical findings and prior treatment records should be available? | The documentation the policy expects the practice to retain |
| What does the policy require for conservative treatment? | The rule for the applicable pathway, including duration and lack of response |
| What red flags does the policy describe for earlier imaging? | Examples described in the policy and the role of the history and exam |
| How should the record explain what the MRI would change? | The connection between the findings and a potential change in diagnosis or treatment |
| What documentation supports a repeat MRI or both MRI and CT? | The rationale for repeat or additional imaging |

Staff also need to verify whether the member's specific plan requires authorization for the ordered exam and facility. That applies before document gathering. The selected LCD is a coverage source. Plan applicability, procedure code, and site-of-service verification require separate sources or payer tools. [UnitedHealthcare radiology authorization guidance](https://ams-gateway.uhcprovider.com/en/prior-auth-advance-notification/radiology-prior-authorization.html)

## LangChain retrieval and answer generation

One versioned policy is divided into seven authored passages. LangChain indexes each passage with its search aliases using an adapter for the existing local lexical embeddings. The selected preset supplies query text. LangChain’s in-memory vector store ranks passages within the selected policy revision, applying the lexical overlap and similarity checks. There are no fixed preset-to-passage mappings.

In model mode, LangChain formats the prompt from the query and sentences from up to three retrieved passages. The model selects short sentence IDs, and the app displays the original sentences and citations. It rejects unknown IDs. The integration test substitutes a provider response and checks that the UI sends one request on submission and none on rerender.

Across the six presets, retrieval supplied one or two passages per question. Their text was 106 to 377 characters, compared with 1,262 characters for all seven excerpts. These are context-text measurements. They exclude prompt instructions and metadata and do not measure billed tokens. All six presets retrieved their expected sources, and the 21 earlier development questions passed the regression suite.

## Earlier free-text retrieval experiment

The corpus covers seven selected paraphrases of [Noridian LCD L34220](https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdid=34220), revision effective October 23, 2025. Each passage ID contains the policy ID, revision date and section ID. The index builds from these sections and stores hashed lexical vectors in memory. The offline path displays the highest-scoring excerpt or an explicit fallback. Optional OpenRouter mode can select retrieved passage IDs, and the application supplies the actual answer and citation from the corpus.

| Check | Observed result |
|---|---|
| Initial 15 questions | 10 of 10 returned the expected source and 5 of 5 unsupported questions returned a fallback |
| Six additional questions, before adjustments | 2 of 6 matched expectations. Two supported rephrasings were missed, and two unsupported questions returned an order excerpt |
| Regression run after adjustments | All 21 questions matched their expected passage or fallback |
| Earlier UI flow | The previous Streamlit test verified a cited answer, its source link and an unsupported response replacing the old result. The current UI test covers preset selection and citations. |
| Optional model path | Fake responses verified that out-of-scope source IDs are discarded and displayed answer text comes from the corpus |

The [test questions and expected sections](../../tests/test_policy.py) are reproducible development checks. The six additional questions were used to improve the implementation and now serve as regression cases. Independent evaluation, live model verification, submission packaging and the demo recording remain open. The next evaluation should include paraphrases, compound questions, adjacent unsupported topics and source relevance. Compare lexical retrieval with a semantic alternative before choosing a submission baseline.

## 15-question evaluation

The [evaluation questions](../../evals/week2_questions.json) are separate from the preset tests. Each of the five pinned policy sources has two answerable questions and one unsupported question. The same lumbar MRI question runs under both payers, with separate expected passages. The runner uses the same pipeline as the app, and the UI retains its preset questions.

```bash
uv run python evals/week2.py
uv run python evals/week2.py --live
```

The second command requires the local OpenRouter model and key described in the [README](../../README.md#quickstart). The flag selects OpenRouter for the evaluation itself. It prints the retrieved passages, answers and citations for manual review. Score each row Pass, Partial or Fail using the expected result. Verify whether the cited sentence answers the question and preserves qualifications. An explicit empty answer counts as model abstention. Missing retrieval skips the model, and invalid model responses count as failures rather than abstentions.

The [original five-policy run](../../evals/week2_pre_compound_fix_offline_baseline.md) retrieved all required sources for **7/10** answerable questions. The [rerun after fixing compound retrieval](../../evals/week2_offline_baseline.md) retrieved all required sources for **10/10** on the same questions. The three recovered passages were for Aetna lumbar MRI radiculopathy, Noridian documentation for needing both MRI and CT, and Aetna bariatric preparatory program components. Both offline runs withheld passages for **2/5** unsupported questions and had zero out-of-scope sources or run errors. Live model abstention is a separate measurement. The rerun is a regression check because these questions informed the fix.

The [archived Noridian-only scorecard](../../evals/week2_noridian_offline_baseline.md) covers a different set of questions. Run that set with `uv run python evals/week2.py --dataset evals/week2_noridian_questions.json`.

The [first live attempt](../../evals/week2_live_attempt.md) ended at the OpenRouter account credit check. Two unsupported cases were withheld before generation, and no model response was available to score. The free fallback probe did not route under the required data policy.

The [first funded run](../../evals/week2_live_initial_report.md) used GPT-5 Mini. It withheld all five unsupported questions, and six of ten answerable responses passed. Four outputs failed validation despite complete retrieval. Follow-up checks showed miscopied source IDs. The model now returns short sentence IDs that the app resolves to original text and citations. In the [live rerun](../../evals/week2_live_report.md), all ten answerable cases passed the rubric. The model abstained on the three unsupported cases it saw, and the other two stopped before a model call. No output validation failures, request errors, or out-of-scope sources were recorded. The results describe this 15-question development set.
