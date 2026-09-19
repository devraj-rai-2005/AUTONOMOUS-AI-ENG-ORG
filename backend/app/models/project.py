from __future__ import annotations

import uuid
from typing import List, Optional
from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Project(Base, TimestampMixin):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    repo_url: Mapped[str] = mapped_column(String(512), nullable=False)
    default_branch: Mapped[str] = mapped_column(String(128), default="main")

    tasks: Mapped[List[EngineeringTask]] = relationship(
        "EngineeringTask", back_populates="project", cascade="all, delete-orphan"
    )


class EngineeringTask(Base, TimestampMixin):
    __tablename__ = "engineering_tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    user_request: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(64), default="pending", index=True)
    branch_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    target_branch: Mapped[str] = mapped_column(String(128), default="main")

    # Serialized snapshots & artifacts
    technical_constraints: Mapped[list] = mapped_column(JSON, default=list)
    acceptance_criteria: Mapped[list] = mapped_column(JSON, default=list)
    architecture_plan: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    uncommitted_diff: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pull_request_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    failure_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)

    project: Mapped[Project] = relationship("Project", back_populates="tasks")
    workflow_runs: Mapped[List[WorkflowRun]] = relationship(
        "WorkflowRun", back_populates="task", cascade="all, delete-orphan"
    )