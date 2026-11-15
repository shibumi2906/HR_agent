from unittest.mock import AsyncMock, MagicMock
import httpx
import openai
import pytest
from app.core.evaluator import _openai_chat_completion
from app.config.settings import settings


@pytest.mark.asyncio
@pytest.mark.parametrize("status, attempts", [(429, 2), (500, 2), (401, 1)])
async def test_retry_policy(monkeypatch, status, attempts):
    monkeypatch.setattr(settings, "OPENAI_MAX_RETRIES", 2)
    monkeypatch.setattr(settings, "OPENAI_RETRY_BASE_DELAY", 0)
    client = MagicMock()
    response = httpx.Response(status, request=httpx.Request("POST", "https://example.org"))
    error = openai.APIStatusError("Provider error", response=response, body=None)
    client.chat.completions.create = AsyncMock(side_effect=error)
    with pytest.raises(openai.APIStatusError):
        await _openai_chat_completion(client, "test")
    assert client.chat.completions.create.await_count == attempts
    assert client.chat.completions.create.call_args.kwargs["response_format"] == {"type": "json_object"}
