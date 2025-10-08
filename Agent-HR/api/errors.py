from typing import Union
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from api.models_api import ErrorResponse
import logging

logger = logging.getLogger("api")


class APIException(Exception):
    """Base exception for API errors."""
    
    def __init__(self, code: int, detail: str, request_id: str = None):
        self.code = code
        self.detail = detail
        self.request_id = request_id
        super().__init__(detail)


class ValidationAPIException(APIException):
    """Exception for validation errors."""
    
    def __init__(self, detail: str, request_id: str = None):
        super().__init__(400, detail, request_id)


class BusinessLogicException(APIException):
    """Exception for business logic errors."""
    
    def __init__(self, detail: str, request_id: str = None):
        super().__init__(400, detail, request_id)


def get_request_id(request: Request) -> str:
    """Extract request_id from request state."""
    return getattr(request.state, 'request_id', 'unknown')


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors."""
    request_id = get_request_id(request)
    
    # Format validation errors
    errors = []
    for error in exc.errors():
        field = " -> ".join(str(loc) for loc in error["loc"])
        errors.append(f"{field}: {error['msg']}")
    
    detail = f"Validation error: {'; '.join(errors)}"
    
    logger.warning("Validation error", extra={
        "request_id": request_id,
        "errors": errors
    })
    
    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            error={
                "code": 422,
                "detail": detail,
                "request_id": request_id
            }
        ).model_dump()
    )


async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions."""
    request_id = get_request_id(request)
    
    logger.warning("HTTP exception", extra={
        "request_id": request_id,
        "status_code": exc.status_code,
        "detail": exc.detail
    })
    
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error={
                "code": exc.status_code,
                "detail": exc.detail,
                "request_id": request_id
            }
        ).model_dump()
    )


async def api_exception_handler(request: Request, exc: APIException):
    """Handle custom API exceptions."""
    request_id = exc.request_id or get_request_id(request)
    
    logger.error("API exception", extra={
        "request_id": request_id,
        "code": exc.code,
        "detail": exc.detail
    })
    
    return JSONResponse(
        status_code=exc.code,
        content=ErrorResponse(
            error={
                "code": exc.code,
                "detail": exc.detail,
                "request_id": request_id
            }
        ).model_dump()
    )


async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    request_id = get_request_id(request)
    
    logger.error("Unexpected exception", extra={
        "request_id": request_id,
        "exception_type": type(exc).__name__,
        "exception_detail": str(exc)
    })
    
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error={
                "code": 500,
                "detail": "Internal server error",
                "request_id": request_id
            }
        ).model_dump()
    )


def setup_exception_handlers(app: FastAPI):
    """Setup all exception handlers for the FastAPI app."""
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(APIException, api_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)

