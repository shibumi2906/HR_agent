import json
import pytest
from app.core.evaluator import parse_evaluation, InvalidModelResponse
from app.core.prompts import build_user_prompt


@pytest.fixture
def result():
    return dict(overall_score=76, formal_match=80, spirit_match=70,
                summary="Partial match", strengths=["Python"], gaps=[], concerns=[],
                evidence=[dict(source="vacancy", quote="Python", why_it_matters="Required"),
                          dict(source="resume", quote="APIs", why_it_matters="Experience")],
                recommendation="maybe")


@pytest.mark.parametrize("change", [
    {"overall_score": 0}, {"formal_match": 101}, {"formal_match": "80"},
    {"overall_score": True}, {"recommendation": "hire"}, {"summary": ""},
    {"evidence": []}, {"unexpected": "field"},
    {"evidence": [{"source": "resume", "quote": "Python", "why_it_matters": "wrong source"}]},
])
def test_reject_invalid_contract(result, change):
    result.update(change)
    with pytest.raises(InvalidModelResponse):
        parse_evaluation(json.dumps(result), {"description": "Python"}, {"experience": "APIs"})


@pytest.mark.parametrize("raw", ["Score: 80", "{}", "```json\n{}\n```", "{truncated"])
def test_reject_invalid_json(raw):
    with pytest.raises(InvalidModelResponse):
        parse_evaluation(raw, {}, {})


def test_nested_source_quotes(result):
    parsed = parse_evaluation(json.dumps(result), {"skills": ["Python"]},
                              {"jsonDataHH": {"experience": "Built APIs"}})
    assert parsed.overall_score == 76


def test_all_input_fields_preserved():
    vacancy = {"description": "<p>Python</p>", "skills": ["Python"], "requirements": "APIs"}
    resume = {"name": "Developer", "jsonDataHH": {"skill_set": ["Python"]}}
    assert json.loads(build_user_prompt(vacancy, resume))["sources"] == {"vacancy": vacancy, "resume": resume}
