"""LLM gateway: the single egress point for text leaving this process.

Every model call goes through `LLMGateway.complete`. The gateway:
- scans outgoing messages for identifiers and blocks or redacts per policy,
- calls the configured provider (fake by default; OpenRouter when configured),
- records an audit entry with model, purpose, token counts and a prompt hash, never the prompt.

Provider SDKs must not be imported anywhere else in the codebase.
"""

import hashlib
import json
import re
from collections import Counter
from collections.abc import Sequence
from math import sqrt
from typing import Literal, Protocol

import httpx
from pydantic import BaseModel

from priorauth import privacy
from priorauth.audit import AuditLog
from priorauth.config import Settings

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
_EMBEDDING_SIZE = 512
_STOP_WORDS = frozenset(
    "a an and are as at be by can could do does for from how i if in is it may me mri of on "
    "or our policy s should spine that the this to under was what when where which who will "
    "with would you lumbar medicare noridian coverage covered require requires".split()
)


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class LLMResponse(BaseModel):
    text: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class PHIEgressBlocked(RuntimeError):
    """Raised when outgoing text contains identifier-like content and policy is 'block'."""

    def __init__(self, kinds: list[str]) -> None:
        self.kinds = kinds
        super().__init__(f"blocked outgoing LLM call: identifier-like content found ({kinds})")


class LLMProvider(Protocol):
    def complete(self, messages: list[Message], model: str) -> LLMResponse: ...


class FakeProvider:
    """Deterministic, offline provider for tests and CI. Records what it was sent."""

    def __init__(self, reply: str = '{"status": "insufficient_evidence"}') -> None:
        self.reply = reply
        self.calls: list[list[Message]] = []

    def complete(self, messages: list[Message], model: str) -> LLMResponse:
        self.calls.append(messages)
        return LLMResponse(text=self.reply, model=model, input_tokens=0, output_tokens=0)


class OpenRouterProvider:
    def __init__(self, api_key: str, timeout: float = 60.0) -> None:
        self._api_key = api_key
        self._timeout = timeout

    def complete(self, messages: list[Message], model: str) -> LLMResponse:
        payload = {
            "model": model,
            "messages": [m.model_dump() for m in messages],
            # Decision D-008: only providers with no data collection AND zero data retention.
            # If no ZDR endpoint serves the model, the call fails rather than falling back.
            # Also enable ZDR in the OpenRouter account privacy settings (belt and braces).
            "provider": {"data_collection": "deny", "zdr": True},
        }
        resp = httpx.post(
            OPENROUTER_URL,
            headers={"Authorization": f"Bearer {self._api_key}"},
            json=payload,
            timeout=self._timeout,
        )
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage") or {}
        return LLMResponse(
            text=data["choices"][0]["message"]["content"],
            model=data.get("model", model),
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
        )


def _prompt_hash(messages: list[Message]) -> str:
    raw = json.dumps([m.model_dump() for m in messages], sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


class LLMGateway:
    def __init__(self, provider: LLMProvider, settings: Settings, audit: AuditLog) -> None:
        self.provider = provider
        self.settings = settings
        self.audit = audit

    def embed(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]:
        """Create local lexical embeddings. Input stays in process."""
        vectors = []
        for text in texts:
            counts = Counter(
                token
                for token in re.findall(r"[a-z0-9]+", text.lower())
                if token not in _STOP_WORDS
            )
            vector = [0.0] * _EMBEDDING_SIZE
            for token, count in counts.items():
                digest = hashlib.blake2s(token.encode(), digest_size=4).digest()
                position = int.from_bytes(digest) % _EMBEDDING_SIZE
                vector[position] += sqrt(count)
            norm = sqrt(sum(value * value for value in vector)) or 1.0
            vectors.append(tuple(value / norm for value in vector))
        return tuple(vectors)

    def complete(
        self, messages: list[Message], *, purpose: str, model: str | None = None
    ) -> LLMResponse:
        model = model or self.settings.default_model or "fake-model"
        kinds = sorted({f.kind for m in messages for f in privacy.scan(m.content)})

        if kinds and self.settings.egress_policy == "block":
            self.audit.append("llm_egress_blocked", purpose=purpose, model=model, kinds=kinds)
            raise PHIEgressBlocked(kinds)
        if kinds:
            messages = [
                m.model_copy(update={"content": privacy.redact(m.content)}) for m in messages
            ]

        prompt_hash = _prompt_hash(messages)
        try:
            response = self.provider.complete(messages, model)
        except Exception:
            self.audit.append(
                "llm_call_failed",
                purpose=purpose,
                model=model,
                prompt_hash=prompt_hash,
                redacted_kinds=kinds,
            )
            raise
        self.audit.append(
            "llm_call",
            purpose=purpose,
            model=response.model,
            prompt_hash=prompt_hash,
            redacted_kinds=kinds,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
        )
        return response


def build_gateway(settings: Settings | None = None) -> LLMGateway:
    settings = settings or Settings()
    provider: LLMProvider
    if settings.llm_provider == "openrouter":
        if settings.openrouter_api_key is None:  # also enforced by Settings
            raise ValueError("OPENROUTER_API_KEY is required")
        provider = OpenRouterProvider(settings.openrouter_api_key.get_secret_value())
    else:
        provider = FakeProvider()
    return LLMGateway(provider, settings, AuditLog(settings.audit_log_path))
