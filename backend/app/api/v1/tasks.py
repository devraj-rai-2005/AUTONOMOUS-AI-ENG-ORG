import uuid
from typing import Any
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from langgraph.types import Command
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.engine.state import EngineeringOrgState, WorkflowStatus
from app.models.project import EngineeringTask, Project
from app.schemas.approval import ApprovalSubmissionRequest
from app.schemas.task import CreateTaskRequest, TaskResponse
from app.services.runner import workflow_bus
from app.services.workspace import WorkspaceService

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post("", response_model=TaskResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_engineering_task(
    payload: CreateTaskRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session),
) -> Any:
    # Resolve or create parent Project
    project_id = payload.project_id
    if not project_id:
        project = Project(
            name=payload.repo_url.split("/")[-1].replace(".git", ""),
            repo_url=payload.repo_url,
            default_branch=payload.target_branch,
        )
        db.add(project)
        await db.flush()
        project_id = project.id

    # Create Task Record
    task_id = uuid.uuid4()
    task = EngineeringTask(
        id=task_id,
        project_id=project_id,
        user_request=payload.user_request,
        technical_constraints=payload.technical_constraints,
        acceptance_criteria=payload.acceptance_criteria,
        target_branch=payload.target_branch,
        status=WorkflowStatus.PENDING,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    # Provision workspace
    WorkspaceService.provision_workspace(
        task_id=str(task_id),
        repo_url=payload.repo_url,
        branch=payload.target_branch,
    )

    # Prepare initial LangGraph state
    initial_state: EngineeringOrgState = {
        "task_id": str(task_id),
        "project_id": str(project_id),
        "repo_url": payload.repo_url,
        "branch_name": f"ai-eng/{str(task_id)[:8]}",
        "base_commit": payload.target_branch,
        "user_request": payload.user_request,
        "technical_constraints": payload.technical_constraints,
        "acceptance_criteria": payload.acceptance_criteria,
        "repository_manifest": {},
        "relevant_files": [],
        "architecture_plan": None,
        "task_breakdown": [],
        "file_changes": [],
        "uncommitted_diff": None,
        "test_results": None,
        "security_findings": [],
        "review_findings": [],
        "retry_count": 0,
        "max_retries": 3,
        "failure_reason": None,
        "plan_approval": None,
        "plan_feedback": None,
        "release_approval": None,
        "release_feedback": None,
        "event_logs": [],
        "workflow_status": WorkflowStatus.PENDING,
        "final_pr_url": None,
    }

    # Dispatch graph in background
    background_tasks.add_task(workflow_bus.run_workflow, str(task_id), initial_state)

    return task


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_details(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
) -> Any:
    stmt = select(EngineeringTask).where(EngineeringTask.id == task_id)
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("/{task_id}/approval", status_code=status.HTTP_200_OK)
async def submit_human_approval(
    task_id: uuid.UUID,
    approval: ApprovalSubmissionRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    stmt = select(EngineeringTask).where(EngineeringTask.id == task_id)
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Resume graph execution using LangGraph Command
    resume_cmd = Command(
        resume={"decision": approval.decision, "feedback": approval.feedback}
    )
    background_tasks.add_task(
        workflow_bus.run_workflow, str(task_id), None, resume_cmd
    )

    return {
        "status": "resumed",
        "task_id": str(task_id),
        "decision": approval.decision,
    }