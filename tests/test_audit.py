import json

import pytest

from priorauth.audit import AuditPayloadError


def test_chain_verifies(audit):
    audit.append("decision", rule_id="LMRI-01", status="met", note_id="note-01")
    audit.append("decision", rule_id="LMRI-02", status="insufficient_evidence")
    assert audit.verify()


def test_tampering_is_detected(audit):
    audit.append("decision", rule_id="LMRI-01", status="not_met")
    audit.append("decision", rule_id="LMRI-02", status="met")
    lines = audit.path.read_text().splitlines()
    first = json.loads(lines[0])
    first["fields"]["status"] = "met"  # rewrite history
    lines[0] = json.dumps(first, sort_keys=True)
    audit.path.write_text("\n".join(lines) + "\n")
    assert not audit.verify()


def test_identifiers_cannot_enter_the_audit_log(audit):
    with pytest.raises(AuditPayloadError):
        audit.append("decision", note="patient phone 555-010-2233")


def test_long_text_cannot_enter_the_audit_log(audit):
    with pytest.raises(AuditPayloadError):
        audit.append("decision", rationale="x" * 500)


@pytest.mark.parametrize(
    ("event", "fields"),
    [
        ("555-010-2233", {}),
        ("decision", {"555-010-2233": "value"}),
        ("decision", {"details": {"phone": "555-010-2233"}}),
        ("decision", {"details": [["555-010-2233"]]}),
        ("decision", {"details": ["555-010-2233"]}),
        ("decision", {"details": "Short chart sentence"}),
    ],
)
def test_payloads_are_rejected_before_write(audit, event, fields):
    with pytest.raises(AuditPayloadError, match="audit"):
        audit.append(event, **fields)
    assert not audit.path.exists()
