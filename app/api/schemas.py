from __future__ import annotations

from typing import Any, Dict, List, Optional, Literal

from pydantic import BaseModel, Field, ConfigDict


class Vacancy(BaseModel):
    # Принимаем варианты полей и не падаем на лишних ключах
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    # Делаем id необязательным (если не пришёл — можно сгенерировать в обработчике)
    id: Optional[str] = None

    # Разрешаем присылать title под ключом "name"
    title: Optional[str] = Field(default=None, alias="name")

    # Часто встречающиеся поля; остальные пропустим через extra="allow"
    description: Optional[str] = None
    skills: Optional[List[str]] = None

    # Поля из примеров входа
    salary: Optional[str] = None
    currency: Optional[str] = None
    period: Optional[str] = None
    requirements: Optional[str] = None
    responsibilities: Optional[str] = None
    workTerms: Optional[str] = None


class Resume(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    id: Optional[str] = None

    # Разрешаем присылать name под ключом "title"
    name: Optional[str] = Field(default=None, alias="title")

    experience: Optional[str] = None
    skills: Optional[List[str]] = None

    # Полностью принимаем blob от HH как есть
    jsonDataHH: Optional[Dict[str, Any]] = None


class EvaluationRequest(BaseModel):
    vacancy: Vacancy
    resume: Resume


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: Literal["vacancy", "resume"]
    quote: str = Field(min_length=1)
    why_it_matters: str = Field(min_length=1)


class ModelEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    overall_score: int = Field(ge=0, le=100)
    formal_match: int = Field(ge=0, le=100)
    spirit_match: int = Field(ge=0, le=100)
    summary: str = Field(min_length=1)
    strengths: List[str]
    gaps: List[str]
    concerns: List[str]
    evidence: List[Evidence] = Field(min_length=2)
    recommendation: Literal["proceed", "maybe", "reject"]


class EvaluationResponse(BaseModel):
    score: int = Field(ge=0, le=100)
    explanation: str
    analysis: ModelEvaluation
    vacancy_id: str
    resume_id: str
