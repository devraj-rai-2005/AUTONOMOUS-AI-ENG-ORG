from __future__ import annotations

import uuid
from typing import Optional
from sqlalchemy import JSON, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class WorkflowRun(Base, TimestampMixin):
    __tablename__ = "workflow_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("engineering_tasks.id", ondelete="CASCADE"), nullable=False
    )
    checkpoint_thread_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    current_node: Mapped[str] = mapped_column(String(128), default="analyze_requirements")
    status: Mapped[str] = mapped_column(String(64), default="running")
    state_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)

    task: Mapped[EngineeringTask] = relationship("EngineeringTask", back_populates="workflow_runs")


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    task_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True, nullable=False)
    agent_name: Mapped[str] = mapped_column(String(128), nullable=False)
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict)