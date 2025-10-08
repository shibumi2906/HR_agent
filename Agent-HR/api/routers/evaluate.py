import httpx
import asyncio
from typing import Union, Dict, Any
from fastapi import APIRouter, Depends, BackgroundTasks, Request
from api.models_api import EvaluateRequest, EvaluateResponse, CallbackResponse
from api.security import verify_api_key
from api.adapter import external_to_internal, evaluate
import logging

logger = logging.getLogger("api")

router = APIRouter()


async def send_callback(callback_url: str, callback_token: str, response_data: Dict[str, Any], request_id: str):
    """
    Send callback POST request with retry logic.
    """
    headers = {
        "Content-Type": "application/json",
        "X-Callback-Token": callback_token
    }
    
    max_retries = 3
    for attempt in range(1, max_retries + 1):
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(callback_url, json=response_data, headers=headers)
                resp.raise_for_status()
                
                logger.info("Callback sent successfully", extra={
                    "request_id": request_id,
                    "callback_url": callback_url,
                    "attempt": attempt,
                    "status_code": resp.status_code
                })
                return
                
        except httpx.HTTPStatusError as e:
            if e.response.status_code < 500:
                # Client error (4xx) - don't retry
                logger.error("Callback failed with client error", extra={
                    "request_id": request_id,
                    "callback_url": callback_url,
                    "attempt": attempt,
                    "status_code": e.response.status_code
                })
                return
            else:
                # Server error (5xx) - retry
                logger.warning("Callback failed with server error, retrying", extra={
                    "request_id": request_id,
                    "callback_url": callback_url,
                    "attempt": attempt,
                    "status_code": e.response.status_code
                })
                
        except Exception as e:
            logger.error("Callback failed with exception", extra={
                "request_id": request_id,
                "callback_url": callback_url,
                "attempt": attempt,
                "error": str(e)
            })
        
        if attempt < max_retries:
            await asyncio.sleep(2 ** attempt)  # Exponential backoff
    
    logger.error("Callback failed after all retries", extra={
        "request_id": request_id,
        "callback_url": callback_url,
        "max_retries": max_retries
    })


@router.post("/evaluate", response_model=Union[EvaluateResponse, CallbackResponse])
async def evaluate_endpoint(
    request_data: Union[EvaluateRequest, Dict[str, Any]],
    background_tasks: BackgroundTasks,
    request: Request,
    _: str = Depends(verify_api_key)
):
    """
    Evaluate request endpoint with optional callback support.
    """
    request_id = getattr(request.state, 'request_id', 'unknown')
    
    # Convert dict to EvaluateRequest if needed
    if isinstance(request_data, dict):
        try:
            evaluate_request = external_to_internal(request_data)
        except ValueError as e:
            from api.errors import ValidationAPIException
            raise ValidationAPIException(str(e), request_id)
    else:
        evaluate_request = request_data
    
    # Log the request
    logger.info("Evaluation request received", extra={
        "request_id": request_id,
        "mode": evaluate_request.mode,
        "has_callback": evaluate_request.callback_url is not None
    })
    
    # If callback URL is provided, return 202 and process asynchronously
    if evaluate_request.callback_url:
        # Start background task
        background_tasks.add_task(
            process_evaluation_async,
            evaluate_request,
            request_id
        )
        
        return CallbackResponse(
            request_id=request_id,
            status="queued"
        )
    
    # Process synchronously
    try:
        result, explanation, citations = evaluate(evaluate_request.payload, evaluate_request.mode)
        
        response = EvaluateResponse(
            result=result,
            explanation=explanation,
            citations=citations,
            request_id=request_id
        )
        
        logger.info("Evaluation completed", extra={
            "request_id": request_id,
            "mode": evaluate_request.mode
        })
        
        return response
        
    except Exception as e:
        logger.error("Evaluation failed", extra={
            "request_id": request_id,
            "mode": evaluate_request.mode,
            "error": str(e)
        })
        from api.errors import APIException
        raise APIException(500, f"Evaluation failed: {str(e)}", request_id)


async def process_evaluation_async(evaluate_request: EvaluateRequest, request_id: str):
    """
    Process evaluation asynchronously and send callback.
    """
    try:
        result, explanation, citations = evaluate(evaluate_request.payload, evaluate_request.mode)
        
        response_data = EvaluateResponse(
            result=result,
            explanation=explanation,
            citations=citations,
            request_id=request_id
        ).model_dump()
        
        # Send callback
        if evaluate_request.callback_url and evaluate_request.callback_token:
            await send_callback(
                str(evaluate_request.callback_url),
                evaluate_request.callback_token,
                response_data,
                request_id
            )
        
        logger.info("Async evaluation completed", extra={
            "request_id": request_id,
            "mode": evaluate_request.mode
        })
        
    except Exception as e:
        logger.error("Async evaluation failed", extra={
            "request_id": request_id,
            "mode": evaluate_request.mode,
            "error": str(e)
        })
        
        # Send error callback if possible
        if evaluate_request.callback_url and evaluate_request.callback_token:
            error_response = {
                "error": {
                    "code": 500,
                    "detail": f"Evaluation failed: {str(e)}",
                    "request_id": request_id
                }
            }
            await send_callback(
                str(evaluate_request.callback_url),
                evaluate_request.callback_token,
                error_response,
                request_id
            )

