import uuid
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class CreateTaskRequest(BaseModel):
    project_id: Optional[uuid.UUID] = None
    repo_url: str = Field(..., description="Target repository URL (e.g. https://github.com/org/repo)")
    user_request: str = Field(..., min_length=10, description="Feature description or bug fix requirement")
    technical_constraints: List[str] = Field(default_factory=list)
    acceptance_criteria: List[str] = Field(default_factory=list)
    target_branch: str = Field(default="main")


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    status: str
    user_request: str
    branch_name: Optional[str] = None
    architecture_plan: Optional[str] = None
    uncommitted_diff: Optional[str] = None
    pull_request_url: Optional[str] = None
    failure_reason: Optional[str] = None
    retry_count: int = 0