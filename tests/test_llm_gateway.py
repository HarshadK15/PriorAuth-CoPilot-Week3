import json

import pytest
from pydantic import ValidationError

from priorauth.config import Settings
from priorauth.llm import FakeProvider, LLMGateway, Message, PHIEgressBlocked

PHI_PROMPT = [Message(role="user", content="Evaluate chart for DOB: 04/12/1961, MRN 00A12345")]
CLEAN_PROMPT = [Message(role="user", content="Evaluate: 6 weeks of physical therapy completed.")]


def test_default_policy_is_redact():
    assert Settings(_env_file=None).egress_policy == "redact"


def test_redact_masks_before_sending_and_audits_the_redaction(settings, audit):
    provider = FakeProvider()
    LLMGateway(provider, settings, audit).complete(PHI_PROMPT, purpose="criteria_eval")
    sent = provider.calls[0][0].content
    assert "1961" not in sent and "00A12345" not in sent
    entry = json.loads(audit.path.read_text().splitlines()[-1])
    assert entry["fields"]["redacted_kinds"] == ["DOB", "MRN"]  # leak at intake stays visible
    assert "1961" not in audit.path.read_text()


def test_block_policy_stops_identifiers_before_the_provider(block_settings, audit):
    provider = FakeProvider()
    gateway = LLMGateway(provider, block_settings, audit)
    with pytest.raises(PHIEgressBlocked) as exc:
        gateway.complete(PHI_PROMPT, purpose="criteria_eval")
    assert provider.calls == []  # nothing left the process
    assert set(exc.value.kinds) == {"DOB", "MRN"}


def test_clean_prompt_goes_through_and_is_audited_without_content(settings, audit):
    gateway = LLMGateway(FakeProvider(), settings, audit)
    gateway.complete(CLEAN_PROMPT, purpose="criteria_eval")
    log = audit.path.read_text()
    assert "physical therapy" not in log  # pointers, not payloads
    entry = json.loads(log.splitlines()[-1])
    assert entry["event"] == "llm_call"
    assert entry["fields"]["purpose"] == "criteria_eval"
    assert audit.verify()


def test_blocked_call_is_audited(block_settings, audit):
    with pytest.raises(PHIEgressBlocked):
        LLMGateway(FakeProvider(), block_settings, audit).complete(PHI_PROMPT, purpose="x")
    assert json.loads(audit.path.read_text().splitlines()[-1])["event"] == "llm_egress_blocked"


def test_provider_failure_audits_redaction_without_exception_payload(settings, audit, monkeypatch):
    detail = "Private diagnostic text from provider 555-010-2233"

    def fail(messages, model):
        assert "00A12345" not in messages[0].content
        raise RuntimeError(detail)

    provider = FakeProvider()
    monkeypatch.setattr(provider, "complete", fail)
    gateway = LLMGateway(provider, settings, audit)
    with pytest.raises(RuntimeError, match="Private diagnostic text"):
        gateway.complete(PHI_PROMPT, purpose="criteria_eval")

    raw = audit.path.read_text()
    entry = json.loads(raw)
    assert detail not in raw and "00A12345" not in raw
    assert entry["event"] == "llm_call_failed"
    assert entry["fields"]["redacted_kinds"] == ["DOB", "MRN"]
    assert audit.verify()


def test_real_data_mode_is_not_configurable():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, data_mode="real")


def test_openrouter_requires_key_and_model():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_provider="openrouter")


@pytest.mark.parametrize("key", ["", "  "])
def test_openrouter_rejects_blank_key(monkeypatch: pytest.MonkeyPatch, key: str) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", key)
    with pytest.raises(ValidationError, match="requires OPENROUTER_API_KEY"):
        Settings(_env_file=None, llm_provider="openrouter", default_model="test-model")
