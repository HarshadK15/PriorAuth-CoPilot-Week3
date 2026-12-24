import json
from pathlib import Path

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from priorauth.audit import AuditLog
from priorauth.config import Settings
from priorauth.domain import Case, ClinicalNote
from priorauth.llm import FakeProvider, LLMGateway
from priorauth.policy import PolicyAnswer, PolicyDocument
from priorauth.review import CaseReview, ReviewAction


def _review(tmp_path: Path, provider: FakeProvider | None = None) -> CaseReview:
    settings = Settings(_env_file=None, llm_provider="fake")
    gateway = LLMGateway(provider or FakeProvider(), settings, AuditLog(tmp_path / "audit.jsonl"))
    return CaseReview(gateway, tmp_path / "review.sqlite3", use_model=provider is not None)


def test_staff_approval_resumes_from_disk_and_unlocks_the_same_draft(tmp_path: Path) -> None:
    review = _review(tmp_path)
    run_id = review.start("review-ready")
    pending = review.state(run_id)
    assert pending["phase"] == "pending review"
    preview = review.draft(pending)
    assert b"Completed 8 weeks" not in review.database.read_bytes()
    with pytest.raises(ValueError, match="approval"):
        review.export(run_id)

    reopened = _review(tmp_path)
    with pytest.raises(ValueError, match="no longer pending"):
        reopened.decide(run_id, "approve", "different-draft")
    assert reopened.decide(run_id, "approve", pending["draft_id"])["phase"] == "approved"
    assert reopened.export(run_id) == preview
    assert all(item["evidence"] for item in json.loads(preview)["criteria"])


@pytest.mark.parametrize(
    ("action", "phase"), [("reject", "rejected"), ("request changes", "revision requested")]
)
def test_review_reject_or_request_changes_does_not_enable_export(
    tmp_path: Path, action: ReviewAction, phase: str
) -> None:
    review = _review(tmp_path)
    run_id = review.start("review-ready")
    assert review.decide(run_id, action, review.state(run_id)["draft_id"])["phase"] == phase
    with pytest.raises(ValueError, match="approval"):
        review.export(run_id)


@pytest.mark.parametrize(
    ("case_id", "expected"),
    [
        ("review-incomplete", ["met", "insufficient_evidence", "insufficient_evidence"]),
        ("review-short-trial", ["met", "met", "not_met"]),
        ("review-knee-missing-grade", ["met", "met", "met", "insufficient_evidence"]),
        ("review-knee-grade-two", ["met", "met", "met", "not_met"]),
        ("review-sleep-no-follow-up", ["met", "insufficient_evidence", "met"]),
        ("review-sleep-positive-portable", ["met", "met", "not_met"]),
        ("review-bariatric-missing-components", ["met", "met", "insufficient_evidence"]),
        ("review-bariatric-short-program", ["not_met", "met", "met"]),
    ],
)
def test_missing_and_contrary_chart_evidence_take_different_paths(
    tmp_path: Path, case_id: str, expected: list[str]
) -> None:
    review = _review(tmp_path)
    run_id = review.start(case_id)
    state = review.state(run_id)
    assert state["phase"] == "needs documentation"
    assert [decision.status for decision in review.decisions(state)] == expected
    assert "draft_id" not in state


@pytest.mark.parametrize(
    ("case_id", "policy", "presets"),
    [
        ("review-knee-ready", "AETNA-0660", ("function", "radiographs")),
        ("review-sleep-ready", "AETNA-0004", ("attended", "home-test")),
        ("review-bariatric-ready", "AETNA-0157", ("program", "program-components")),
    ],
)
def test_each_service_retrieves_its_own_sources_and_approves_its_exact_draft(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    case_id: str,
    policy: str,
    presets: tuple[str, ...],
) -> None:
    review = _review(tmp_path)
    retrieved: list[tuple[str, str]] = []
    answer_preset = review.explorer.answer_preset

    def record_source(document: PolicyDocument, preset: str) -> PolicyAnswer:
        retrieved.append((document.policy_id, preset))
        return answer_preset(document, preset)

    monkeypatch.setattr(review.explorer, "answer_preset", record_source)
    run_id = review.start(case_id)
    pending = review.state(run_id)
    assert retrieved == [(policy, preset) for preset in presets]
    assert pending["phase"] == "pending review"
    preview = review.draft(pending)
    data = json.loads(preview)
    assert data["policy"] == policy
    assert len({item["policy_section"] for item in data["criteria"]}) == len(presets)
    assert all(item["evidence"] for item in data["criteria"])
    with pytest.raises(ValueError, match="approval"):
        review.export(run_id)

    reopened = _review(tmp_path)
    reopened.decide(run_id, "approve", pending["draft_id"])
    assert reopened.export(run_id) == preview


def test_exam_distribution_must_match_the_note_and_changed_source_blocks_approval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    review = _review(tmp_path)
    original = review._case
    ready = review.start("review-ready")
    draft_id = review.state(ready)["draft_id"]

    def switched_side(case_id: str) -> Case:
        case = original(case_id)
        changed = ClinicalNote(
            note_id=case.notes[0].note_id,
            text=case.notes[0].text.replace(
                "the right L5 distribution", "the left L5 distribution"
            ),
        )
        return case.model_copy(update={"notes": [changed, *case.notes[1:]]})

    monkeypatch.setattr(review, "_case", switched_side)
    assert review.decide(ready, "approve", draft_id)["phase"] == "blocked"
    changed_state = review.state(review.start("review-ready"))
    assert changed_state["phase"] == "needs documentation"
    assert review.decisions(changed_state)[1].status == "insufficient_evidence"


@pytest.mark.parametrize("recovers", [True, False])
def test_evidence_tool_retry_is_bounded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, recovers: bool
) -> None:
    provider = FakeProvider(reply='{"sentence_ids": ["S1", "S2", "S3"]}')
    complete = provider.complete
    attempts = 0

    def flaky(messages, model):
        nonlocal attempts
        attempts += 1
        if attempts == 1 or not recovers:
            raise httpx.ConnectError("test transport interruption")
        return complete(messages, model)

    monkeypatch.setattr(provider, "complete", flaky)
    review = _review(tmp_path, provider)
    run_id = review.start("review-ready")
    state = review.state(run_id)
    assert attempts == state["attempts"] == 2
    assert state["phase"] == ("pending review" if recovers else "blocked")
    assert "test transport interruption" not in str(state)
    if not recovers:
        with pytest.raises(ValueError, match="approval"):
            review.export(run_id)


def test_review_chat_reopens_the_case_and_keeps_export_behind_staff_approval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PA_LLM_PROVIDER", "fake")
    app = AppTest.from_file(app_path)
    app.query_params["workspace"] = "case-review"
    app.run()
    app.sidebar.selectbox[0].set_value("Lumbar spine MRI").run()
    app.sidebar.selectbox[1].set_value("review-ready").run()
    app.chat_input[0].set_value("Can you review this chart?").run()
    run_id = app.query_params["review"]
    assert not app.exception
    assert any("ready for staff review" in message.value for message in app.markdown)
    assert not app.get("download_button")

    app.chat_input[0].set_value("Show the evidence").run()
    assert app.query_params["review"] == run_id
    assert any("Here are the chart citations" in message.value for message in app.markdown)
    app.chat_input[0].set_value("Approve the draft").run()
    assert not app.get("download_button")
    assert any("Use the staff review buttons" in message.value for message in app.markdown)

    app = AppTest.from_file(app_path)
    app.query_params["review"] = run_id
    app.run()
    assert app.sidebar.radio[0].value == "Case Review"
    assert app.sidebar.selectbox[0].value == "Lumbar spine MRI"
    assert app.sidebar.selectbox[1].value == "review-ready"
    assert not app.get("download_button")
    approve = next(button for button in app.button if button.label == "Approve for export")
    approve.click().run()
    assert not app.exception
    assert app.get("download_button")


def test_review_chat_scopes_follow_ups_and_does_not_retain_identifiers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PA_LLM_PROVIDER", "fake")
    app = AppTest.from_file(app_path)
    app.query_params["workspace"] = "case-review"
    app.run()
    app.chat_input[0].set_value("What's missing?").run()
    assert any("ask me to review it first" in message.value for message in app.markdown)

    app.sidebar.selectbox[0].set_value("Lumbar spine MRI").run()
    app.sidebar.selectbox[1].set_value("review-incomplete").run()
    app.chat_input[0].set_value("Review this chart").run()
    incomplete = app.query_params["review"]
    assert any("I found documentation gaps" in message.value for message in app.markdown)
    next(button for button in app.button if button.label == "What's missing?").click().run()
    assert app.query_params["review"] == incomplete
    assert any("where its evidence falls short" in message.value for message in app.markdown)

    identifier = "MRN: 123456"
    app.chat_input[0].set_value(identifier).run()
    assert any("keep identifying details out of chat" in message.value for message in app.markdown)
    assert all(identifier not in str(message.value) for message in app.markdown)
    assert identifier not in str(app.session_state["review_chat_turns"])

    app.sidebar.selectbox[0].set_value("Polysomnography (sleep study)").run()
    assert app.sidebar.selectbox[1].value is None
    app.sidebar.selectbox[1].set_value("review-sleep-ready").run()
    app.chat_input[0].set_value("Show the evidence").run()
    assert app.query_params["review"] == incomplete
    assert any(
        "aetna.com/cpb/medical/data/200_299/0236.html" in message.value for message in app.markdown
    )
    app.chat_input[0].set_value("Review this chart").run()
    assert app.query_params["review"] != incomplete
    assert not app.session_state["review_chat_turns"]
    app.chat_input[0].set_value("Show the evidence").run()
    assert any(
        "aetna.com/cpb/medical/data/1_99/0004.html" in message.value for message in app.markdown
    )
    assert all(
        "aetna.com/cpb/medical/data/200_299/0236.html" not in message.value
        for message in app.markdown
    )
    assert not app.exception


def test_review_chat_can_demonstrate_a_local_tool_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PA_LLM_PROVIDER", "fake")
    app = AppTest.from_file(app_path)
    app.query_params["workspace"] = "case-review"
    app.run()
    app.sidebar.selectbox[0].set_value("Total knee arthroplasty").run()
    app.sidebar.selectbox[1].set_value("review-knee-ready").run()
    app.sidebar.checkbox[0].check().run()
    app.chat_input[0].set_value("Review this chart").run()
    assert not app.exception
    assert any("Simulated tool interruption · Retry succeeded." in c.value for c in app.caption)
    assert any("ready for staff review" in m.value for m in app.markdown)
    assert not app.get("download_button")
