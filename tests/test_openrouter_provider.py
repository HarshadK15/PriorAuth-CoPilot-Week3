"""The OpenRouter provider must always request zero-retention, no-data-collection routing."""

import httpx

from priorauth.llm import Message, OpenRouterProvider


class _Resp:
    def raise_for_status(self) -> None:
        pass

    def json(self) -> dict:
        return {"choices": [{"message": {"content": "ok"}}], "model": "m", "usage": {}}


def test_requests_zero_data_retention(monkeypatch):
    sent = {}

    def fake_post(url, *, headers, json, timeout):
        sent.update(json)
        return _Resp()

    monkeypatch.setattr(httpx, "post", fake_post)
    OpenRouterProvider("test-key").complete([Message(role="user", content="hi")], "m")
    assert sent["provider"] == {"data_collection": "deny", "zdr": True}
