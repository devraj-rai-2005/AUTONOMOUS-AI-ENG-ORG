import asyncio
import shutil
import tempfile
import time
from pathlib import Path
from typing import List
import git
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from app.core.config import get_settings
from app.core.logging import logger
from app.engine.graph import build_engineering_graph
from app.engine.state import EngineeringOrgState, HumanDecision, WorkflowStatus
from app.evaluation.benchmark_data import BENCHMARK_SCENARIOS
from app.evaluation.evaluator import BenchmarkEvaluator
from app.evaluation.schemas import BenchmarkScenario, BenchmarkSummary, ScenarioScorecard
from app.sandbox.manager import SandboxManager
from app.sandbox.parsers import parse_pytest_output
from app.tools.git_tools import GitDiffTool
from app.tools.base import ToolExecutionContext

settings = get_settings()


class BenchmarkHarness:
    """Orchestrates end-to-end benchmark suites against the LangGraph engineering workflow."""

    def __init__(self, scenarios: List[BenchmarkScenario] | None = None) -> None:
        self.scenarios = scenarios or BENCHMARK_SCENARIOS

    def _setup_scenario_workspace(self, root: Path, scenario: BenchmarkScenario) -> None:
        """Seeds initial files, tests, and initializes a clean git tracking repo."""
        root.mkdir(parents=True, exist_ok=True)

        # Write initial repo files
        for rel_path, content in scenario.initial_files.items():
            file_p = root / rel_path
            file_p.parent.mkdir(parents=True, exist_ok=True)
            file_p.write_text(content, encoding="utf-8")

        # Write existing tests
        for rel_path, content in scenario.existing_tests.items():
            file_p = root / rel_path
            file_p.parent.mkdir(parents=True, exist_ok=True)
            file_p.write_text(content, encoding="utf-8")

        # Initialize Git repo
        repo = git.Repo.init(root)
        repo.git.add(A=True)
        author = git.Actor("Benchmark Setup", "bench@test.org")
        repo.index.commit("Initial scenario baseline", author=author, committer=author)

        # Write hidden validation tests (uncommitted to git index)
        for rel_path, content in scenario.hidden_validation_tests.items():
            file_p = root / rel_path
            file_p.parent.mkdir(parents=True, exist_ok=True)
            file_p.write_text(content, encoding="utf-8")

    async def execute_scenario(self, scenario: BenchmarkScenario) -> ScenarioScorecard:
        logger.info("starting_benchmark_scenario", scenario_id=scenario.id)
        start_time = time.perf_counter()

        with tempfile.TemporaryDirectory(prefix=f"bench_{scenario.id}_") as tmp_dir:
            ws_path = Path(tmp_dir)
            self._setup_scenario_workspace(ws_path, scenario)

            task_id = f"eval-{scenario.id}"
            thread_config = {"configurable": {"thread_id": task_id}}

            # Construct initial state
            state: EngineeringOrgState = {
                "task_id": task_id,
                "project_id": "eval-project",
                "repo_url": "file://" + str(ws_path),
                "branch_name": f"eval/{scenario.id}",
                "base_commit": "main",
                "user_request": scenario.user_request,
                "technical_constraints": scenario.technical_constraints,
                "acceptance_criteria": scenario.acceptance_criteria,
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

            # Temporarily point WORKSPACE_BASE_PATH to temporary root
            original_ws = settings.WORKSPACE_BASE_PATH
            settings.WORKSPACE_BASE_PATH = str(ws_path.parent)

            checkpointer = MemorySaver()
            graph = build_engineering_graph(checkpointer=checkpointer)
            sandbox = SandboxManager(task_id=task_id, workspace_path=ws_path)

            try:
                # 1. Run until first interrupt (Architecture Approval Gate)
                async for _ in graph.astream(state, config=thread_config):
                    pass

                # Check if paused for plan approval; auto-approve in evaluation mode
                checkpoint_1 = await graph.aget_state(thread_config)
                if checkpoint_1.next and "wait_plan_approval" in checkpoint_1.next:
                    cmd = Command(
                        resume={"decision": HumanDecision.APPROVED, "feedback": "Auto-approved for eval."}
                    )
                    async for _ in graph.astream(cmd, config=thread_config):
                        pass

                # 2. Check if paused for release approval; auto-approve in evaluation mode
                checkpoint_2 = await graph.aget_state(thread_config)
                if checkpoint_2.next and "wait_release_approval" in checkpoint_2.next:
                    cmd = Command(
                        resume={"decision": HumanDecision.APPROVED, "feedback": "Auto-approved for eval."}
                    )
                    async for _ in graph.astream(cmd, config=thread_config):
                        pass

                # Final state inspection
                final_state = await graph.aget_state(thread_config)
                completed = final_state.values.get("workflow_status") == WorkflowStatus.COMPLETED
                repair_loops = final_state.values.get("retry_count", 0)

                # Extract diff
                tool_ctx = ToolExecutionContext(task_id=task_id, workspace_root=ws_path)
                diff_tool = GitDiffTool(context=tool_ctx)
                git_diff = diff_tool._run(staged=False)

                # 3. Validation Evaluations
                # Check regression on original tests
                reg_res = await sandbox.execute_command(
                    ["pytest", "tests/test_existing.py", "-v"], timeout_seconds=60
                )
                existing_passed = parse_pytest_output(reg_res).passed

                # Run hidden validation test suite
                validation_passed = await BenchmarkEvaluator.run_hidden_validation_tests(sandbox)

                # Check blast radius boundary violations
                violations = BenchmarkEvaluator.check_blast_radius(
                    ws_path, scenario.expected_modified_files
                )

                # Score using LLM-as-a-judge
                judge_score = None
                try:
                    judge_score = await BenchmarkEvaluator.judge_code_quality(
                        user_request=scenario.user_request,
                        acceptance_criteria=scenario.acceptance_criteria,
                        git_diff=git_diff,
                    )
                except Exception as ex:
                    logger.warn("llm_judge_scoring_skipped", reason=str(ex))

                runtime = time.perf_counter() - start_time
                overall_score = BenchmarkEvaluator.compute_composite_score(
                    existing_passed=existing_passed,
                    validation_passed=validation_passed,
                    blast_radius_violations=violations,
                    judge=judge_score,
                )

                return ScenarioScorecard(
                    scenario_id=scenario.id,
                    completed=completed,
                    existing_tests_passed=existing_passed,
                    validation_tests_passed=validation_passed,
                    blast_radius_violations=violations,
                    repair_loops_used=repair_loops,
                    runtime_seconds=round(runtime, 2),
                    total_tokens=0,
                    estimated_cost_usd=0.0,
                    judge_score=judge_score,
                    overall_score=overall_score,
                )
            finally:
                settings.WORKSPACE_BASE_PATH = original_ws
                sandbox.cleanup()

    async def run_all(self) -> BenchmarkSummary:
        scorecards: List[ScenarioScorecard] = []
        for s in self.scenarios:
            card = await self.execute_scenario(s)
            scorecards.append(card)

        total = len(scorecards)
        completed = sum(1 for c in scorecards if c.completed and c.validation_tests_passed)
        pass_rate = (completed / total * 100.0) if total > 0 else 0.0
        avg_runtime = sum(c.runtime_seconds for c in scorecards) / total if total > 0 else 0.0
        avg_repair = sum(c.repair_loops_used for c in scorecards) / total if total > 0 else 0.0

        return BenchmarkSummary(
            total_scenarios=total,
            completed_scenarios=completed,
            pass_rate_percentage=round(pass_rate, 2),
            avg_runtime_seconds=round(avg_runtime, 2),
            avg_repair_loops=round(avg_repair, 2),
            total_cost_usd=0.0,
            scorecards=scorecards,
        )