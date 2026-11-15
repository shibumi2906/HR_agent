import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
import openai
from httpx import Request
from httpx import AsyncClient, ASGITransport
from app.main import create_app
from app.config.settings import settings
from app.core import evaluator


@pytest.fixture(autouse=True)
def isolated_provider(monkeypatch):
    client = MagicMock()
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=False)
    monkeypatch.setattr(evaluator.openai, "AsyncOpenAI", MagicMock(return_value=client))


@pytest.fixture
def model_result():
    return dict(overall_score=76, formal_match=80, spirit_match=70,
                summary="Relevant Python experience; FastAPI is not evidenced.",
                strengths=["Python"], gaps=["FastAPI is not evidenced"], concerns=[],
                evidence=[dict(source="vacancy", quote="Python and FastAPI", why_it_matters="Required skills"),
                          dict(source="resume", quote="Built Python APIs", why_it_matters="Relevant experience")],
                recommendation="maybe")


async def request(payload):
    async with AsyncClient(transport=ASGITransport(app=create_app()), base_url="http://test") as client:
        return await client.post("/v1/evaluate", json=payload, headers={"Authorization": "Bearer test"})


@pytest.fixture
def payload():
    return {"vacancy": {"id": "v1", "description": "Python and FastAPI"},
            "resume": {"id": "r1", "experience": "Built Python APIs"}}


@pytest.mark.asyncio
async def test_full_model_path(monkeypatch, payload, model_result):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-key-only")
    completion = AsyncMock(return_value=SimpleNamespace(choices=[SimpleNamespace(
        finish_reason="stop", message=SimpleNamespace(content=json.dumps(model_result)))]))
    monkeypatch.setattr(evaluator, "_openai_chat_completion", completion)
    response = await request(payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data == dict(score=76, explanation=model_result["summary"],
                        analysis=model_result, vacancy_id="v1", resume_id="r1")
    prompt = json.loads(completion.call_args.args[1])
    assert prompt["sources"]["vacancy"]["description"] == "Python and FastAPI"
    assert prompt["sources"]["resume"]["experience"] == "Built Python APIs"


@pytest.mark.asyncio
async def test_ungrounded_model_returns_502(monkeypatch, payload, model_result):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-key-only")
    model_result["evidence"][1]["quote"] = "Invented experience"
    monkeypatch.setattr(evaluator, "_openai_chat_completion", AsyncMock(return_value=SimpleNamespace(
        choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content=json.dumps(model_result)))])))
    response = await request(payload)
    assert response.status_code == 502
    assert "score" not in response.json()


@pytest.mark.asyncio
async def test_truncated_output_is_rejected(monkeypatch, payload, model_result):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-key-only")
    monkeypatch.setattr(evaluator, "_openai_chat_completion", AsyncMock(return_value=SimpleNamespace(
        choices=[SimpleNamespace(finish_reason="length", message=SimpleNamespace(content=json.dumps(model_result)))])))
    assert (await request(payload)).status_code == 502


@pytest.mark.asyncio
async def test_provider_failure_is_explicit(monkeypatch, payload):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-key-only")
    monkeypatch.setattr(evaluator, "_openai_chat_completion", AsyncMock(side_effect=openai.APIError(
        "Internal provider detail", request=Request("POST", "https://example.org"), body=None)))
    response = await request(payload)
    assert response.status_code == 503
    assert "Internal provider detail" not in response.text
