from unittest.mock import AsyncMock, patch
import pytest
from langgraph.checkpoint.memory import MemorySaver
from app.engine.graph import build_engineering_graph
from app.engine.state import (
    EngineeringOrgState,
    HumanDecision,
    TestRunResult,
    WorkflowStatus,
)
from app.agents.schemas import RequirementAnalysisOutput, ArchitecturePlanOutput, TaskItem


@pytest.fixture
def initial_state() -> EngineeringOrgState:
    return {
        "task_id": "test-task-101",
        "project_id": "proj-alpha",
        "repo_url": "https://github.com/org/repo",
        "branch_name": "feature/auth",
        "base_commit": "main",
        "user_request": "Add OAuth2 authentication to FastAPI backend",
        "technical_constraints": ["Use python-jose", "PostgreSQL token store"],
        "acceptance_criteria": ["All tests pass", "Swagger documentation updated"],
        "repository_manifest": {},
        "relevant_files": [],
        "architecture_plan": None,
        "task_breakdown": [],
        "file_changes": [],
        "uncommitted_diff": None,
        "test_results": TestRunResult(passed=True),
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


@pytest.mark.asyncio
async def test_graph_interrupt_and_resume_cycle(initial_state: EngineeringOrgState):
    """Verifies that the graph pauses at the approval interrupt and resumes smoothly with user input."""
    checkpointer = MemorySaver()
    graph = build_engineering_graph(checkpointer=checkpointer)
    thread_config = {"configurable": {"thread_id": initial_state["task_id"]}}

    mock_analysis = RequirementAnalysisOutput(
        summary="Requirement analysis complete",
        functional_requirements=["Auth flow"],
        technical_constraints=[],
        acceptance_criteria=["Tests pass"],
        potential_ambiguities=[],
    )
    mock_arch = ArchitecturePlanOutput(
        architecture_overview="Implementation plan approved for auth",
        affected_components=["app/auth.py"],
        tasks=[TaskItem(id="1", title="Setup auth", description="Implement auth logic")],
        architectural_risks=[],
    )

    with patch("app.agents.analyst.ProductAnalystAgent.run", new_callable=AsyncMock) as mock_analyst, \
         patch("app.agents.architect.SoftwareArchitectAgent.run", new_callable=AsyncMock) as mock_architect:
        
        mock_analyst.return_value = mock_analysis
        mock_architect.return_value = mock_arch

        # 1. Run until first Gate (wait_plan_approval)
        async for event in graph.astream(initial_state, config=thread_config):
            pass

        # Verify execution halted at wait_plan_approval
        checkpoint_state = await graph.aget_state(thread_config)
        assert len(checkpoint_state.next) > 0
        assert "wait_plan_approval" in checkpoint_state.next

        # 2. Inject user approval into state and resume
        await graph.aupdate_state(
            thread_config,
            {"plan_approval": HumanDecision.APPROVED, "plan_feedback": "LGTM! Proceed."},
            as_node="wait_plan_approval",
        )

        async for event in graph.astream(None, config=thread_config):
            pass

        # 3. Verify it halts at the second Gate (wait_release_approval)
        checkpoint_state_2 = await graph.aget_state(thread_config)
        assert len(checkpoint_state_2.next) > 0
        assert "wait_release_approval" in checkpoint_state_2.next

        # 4. Inject final release approval and resume to completion
        await graph.aupdate_state(
            thread_config,
            {"release_approval": HumanDecision.APPROVED, "release_feedback": "Release approved."},
            as_node="wait_release_approval",
        )

        async for event in graph.astream(None, config=thread_config):
            pass

        # 5. Confirm complete execution
        final_state = await graph.aget_state(thread_config)
        assert len(final_state.next) == 0  # Graph successfully reached END
        assert final_state.values["workflow_status"] == WorkflowStatus.COMPLETED
        assert final_state.values["final_pr_url"] is not None