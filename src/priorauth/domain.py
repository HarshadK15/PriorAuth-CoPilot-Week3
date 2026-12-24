"""Core domain contract.

These models are the boundary between the LLM (which extracts evidence) and the
deterministic rules engine (which decides). They encode two product rules in the type
system so they cannot be skipped:

1. A MET or NOT_MET decision must cite evidence. An uncited decision is a validation error.
2. INSUFFICIENT_EVIDENCE is the honest default when the chart doesn't settle a criterion.
"""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class CriterionStatus(StrEnum):
    MET = "met"
    NOT_MET = "not_met"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class PolicyRule(BaseModel):
    """One criterion from a payer policy, compiled into an explicit rule."""

    rule_id: str = Field(pattern=r"^[A-Z0-9][A-Z0-9_.-]*$")
    description: str = Field(min_length=1)
    policy_source: str = Field(min_length=1, description="Citation or URL of the public policy")


class ClinicalNote(BaseModel):
    note_id: str = Field(min_length=1)
    text: str = Field(min_length=1)


class EvidenceRef(BaseModel):
    """A pointer into the chart: which note, and the exact supporting quote."""

    note_id: str = Field(min_length=1)
    quote: str = Field(min_length=1)

    @field_validator("note_id", "quote")
    @classmethod
    def _require_nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("evidence reference cannot be blank")
        return value


class CriterionDecision(BaseModel):
    rule_id: str = Field(min_length=1)
    status: CriterionStatus
    evidence: list[EvidenceRef] = Field(default_factory=list)
    rationale: str = Field(min_length=1)

    @model_validator(mode="after")
    def _decisions_must_be_cited(self) -> "CriterionDecision":
        decisive = {CriterionStatus.MET, CriterionStatus.NOT_MET}
        if self.status in decisive and not self.evidence:
            raise ValueError(
                f"{self.status.value} for {self.rule_id} has no evidence; "
                "cite the chart or return insufficient_evidence"
            )
        return self


class Case(BaseModel):
    """A prior auth case. `synthetic: true` is required; anything else fails to load."""

    case_id: str = Field(min_length=1)
    synthetic: Literal[True]
    service: str = Field(min_length=1)
    notes: list[ClinicalNote] = Field(min_length=1)
