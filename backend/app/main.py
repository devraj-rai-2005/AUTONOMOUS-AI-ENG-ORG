import asyncio
import signal
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.v1.stream import router as stream_router
from app.api.v1.tasks import router as task_router
from app.core.config import get_settings
from app.core.database import engine
from app.core.logging import configure_logging, logger
from app.core.telemetry import setup_telemetry
from app.engine.checkpointer import checkpointer_manager
from app.observability.metrics import CONTENT_TYPE_LATEST, METRICS_REGISTRY, generate_latest
from app.services.runner import workflow_bus

settings = get_settings()
configure_logging()
setup_telemetry()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("system_bootstrapping", env=settings.ENVIRONMENT)

    # 1. Initialize DB Pool & Checkpointer Pool
    await checkpointer_manager.initialize()
    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))

    logger.info("system_fully_operational")
    yield

    # --- Graceful Shutdown Sequence ---
    logger.info("initiating_graceful_shutdown")

    # 2. Drain and notify active background workflow buses
    active_count = len(workflow_bus.active_tasks)
    if active_count > 0:
        logger.info("draining_active_workflows", count=active_count)
        for task_id in list(workflow_bus.subscribers.keys()):
            await workflow_bus.broadcast_event(
                task_id,
                {"type": "error", "message": "Server shutdown initiated. Preserving thread state to checkpoint."},
            )

    # 3. Terminate Checkpointer & DB Connection Pool
    await checkpointer_manager.close()
    await engine.dispose()
    logger.info("database_pools_closed_shutdown_complete")


app = FastAPI(
    title="Autonomous AI Software Engineering Organization",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(task_router, prefix="/api/v1")
app.include_router(stream_router, prefix="/api/v1")


@app.get("/healthz", status_code=status.HTTP_200_OK, tags=["Health"])
async def healthcheck() -> dict[str, str]:
    return {"status": "healthy", "database": "connected"}


@app.get("/metrics", tags=["Observability"])
def get_prometheus_metrics():
    from fastapi.responses import Response
    return Response(
        content=generate_latest(METRICS_REGISTRY),
        media_type=CONTENT_TYPE_LATEST,
    )