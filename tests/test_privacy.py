import pytest

from priorauth import privacy


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("SSN 999-12-3456 on file", "SSN"),
        ("call (555) 010-2233 to confirm", "PHONE"),
        ("reach me at jane.doe@example.com", "EMAIL"),
        ("MRN: 00A12345", "MRN"),
        ("DOB: 04/12/1961", "DOB"),
    ],
)
def test_detects_direct_identifiers(text, kind):
    assert kind in {f.kind for f in privacy.scan(text)}


def test_clinical_text_has_no_false_positives():
    text = (
        "Low back pain radiating to the left leg for 8 weeks. L4-L5 disc bulge on prior imaging "
        "(2026-08-14). Completed 12 sessions of PT. ICD-10 M54.16. Pain 7/10."
    )
    assert privacy.scan(text) == []


def test_redact_masks_identifiers():
    out = privacy.redact("Patient DOB: 04/12/1961, phone 555-010-2233.")
    assert "1961" not in out and "2233" not in out
    assert "[REDACTED:DOB]" in out and "[REDACTED:PHONE]" in out


def test_findings_do_not_carry_values():
    finding = privacy.scan("SSN 999-12-3456")[0]
    assert not hasattr(finding, "value")
