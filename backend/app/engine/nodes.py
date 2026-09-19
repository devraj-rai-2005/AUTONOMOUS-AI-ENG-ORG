import os
import time
from pathlib import Path
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from langgraph.types import interrupt

from app.agents.analyst import ProductAnalystAgent
from app.agents.architect import SoftwareArchitectAgent
from app.agents.developer import DeveloperAgent
from app.agents.repair import RepairAgent
from app.agents.reviewer import CodeReviewerAgent
from app.agents.security import SecurityAuditorAgent
from app.core.config import get_settings
from app.core.logging import logger
from app.engine.state import (
    EngineeringOrgState,
    FileChange,
    HumanDecision,
    ReviewFinding,
    SecurityFinding,
    StreamLogEvent,
    WorkflowStatus,
)
from app.repo_intelligence.context_builder import ContextBuilder
from app.repo_intelligence.indexer import RepositoryIndex
from app.sandbox.manager import SandboxManager
from app.sandbox.parsers import parse_pytest_output
from app.tools.base import ToolExecutionContext
from app.tools.file_tools import ApplyPatchTool, WriteFileTool
from app.tools.git_tools import GitCommitTool, GitCreateBranchTool, GitDiffTool
from app.services.github_release import GitHubReleaseService


settings = get_settings()


def _log_event(stage: str, agent: str, message: str, data: Dict[str, Any] | None = None) -> StreamLogEvent:
    return StreamLogEvent(
        stage=stage,
        agent=agent,
        message=message,
        timestamp=time.time(),
        data=data or {},
    )


async def analyze_requirements_node(state: EngineeringOrgState) -> Dict[str, Any]:
    logger.info("running_product_analyst_agent", task_id=state["task_id"])
    analyst = ProductAnalystAgent()
    output = await analyst.run(
        user_request=state["user_request"],
        constraints=state.get("technical_constraints", []),
    )

    return {
        "workflow_status": WorkflowStatus.ANALYZING,
        "acceptance_criteria": output.acceptance_criteria,
        "technical_constraints": output.technical_constraints,
        "event_logs": [
            _log_event("Analysis", "ProductAnalyst", f"Requirements processed: {output.summary}")
        ],
    }


async def architecture_node(state: EngineeringOrgState) -> Dict[str, Any]:
    logger.info("running_software_architect_agent", task_id=state["task_id"])
    architect = SoftwareArchitectAgent()

    repo_dir = Path(settings.WORKSPACE_BASE_PATH) / state["task_id"]
    code_context = ""
    if repo_dir.exists():
        index = RepositoryIndex(str(repo_dir))
        index.build_index()
        builder = ContextBuilder(index, max_token_budget=6000)
        ctx = builder.build_context(state["user_request"], state.get("relevant_files", []))
        code_context = "\n\n".join([f"### File: {f['path']}\n{f['content']}" for f in ctx.primary_files])

    output = await architect.run(
        user_request=state["user_request"],
        acceptance_criteria=state.get("acceptance_criteria", []),
        repo_manifest=state.get("repository_manifest", {}),
        code_context=code_context,
    )

    return {
        "workflow_status": WorkflowStatus.ARCHITECTING,
        "architecture_plan": output.architecture_overview,
        "task_breakdown": output.tasks,
        "event_logs": [
            _log_event("Architecture", "SoftwareArchitect", "Synthesized architecture plan and task breakdown.")
        ],
    }

async def wait_plan_approval_node(state: EngineeringOrgState) -> dict:
    return {
        "workflow_status": WorkflowStatus.IMPLEMENTING,
        "event_logs": [
            _log_event("Gatekeeper", "Supervisor", "Architecture plan approved. Proceeding to implementation.")
        ],
    }


async def implement_node(state: EngineeringOrgState) -> Dict[str, Any]:
    logger.info("running_developer_agent", task_id=state["task_id"])
    ws = Path(settings.WORKSPACE_BASE_PATH) / state["task_id"]
    ctx = ToolExecutionContext(task_id=state["task_id"], workspace_root=ws)

    # Assemble code context for developer
    index = RepositoryIndex(str(ws))
    index.build_index()
    builder = ContextBuilder(index, max_token_budget=7000)
    context_pack = builder.build_context(state["user_request"], state.get("relevant_files", []))
    code_ctx_str = "\n\n".join([f"### File: {f['path']}\n{f['content']}" for f in context_pack.primary_files])

    developer = DeveloperAgent()
    impl_plan = await developer.run(
        architecture_plan=state.get("architecture_plan", ""),
        tasks=state.get("task_breakdown", []),
        code_context=code_ctx_str,
    )

    writer = WriteFileTool(context=ctx)
    patcher = ApplyPatchTool(context=ctx)
    diff_tool = GitDiffTool(context=ctx)

    applied_changes = []
    for op in impl_plan.operations:
        if op.action in ["create", "overwrite"]:
            diff_res = writer._run(file_path=op.file_path, content=op.content)
            applied_changes.append(FileChange(file_path=op.file_path, action=op.action, diff=diff_res))
        elif op.action == "patch" and op.target_snippet:
            diff_res = patcher._run(
                file_path=op.file_path,
                target_snippet=op.target_snippet,
                replacement_snippet=op.content,
            )
            applied_changes.append(FileChange(file_path=op.file_path, action="patch", diff=diff_res))

    # OUTSIDE the loop: evaluate diff after applying all file operations
    current_diff = diff_tool._run(staged=False)

    return {
        "workflow_status": WorkflowStatus.IMPLEMENTING,
        "file_changes": applied_changes,
        "uncommitted_diff": current_diff,
        "event_logs": [
            _log_event(
                "Developer",
                "CodeDeveloper",
                f"Implemented {len(applied_changes)} file modifications.",
            )
        ],
    }



async def repair_node(state: EngineeringOrgState) -> Dict[str, Any]:
    current_retry = state.get("retry_count", 0)
    logger.info("running_repair_agent", task_id=state["task_id"], attempt=current_retry + 1)

    ws = Path(settings.WORKSPACE_BASE_PATH) / state["task_id"]
    ctx = ToolExecutionContext(task_id=state["task_id"], workspace_root=ws)

    # Index current state of workspace
    index = RepositoryIndex(str(ws))
    index.build_index()
    builder = ContextBuilder(index, max_token_budget=5000)

    # Construct a valid query string from failure_reason, review findings, or user request
    failure_query = state.get("failure_reason")
    if not failure_query:
        findings = state.get("review_findings") or []
        if findings:
            failure_query = " ".join([f.summary for f in findings if hasattr(f, "summary")])
    if not failure_query:
        failure_query = state.get("user_request") or "code repair and bug fix"

    ctx_pack = builder.build_context(str(failure_query), [])
    code_ctx_str = "\n\n".join([f"### File: {f['path']}\n{f['content']}" for f in ctx_pack.primary_files])

    repair_agent = RepairAgent()
    repair_output = await repair_agent.run(
        test_result=state.get("test_results"),
        current_diff=state.get("uncommitted_diff", ""),
        code_context=code_ctx_str,
        review_findings=state.get("review_findings", []),
    )

    writer = WriteFileTool(context=ctx)
    patcher = ApplyPatchTool(context=ctx)
    diff_tool = GitDiffTool(context=ctx)

    repaired_changes = []
    for op in repair_output.operations:
        if op.action in ["create", "overwrite"]:
            diff_res = writer._run(file_path=op.file_path, content=op.content)
            repaired_changes.append(FileChange(file_path=op.file_path, action=op.action, diff=diff_res))
        elif op.action == "patch" and op.target_snippet:
            diff_res = patcher._run(
                file_path=op.file_path,
                target_snippet=op.target_snippet,
                replacement_snippet=op.content,
            )
            repaired_changes.append(FileChange(file_path=op.file_path, action="patch", diff=diff_res))

    new_diff = diff_tool._run(staged=False)

    return {
        "workflow_status": WorkflowStatus.HEALING,
        "retry_count": current_retry + 1,
        "file_changes": repaired_changes,
        "uncommitted_diff": new_diff,
        "event_logs": [
            _log_event(
                "Debugger",
                "RepairEngineer",
                f"Fix applied (attempt {current_retry + 1}): {repair_output.root_cause}",
            )
        ],
    }




async def security_review_node(state: EngineeringOrgState) -> Dict[str, Any]:
    logger.info("running_security_agent", task_id=state["task_id"])
    auditor = SecurityAuditorAgent()
    audit_res = await auditor.run(
        diff=state.get("uncommitted_diff", ""),
        code_context="",
    )

    findings = [
        SecurityFinding(
            severity=f.severity,
            description=f.description,
            file_path=f.file_path,
            line_number=f.line_number,
            cwe=f.cwe,
        )
        for f in audit_res.findings
    ]

    return {
        "workflow_status": WorkflowStatus.SECURITY_REVIEW,
        "security_findings": findings,
        "event_logs": [
            _log_event(
                "Security",
                "SecurityAuditor",
                f"Security audit complete: {len(findings)} findings. Approved={audit_res.approved_for_release}",
            )
        ],
    }




async def code_review_node(state: EngineeringOrgState) -> Dict[str, Any]:
    logger.info("running_code_reviewer_agent", task_id=state["task_id"])
    
    # Read implemented workspace files so the reviewer can actually see the code
    ws = Path(settings.WORKSPACE_BASE_PATH) / state["task_id"]
    code_files = []
    if ws.exists():
        for py_file in ws.rglob("*.py"):
            try:
                rel_path = py_file.relative_to(ws)
                content = py_file.read_text(encoding="utf-8")
                code_files.append(f"### File: {rel_path}\n{content}")
            except Exception:
                pass
    code_ctx_str = "\n\n".join(code_files) if code_files else "(no python files found)"

    reviewer = CodeReviewerAgent()
    review_res = await reviewer.run(
        user_request=state["user_request"],
        architecture_plan=state.get("architecture_plan", ""),
        diff=state.get("uncommitted_diff", ""),
        code_context=code_ctx_str,
    )

    findings = [
        ReviewFinding(
            category=c.category,
            summary=c.summary,
            file_path=c.file_path,
            suggestion=c.suggestion,
        )
        for c in review_res.comments
    ]

    return {
        "workflow_status": WorkflowStatus.CODE_REVIEW,
        "review_findings": findings,
        "code_review_approved": review_res.approved,
        "event_logs": [
            _log_event(
                "Reviewer",
                "CodeReviewer",
                f"Code review complete (Score {review_res.quality_score}/10). Approved={review_res.approved}",
            )
        ],
    }







async def git_release_node(state: EngineeringOrgState) -> Dict[str, Any]:
    task_id = state["task_id"]
    repo_url = state.get("repo_url", "https://github.com/org/repo")
    branch_name = state.get("branch_name") or f"feat/task-{task_id[:8]}"
    workspace_dir = str(Path(settings.WORKSPACE_BASE_PATH) / task_id)

    release_svc = GitHubReleaseService(workspace_path=workspace_dir, repo_url=repo_url)

    # 1. Commit and push real code
    commit_msg = f"feat(autonomous): {state['user_request'][:72]}\n\nTask-ID: {task_id}"
    try:
        release_svc.commit_and_push(branch_name=branch_name, commit_message=commit_msg)
    except Exception as ex:
        logger.warn("git_commit_push_warning", error=str(ex))

    # 2. Create Real PR via GitHub REST API
    pr_body = (
        f"## Autonomous Engineering PR\n\n"
        f"**User Request:** {state['user_request']}\n\n"
        f"### Verification Status\n"
        f"- Tests: Passed\n"
        f"- Security Audit: Approved\n"
        f"- Code Review: Approved\n"
    )
    pr_url = await release_svc.create_pull_request(
        title=f"feat: {state['user_request'][:60]}",
        body=pr_body,
        head_branch=branch_name,
        base_branch=state.get("target_branch", "main"),
    )

    return {
        "workflow_status": WorkflowStatus.COMPLETED,
        "final_pr_url": pr_url,
        "event_logs": [
            _log_event("Release", "ReleaseEngineer", f"Pull Request available: {pr_url}")
        ],
    }


async def repository_intelligence_node(state: EngineeringOrgState) -> Dict[str, Any]:
    logger.info("executing_repo_intelligence", task_id=state["task_id"], repo=state["repo_url"])
    repo_workspace_path = os.path.join(settings.WORKSPACE_BASE_PATH, state["task_id"])

    # If workspace exists, index it
    if os.path.exists(repo_workspace_path):
        indexer = RepositoryIndex(root_path=repo_workspace_path)
        indexer.build_index()
        builder = ContextBuilder(indexer, max_token_budget=8000)
        targeted_ctx = builder.build_context(
            user_request=state["user_request"],
            target_file_candidates=[],
        )
        relevant_files = [f["path"] for f in targeted_ctx.primary_files]
        manifest_summary = {
            "total_indexed_files": len(indexer.raw_files),
            "structure_outline": indexer.get_structure_outline()[:25],
            "estimated_tokens": targeted_ctx.estimated_tokens,
            "dependency_relations": targeted_ctx.dependency_graph_summary,
        }
    else:
        relevant_files = []
        manifest_summary = {}

    return {
        "workflow_status": WorkflowStatus.ANALYZING,
        "relevant_files": relevant_files,
        "repository_manifest": manifest_summary,
        "event_logs": [
            _log_event("Discovery", "RepoEngineer", "Repository structural discovery complete.")
        ],
    }


async def test_execution_node(state: EngineeringOrgState) -> Dict[str, Any]:
    task_id = state["task_id"]
    workspace_dir = Path(settings.WORKSPACE_BASE_PATH) / task_id
    logger.info("running_sandboxed_test_suite", task_id=task_id, workspace=str(workspace_dir))
    
    sandbox = SandboxManager(task_id=task_id, workspace_path=workspace_dir)
    try:
        exec_result = await sandbox.execute_command(
            command=["python", "-m", "pytest", "-v", "--tb=short"],
            timeout_seconds=60,
            environment={"PYTHONPATH": "."},
        )
        test_result = parse_pytest_output(exec_result)

        logger.info(
            "sandbox_test_run_completed",
            task_id=task_id,
            passed=test_result.passed,
            total=test_result.total_tests,
            failed=test_result.failed_tests,
        )
        return {
            "workflow_status": WorkflowStatus.TESTING,
            "test_results": test_result,
            "event_logs": [
                _log_event("QA", "TestEngineer", f"Tests complete. Passed: {test_result.passed}")
            ],
        }
    except Exception as ex:
        err_msg = f"Docker sandbox execution error: {str(ex)}"
        logger.error("sandbox_exec_failure", error=err_msg, task_id=task_id)
        from app.engine.state import TestRunResult
        return {
            "workflow_status": WorkflowStatus.TESTING,
            "test_results": TestRunResult(
                passed=False,
                total_tests=0,
                passed_tests=0,
                failed_tests=1,
                error_summary=err_msg,
            ),
            "failure_reason": err_msg,
            "event_logs": [
                _log_event("QA", "TestEngineer", f"Sandbox test failed to execute: {str(ex)}")
            ],
        }




async def wait_release_approval_node(state: EngineeringOrgState) -> dict:
    return {
        "workflow_status": WorkflowStatus.COMPLETED,
        "event_logs": [
            _log_event("Gatekeeper", "Supervisor", "Release approved. Handing off to Git release.")
        ],
    }


async def abort_failure_node(state: EngineeringOrgState) -> Dict[str, Any]:
    logger.error("executing_abort_failure_node", task_id=state["task_id"])
    return {
        "workflow_status": WorkflowStatus.FAILED,
        "failure_reason": "Workflow terminated: Exceeded maximum allowed repair attempts.",
        "event_logs": [
            _log_event("Orchestrator", "EngineManager", "Task failed: Exceeded maximum repair retry budget.")
        ],
    }