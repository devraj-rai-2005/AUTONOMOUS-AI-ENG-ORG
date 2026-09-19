import asyncio
from logging.config import fileConfig
from pathlib import Path
import importlib

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# 1. Import application settings and Base
from app.core.config import get_settings
from app.models.project import Base

# 2. Dynamically import all model files in app/models so Alembic detects all tables
models_dir = Path(__file__).resolve().parent.parent / "app" / "models"
for model_file in models_dir.glob("*.py"):
    if not model_file.name.startswith("__"):
        importlib.import_module(f"app.models.{model_file.stem}")

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set the target metadata for autogenerate support
target_metadata = Base.metadata

# Inject the application's actual database URL
settings = get_settings()
config.set_main_option("sqlalchemy.url", str(settings.SQLALCHEMY_DATABASE_URI))


def include_object(object, name, type_, reflected, compare_to):
    """Filter out LangGraph checkpoint tables so Alembic does not touch or drop them."""
    if type_ == "table" and (name.startswith("checkpoint") or name == "checkpoints"):
        return False
    if type_ == "index" and name and "checkpoint" in name:
        return False
    return True


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_object=include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode with an async engine."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()