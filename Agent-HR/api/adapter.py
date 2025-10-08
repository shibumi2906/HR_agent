from typing import Dict, Any, List, Tuple
from api.models_api import EvaluateRequest, Citation


def external_to_internal(raw: Dict[str, Any]) -> EvaluateRequest:
    """
    Convert external JSON format to internal EvaluateRequest.
    This is a thin adapter layer for external API compatibility.
    """
    # Extract mode with validation
    mode = raw.get("mode", "analyze")
    if mode not in ["analyze", "fill", "simulate"]:
        raise ValueError(f"Invalid mode: {mode}. Must be one of: analyze, fill, simulate")
    
    # Extract payload
    payload = raw.get("payload", {})
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a dictionary")
    
    # Extract optional callback parameters
    callback_url = raw.get("callback_url")
    callback_token = raw.get("callback_token")
    
    return EvaluateRequest(
        mode=mode,
        payload=payload,
        callback_url=callback_url,
        callback_token=callback_token
    )


def evaluate(payload: Dict[str, Any], mode: str) -> Tuple[Dict[str, Any], str, List[Citation]]:
    """
    MVP evaluation function - placeholder for actual agent integration.
    
    TODO: Replace this with actual integration to your agent pipeline.
    This is where you would call your existing agents/GUI/Selenium logic.
    
    Args:
        payload: Input data for evaluation
        mode: Evaluation mode (analyze/fill/simulate)
    
    Returns:
        Tuple of (result, explanation, citations)
    """
    # MVP implementation - simple echo with validation
    result = {
        "echo": payload,
        "mode": mode,
        "processed": True,
        "timestamp": "2024-01-01T00:00:00Z"  # Placeholder timestamp
    }
    
    explanation = f"MVP adapter response for mode '{mode}'. This is a placeholder implementation that will be replaced with actual agent integration."
    
    # Generate sample citations from payload keys
    citations = []
    if isinstance(payload, dict) and payload:
        for i, (key, value) in enumerate(payload.items()):
            if isinstance(value, str) and len(value) > 0:
                citations.append(Citation(
                    source="mvp_adapter",
                    start=0,
                    end=len(str(value)),
                    quote=str(value)[:50] + "..." if len(str(value)) > 50 else str(value)
                ))
    
    # If no citations from payload, add a default one
    if not citations:
        citations.append(Citation(
            source="mvp_adapter",
            start=0,
            end=0,
            quote="No specific citations available in MVP mode"
        ))
    
    return result, explanation, citations

