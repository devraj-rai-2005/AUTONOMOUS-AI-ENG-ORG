from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from enum import Enum
try:
    from enum import StrEnum
except ImportError:
    class StrEnum(str, Enum):
        pass


class BenchmarkCategory(StrEnum):
    FEATURE_ADDITION = "feature_addition"
    BUG_FIX = "bug_fix"
    SECURITY_REMEDIATION = "security_remediation"
    REFACTORING = "refactoring"


class BenchmarkScenario(BaseModel):
    id: str = Field(..., description="Unique scenario slug, e.g., 'fastapi_oauth_jwt'")
    title: str
    category: BenchmarkCategory
    user_request: str
    technical_constraints: List[str] = Field(default_factory=list)
    acceptance_criteria: List[str] = Field(default_factory=list)
    initial_files: Dict[str, str] = Field(
        ..., description="Initial repository files (relative path -> raw content)"
    )
    existing_tests: Dict[str, str] = Field(
        ..., description="Existing test suite verifying pre-change behavior"
    )
    hidden_validation_tests: Dict[str, str] = Field(
        ..., description="Hidden golden test suite used exclusively by the evaluation harness"
    )
    expected_modified_files: List[str] = Field(
        ..., description="Permitted files to touch; changes outside this set penalize the blast radius score"
    )


class LLMJudgeScore(BaseModel):
    architecture_score: int = Field(..., ge=1, le=10)
    maintainability_score: int = Field(..., ge=1, le=10)
    security_score: int = Field(..., ge=1, le=10)
    rationale: str


class ScenarioScorecard(BaseModel):
    scenario_id: str
    completed: bool
    existing_tests_passed: bool
    validation_tests_passed: bool
    blast_radius_violations: List[str] = Field(default_factory=list)
    repair_loops_used: int
    runtime_seconds: float
    total_tokens: int
    estimated_cost_usd: float
    judge_score: Optional[LLMJudgeScore] = None
    overall_score: float = Field(..., ge=0.0, le=100.0)


class BenchmarkSummary(BaseModel):
    total_scenarios: int
    completed_scenarios: int
    pass_rate_percentage: float
    avg_runtime_seconds: float
    avg_repair_loops: float
    total_cost_usd: float
    scorecards: List[ScenarioScorecard]