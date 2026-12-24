"""Deterministic grounding check: every cited quote must exist verbatim in the cited note.

This is the cheapest, most reliable guard against fabricated evidence, and it seeds
HealthGuard's first grader. It runs before any model-based grading.
"""

from priorauth.domain import ClinicalNote, CriterionDecision


def _normalize(text: str) -> str:
    return " ".join(text.split()).lower()


def ungrounded_quotes(decision: CriterionDecision, notes: list[ClinicalNote]) -> list[str]:
    """Return quotes that do not appear in their cited note (empty list = fully grounded)."""
    by_id = {note.note_id: _normalize(note.text) for note in notes}
    failures = []
    for ref in decision.evidence:
        source = by_id.get(ref.note_id)
        quote = _normalize(ref.quote)
        if source is None or not quote or quote not in source:
            failures.append(ref.quote)
    return failures
