"""Velora Agent Engine — FastAPI application."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes import agents, brain, briefings, decisions, health, idea


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    print(f"🚀 Velora Agent Engine starting ({settings.app_env})")
    yield
    # Shutdown
    print("👋 Velora Agent Engine shutting down")


app = FastAPI(
    title="Velora Agent Engine",
    description="AI-powered company operating system",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS — allow Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://velora.ai",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(health.router, tags=["health"])
app.include_router(brain.router, prefix="/api/brain", tags=["brain"])
app.include_router(agents.router, prefix="/api/agents", tags=["agents"])
app.include_router(briefings.router, prefix="/api/briefings", tags=["briefings"])
app.include_router(decisions.router, prefix="/api/decisions", tags=["decisions"])
app.include_router(idea.router, prefix="/api/idea", tags=["idea-analyzer"])
