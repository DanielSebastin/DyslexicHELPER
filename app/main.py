"""FastAPI application factory and lifespan."""

from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from app.config import settings
from app.db.engine import init_db, close_db

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown."""
    import asyncio
    from app.agent.service import agent_service

    logger.info("Starting application", env=settings.app_env)
    await init_db()

    # Start agent background service
    agent_task = asyncio.create_task(agent_service.run_agent_loop())

    yield

    # Stop agent
    await agent_service.stop()
    agent_task.cancel()

    await close_db()
    logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Dyslexia Assessment & Training Platform",
        version="0.1.0",
        description="Voice-first, domain-personalized dyslexia assessment and training backend.",
        lifespan=lifespan,
    )

    # CORS — permissive for testing UI (tighten for production)
    from fastapi.middleware.cors import CORSMiddleware

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers
    from app.api.routers import profile, assessment, streaming, progression, training

    app.include_router(profile.router, prefix="/api/v1", tags=["Profile"])
    app.include_router(assessment.router, prefix="/api/v1", tags=["Assessment"])
    app.include_router(streaming.router, prefix="/ws", tags=["Streaming"])
    app.include_router(progression.router, prefix="/api/v1", tags=["Progression"])
    app.include_router(training.router, prefix="/api/v1", tags=["Training"])

    @app.get("/health", tags=["Health"])
    async def health_check():
        return {"status": "healthy", "version": "0.1.0"}

    return app


app = create_app()
