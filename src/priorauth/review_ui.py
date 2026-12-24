"""Streamlit conversation for the synthetic chart review workflow."""

import re
from pathlib import Path
from typing import Literal

import streamlit as st

from priorauth import privacy
from priorauth.config import Settings
from priorauth.domain import CriterionDecision, CriterionStatus
from priorauth.llm import build_gateway
from priorauth.review import CaseReview, ReviewAction, ReviewPathway, ReviewState

Intent = Literal["review", "gaps", "evidence", "status", "draft", "decision", "other", "private"]
_QUESTIONS: dict[Intent, str] = {
    "review": "Review this chart",
    "gaps": "What's missing?",
    "evidence": "Show the evidence",
    "status": "Where are we in the review?",
    "draft": "Show the draft",
    "decision": "Make a staff decision",
    "other": "Other request",
    "private": "Message with identifying details",
}
_ALIASES: dict[str, Intent] = {
    "review this chart": "review",
    "review the chart": "review",
    "review this case": "review",
    "check this chart": "review",
    "start review": "review",
    "start a new review": "review",
    "what's missing": "gaps",
    "what is missing": "gaps",
    "show the gaps": "gaps",
    "what documentation is missing": "gaps",
    "what is missing from this chart": "gaps",
    "show the evidence": "evidence",
    "show evidence": "evidence",
    "what did you check": "evidence",
    "what evidence did you use": "evidence",
    "where are we in the review": "status",
    "review status": "status",
    "what's the status": "status",
    "why did it stop": "status",
    "show the draft": "draft",
    "show me the draft": "draft",
    "is the draft ready": "draft",
    "approve": "decision",
    "approve the draft": "decision",
    "approve for export": "decision",
    "request changes": "decision",
    "reject": "decision",
    "reject the draft": "decision",
}
_PHASE_MESSAGES = {
    "pending review": "The chart supports these criteria. The draft is ready for staff review.",
    "needs documentation": "I found documentation gaps to review before preparing a draft.",
    "blocked": "The review stopped before a draft could be prepared.",
    "approved": "Staff approved this draft for local export.",
    "revision requested": "Staff requested changes to the draft.",
    "rejected": "Staff rejected the draft.",
}
_REVIEW_ACTIONS: tuple[tuple[str, ReviewAction], ...] = (
    ("Approve for export", "approve"),
    ("Request changes", "request changes"),
    ("Reject", "reject"),
)


def _intent(message: str) -> Intent:
    if privacy.scan(message):
        return "private"
    text = " ".join(message.casefold().replace("’", "'").split()).rstrip("!.?")
    text = re.sub(r"^(?:(?:can|could|would) you |please )+", "", text)
    return _ALIASES.get(text.removesuffix(" please").rstrip(","), "other")


def _reply(
    intent: Intent,
    state: ReviewState,
    decisions: list[CriterionDecision],
    *,
    stale: bool,
) -> str:
    if intent == "private":
        return (
            "Please keep identifying details out of chat. I can work with the selected demo chart."
        )
    if intent == "other":
        return "I can review a demo chart, explain gaps, show evidence, or open the draft."
    if intent == "decision":
        if state.get("phase") == "pending review" and not stale:
            return "Use the staff review buttons below to record your decision."
        return "There is no draft awaiting a staff decision."
    if not state:
        return "Choose a synthetic chart in the sidebar and ask me to review it first."
    if stale:
        return "The chart or policy has changed since this review. Start a new review to continue."
    if intent == "gaps":
        if not decisions:
            return "The review did not complete the documentation checks."
        gaps = sum(decision.status != CriterionStatus.MET for decision in decisions)
        if gaps == 0:
            return "The chart supports every criterion checked for this pathway."
        return "Here’s what the chart is missing or where its evidence falls short."
    if intent == "evidence":
        if decisions:
            return "Here are the chart citations and policy clause used for this review."
        return "The review stopped before chart evidence was evaluated."
    if intent == "draft":
        if state["phase"] in {"pending review", "approved"}:
            return "The draft is below."
        return "A draft is unavailable for this review."
    return _PHASE_MESSAGES.get(state["phase"], "Check the saved review below.")


def _show_findings(
    pathway: ReviewPathway, decisions: list[CriterionDecision], *, gaps_only: bool = False
) -> None:
    rules = {rule.id: rule for rule in pathway.rules.criteria}
    for decision in decisions:
        if gaps_only and decision.status == CriterionStatus.MET:
            continue
        rule = rules[decision.rule_id]
        status = decision.status.value.replace("_", " ")
        st.markdown(f"**{rule.title}** · {status}")
        st.write(decision.rationale)
        st.caption(pathway.section_for(rule).locator)
        for evidence in decision.evidence:
            st.caption(f"{evidence.note_id}: {evidence.quote}")


def _show_evidence(
    pathway: ReviewPathway, decisions: list[CriterionDecision], *, expanded: bool = False
) -> None:
    with st.expander("Evidence and policy", expanded=expanded):
        _show_findings(pathway, decisions)
        st.markdown("**Payer policy**")
        for section in pathway.sections.values():
            st.caption(section.locator)
            st.write(section.text)
        st.markdown(f"[Open original policy]({pathway.document.source_url})")


def _show_staff_review(
    review: CaseReview, run_id: str, state: ReviewState, *, expanded: bool
) -> None:
    if state["phase"] not in {"pending review", "approved"}:
        return
    with st.chat_message("assistant"):
        if state["phase"] == "pending review":
            st.markdown("**Staff review**")
            with st.expander("Draft for review", expanded=expanded):
                st.code(review.draft(state), language="json")
            for column, (label, action) in zip(st.columns(3), _REVIEW_ACTIONS, strict=True):
                if column.button(
                    label, key=f"review:{run_id}:{state['draft_id']}:{action}", width="stretch"
                ):
                    review.decide(run_id, action, state["draft_id"])
                    st.rerun()
        else:
            with st.expander("Approved draft", expanded=expanded):
                draft = review.export(run_id)
                st.code(draft, language="json")
            st.download_button(
                "Download approved draft",
                draft,
                file_name=f"{state['case_id']}-draft.json",
                mime="application/json",
            )


def show_case_review() -> None:
    st.title("Case Review")
    try:
        settings = Settings()
        use_model = settings.llm_provider == "openrouter" and st.sidebar.checkbox(
            "Use OpenRouter for synthetic evidence",
            help="Send eligible sentences from the selected synthetic chart to OpenRouter.",
        )
        review = CaseReview(
            build_gateway(settings), Path("var/case-review.sqlite3"), use_model=use_model
        )
    except Exception:
        st.error("Case Review couldn't start. Check local configuration and policy files.")
        return

    run_id = st.query_params.get("review", "")
    state: ReviewState = {}
    if run_id:
        try:
            state = review.state(run_id)
        except Exception:
            state = {}
        if not state:
            st.info("This saved review is unavailable. Start a new review.")

    active_case = state.get("case_id", "")
    active_entry = review.cases.get(active_case)
    active_service = active_entry.pathway.document.service if active_entry else None
    services = sorted({entry.pathway.document.service for entry in review.cases.values()})
    service = st.sidebar.selectbox(
        "Service",
        services,
        index=services.index(active_service) if active_service in services else None,
        placeholder="Choose a service",
        key="review_service",
    )
    cases = [
        case_id
        for case_id, entry in review.cases.items()
        if entry.pathway.document.service == service
    ]
    case_id = st.sidebar.selectbox(
        "Synthetic chart",
        cases,
        index=cases.index(active_case) if active_case in cases else None,
        placeholder="Choose a demo chart",
        disabled=service is None,
        format_func=lambda selected: review.cases[selected].label,
        key=f"review_case:{service}",
    )
    simulate_retry = False
    if not review.use_model:
        st.sidebar.caption("Evidence matching runs locally.")
        with st.sidebar.expander("Demo controls"):
            simulate_retry = st.checkbox("Simulate one evidence-tool interruption")

    typed = st.chat_input("Ask about this case review", max_chars=160)
    intent: Intent | None = st.session_state.pop("review_chat_intent", None)
    if typed:
        intent = _intent(typed)
    if st.sidebar.button("Review selected chart", disabled=case_id is None):
        intent = "review"

    try:
        if intent == "review" and case_id:
            with st.spinner("Retrieving the policy and checking the chart…"):
                new_run = review.start(case_id, simulate_retry=simulate_retry)
                state = review.state(new_run)
            st.query_params["review"] = run_id = new_run
            intent = None

        if st.session_state.get("review_chat_run") != run_id:
            st.session_state.review_chat_run = run_id
            st.session_state.review_chat_turns = []

        decisions = review.decisions(state)
        stale = bool(state.get("findings") and not decisions)
        turns: list[tuple[Intent, str]] = st.session_state.review_chat_turns
        if intent:
            turns = [*turns[-9:], (intent, _reply(intent, state, decisions, stale=stale))]
            st.session_state.review_chat_turns = turns
        latest_intent = turns[-1][0] if turns else None

        entry = review.cases.get(state.get("case_id", ""))
        if entry is None and case_id is not None:
            entry = review.cases[case_id]
        pathway = entry.pathway if entry else None
        if pathway:
            st.caption(f"{pathway.document.payer} · {pathway.document.service}")
            st.caption(f"{pathway.rules.scope} · Selected documentation criteria")
        if state and entry and pathway:
            with st.chat_message("user"):
                st.write(f"Review this chart · {entry.label}")
            with st.chat_message("assistant"):
                if stale:
                    st.warning("The chart or policy changed. Start a new review to continue.")
                else:
                    st.write(_PHASE_MESSAGES.get(state["phase"], "Review loaded."))
                    if state.get("failure"):
                        st.caption(f"Reason: {state['failure']}.")
                    if state.get("attempts", 0) > 1:
                        if state.get("simulate_retry"):
                            outcome = "stopped" if state["phase"] == "blocked" else "succeeded"
                            st.caption(f"Simulated tool interruption · Retry {outcome}.")
                        else:
                            st.caption(f"Evidence tool attempts: {state['attempts']}")
                    if decisions and latest_intent != "evidence":
                        _show_evidence(pathway, decisions)
        else:
            with st.chat_message("assistant"):
                st.write(
                    "Choose a service and synthetic chart, then ask me to review it. "
                    "I’ll show what the chart documents for the selected payer criteria."
                )

        for index, (turn, reply) in enumerate(turns):
            with st.chat_message("user"):
                st.write(_QUESTIONS[turn])
            with st.chat_message("assistant"):
                st.write(reply)
                if index == len(turns) - 1 and pathway and decisions and not stale:
                    if turn == "evidence":
                        _show_evidence(pathway, decisions, expanded=True)
                    if turn == "gaps":
                        _show_findings(pathway, decisions, gaps_only=True)

        if state and not stale:
            _show_staff_review(review, run_id, state, expanded=latest_intent == "draft")
            if decisions:
                for column, follow_up in zip(st.columns(2), ("gaps", "evidence"), strict=True):
                    column.button(
                        _QUESTIONS[follow_up],
                        on_click=st.session_state.update,
                        kwargs={"review_chat_intent": follow_up},
                        width="stretch",
                    )
    except Exception:
        st.error("This review could not be loaded or continued. Start a new review.")
