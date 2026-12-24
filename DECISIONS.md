# Decision Log

Every product and technical decision, with the options considered, what was chosen, and why. Technical deep dives live in `docs/decisions/` (ADRs) and are linked from here.

**Statuses:** Open (needs a call) · Proposed (recommended, awaiting confirmation) · Accepted · Superseded

| ID | Decision | Status | Date |
|---|---|---|---|
| D-001 | Build PriorAuth Copilot + HealthGuard | Accepted | 2026-09-30 |
| D-002 | Wedge: lumbar spine MRI only | Superseded by D-015 | 2026-10-03 |
| D-003 | Repo stays private until go-public decision | Accepted | 2026-10-03 |
| D-004 | Build-in-public posts drafted privately, published later | Accepted | 2026-10-03 |
| D-005 | Privacy by design, enforced in code | Accepted | 2026-10-03 |
| D-006 | Thin skeleton; frameworks arrive in the week that needs them | Accepted | 2026-10-03 |
| D-007 | Egress policy: redact and mask by default | Accepted | 2026-10-03 |
| D-008 | Zero-data-retention model providers only | Accepted | 2026-10-03 |
| D-009 | Traces: hosted tool, with identifiers masked | Accepted | 2026-10-03 |
| D-010 | Error asymmetry: prefer "insufficient evidence" over a false "met" | Accepted | 2026-10-03 |
| D-011 | Per-contributor API keys; build works solo or as a group | Accepted | 2026-10-03 |
| D-012 | Repo renamed to PriorAuth-CoPilot | Accepted | 2026-10-03 |
| D-013 | Protect `main` branch | Open | 2026-10-03 |
| D-014 | Arena kept out of the data path | Proposed | 2026-10-03 |
| D-015 | Multi-service-line portfolio (lumbar MRI, knee replacement, sleep study, bariatric surgery) | Accepted | 2026-10-03 |
| D-016 | Cumulative course milestones with a functional UI from Week 2 | Accepted | 2026-11-20 |
| D-017 | Provider-office persona and initial customer profile | Proposed | 2026-11-22 |
| D-018 | Local, excerpt-first Policy Explorer baseline | Accepted | 2026-11-22 |
| D-019 | Use preset questions for coordinator policy checks | Accepted, retrieval revised by D-020 | 2026-11-22 |
| D-020 | Use LangChain for the Week 2 preset RAG pipeline | Accepted | 2026-11-22 |
| D-021 | Add Aetna and the four roadmap services to Policy Explorer | Accepted | 2026-11-22 |
| D-022 | Balance the Week 2 evaluation across all five policies | Accepted | 2026-11-22 |
| D-023 | Retrieve across compound clauses and score model abstention separately | Accepted | 2026-11-22 |
| D-024 | Map short model-selected sentence IDs to policy citations | Accepted | 2026-11-22 |

---

## D-001: Build PriorAuth Copilot + HealthGuard
- **Status:** Accepted, by HK, 2026-09-30
- **Question:** What capstone project best shows product judgment, builder credibility and leadership?
- **Options:**
  - prior auth copilot
  - payer prior auth scorecard
  - patient bill advocate
  - clinical trial matcher
  - front-desk voice agent
- **Decision:** A prior auth documentation assistant, with HealthGuard as its eval and safety layer.
- **Rationale:** Regulatory tailwind (CMS-0057-F), maps one layer per course module, and makes an auditable-AI story that is hard to dismiss. The space is crowded as a venture, so it's positioned as a portfolio and thesis piece.

## D-002: Wedge: lumbar spine MRI only
- **Status:** Superseded by D-015. HK wants a varied dataset across conditions so the product generalizes. Lumbar spine MRI stays as the first, reference service line.
- **Options:**
  - lumbar spine MRI
  - knee replacement / arthroscopy
  - sleep studies
- **Recommendation:** Lumbar spine MRI. See rationale below.
- **Rationale:**
  - high-volume imaging prior auth
  - criteria are public and documentation-based (conservative therapy duration, neurological deficits, red-flag exceptions)
  - criteria don't require interpreting images
  - the red-flag bypass is a natural test of the rules engine
  - easy to demo in 90 seconds
- **Known risk:** Radiology benefit managers already automate parts of this.

## D-003: Repo stays private until go-public decision
- **Status:** Accepted, by HK.
- **Decision:** Private repo; built as if public (no secrets in history, synthetic data only, no employer or client references), so flipping to public needs no cleanup.

## D-004: Build-in-public posts drafted privately
- **Status:** Accepted, by HK.
- **Original decision:** Substack drafts live in `docs/weekly/` and are published when HK decides.
- **Amendment, 2026-11-20:** The user wants an ongoing record of progress, learnings, experiments, failures, insights and technical discoveries, with LinkedIn drafts ready to discuss and share when time permits.
- **Options:** Keep the original Substack-led weekly notes; retain the material only in chat; or maintain a dated repository journal and a LinkedIn draft backlog.
- **Decision:** Keep `docs/build-in-public/journal.md` and drafts in `docs/build-in-public/posts/`. Update the record after meaningful work and refresh the next draft when relevant evidence changes. Weekly milestone notes remain course evidence. LinkedIn is the current priority; longer blog posts are optional. There is no weekly publication commitment or automatic publishing.
- **Rationale:** Capturing work as it happens preserves specific lessons without making publication cadence a prerequisite. Posts may be shared while the repository stays private; opening the repository remains a separate decision.

## D-005: Privacy by design, enforced in code
- **Status:** Accepted. See [ADR 0001](docs/decisions/0001-privacy-by-design.md).
- **Decision:**
  - synthetic-only data gate
  - single LLM egress gateway
  - pointers-only, tamper-evident audit log
  - citations required by the type system
  - secret scanning in pre-commit and CI

## D-006: Thin skeleton
- **Status:** Accepted. See [ADR 0002](docs/decisions/0002-thin-skeleton-defer-frameworks.md).
- **Decision:** Build only the cross-cutting core now. Pipeline modules and LangGraph arrive in the course week that teaches them.

## D-007: Egress policy: redact and mask by default
- **Status:** Accepted, by HK. Claude had recommended block; HK chose redact to keep runs moving.
- **Question:** When text about to be sent to a model looks like it contains a patient identifier, should the system refuse the call or mask the identifier and continue?
- **Options:**
  - **Block (current default):** the call fails loudly and is logged. Safest; forces identifiers to be stripped at intake. Cost: false positives stop the pipeline until the pattern or intake is fixed.
  - **Redact:** identifiers are replaced with `[REDACTED:KIND]` and the call proceeds. Keeps things moving. Cost: anything the pattern misses passes silently, and teams stop fixing the root cause.
- **Decision:** Redact by default. Block remains available as a stricter setting (`PA_EGRESS_POLICY=block`).
- **Implementation:** `egress_policy` defaults to `redact`; every redaction is recorded in the audit log (`redacted_kinds`), never the values. Tests cover both modes.
- **Guardrail on the tradeoff:** a non-zero redaction count means intake let identifiers through. HealthGuard will report it as a metric, and it is treated as a defect to fix at intake.

## D-008: Zero-data-retention model providers only
- **Status:** Accepted, by HK.
- **Decision:** Route model calls only to providers with no data collection and zero data retention.
- **Implementation:** The OpenRouter provider sends `provider: {"data_collection": "deny", "zdr": true}` on every request (test: `tests/test_openrouter_provider.py`). If no compliant endpoint serves a model, the call fails rather than falling back. Also enable ZDR in the OpenRouter account privacy settings.
- **Tradeoff accepted:** fewer model choices and possibly higher cost.

## D-009: Traces: hosted tool, with identifiers masked
- **Status:** Accepted, by HK. Specific tool chosen once partner credits are known (week 3, when tracing is wired in).
- **Question:** Agent traces record every step of a run (prompts, outputs, tool calls, latency, cost). They are essential for debugging and the week 4 evals, but they contain prompt text, so wherever they're stored becomes another place data goes.
- **Options:**
  - **Hosted** (e.g., Langfuse Cloud, LangSmith, Arize, Braintrust): fastest, uses credits, best UI. A third party stores trace content.
  - **Self-hosted Langfuse** (Docker): data stays on our machine. More setup; only available while it's running.
  - **Hosted, masked:** identifiers masked before traces leave. Keeps most debugging value.
- **Decision:** Hosted, with identifiers masked before traces leave (same redaction as the gateway). A real deployment would self-host or require a BAA.
- **Cost note:** both options are usually free at this scale (hosted free tiers or credits; self-hosting costs setup time, not money). Hosted wins on speed and time.

## D-010: Error asymmetry: prefer "insufficient evidence"
- **Status:** Accepted and reconfirmed, by HK.
- **Decision:** When the system is unsure, it says "insufficient evidence", never "met." A false "met" means a likely denial and delayed care. A false "insufficient" costs a coordinator a few minutes, which the gap finder minimizes by saying exactly what's missing.
- **Technical translation:**

  | Layer | How the decision is embedded | Status |
  |---|---|---|
  | Domain model | `met`/`not_met` require evidence or fail validation; `insufficient_evidence` is the fallback | Built |
  | Grounding | A quote not found verbatim in the note downgrades `met` → `insufficient_evidence` | Week 2 |
  | Extraction prompt | Return "insufficient" when the chart doesn't state a fact explicitly; never infer from absence | Week 1–2 |
  | Rules engine | `met` only if every required fact is present and grounded; any gap → `insufficient`; `not_met` only on explicit contrary evidence | Week 2 |
  | Confidence threshold | Extraction below a configurable threshold → `insufficient` | Week 2 |
  | Evals and CI | **False-met rate** is the primary metric and gates CI; **false-insufficient rate** is tracked as coordinator burden | Week 4 |
  | UX | Every `insufficient` shows the gap finder's "what's missing" list | Week 3 |

## D-011: Per-contributor API keys; solo or group
- **Status:** Accepted, by HK. Whether this becomes the group project is still open.
- **Decision:** The build works for one person or many. Each contributor uses their own keys in their own `.env`; no shared keys in the repo, CI or chat. Tests and CI need no keys at all.

## D-012: Repo renamed to PriorAuth-CoPilot
- **Status:** Accepted, by HK. GitHub redirects the old name.

## D-013: Protect the `main` branch
- **Status:** Open.
- **Question:** Require pull requests and passing CI before anything lands on `main`, and block force-pushes and deletion?
- **Constraint:** GitHub's free plan doesn't offer branch protection on private repos. Options:
  - upgrade to GitHub Pro
  - rely on the PR habit plus CI until going public (protection is free on public repos)

## D-014: Arena kept out of the data path
- **Status:** Proposed.
- **Decision:** Arena (a public comparison platform) is used only for model shortlisting with illustrative prompts, never with project data. Model comparisons on our cases run through OpenRouter and HealthGuard.

## D-015: Multi-service-line portfolio instead of a single wedge
- **Status:** Accepted, by HK (direction and the 4-service-line lineup, option B of three).
- **Question:** One service line is easy to demo but proves little about generalization. Which conditions, and how many?
- **Principle:** Choose service lines that stress different **rule shapes**, not just different body parts. Policies are data the engine reads, so adding a service line means adding a policy and cases, not new code.
- **Options considered:**
  - A: imaging only (3)
  - **B: cross-category (4), chosen**
  - C: breadth (6+), too thin for 6 weeks
- **Lineup (4 service lines, about 25 golden cases each):**

  | Service line | Category | Rule shapes it tests |
  |---|---|---|
  | Lumbar spine MRI (reference) | Advanced imaging | Duration threshold (weeks of conservative therapy); either/or red-flag bypass |
  | Total knee arthroplasty | Elective surgery | Evidence spread across many documents; imaging findings; failed treatments listed over months |
  | Polysomnography (sleep study) | Diagnostic test | Numeric thresholds from questionnaires; home vs in-lab test, depending on conditions |
  | Bariatric surgery | Elective surgery | Many combined criteria (BMI threshold plus comorbidities); time windows (supervised diet program); required evaluations |

- **Variety beyond conditions:**
  - the same service line under two payers' criteria
  - messy documentation styles (fax and OCR noise, copy-paste notes)
  - adversarial notes
  - varied demographics
- **Excluded:** prescription drug prior auth runs on different rails, and the CMS rule's API requirements exclude drugs.
- **Sequencing:** lumbar MRI end to end in weeks 1–2, then one new service line per week as the policy compiler matures.
- **New metric:** time and effort to onboard a new service line. That is the product's real scalability claim.

## D-016: Cumulative course milestones with a functional UI from Week 2
- **Status:** Direction accepted by the user on 2026-11-20: sequence the work so each milestone builds on the previous one and include a UI. The detailed build sequence below is the implementation plan; application development and course submissions have not been completed. Streamlit remains the recommended UI technology, not a user-mandated framework.
- **Question:** Can the existing product satisfy the Week 2 RAG and Week 3 agent projects while keeping certificate completion manageable?
- **Evidence:** Both supplied October 2026 handouts explicitly allow an original use case. Week 2 requires ingestion, chunking, embeddings, storage, retrieval and cited answers; its Enterprise Policy Q&A example includes a 15-question evaluation report. Week 3 emphasizes tool use, state, control flow, failure recovery and human handoff. Both request project documentation, a demo of at most five minutes and GitHub assets. The user confirmed that late submission is approved.
- **Options:**
  - Build two unrelated course examples.
  - Extend PriorAuth in two separately demonstrable increments, recommended.
  - Implement the full four-service-line roadmap before submitting, which adds work beyond these assignments.
- **Recommendation:** Week 2 is payer-policy Q&A over a small versioned public-policy corpus, with citations, an unsupported-question path and a 15-question retrieval/faithfulness report. Week 3 reuses retrieval within a stateful case-review workflow that loads synthetic cases, extracts cited evidence, checks reviewed policy rules, identifies documentation gaps and presents a draft for human approval. Start with lumbar MRI; retain the four-service-line direction from D-015 as later expansion through policy and case data.
- **Scope:** Prefer the Week 3 original-use-case route with one orchestrator and bounded tools. Adapting the named multi-agent deal-review example is an alternative, but its specific deliverable calls for three or more specialized agents. FHIR/MCP, voice outreach, appeals and the full HealthGuard package are outside the proposed certificate milestone; small assignment-specific evaluations are included now.
- **Guardrails:** Keep all model operations, including embeddings when added, behind LLMGateway. Use public policy text for the retrieval corpus and synthetic cases through load_case. Preserve deterministic criterion checks, source validation, local case state and pointers-only logs/traces. Human review precedes packet export or any submission action; there is no automatic payer submission.
- **Rationale:** The Week 2 artifact becomes a reusable Week 3 tool, while separate docs, demo recordings and reproducible milestones make each assignment independently assessable. Repair the audit and citation gaps recorded in LESSONS.md before extending the workflow. Final grading remains with the course reviewers.

### Build sequence

Each milestone extends the same application and retains the previous milestone's behavior. Add modules and screens only as their working functionality is implemented, consistent with ADR 0002.

| Order | Milestone | Working UI | Shared capability added or reused | Completion evidence |
|---|---|---|---|---|
| 0 | Repair the existing foundation | No new screen required for this prerequisite | Fix the documented audit validation, blank evidence and provider-failure audit gaps without bypassing the gateway | Focused regression tests and the existing offline suite pass |
| 1 | Week 2 first usable policy search | Policy Explorer with payer/service selection, question input, answer area and a source viewer | Versioned public-policy ingestion, chunking, embeddings through the gateway, retrieval, typed answers and citations | A question works end to end in the UI; the displayed citation opens the exact supporting passage; unsupported questions have a visible fallback |
| 2 | Week 2 submission milestone | Extend the same Policy Explorer with clear loading, empty, ambiguous and error states | Improve the same retrieval functions using the 15-question evaluation; retain the dataset, expected sources and grader outputs for later regression checks | Evaluation report, reproducible launch instructions, project documentation and a demo of at most five minutes; record the submission's code revision |
| 3 | Week 3 case review | Add Case Review to the same navigation: synthetic-case picker, progress, criterion/evidence table and missing-documentation list | Reuse the policy index, retriever, source viewer, gateway and domain models; add evidence extraction, grounding, deterministic checks against reviewed policy rules and LangGraph orchestration | Existing Week 2 evaluation still runs; sufficient and insufficient documentation take distinct paths; tool failures recover within a bound or escalate visibly |
| 4 | Week 3 review and export | Add a review screen with draft preview, request-revision/reject controls, explicit approval and export | Add durable local workflow state and approval tied to the exact draft revision; changed evidence, policy or draft invalidates approval | A paused case resumes after refresh/restart; rejection prevents export; approved export does not submit to a payer; documentation and a demo of at most five minutes record the final milestone |
| 5 | Later product expansion | Add service choices and evaluation views as their capabilities arrive | Additional services use policies and synthetic cases; HealthGuard reuses earlier evaluation fixtures and checks | New services need no condition-specific workflow; earlier policy Q&A and case-review checks remain regression coverage |

### Reuse boundaries

- **UI:** Render inputs, structured outputs, source passages and review actions. Keep retrieval, prompts, model calls and criterion logic out of page code. Week 2's Policy Explorer remains available when Week 3 screens arrive.
- **Application functions:** Expose typed operations for policy search and answers in Week 2. Add case-review operations in Week 3. The UI and LangGraph call these same functions; graph nodes coordinate the work rather than duplicate it. No separate HTTP API is required for the initial Python UI.
- **Sources and citations:** Establish stable policy/version/chunk identifiers and source locators with the first retrieval feature. Reuse the same citation representation and source viewer for answers and case review. Chart evidence retains note references and grounding checks. A retrieved answer is not itself an executable policy rule: case evaluation uses reviewed rules with explicit policy provenance.
- **Workflow state:** UI session state holds temporary selections. Durable case/run state belongs to the backend when pause/resume is introduced. Use a local store, keep logs and traces pointers-only, and require approval for the current draft revision before export. UI reruns must not repeat model calls or export actions unintentionally.
- **Regression evidence:** Keep Week 2's questions, expected citations and measured results runnable after adding Week 3. Version submitted milestones in the same repository instead of creating separate implementations. Data/schema changes may need migrations; the design minimizes rework without promising that all future changes are free.

### UI technology recommendation

- **Recommended:** Streamlit for both certificate milestones, with one navigation shell and shared source/evidence components. It fits the existing Python stack and supports adding pages to the same application. Keep domain logic independent of Streamlit from the first feature.
- **Alternative:** A React frontend with a Python HTTP API gives more custom interaction and visual control, with additional frontend and integration work before the first usable milestone. Consider this only if that degree of UI customization becomes a requirement.
- **References:** [Streamlit multipage applications](https://docs.streamlit.io/develop/concepts/multipage-apps/page-and-navigation) and [session state](https://docs.streamlit.io/develop/concepts/architecture/session-state). Local UI development introduces no hosted service; any later hosting or external service still requires the vendor-data review specified in AGENTS.md.

## D-017: Provider-office persona and initial customer profile
- **Status:** Proposed refinement. The provider-office orientation is already established in project context; the narrower segment and buyer roles below are hypotheses offered in response to the user's persona/ICP question, not validated market findings.
- **Question:** Who uses the application, which organization is the initial customer, and who would buy it?
- **Options:** An independent specialty practice's authorization team; a revenue-cycle/authorization service working for practices; or an insurer's utilization-management team.
- **Recommendation:** Start with an independent US outpatient orthopedic/spine practice that owns authorization preparation for ordered lumbar MRI, has named authorization staff, works across multiple payer policies, and has unresolved manual documentation work. Keep the broader four-service-line roadmap from D-015. An outsourced provider-side service is a later segment; insurer decisioning is outside the current scope.
- **Roles:** The daily user is a prior authorization coordinator. A team lead or revenue-cycle manager is a likely champion. The practice administrator/owner or revenue-cycle/operations director is a buyer hypothesis depending on the organization. Clinical staff clarify records when needed; the payer makes the authorization decision.
- **User job:** Prepare a complete, traceable request by finding applicable requirements, matching existing chart evidence, identifying documentation gaps and presenting a draft for human review. Do not generate clinical recommendations or manufacture supporting documentation.
- **UI consequence:** Policy Explorer and Case Review are provider-office tools. Display documentation readiness, not predicted insurer approval. Use "Approve draft for export" for staff approval and distinguish it from coverage authorization. Case review must show both policy and chart evidence.
- **Qualification:** Authorization ownership, recurring manual work, multiple payer requirements, a reachable budget owner and feasible adoption matter more than a specific practice-size cutoff. The existing non-Epic assumption is an integration starting point, not proof of demand. Production integrations and real patient data remain outside this synthetic prototype.
- **Rationale and evidence:** The initial user is already named in `docs/project-context.md`; lumbar MRI is the reference service in D-015 and D-016. [The AMA's 2025 survey release](https://www.ama-assn.org/press-center/ama-press-releases/ama-survey-prior-authorization-reform-pledge-falls-short-physicians) reports physician/staff burden and dedicated authorization staff, supporting the general workflow problem. It does not establish demand, buyer identity or willingness to pay in this specific segment.
- **Validation needed:** Interview coordinators and practice managers about workflow ownership, documentation rework, existing tools, budget authority and adoption constraints. Measure preparation time, rework and evidence quality in later testing; do not claim savings or approval-rate gains before measuring them.

## D-018: Local, excerpt-first Policy Explorer baseline
- **Options:** Start with a hosted vector store and model-generated answers, build a custom UI, or ship a local Streamlit UI with a small vector index and selectable excerpts.
- **Choice:** Start with the local Streamlit UI and a versioned set of paraphrased sections from Noridian LCD L34220. Use hashed lexical vectors through the gateway and keep the index in memory. The default returns retrieved excerpts. Optional OpenRouter mode can select from retrieved passage IDs using the existing routing controls. The app supplies the answer text and citation from the corpus.
- **Rationale:** A repeatable offline baseline makes it possible to test which paragraph the coordinator sees before comparing semantic retrieval or adding hosting. A single jurisdiction and stable passage IDs keep the first test tractable. Lexical matching and the current excerpt scope can miss relevant paraphrases or return an incomplete match.
- **Foundation repair:** Audit writes accept short pointer tokens, counts and flat lists of pointer strings. Reject nested payloads and invalid event names, leave a pointer-only event on provider failure, and reject blank evidence both at validation and grounding. Existing audit entries retain their original hash format. Serializing writes within one process supports this local UI.
- **Evidence:** [Week 2 prototype notes](docs/weekly/week-2.md) record the initial question set, observed misses, and remaining validation.

## D-019: Use preset questions for coordinator policy checks

- **Options:** Keep free text, send fixed prompts to the model, or map fixed questions directly to reviewed policy passages.
- **Initial choice:** Show six curated documentation questions for the selected policy revision, with direct mappings to reviewed passages. D-020 replaces direct mappings with retrieval and generation while keeping the six questions. Authorization applicability is a separate member-plan check.
- **Rationale:** A fixed question with a fixed source does not need inference. Repeatable source mappings remove routing errors and model usage from this screen. A small menu trades coverage of unusual questions for consistency and requires review whenever a policy revision changes.
- **Course impact:** Keep the earlier free-text retrieval implementation and tests as a separate engineering and assessment path. Preset lookup alone does not demonstrate the Week 2 retrieval requirement from D-016.
- **Evidence:** [Provider workflow research and preset scope](docs/weekly/week-2.md#coordinator-policy-checks).

## D-020: Use LangChain for the Week 2 preset RAG pipeline

- **Options:** Keep direct preset lookups, keep the custom Python retriever and prompt, or use LangChain's core indexing and prompt components.
- **Choice:** Use `langchain-core` for its `Document`, `Embeddings`, `InMemoryVectorStore` and `ChatPromptTemplate` interfaces. Each preset supplies a query. LangChain ranks the selected policy's passages, and the existing gateway gives the configured model up to three retrieved passages for a cited extractive answer. Offline mode displays retrieved passages.
- **Rationale:** One policy already has distinct sections worth retrieving separately. The shared interfaces satisfy the requested course track and let the team replace embeddings or storage while retaining the app and tests. The small corpus fits in memory. Keep stateful orchestration for Week 3 under D-016.
- **Privacy:** The existing gateway owns embeddings and model calls. This feature uses no hosted vector store or tracing setup. The model receives general policy questions and public policy excerpts only.

## D-021: Add Aetna and the four roadmap services to Policy Explorer

- **Options:** Add a second MRI source first, build a broad payer catalog, or cover the four planned services with one additional payer to test reuse.
- **Choice:** Add four starter Aetna bulletins alongside the Noridian LCD. Select the service first and show the payers that have a source. Within the selection, use the same preset and retrieval pipeline for every service. Keep each index and UI answer scoped by payer, service, policy ID and revision marker.
- **Rationale:** The second lumbar MRI policy demonstrates how documentation criteria vary by payer. Three additional services test whether adding a service is a data change. Curated paraphrases establish bounded demo coverage and preserve a link to the authoritative policy. Aetna’s date label reflects its published last review date.
- **Evaluation:** Keep the original 15-question baseline pinned to Noridian. Verify the new preset retrieval separately before extending the live and human-graded evaluation across policies.

## D-022: Balance the Week 2 evaluation across all five policies

- **Options:** Keep the Medicare-only evaluation as the default, expand the question count, or retain 15 questions and divide them evenly among the five indexed sources.
- **Choice:** Use two answerable questions and one unsupported question for each pinned policy. Ask the same lumbar imaging question separately under Noridian and Aetna. Report passage coverage, unsupported results and source scope separately. Archive the original Noridian dataset and report.
- **Rationale:** The same number of questions exercises service changes and payer selection without hiding failures in the overall score. Pinning dates and expected sections makes the result reproducible. Three questions per policy provide a smoke test, with live answer relevance and completeness still requiring human grading.

## D-023: Retrieve across compound clauses and score model abstention separately

- **Options:** Increase the number of passages everywhere, use a model to decompose the query, or use local searches for the whole question and explicit follow-up clauses.
- **Choice:** Preserve the leading whole-question result and make room for the leading results of separate question clauses, with the existing three-passage cap. Add search aliases where indexed policy concepts were missing from the matched terms. Track explicit model abstention, rejected output and absence of a model call separately.
- **Rationale:** Long queries can dilute the score for a second relevant passage. Local clause searches increase coverage without another inference call. Rejected outputs protect the UI but do not establish deliberate abstention.
- **Evidence:** Compare the [pre-fix report](evals/week2_pre_compound_fix_offline_baseline.md) and the [rerun](evals/week2_offline_baseline.md). The five-policy question set was held fixed and used to tune retrieval, so the rerun is regression evidence.

## D-024: Map short model-selected sentence IDs to policy citations

- **Options:** Keep asking the model to copy source IDs and text, relax validation, or have the model return short IDs that the app resolves locally.
- **Choice:** Give each complete retrieved sentence a short ID for the current request. The model returns only those IDs or an empty list. The app assembles the answer from the original corpus and rejects any ID outside the supplied set.
- **Rationale:** The first funded run rejected four outputs, and follow-up demo checks confirmed invalid source references in two responses. Keeping text and citation assembly in the app preserves grounding and avoids making the model transcribe policy IDs or source text.
- **Evidence:** [Initial funded run](evals/week2_live_initial_report.md) and [live rerun](evals/week2_live_report.md). The question set and model remain fixed for comparison.

