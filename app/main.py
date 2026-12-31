# app/main.py

from typing import Dict, Any
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.logger import logger
from app.routers.document_router import router as document_router
from app.routers.retrieval_router import router as retrieval_router
from app.routers.rag_router import router as rag_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Legal Document Ingestion & Grounded RAG Assistant",
    version="1.0.0"
)

# 1. Allow React frontend (Vite default port 5173 and standard port 3000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. Register routers
app.include_router(document_router)
app.include_router(retrieval_router)
app.include_router(rag_router)


@app.get("/health", status_code=status.HTTP_200_OK, tags=["System"])
async def health_check() -> Dict[str, Any]:
    logger.info("Health check ping received.")
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "environment": settings.ENVIRONMENT
    }