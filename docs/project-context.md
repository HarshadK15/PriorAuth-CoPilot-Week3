# Project Context: PriorAuth Copilot + HealthGuard

Knowledge file for Claude. Read this before every working session. Last updated: Oct 4, 2026.

**Source-of-truth order:** `DECISIONS.md` (what was decided) > `AGENTS.md` (how code is built) > this file (why, and the plan). If they conflict, the higher one wins.

This file holds project context only. The owner's personal goals are kept outside the repo.

---

## 1. Why this project exists

The project is built to demonstrate three things:

1. **Product judgment:** the right problem, scoped, with tradeoffs made and documented.
2. **Builder credibility:** a working agentic system, not a slide about one.
3. **Leadership:** a 10-person group build led to a Demo Day deliverable.

**Success criteria by Dec 2026:**
- Public GitHub repo with working demo, eval scorecard, and product docs
- 4 to 6 Substack posts documenting the build
- 3-minute demo video
- Clear personal role statement for the group build
- 5+ discovery conversations with prior auth coordinators or RCM leaders

---

## 2. Course context

- **Course:** Mastering Agentic AI (The Gen Academy, Maven), instructors Aishwarya Srinivasan and Arvind Narayanamurthy. Arvind founded Eikos Health (agentic scheduling for clinics), so he is the healthcare sparring partner. Do not build a scheduling product.
- **Dates:** Oct 3 to Nov 12, 2026. Two 3-hour live sessions per week plus office hours.
- **Structure:**
  - Weekly individual projects, weeks 1 to 5
  - Learning-buddy groups of 10 from week 3
  - Group build from week 4
  - Demo Day (group project, prizes) in week 6
- **Partner credits:** TBD. HK will confirm which tools the cohort gets. Prefer credited tools when they fit the need; credits are a tiebreaker, not the decision driver.

| Week | Course topic | Individual project | HealthGuard thread |
|---|---|---|---|
| 1 | Gen AI building blocks | Chart note to structured criteria output; cost and latency budget | Repo skeleton, case taxonomy |
| 2 | Context engineering, RAG, RAG evals | Payer policy retrieval plus policy-to-rules compiler | Retrieval-accuracy eval |
| 3 | Agentic patterns, tool use, memory, orchestration | LangGraph pipeline, FHIR MCP server, human approval step | Tracing in every step |
| 4 | Evals, observability, monitoring | Error analysis | Golden set, automated graders, dashboards. **Group build starts.** |
| 5 | Fine-tuning and post-training | Denial-reason classifier (LoRA) | Fine-tuned vs base model comparison |
| 6 | Security, safety, production readiness | Hardening | Red-team suite, guardrails. **Demo Day.** Feature freeze end of week 5. |

---

## 3. The product

### Problem
Prior authorization is one of healthcare's costliest admin bottlenecks. Coordinators manually match charts to payer policies, chase missing documentation, and write appeals. CMS-0057-F has applied 7-day standard and 72-hour expedited decision timelines and specific denial reasons since Jan 1, 2026. Payer FHIR prior auth APIs are due Jan 1, 2027.

### User
Prior auth coordinator at an independent specialty practice on a non-Epic EHR (athenahealth, ModMed, eClinicalWorks). Epic is building prior auth tools natively, so large Epic health systems are out of scope.

### Service lines (D-015)
Four service lines chosen to stress different **rule shapes**, about 25 golden cases each:

| Service line | Rule shapes it tests |
|---|---|
| Lumbar spine MRI (reference, built first) | Duration threshold (weeks of conservative therapy); either/or red-flag bypass |
| Total knee arthroplasty | Evidence spread across months of records; imaging findings; failed treatments |
| Polysomnography (sleep study) | Numeric questionnaire thresholds; home vs in-lab conditions |
| Bariatric surgery | Many combined criteria (BMI plus comorbidities); time windows; required evaluations |

Service lines are **data** (a compiled policy plus cases), never per-condition code. Excluded: prescription drug prior auth. Sequencing: lumbar MRI end to end in weeks 1–2, then one new line per week. Product metric: time to onboard a new service line.

### Pipeline (PriorAuth Copilot)
1. **Intake:** MCP server pulls the patient record from a HAPI FHIR sandbox loaded with Synthea patients.
2. **Policy-to-rules compiler:** converts payer policy (CMS coverage rules plus public commercial policies) into an explicit structured rule set.
3. **Criteria evaluator:** the LLM extracts evidence and a deterministic rules engine decides each criterion: met / not met / insufficient evidence. Every decision cites a chart sentence and a policy clause.
4. **Gap finder:** lists missing documentation before submission.
5. **Patient outreach (stretch):** a voice or text agent asks the patient for missing items.
6. **Packet assembler:** letter of medical necessity plus a structured request, loosely modeled on the HL7 Da Vinci CRD / DTR / PAS standards.
7. **Human approval step:** never auto-submits.
8. **Denial analyzer and appeal drafter.**

### Design principles
- **Assist, don't decide.** Checks documentation against payer rules; never recommends clinical care.
- **Every claim is cited.** A "met" without chart evidence is a defect.
- **When unsure, say "insufficient evidence" (D-010).** A false "met" risks a denial; a false "insufficient" costs a coordinator minutes. False-met rate is the primary metric and gates CI.
- **Synthetic data only.** No real patient information anywhere in the repo or posts.
- **Privacy is a pillar, enforced in code (D-005, D-007, D-008).**
  - one egress gateway masks identifiers and audits every redaction
  - zero-data-retention model providers only
  - audit log holds pointers, never chart text
  - synthetic-only data gate
- **Auditability over cleverness.** Prefer deterministic rules where possible.

### HealthGuard (eval and safety layer, publishable on its own)
- **Golden dataset:** about 100 synthetic cases.

  | Case type | Count |
  |---|---|
  | Clean approvals | 40 |
  | Missing documentation | 30 |
  | Edge cases | 20 |
  | Adversarial | 10 |

  HK hand-labels the first 30.
- **Graders:**
  - Deterministic checks: cited text exists; rule IDs are valid.
  - Model-as-judge rubrics: grounding, policy faithfulness, no clinical advice.
- **Red-team suite:**
  - patient-data leakage
  - hidden instructions planted in chart notes or faxes
  - invented policy citations
  - scope creep into treatment advice
- **Guardrails:** identifier redaction (Presidio), citation checker, output validators, CI regression gate.
- **Positioning:** a developer kit for teams shipping healthcare admin agents. It complements Stanford's HealthAdminBench (a benchmark and leaderboard, where the best agent completed only 36.3% of tasks end to end) rather than competing with it.

### Metrics to report
- **false-met rate (primary, gates CI)**
- false-insufficient rate (coordinator burden)
- redaction count (intake leakage; target zero)
- accuracy per criterion
- correct use of "insufficient evidence"
- packet completeness
- minutes saved per case (estimated)
- cost per case
- latency per case
- red-team pass rate

---

## 4. Market landscape (as of Oct 2026)

- **EHR-native:** Epic (Penny revenue cycle AI; Coverage Requirements Discovery API live Aug 2026 with UnitedHealthcare and Aetna; Agent Factory).
- **Scaled platforms:** utilization-management vendors processing authorizations at national scale, plus Availity AuthAI, Waystar, Optum.
- **AI-native startups:** a crowded field of venture-backed prior auth automation companies (several Series A rounds in 2026), for example:

  | Company | Notes |
  |---|---|
  | Develop Health | $14.3M Series A |
  | Anterior | — |
  | Myndshft | — |
  | Infinitus | Phone-call automation |
- **Eval landscape:**
  - Benchmarks: HealthBench (OpenAI), MedHELM and HealthAdminBench (Stanford)
  - General eval platforms: Braintrust, Arize, Galileo, Future AGI
  - Red-team tools: promptfoo, Giskard, Garak, PyRIT
- **Implication:** as a venture, the space is crowded. The project is positioned as a reference implementation and thesis piece, not a startup. The remaining white space is independent specialty practices on non-Epic EHRs.

---

## 5. Tech stack

**Built (on `main`):**
- Python 3.11+, `uv`, `pytest`, `ruff`
- Pydantic domain models
- LLM gateway (offline fake provider by default; OpenRouter with zero data retention)
- hash-chained audit log
- CI: tests, lint, gitleaks

**Candidates (finalize once partner credits are known):**

| Layer | Default candidate | Alternatives | Credits? |
|---|---|---|---|
| Model access | OpenRouter (built) | direct provider APIs | Yes |
| Model shortlisting | Arena (illustrative prompts only, never project data) | n/a | Yes |
| Fine-tuning, datasets, demo hosting | Hugging Face | Fireworks | Yes |
| Orchestration | LangGraph | Pydantic AI, CrewAI | n/a |
| Tool protocol | MCP (FHIR server) | n/a | n/a |
| EHR sandbox | HAPI FHIR + Synthea | n/a | free |
| Vector DB | Pinecone | Qdrant, Chroma | TBD |
| Memory (outreach) | Mem0 | Zep, Letta | TBD |
| Voice (stretch) | ElevenLabs | n/a | TBD |
| Observability | Hosted tool with identifiers masked (D-009) | Langfuse Cloud, LangSmith, Arize | TBD |
| Evals | Braintrust or promptfoo | DeepEval | TBD |
| Red team / guardrails | promptfoo, Presidio | Lakera | TBD |
| UI | Streamlit or Lovable front end | n/a | TBD |

---

## 6. GitHub repo

**Repo:** github.com/HarshadK15/PriorAuth-CoPilot (private). HealthGuard becomes a top-level package in week 4; split into its own repo after the course.

**Structure (target end state; the current layout is in AGENTS.md, and modules arrive in the week that needs them):**
```
priorauth-copilot/
├── README.md                # exec one-pager: problem, demo, architecture, scorecard
├── LESSONS.md               # running lessons-learned log
├── docs/
│   ├── prd.md               # product requirements
│   ├── gtm-memo.md          # market and go-to-market thesis
│   ├── discovery/           # interview notes (anonymized)
│   ├── decisions/           # ADRs: one file per significant decision
│   └── weekly/              # week-N.md build notes, source for Substack
├── src/
│   ├── intake/              # FHIR MCP server
│   ├── policy/              # retrieval + rules compiler
│   ├── agent/               # LangGraph pipeline
│   ├── packet/              # letter + structured request
│   └── outreach/            # stretch: patient voice/text agent
├── healthguard/
│   ├── datasets/            # golden cases (synthetic)
│   ├── graders/
│   ├── redteam/
│   └── guardrails/
├── data/                    # synthetic patients, public policies
├── demo/                    # app + demo script
└── .github/workflows/       # CI: tests + eval regression gate
```

**Visibility:** **Private** until HK decides to go public. Group members are added as collaborators. Build as if it will be public: no secrets in history, no employer or client references, synthetic data only. Flipping to public then needs no cleanup.

**Go-public checklist:**
- Scan history for secrets (e.g., gitleaks)
- Remove any private discovery notes or names from `docs/discovery/`
- Get every contributor's OK
- Polish the README
- Release the Substack backlog

**Conventions:**
- MIT license (applies once public). Synthetic data only.
- `.env` is never committed.
- Every significant choice gets an ADR in `docs/decisions/`.
- CONTRIBUTORS.md records each group member's role. HK's role: product lead and integrator.
- Every change lands through a pull request with CI green. `main` protection waits for go-public (free plan limit, D-013).
- Each contributor uses their own API keys (D-011). The build works solo or as a group.

**LESSONS.md entry format:**
```
## YYYY-MM-DD: <short title>
- Context: what we were trying to do
- What happened: what broke or surprised us
- Lesson: what we'd do differently
- Product implication: what it means for a real customer
```

---

## 7. Build in public

**Substack cadence:** 6 posts total, roughly one every 1 to 2 weeks, drafted from `docs/weekly/`.

1. Why prior auth, and why I'm building in public (problem, wedge, course)
2. Turning payer policy into rules an AI can be audited against (weeks 1 to 2)
3. Agents, MCP, and the first time it broke (week 3)
4. How do you know an AI agent is right? Building HealthGuard (week 4)
5. Leading a 10-person build in 3 weeks (weeks 4 to 6)
6. Demo Day, results, and what I'd do as the PM of this product (week 6+)

**Voice:** PM and operator lens. Tradeoffs, decisions, numbers, what failed. Not a tutorial.

**Public guardrails:**
- Never name the owner's employer or its clients, or companies the project has no public relationship with.
- No patient data.
- No claims of clinical accuracy.

**Demo video:** 3 minutes.
1. Problem (20s)
2. Live walkthrough of one case (90s)
3. Eval scorecard and red-team results (40s)
4. What's next (30s)

Recorded by HK (Loom or Screen Studio). Claude writes the script and shot list.

---

## 8. Open decisions
Tracked in `DECISIONS.md`. Currently open:
- Partner credits and final tool choices (observability tool, fine-tune host)
- D-013: branch protection (Pro upgrade vs wait for go-public)
- Whether weekly individual projects allow our own topic (ask in office hours)
- Whether the group adopts this as the Demo Day project
- When to make the repo public
- Substack: real name vs pen name, timing of first post
- Which commercial payer policy per service line (respect terms of use)

## 9. Working agreement with Claude

- HK talks fast and expects judgment calls; Claude decides and flags assumptions at the end.
- Offer 2 to 3 variants on strategic or writing outputs.
- Consulting-grade language for docs and memos; plain, human voice for Substack.
- Push back when something is infeasible or off-strategy.
- End each working session by proposing a LESSONS.md entry and any new DECISIONS.md entries.
