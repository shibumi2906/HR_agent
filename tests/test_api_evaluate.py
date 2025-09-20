# tests/test_api_evaluate.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_evaluate_returns_expected_schema():
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {
            "vacancy": {
                "name": "Помощник руководителя",
                "salary": "100000",
                "currency": "RUB",
                "period": "month",
                "requirements": "Ответственность, коммуникации, работа с документами",
                "responsibilities": "Календарь, встречи, переписка",
                "workTerms": "Полный день, офис"
            },
            "resume": {
                "jsonDataHH": {
                    "title": "Ассистент / офис-менеджер",
                    "skill_set": ["Документы", "Коммуникации", "Excel"],
                    "experience": "3 года ассистентом руководителя",
                    "skills": "Организация встреч, деловая переписка"
                }
            }
        }
        resp = await ac.post("/v1/evaluate", json=payload, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200, resp.text

        data = resp.json()
        if {"overall_score", "formal_match", "spirit_match"}.issubset(data.keys()):
            assert isinstance(data["overall_score"], int) and 0 <= data["overall_score"] <= 100
            assert isinstance(data["formal_match"], int)
            assert isinstance(data["spirit_match"], int)
            assert isinstance(data.get("summary", ""), str)
            assert isinstance(data.get("strengths", []), list)
            assert isinstance(data.get("gaps", []), list)
            assert isinstance(data.get("concerns", []), list)
            assert isinstance(data.get("evidence", []), list)
            assert data.get("recommendation") in {"proceed", "maybe", "reject"}
        else:
            assert "score" in data and "explanation" in data
            assert isinstance(data["score"], int) and 0 <= data["score"] <= 100
            assert isinstance(data["explanation"], str)


