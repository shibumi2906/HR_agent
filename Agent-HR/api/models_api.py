from typing import List, Literal, Optional, Dict, Any
from pydantic import BaseModel, HttpUrl


class Citation(BaseModel):
    source: str
    start: int
    end: int
    quote: str


class EvaluateRequest(BaseModel):
    mode: Literal["analyze", "fill", "simulate"]
    payload: Dict[str, Any]
    callback_url: Optional[HttpUrl] = None
    callback_token: Optional[str] = None


class EvaluateResponse(BaseModel):
    result: Dict[str, Any]
    explanation: str
    citations: List[Citation]
    request_id: str


class ErrorResponse(BaseModel):
    error: Dict[str, Any]  # {"code": int, "detail": str, "request_id": str}


class HealthResponse(BaseModel):
    status: str


class CallbackResponse(BaseModel):
    request_id: str
    status: str

