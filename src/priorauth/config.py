"""Runtime settings, loaded from environment variables or a local .env file.

Privacy-relevant defaults are deliberately strict: the safe behavior is the default,
and loosening it requires an explicit, reviewable change.
"""

from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="PA_", extra="ignore")

    # Real patient data is not a configuration option; it would be a different product
    # with BAAs, a HIPAA security program, and an access-controlled environment.
    data_mode: Literal["synthetic"] = "synthetic"

    # "fake" needs no key and costs nothing; tests and CI always use it.
    llm_provider: Literal["fake", "openrouter"] = "fake"
    default_model: str | None = None
    openrouter_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("OPENROUTER_API_KEY")
    )

    # What the LLM gateway does when outgoing text looks like it contains identifiers.
    # "redact" masks them and proceeds (default, decision D-007); "block" refuses the call.
    # Every redaction is recorded in the audit log, so leaks at intake stay visible.
    egress_policy: Literal["block", "redact"] = "redact"

    audit_log_path: Path = Path("var/audit.jsonl")

    @model_validator(mode="after")
    def _require_credentials_for_real_providers(self) -> "Settings":
        if self.llm_provider == "openrouter":
            if (
                self.openrouter_api_key is None
                or not self.openrouter_api_key.get_secret_value().strip()
            ):
                raise ValueError("PA_LLM_PROVIDER=openrouter requires OPENROUTER_API_KEY")
            if not self.default_model:
                raise ValueError("PA_LLM_PROVIDER=openrouter requires PA_DEFAULT_MODEL")
        return self
