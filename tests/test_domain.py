import pytest
from pydantic import ValidationError

from priorauth.domain import ClinicalNote, CriterionDecision, CriterionStatus, EvidenceRef
from priorauth.grounding import ungrounded_quotes

NOTE = ClinicalNote(note_id="n1", text="Completed 6 weeks of physical therapy without improvement.")


def test_met_without_evidence_is_rejected():
    with pytest.raises(ValidationError, match="no evidence"):
        CriterionDecision(rule_id="LMRI-01", status=CriterionStatus.MET, rationale="looks fine")


def test_not_met_without_evidence_is_rejected():
    with pytest.raises(ValidationError):
        CriterionDecision(rule_id="LMRI-01", status=CriterionStatus.NOT_MET, rationale="no")


def test_insufficient_evidence_needs_no_citation():
    d = CriterionDecision(
        rule_id="LMRI-02", status=CriterionStatus.INSUFFICIENT_EVIDENCE, rationale="not documented"
    )
    assert d.evidence == []


def test_verbatim_quote_is_grounded():
    d = CriterionDecision(
        rule_id="LMRI-01",
        status=CriterionStatus.MET,
        evidence=[EvidenceRef(note_id="n1", quote="6 weeks of  physical therapy")],
        rationale="conservative therapy documented",
    )
    assert ungrounded_quotes(d, [NOTE]) == []


def test_fabricated_quote_is_flagged():
    d = CriterionDecision(
        rule_id="LMRI-01",
        status=CriterionStatus.MET,
        evidence=[EvidenceRef(note_id="n1", quote="12 weeks of chiropractic care")],
        rationale="conservative therapy documented",
    )
    assert ungrounded_quotes(d, [NOTE]) == ["12 weeks of chiropractic care"]


def test_quote_citing_wrong_note_is_flagged():
    d = CriterionDecision(
        rule_id="LMRI-01",
        status=CriterionStatus.MET,
        evidence=[EvidenceRef(note_id="missing", quote="6 weeks of physical therapy")],
        rationale="x",
    )
    assert ungrounded_quotes(d, [NOTE]) == ["6 weeks of physical therapy"]


def test_blank_citation_is_rejected_or_flagged():
    with pytest.raises(ValidationError, match="cannot be blank"):
        EvidenceRef(note_id="n1", quote=" \n\t")

    legacy_ref = EvidenceRef.model_construct(note_id="n1", quote="  ")
    decision = CriterionDecision(
        rule_id="LMRI-01", status=CriterionStatus.MET, evidence=[legacy_ref], rationale="test"
    )
    assert ungrounded_quotes(decision, [NOTE]) == ["  "]
