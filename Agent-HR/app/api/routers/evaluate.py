from fastapi import APIRouter, Depends
from app.api.schemas import EvaluationRequest, EvaluationResponse
from app.api import deps
from app.core.evaluator import evaluate_resume

router = APIRouter()

@router.post("/evaluate", response_model=EvaluationResponse)
async def evaluate(req: EvaluationRequest, _=Depends(deps.verify_token)):
    result = await evaluate_resume(req.vacancy.model_dump(), req.resume.model_dump())
    return EvaluationResponse(**result, vacancy_id=req.vacancy.id, resume_id=req.resume.id)
