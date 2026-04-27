"""
backend/main.py
────────────────
FastAPI application entry point.
"""

from __future__ import annotations

import sys

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from backend.core.config import get_settings
from backend.api.routes import router
from backend.api.webhooks import webhook_router

settings = get_settings()

# ─── Logging ──────────────────────────────────────────────────────────────────
logger.remove()
logger.add(sys.stderr, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | {message}")
logger.add("logs/agentic_ai.log", rotation="20 MB", retention="14 days", level="DEBUG")

# ─── App ──────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Agentic AI Workflow Automation",
    description=(
        "LLM-powered code review, bug detection, and test generation "
        "using LangChain Agents + GPT-4. "
        "GitHub API integration posts AI feedback on PRs automatically."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1", tags=["Review"])
app.include_router(webhook_router, prefix="", tags=["Webhooks"])


@app.on_event("startup")
async def startup():
    logger.info("Agentic AI Workflow API starting up …")
    logger.info(f"Model: {settings.openai_model}")


@app.on_event("shutdown")
async def shutdown():
    logger.info("Shutting down …")


if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
        log_level="info",
    )
