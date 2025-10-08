import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


def setup_cors(app: FastAPI) -> None:
    """
    Setup CORS middleware with customer origin from environment.
    """
    customer_origin = os.getenv("CUSTOMER_ORIGIN", "http://localhost:3000")
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[customer_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

