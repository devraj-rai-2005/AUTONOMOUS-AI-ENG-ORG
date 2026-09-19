from contextlib import asynccontextmanager
from typing import AsyncGenerator
from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()

# Allowed dataclasses for safe deserialization
ALLOWED_MSGPACK_MODULES = [
    ("app.engine.state", "FileChange"),
    ("app.engine.state", "TestRunResult"),
    ("app.engine.state", "ReviewFinding"),
    ("app.engine.state", "SecurityFinding"),
    ("app.engine.state", "StreamLogEvent"),
    ("app.engine.state", "TaskItem"),
]

# Configure serializer with allowed modules
custom_serde = JsonPlusSerializer()
if hasattr(custom_serde, "allowed_msgpack_modules"):
    custom_serde.allowed_msgpack_modules.extend(ALLOWED_MSGPACK_MODULES)


class CheckpointManager:
    """Manages AsyncPostgresSaver pool and schema migrations for LangGraph."""

    def __init__(self) -> None:
        self.conn_string = (
            f"postgresql://{settings.POSTGRES_USER}:{settings.POSTGRES_PASSWORD}@"
            f"{settings.POSTGRES_SERVER}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}"
        )
        self._pool: AsyncConnectionPool | None = None

    async def initialize(self) -> None:
        if self._pool is None:
            self._pool = AsyncConnectionPool(
                conninfo=self.conn_string,
                max_size=settings.POSTGRES_POOL_SIZE,
                kwargs={"autocommit": True},
            )
            await self._pool.open()
            logger.info("checkpoint_connection_pool_opened")

            # Run LangGraph checkpoint schema setup
            async with self._pool.connection() as conn:
                checkpointer = AsyncPostgresSaver(conn, serde=custom_serde)
                await checkpointer.setup()
                logger.info("langgraph_checkpoint_tables_verified")

    async def close(self) -> None:
        if self._pool:
            await self._pool.close()
            self._pool = None
            logger.info("checkpoint_connection_pool_closed")

    @asynccontextmanager
    async def get_checkpointer(self) -> AsyncGenerator[AsyncPostgresSaver, None]:
        if self._pool is None:
            await self.initialize()

        assert self._pool is not None
        async with self._pool.connection() as conn:
            yield AsyncPostgresSaver(conn, serde=custom_serde)


checkpointer_manager = CheckpointManager()