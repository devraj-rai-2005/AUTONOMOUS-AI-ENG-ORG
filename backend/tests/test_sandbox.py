import pytest
from app.engine.state import FailureClassification
from app.sandbox.manager import ExecutionResult
from app.sandbox.parsers import parse_pytest_output
from app.sandbox.security import (
    SandboxSecurityViolation,
    validate_and_sanitize_command,
)


def test_command_security_allowlist():
    # Permitted commands
    assert validate_and_sanitize_command("pytest -v") == ["pytest", "-v"]
    assert validate_and_sanitize_command("ruff check .") == ["ruff", "check", "."]
    assert validate_and_sanitize_command(["mypy", "app/main.py"]) == ["mypy", "app/main.py"]

    # Block unauthorized binaries
    with pytest.raises(SandboxSecurityViolation, match="not permitted"):
        validate_and_sanitize_command("bash -c 'echo pwned'")

    with pytest.raises(SandboxSecurityViolation, match="not permitted"):
        validate_and_sanitize_command("rm -rf /")

    # Block shell metacharacters and chaining
    with pytest.raises(SandboxSecurityViolation, match="forbidden characters"):
        validate_and_sanitize_command("pytest && rm -rf /")

    with pytest.raises(SandboxSecurityViolation, match="forbidden characters"):
        validate_and_sanitize_command("pytest; cat /etc/passwd")

    with pytest.raises(SandboxSecurityViolation, match="forbidden characters"):
        validate_and_sanitize_command("pytest $(whoami)")


def test_pytest_output_parser_success():
    raw_stdout = """
============================= test session starts ==============================
rootdir: /workspace
collected 4 items

test_app.py::test_login PASSED                                           [ 25%]
test_app.py::test_logout PASSED                                          [ 50%]
test_app.py::test_token_refresh PASSED                                   [ 75%]
test_app.py::test_profile PASSED                                         [100%]

============================== 4 passed in 0.42s ===============================
"""
    exec_result = ExecutionResult(
        exit_code=0,
        stdout=raw_stdout,
        stderr="",
        runtime_seconds=0.45,
        timed_out=False,
    )

    parsed = parse_pytest_output(exec_result)
    assert parsed.passed is True
    assert parsed.total_tests == 4
    assert parsed.passed_tests == 4
    assert parsed.failed_tests == 0
    assert parsed.failure_classification is None


def test_pytest_output_parser_failure_and_classification():
    raw_stdout = """
============================= test session starts ==============================
test_auth.py::test_hash FAILED                                           [100%]

=================================== FAILURES ===================================
__________________________________ test_hash ___________________________________
    def test_hash():
>       assert hash_pw("abc") == "expected"
E       AssertionError: assert 'mismatch' == 'expected'

=========================== 1 failed in 0.15s ===========================
"""
    exec_result = ExecutionResult(
        exit_code=1,
        stdout=raw_stdout,
        stderr="",
        runtime_seconds=0.2,
        timed_out=False,
    )

    parsed = parse_pytest_output(exec_result)
    assert parsed.passed is False
    assert parsed.total_tests == 1
    assert parsed.failed_tests == 1
    assert parsed.failure_classification == FailureClassification.UNIT_TEST_FAILURE


def test_pytest_output_parser_syntax_error():
    raw_stderr = """
  File "/workspace/test_syntax.py", line 12
    def invalid_syntax(
                       ^
SyntaxError: unexpected EOF while parsing
"""
    exec_result = ExecutionResult(
        exit_code=1,
        stdout="",
        stderr=raw_stderr,
        runtime_seconds=0.05,
        timed_out=False,
    )

    parsed = parse_pytest_output(exec_result)
    assert parsed.passed is False
    assert parsed.failure_classification == FailureClassification.SYNTAX_ERROR