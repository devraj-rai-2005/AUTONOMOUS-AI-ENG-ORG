from typing import List, Optional
from pydantic import BaseModel, Field
from app.engine.state import TaskItem


# --- Product Analyst ---

class RequirementAnalysisOutput(BaseModel):
    summary: str = Field(..., description="High-level engineering summary of the requested feature or bug fix.")
    functional_requirements: List[str] = Field(..., description="Itemized functional deliverables.")
    technical_constraints: List[str] = Field(..., description="Inferred or explicitly stated technical constraints.")
    acceptance_criteria: List[str] = Field(..., description="Deterministic, verifiable testable criteria for acceptance.")
    potential_ambiguities: List[str] = Field(default_factory=list, description="Unresolved assumptions made during analysis.")


# --- Software Architect ---

class ArchitecturePlanOutput(BaseModel):
    architecture_overview: str = Field(..., description="System design explanation for the modification.")
    affected_components: List[str] = Field(..., description="List of modules or directories affected.")
    tasks: List[TaskItem] = Field(..., description="Sequenced task breakdown with target files.")
    architectural_risks: List[str] = Field(..., description="Potential regression or design risks to mitigate.")


# --- Software Developer ---

class SingleFileOperation(BaseModel):
    file_path: str = Field(..., description="Relative path of the target file.")
    action: str = Field(..., description="Action type: 'create', 'overwrite', or 'patch'.")
    target_snippet: Optional[str] = Field(None, description="Exact existing code to replace if action is 'patch'.")
    content: str = Field(..., description="Replacement code snippet or full file content.")


class CodeImplementationPlan(BaseModel):
    rationale: str = Field(..., description="Technical rationale for the chosen implementation.")
    operations: List[SingleFileOperation] = Field(..., description="Ordered list of file modifications to execute.")


# --- Repair / Self-Healing ---

class FailureAnalysisOutput(BaseModel):
    root_cause: str = Field(..., description="Detailed diagnosis of why tests or builds failed.")
    faulty_file: str = Field(..., description="Primary file responsible for the failure.")
    recommended_fix: str = Field(..., description="Summary of the corrective action.")
    operations: List[SingleFileOperation] = Field(..., description="File modifications to heal the codebase.")


# --- Security Auditor ---

class SingleSecurityVulnerability(BaseModel):
    severity: str = Field(..., description="CRITICAL, HIGH, MEDIUM, or LOW.")
    cwe: Optional[str] = Field(None, description="Common Weakness Enumeration identifier (e.g. CWE-89).")
    file_path: str = Field(..., description="File where the security issue resides.")
    line_number: Optional[int] = Field(None, description="Line number if identifiable.")
    description: str = Field(..., description="Explanation of the vulnerability.")
    mitigation: str = Field(..., description="Remediation instructions.")


class SecurityAuditOutput(BaseModel):
    approved_for_release: bool = Field(..., description="True if no CRITICAL or HIGH vulnerabilities exist.")
    findings: List[SingleSecurityVulnerability] = Field(default_factory=list)


# --- Code Reviewer ---

class SingleReviewComment(BaseModel):
    category: str = Field(..., description="maintainability, performance, style, or test_coverage.")
    file_path: str = Field(..., description="File reviewed.")
    summary: str = Field(..., description="Summary of the issue.")
    suggestion: str = Field(..., description="Concrete code or architecture improvement.")


class CodeReviewOutput(BaseModel):
    quality_score: int = Field(..., ge=1, le=10, description="Overall code quality score out of 10.")
    approved: bool = Field(..., description="Whether the change passes engineering standards.")
    comments: List[SingleReviewComment] = Field(default_factory=list)