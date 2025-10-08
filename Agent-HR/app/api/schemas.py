from pydantic import BaseModel

class Vacancy(BaseModel):
    id: str
    title: str
    description: str | None = None
    skills: list[str] | None = None

class Resume(BaseModel):
    id: str
    name: str
    experience: str | None = None
    skills: list[str] | None = None

class EvaluationRequest(BaseModel):
    vacancy: Vacancy
    resume: Resume

class EvaluationResponse(BaseModel):
    score: int
    explanation: str
    vacancy_id: str
    resume_id: str
