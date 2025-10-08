from fastapi import FastAPI
from api.routers import evaluate
from api.cors import setup_cors
from api.logging import setup_logging, RequestLoggingMiddleware
from api.errors import setup_exception_handlers
from api.models_api import HealthResponse

# Setup logging
setup_logging()

# Create FastAPI app
app = FastAPI(
    title="Document Assistant API",
    version="0.1.0",
    description="API for document evaluation and analysis",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Setup middleware and handlers
app.add_middleware(RequestLoggingMiddleware)
setup_cors(app)
setup_exception_handlers(app)

# Include routers
app.include_router(evaluate.router, prefix="/v1")


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    """
    return HealthResponse(status="ok")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

