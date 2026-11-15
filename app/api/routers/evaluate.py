# app/api/routers/evaluate.py
from uuid import uuid4

import openai
from fastapi import APIRouter, Depends, HTTPException

from app.api import deps
from app.api.schemas import EvaluationRequest, EvaluationResponse
from app.core.evaluator import evaluate_resume, InvalidModelResponse

router = APIRouter()


@router.post("/evaluate", response_model=EvaluationResponse)

async def evaluate(req: EvaluationRequest, _=Depends(deps.verify_token)):
    # гарантируем, что vacancy_id и resume_id всегда строки
    vacancy_id = req.vacancy.id or uuid4().hex
    resume_id = req.resume.id or uuid4().hex

    # вызываем движок оценки
    try:
        result = await evaluate_resume(req.vacancy.model_dump(), req.resume.model_dump())
    except InvalidModelResponse:
        raise HTTPException(status_code=502, detail="Model returned an invalid or ungrounded evaluation")
    except openai.APIError:
        raise HTTPException(status_code=503, detail="Evaluation provider unavailable")

    # собираем финальный ответ
    return EvaluationResponse(
        **result,
        vacancy_id=vacancy_id,
        resume_id=resume_id,
    )
