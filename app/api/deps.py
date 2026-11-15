from fastapi import Header, HTTPException
from time import time
from collections import deque
from app.config.settings import settings

# In-memory storage for rate limiting: { token: deque[timestamps] }
_rate_buckets: dict[str, deque] = {}

def _now() -> float:
    return time()

async def verify_token(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer ") or not authorization[7:].strip():
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Rate limit per token
    token = authorization
    window = settings.RATE_WINDOW_SECONDS
    limit = settings.RATE_LIMIT

    bucket = _rate_buckets.setdefault(token, deque())
    now = _now()

    # purge old
    while bucket and (now - bucket[0]) > window:
        bucket.popleft()

    if len(bucket) >= limit:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    bucket.append(now)
