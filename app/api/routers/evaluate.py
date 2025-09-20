# app/api/routers/evaluate.py
from uuid import uuid4

from fastapi import APIRouter, Depends

from app.api import deps
from app.api.schemas import EvaluationRequest, EvaluationResponse
from app.core.evaluator import evaluate_resume

router = APIRouter()


@router.post("/evaluate", response_model=EvaluationResponse)

async def evaluate(req: EvaluationRequest, _=Depends(deps.verify_token)):
    # гарантируем, что vacancy_id и resume_id всегда строки
    vacancy_id = req.vacancy.id or uuid4().hex
    resume_id = req.resume.id or uuid4().hex

    # вызываем движок оценки
    result = await evaluate_resume(req.vacancy.model_dump(), req.resume.model_dump())

    # собираем финальный ответ
    return EvaluationResponse(
        **result,
        vacancy_id=vacancy_id,
        resume_id=resume_id,
    )
