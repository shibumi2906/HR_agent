import os
from fastapi import HTTPException, Header, status
from api.models_api import ErrorResponse


async def verify_api_key(authorization: str = Header(...)) -> str:
    """
    Verify API key from Authorization header.
    Expects format: Bearer <API_KEY>
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format. Expected: Bearer <token>"
        )
    
    token = authorization[7:]  # Remove "Bearer " prefix
    expected_token = os.getenv("API_KEY")
    
    if not expected_token:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API_KEY not configured on server"
        )
    
    if token != expected_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    
    return token

