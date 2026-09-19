import tempfile
from pathlib import Path
import pytest
from app.evaluation.evaluator import BenchmarkEvaluator
from app.evaluation.schemas import LLMJudgeScore


def test_composite_score_perfect_run():
    judge = LLMJudgeScore(
        architecture_score=10,
        maintainability_score=10,
        security_score=10,
        rationale="Flawless architectural separation.",
    )
    score = BenchmarkEvaluator.compute_composite_score(
        existing_passed=True,           # +20
        validation_passed=True,         # +40
        blast_radius_violations=[],     # +15
        judge=judge,                    # +25
    )
    assert score == 100.0


def test_composite_score_broken_validation_and_penalties():
    judge = LLMJudgeScore(
        architecture_score=6,
        maintainability_score=6,
        security_score=6,
        rationale="Adequate implementation with minor maintainability flags.",
    )
    score = BenchmarkEvaluator.compute_composite_score(
        existing_passed=True,                           # +20
        validation_passed=False,                        # +0
        blast_radius_violations=["unauthorized.py"],    # 15 - 5 = +10
        judge=judge,                                    # (6/10) * 25 = +15
    )
    assert score == 45.0


def test_blast_radius_violation_detection():
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)

        (root / "app").mkdir()
        (root / "app" / "main.py").write_text("code", encoding="utf-8")
        (root / "app" / "rogue.py").write_text("malicious or stray file", encoding="utf-8")

        violations = BenchmarkEvaluator.check_blast_radius(
            workspace_root=root,
            expected_files=["app/main.py"],
        )

        assert "app/rogue.py" in violations
        assert len(violations) == 1