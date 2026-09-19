from pathlib import Path
from typing import List, Set
from langchain_core.prompts import ChatPromptTemplate
from app.agents.factory import LLMFactory
from app.evaluation.schemas import LLMJudgeScore, ScenarioScorecard
from app.sandbox.manager import SandboxManager
from app.sandbox.parsers import parse_pytest_output


LLM_JUDGE_PROMPT = """You are an elite Senior Staff Engineer serving as an automated code evaluation judge.
Review the user's initial request, the acceptance criteria, and the generated git diff.

Score the solution on 3 dimensions (1-10 integer scale):
1. Architecture Score: Adherence to idioms, modular design, and appropriate component boundaries.
2. Maintainability Score: Readability, naming conventions, docstrings, and minimal disruption.
3. Security Score: Safe error handling, lack of injection vectors, and no hardcoded credentials.

Provide a concise, critical rationale justifying the scores.
"""


class BenchmarkEvaluator:
    """Evaluates task execution across functional tests, non-regression checks, and LLM code review."""

    @staticmethod
    def check_blast_radius(
        workspace_root: Path,
        expected_files: List[str],
    ) -> List[str]:
        """Detects files that were modified outside the expected blast radius boundary."""
        allowed: Set[str] = {f.replace("\\", "/") for f in expected_files}
        violations = []

        for p in workspace_root.rglob("*"):
            if not p.is_file() or ".git" in p.parts:
                continue
            rel_str = str(p.relative_to(workspace_root)).replace("\\", "/")
            if rel_str.startswith("tests/test_hidden_validation"):
                continue
            # If not in allowed set and was modified or created
            if rel_str not in allowed and not rel_str.startswith("tests/"):
                violations.append(rel_str)

        return violations

    @staticmethod
    async def run_hidden_validation_tests(
        sandbox: SandboxManager,
    ) -> bool:
        """Executes the hidden validation test suite inside the Docker sandbox."""
        exec_res = await sandbox.execute_command(
            command=["pytest", "tests/test_hidden_validation.py", "-v"],
            timeout_seconds=60,
        )
        parsed = parse_pytest_output(exec_res)
        return parsed.passed

    @staticmethod
    async def judge_code_quality(
        user_request: str,
        acceptance_criteria: List[str],
        git_diff: str,
    ) -> LLMJudgeScore:
        """Uses LLM-as-a-judge to grade the resulting diff."""
        llm = LLMFactory.get_chat_model(temperature=0.0)
        structured_judge = llm.with_structured_output(LLMJudgeScore)

        prompt = ChatPromptTemplate.from_messages([
            ("system", LLM_JUDGE_PROMPT),
            (
                "human",
                "User Request:\n{user_request}\n\n"
                "Acceptance Criteria:\n{criteria}\n\n"
                "Git Diff of Changes:\n{diff}",
            ),
        ])

        chain = prompt | structured_judge
        return await chain.ainvoke({
            "user_request": user_request,
            "criteria": "\n".join(acceptance_criteria),
            "diff": git_diff if git_diff.strip() else "(no changes applied)",
        })

    @classmethod
    def compute_composite_score(
        cls,
        existing_passed: bool,
        validation_passed: bool,
        blast_radius_violations: List[str],
        judge: LLMJudgeScore | None,
    ) -> float:
        """
        Calculates composite score (0 - 100):
        - 40% Validation Tests (Functional correctness)
        - 20% Non-regression (Existing tests pass)
        - 15% Blast Radius Control (-5% per unauthorized file)
        - 25% LLM Judge (Architecture, Maintainability, Security)
        """
        score = 0.0

        if validation_passed:
            score += 40.0
        if existing_passed:
            score += 20.0

        # Blast radius (15% max, penalty per extraneous file)
        blast_score = max(0.0, 15.0 - (len(blast_radius_violations) * 5.0))
        score += blast_score

        # Judge scoring (25% max)
        if judge:
            avg_judge = (
                judge.architecture_score + judge.maintainability_score + judge.security_score
            ) / 3.0
            score += (avg_judge / 10.0) * 25.0

        return round(score, 2)