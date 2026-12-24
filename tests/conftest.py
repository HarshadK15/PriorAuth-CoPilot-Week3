import pytest

from priorauth.audit import AuditLog
from priorauth.config import Settings


@pytest.fixture
def audit(tmp_path):
    return AuditLog(tmp_path / "audit.jsonl")


@pytest.fixture
def settings(tmp_path):
    # _env_file=None: tests never read a developer's local .env
    return Settings(_env_file=None, audit_log_path=tmp_path / "audit.jsonl")


@pytest.fixture
def block_settings(tmp_path):
    return Settings(_env_file=None, egress_policy="block", audit_log_path=tmp_path / "audit.jsonl")
