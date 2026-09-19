import re
from app.engine.state import FailureClassification, TestRunResult
from app.sandbox.manager import ExecutionResult


def parse_pytest_output(exec_result: ExecutionResult) -> TestRunResult:
    """
    Extracts total, passed, failed, and skipped metrics from standard pytest terminal outputs
    and identifies failure categories.
    """
    stdout = exec_result.stdout
    stderr = exec_result.stderr
    combined = f"{stdout}\n{stderr}"

    passed_tests = 0
    failed_tests = 0
    total_tests = 0

    # Match summary line: "=== 5 passed, 2 failed in 1.23s ==="
    summary_pattern = re.compile(
        r"=+\s*(?:(?P<passed>\d+)\s+passed)?[,\s]*(?:(?P<failed>\d+)\s+failed)?[,\s]*(?:(?P<skipped>\d+)\s+skipped)?.*in\s+(?P<duration>[\d\.]+)s"
    )

    match = summary_pattern.search(combined)
    runtime = exec_result.runtime_seconds

    if match:
        passed_tests = int(match.group("passed") or 0)
        failed_tests = int(match.group("failed") or 0)
        skipped = int(match.group("skipped") or 0)
        total_tests = passed_tests + failed_tests + skipped
        if match.group("duration"):
            runtime = float(match.group("duration"))
    else:
        # Fallback check for single pass: "1 passed in 0.05s"
        single_pass = re.search(r"(\d+)\s+passed", combined)
        single_fail = re.search(r"(\d+)\s+failed", combined)
        if single_pass:
            passed_tests = int(single_pass.group(1))
        if single_fail:
            failed_tests = int(single_fail.group(1))
        total_tests = passed_tests + failed_tests

    # Determine status & classification
    is_passed = (exec_result.exit_code == 0) and (failed_tests == 0) and not exec_result.timed_out
    classification: FailureClassification | None = None

    if not is_passed:
        if exec_result.timed_out:
            classification = FailureClassification.TIMEOUT_EXCEEDED
        elif "SyntaxError:" in combined or "IndentationError:" in combined:
            classification = FailureClassification.SYNTAX_ERROR
        elif "ModuleNotFoundError:" in combined or "ImportError:" in combined:
            classification = FailureClassification.ENVIRONMENT_OR_DEPENDENCY
        elif failed_tests > 0:
            classification = FailureClassification.UNIT_TEST_FAILURE
        else:
            classification = FailureClassification.UNKNOWN

    return TestRunResult(
        passed=is_passed,
        total_tests=total_tests,
        passed_tests=passed_tests,
        failed_tests=failed_tests,
        runtime_seconds=runtime,
        stdout=stdout,
        stderr=stderr,
        failure_classification=classification,
    )