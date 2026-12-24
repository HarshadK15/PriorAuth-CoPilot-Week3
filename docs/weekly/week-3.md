# Week 3 Case Review implementation

Case Review helps clinic staff check selected documentation criteria in synthetic charts. It finds evidence, identifies gaps and pauses for staff approval before a draft can be downloaded locally. Four services use the same LangGraph workflow with one pinned Aetna pathway each.

The Streamlit chat turns coordinator requests into local review actions. LangGraph runs the agent workflow. Its tools load the chart, retrieve the policy, select evidence, and evaluate the criteria. The graph chooses the next step from the result of each tool and pauses for staff when it has a draft. Follow-up questions read from the active review. The browser session keeps canonical chat turns, and the URL restores the saved review and approval state from SQLite after refresh.

## Agent one-liner

My agent helps prior authorization coordinators review charts in a Streamlit chat, replacing manual chart-to-policy checks that take staff time and lead to rework when documentation gaps are missed, by using four tools to load the chart, retrieve payer policy, select evidence, and check criteria, then handing off to staff for approval before draft export, with success defined as reaching the correct cited gap checklist or review-ready draft in under two minutes on at least 90% of synthetic test cases.

## Agent framework

| Field | PriorAuth Copilot |
|---|---|
| **Agent goal** | Review a synthetic prior authorization chart against selected payer criteria and produce a cited gap checklist or a draft ready for staff review. |
| **Where do people use it?** | Coordinators use **Case Review**, a Streamlit web chat, to select a demo chart, run a review, and ask about gaps, evidence, or the draft. |
| **What steps does it take, in order?** | **1.** Load the selected chart and retrieve its pinned policy sections. **2.** Match chart evidence to each criterion, then **3.** show the gaps or prepare a cited draft and pause for staff review. |
| **What can it actually do?** | Four **read or compute** actions load the synthetic chart, retrieve policy sections, select chart evidence, and check criteria. Two **local writes** save review progress and record the staff member’s decision. |
| **What does it need to remember?** | Across sessions, SQLite keeps case and evidence IDs, source and draft hashes, findings, retry count, and approval state so a saved link can resume the review. Conversation turns stay in the browser session. |
| **What should it never do?** | It must never accept real patient data, invent evidence, give clinical advice, make a coverage decision, or send anything to a payer. |
| **Human-in-the-loop** | The agent pauses on the exact draft so staff can inspect the evidence and approve, request changes, or reject it. Approval unlocks local download for that draft. |
| **What happens when something breaks?** | It retries a transient evidence tool error once and stops with a visible reason if the retry fails or a required source is unavailable. When the chart lacks evidence, it reports the gap so staff can resolve it. |
| **How do you know it worked?** | The evaluation target is to reach the expected gap checklist or review-ready draft with accurate citations in under two minutes on at least 90% of synthetic test cases. |

## Demo cases

Each service has three [synthetic charts](../../data/synthetic/cases) and a [review configuration](../../src/priorauth/review_rules) with its cases, criteria, and pinned citations. The checks use authored chart wording. A draft means that the chart supports the selected criteria and is ready for staff review.

| Service | Documentation checked | Chart with missing evidence | Chart with contrary evidence |
|---|---|---|---|
| Lumbar spine MRI | Persistent pain with radiculopathy, matching exam findings, and conservative treatment. [Aetna CPB 0236](https://www.aetna.com/cpb/medical/data/200_299/0236.html) | Incomplete chart | Short treatment history |
| Total knee arthroplasty | Selected advanced joint disease documentation for knee osteoarthritis. [Aetna CPB 0660](https://www.aetna.com/cpb/medical/data/600_699/0660.html) | Missing radiographic grade | Grade 2 documented |
| Polysomnography | Symptoms, sleep evaluation with follow-up, and a negative or technically inadequate portable test for the selected adult attended testing pathway. [Aetna CPB 0004](https://www.aetna.com/cpb/medical/data/1_99/0004.html) | Follow-up plan missing | Positive portable test |
| Bariatric surgery | Preparatory program participation, separate session dates, timing, and program components. [Aetna CPB 0157](https://www.aetna.com/cpb/medical/data/100_199/0157.html) | Program components incomplete | Ten sessions documented |

## Demo rehearsal

Run `uv run streamlit run app.py` and select **Case Review**. Pick a service and chart, then type “Review this chart.”

1. Lead with **Total knee arthroplasty → Missing radiographic grade**. Ask “What’s missing?” and open the citations to show which evidence the agent checked.
2. Switch to **Polysomnography → Complete chart**. Ask “Show the draft,” refresh using the saved review URL, and approve the draft for local download.
3. In local mode, open **Demo controls** and enable **Simulate one evidence-tool interruption** before starting a fresh review. The agent retries and shows the simulated recovery in chat.

Chat requests are interpreted locally. Browser rehearsal exercised service switching, scoped citations, retry, refresh, and approval. Offline tests also cover retry exhaustion, mismatched source evidence, rejection, and export gating.

## December 14 rehearsal results

Restored Python 3.11.17 in the ignored project runtime directory and rebuilt `.venv` from the existing lockfile. All 100 tests passed. Ruff lint and format checks passed.

An automated offline Chrome walkthrough reached the expected cited outcome in **12 of 12 built-in synthetic cases**. Four reached staff review and eight showed documentation gaps. Time from starting case selection to seeing the requested gap checklist or draft was **0.41–0.98 seconds** on the rehearsal machine. For each result, the check verified the expected criterion statuses, chart quotes against the fixture, and policy link and section locators. This meets the timing target for the scripted fixtures. Coordinator completion time remains unmeasured.

In a separate run, the sleep-study case recovered after the simulated evidence tool interruption. Reopening the saved review restored the pending draft. The download appeared after staff approval, and the downloaded JSON matched the preview.

## OpenRouter rehearsal

The same automated Chrome walkthrough reached the expected cited outcome in **12 of 12 built-in cases** with GPT-5 Mini selecting evidence through OpenRouter. Four reached staff review and eight showed documentation gaps. The live run took **3.58–11.20 seconds per case** (median **5.71 seconds**), compared with **0.41–0.98 seconds** using local matching.

The gateway recorded 12 successful evidence-selection calls, with 1,884 input tokens and 5,080 output tokens. Requests used zero-data-retention routing, denied data collection, and blocked identifiers before egress. The review used synthetic fixtures, and the audit recorded zero provider failures or identifier redactions. The saved live sleep-study draft remained pending after refresh, and the approved download matched the preview. The simulated retry was demonstrated in the offline rehearsal.

## Submission plan

- [ ] **Google Doc.** Explain the project, include the one-liner and framework, describe the datasets and prompts used during AI-assisted coding, and summarize iterations and lessons.
- [ ] **Video demo.** Record a walkthrough of five minutes or less that explains what was built and how AI coding tools were used, then demonstrates the application live.
- [ ] **Code.** Upload the code assets to a private GitHub branch, verify reviewer access, and include the link in the course form.

The live walkthrough shows a documentation gap, a simulated tool failure and retry, and staff approval of a saved draft.

The optional OpenRouter mode selects evidence from eligible synthetic chart sentences. Local evidence matching is the default for Case Review.
