import re
import shlex
from typing import List, Set


class SandboxSecurityViolation(Exception):
    """Raised when a command fails the security allowlist or argument validation checks."""
    pass


# Strictly allowlisted executable binaries
PERMITTED_EXECUTABLES: Set[str] = {
    "pytest",
    "python",
    "python3",
    "ruff",
    "mypy",
    "black",
    "git",
    "npm",
    "npx",
    "node",
}

# Forbidden shell metacharacters and operators
DISALLOWED_PATTERNS: List[re.Pattern] = [
    re.compile(r"[`$]"),          # Variable expansion / command substitution
    re.compile(r"[;&|]"),         # Chaining operators
    re.compile(r"[<>]"),          # File redirection
    re.compile(r"(\.\./)+"),      # Relative directory traversal sequences
    re.compile(r"\bsudo\b"),      # Privilege escalation attempts
    re.compile(r"\bcurl\b|\bwget\b|\bnc\b|\bnetcat\b"),  # Network extraction utilities
]


def validate_and_sanitize_command(command: str | List[str]) -> List[str]:
    """
    Validates that a command string or list uses only allowed binaries and
    contains no shell injection vectors or metacharacters.
    """
    if isinstance(command, str):
        cmd_str = command.strip()
        for pattern in DISALLOWED_PATTERNS:
            if pattern.search(cmd_str):
                raise SandboxSecurityViolation(
                    f"Command contains forbidden characters or operators: '{pattern.pattern}'"
                )
        try:
            tokens = shlex.split(cmd_str)
        except ValueError as ex:
            raise SandboxSecurityViolation(f"Malformed command syntax: {str(ex)}")
    else:
        tokens = list(command)

    if not tokens:
        raise SandboxSecurityViolation("Command vector cannot be empty.")

    executable = tokens[0].strip()
    # Strip any directory prefix (e.g., /usr/local/bin/pytest -> pytest)
    base_executable = executable.split("/")[-1]

    if base_executable not in PERMITTED_EXECUTABLES:
        raise SandboxSecurityViolation(
            f"Executable '{base_executable}' is not permitted in the sandbox. "
            f"Allowed binaries: {sorted(list(PERMITTED_EXECUTABLES))}"
        )

    # Validate individual arguments
    for arg in tokens[1:]:
        for pattern in DISALLOWED_PATTERNS:
            if pattern.search(arg):
                raise SandboxSecurityViolation(
                    f"Argument '{arg}' contains illegal characters: '{pattern.pattern}'"
                )

    return tokens