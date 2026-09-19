import pytest
from unittest.mock import AsyncMock, patch
from app.agents.analyst import ProductAnalystAgent
from app.agents.architect import SoftwareArchitectAgent
from app.agents.developer import DeveloperAgent
from app.agents.repair import RepairAgent
from app.agents.schemas import (
    ArchitecturePlanOutput,
    CodeImplementationPlan,
    FailureAnalysisOutput,
    RequirementAnalysisOutput,
    SingleFileOperation,
)
from app.engine.state import FailureClassification, TaskItem, TestRunResult


@pytest.mark.asyncio
async def test_product_analyst_agent_structured_output():
    mock_res = RequirementAnalysisOutput(
        summary="Add JWT OAuth2 authentication",
        functional_requirements=["Issue JWT tokens", "Validate token middleware"],
        technical_constraints=["Use python-jose", "FastAPI dependency injection"],
        acceptance_criteria=["Return 401 on expired token", "Return 200 with valid bearer"],
        potential_ambiguities=[],
    )

    with patch.object(ProductAnalystAgent, "run", new_callable=AsyncMock) as mock_run:
        mock_run.return_value = mock_res
        agent = ProductAnalystAgent()
        out = await agent.run("Add JWT auth", ["Use python-jose"])

        assert out.summary == "Add JWT OAuth2 authentication"
        assert len(out.acceptance_criteria) == 2
        assert "Use python-jose" in out.technical_constraints


@pytest.mark.asyncio
async def test_software_architect_agent_structured_output():
    mock_res = ArchitecturePlanOutput(
        architecture_overview="Introduce auth router and JWT service",
        affected_components=["app/api/v1/auth.py", "app/core/security.py"],
        tasks=[
            TaskItem(id="1", title="Create security utils", description="Hash passwords and sign JWT"),
            TaskItem(id="2", title="Mount router", description="Add /auth/token endpoint"),
        ],
        architectural_risks=["Ensure secret key is pulled from environment, not hardcoded"],
    )

    with patch.object(SoftwareArchitectAgent, "run", new_callable=AsyncMock) as mock_run:
        mock_run.return_value = mock_res
        agent = SoftwareArchitectAgent()
        out = await agent.run("Add auth", ["Criteria 1"], {}, "context")

        assert len(out.tasks) == 2
        assert out.affected_components[0] == "app/api/v1/auth.py"


@pytest.mark.asyncio
async def test_repair_agent_self_healing_output():
    mock_res = FailureAnalysisOutput(
        root_cause="Missing jose dependency in auth module causing ImportError",
        faulty_file="app/core/security.py",
        recommended_fix="Replace python-jose with PyJWT",
        operations=[
            SingleFileOperation(
                file_path="app/core/security.py",
                action="patch",
                target_snippet="import jose",
                content="import jwt",
            )
        ],
    )

    with patch.object(RepairAgent, "run", new_callable=AsyncMock) as mock_run:
        mock_run.return_value = mock_res
        agent = RepairAgent()
        test_fail = TestRunResult(
            passed=False,
            stdout="",
            stderr="ImportError: No module named 'jose'",
            failure_classification=FailureClassification.ENVIRONMENT_OR_DEPENDENCY,
        )
        out = await agent.run(test_fail, "", "")

        assert out.faulty_file == "app/core/security.py"
        assert len(out.operations) == 1
        assert out.operations[0].content == "import jwt"