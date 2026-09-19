from __future__ import annotations

import operator
from enum import Enum
from typing import Annotated, Any, Dict, List, Optional
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

# Python 3.10 compatibility fallback for StrEnum
try:
    from enum import StrEnum
except ImportError:
    class StrEnum(str, Enum):
        pass


class WorkflowStatus(StrEnum):
    PENDING = "pending"
    ANALYZING = "analyzing"
    ARCHITECTING = "architecting"
    WAITING_PLAN_APPROVAL = "waiting_plan_approval"
    IMPLEMENTING = "implementing"
    TESTING = "testing"
    HEALING = "healing"
    SECURITY_REVIEW = "security_review"
    CODE_REVIEW = "code_review"
    WAITING_RELEASE_APPROVAL = "waiting_release_approval"
    COMPLETED = "completed"
    FAILED = "failed"


class HumanDecision(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"
    CHANGES_REQUESTED = "changes_requested"


class FailureClassification(StrEnum):
    SYNTAX_ERROR = "syntax_error"
    UNIT_TEST_FAILURE = "unit_test_failure"
    INTEGRATION_TEST_FAILURE = "integration_test_failure"
    LINT_OR_STYLE_VIOLATION = "lint_or_style_violation"
    SECURITY_RISK = "security_risk"
    TIMEOUT_EXCEEDED = "timeout_exceeded"
    ENVIRONMENT_OR_DEPENDENCY = "environment_or_dependency"
    UNKNOWN = "unknown"


# --- Domain Schemas ---

class TaskItem(BaseModel):
    id: str
    title: str
    description: str
    target_files: List[str] = Field(default_factory=list)
    completed: bool = False


class FileChange(BaseModel):
    file_path: str
    action: str  # "create", "modify", "delete"
    diff: str
    content: Optional[str] = None


class TestRunResult(BaseModel):
    passed: bool
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    runtime_seconds: float = 0.0
    stdout: str = ""
    stderr: str = ""
    failure_classification: Optional[FailureClassification] = None


class SecurityFinding(BaseModel):
    severity: str  # "CRITICAL", "HIGH", "MEDIUM", "LOW"
    description: str
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    cwe: Optional[str] = None


class ReviewFinding(BaseModel):
    category: str  # "architecture", "maintainability", "style", "regression"
    summary: str
    file_path: Optional[str] = None
    suggestion: str


class StreamLogEvent(BaseModel):
    stage: str
    agent: str
    message: str
    timestamp: float
    data: Dict[str, Any] = Field(default_factory=dict)


# --- Reducers ---

def merge_lists(existing: List[Any], new_items: List[Any]) -> List[Any]:
    """Appends new items while maintaining strict append-only idempotency."""
    if not new_items:
        return existing
    return existing + new_items


def merge_dicts(existing: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    """Shallow merge with new values overwriting matching keys."""
    res = existing.copy()
    res.update(updates)
    return res


# --- LangGraph Root State ---

class EngineeringOrgState(TypedDict):
    # Workflow Identifiers
    task_id: str
    project_id: str
    repo_url: str
    branch_name: str
    base_commit: str

    # Direct User Intent
    user_request: str
    technical_constraints: List[str]
    acceptance_criteria: List[str]

    # Analysis & Architecture Artefacts
    repository_manifest: Dict[str, Any]
    relevant_files: List[str]
    architecture_plan: Optional[str]
    task_breakdown: List[TaskItem]

    # Implementation Artefacts (accumulative)
    file_changes: Annotated[List[FileChange], merge_lists]
    uncommitted_diff: Optional[str]

    # Verification & Quality Checks
    test_results: Optional[TestRunResult]
    security_findings: Annotated[List[SecurityFinding], merge_lists]
    review_findings: Annotated[List[ReviewFinding], merge_lists]
    code_review_approved: Optional[bool]

    # Iteration & Self-Healing Guardrails
    retry_count: int
    max_retries: int = Field(default=4, description="Maximum self-healing attempts")
    failure_reason: Optional[str]

    # Human-in-the-Loop Interruption Payloads
    plan_approval: Optional[HumanDecision]
    plan_feedback: Optional[str]
    release_approval: Optional[HumanDecision]
    release_feedback: Optional[str]

    # Execution Logs (Streamed out to UI via SSE/WebSockets)
    event_logs: Annotated[List[StreamLogEvent], merge_lists]

    # Global FSM Lifecycle
    workflow_status: WorkflowStatus
    final_pr_url: Optional[str]