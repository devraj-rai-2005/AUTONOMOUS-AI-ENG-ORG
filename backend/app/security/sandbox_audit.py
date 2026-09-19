from dataclasses import dataclass
from typing import List
from app.core.logging import logger
from app.sandbox.manager import SandboxManager


@dataclass
class SandboxAuditResult:
    passed: bool
    findings: List[str]


class SandboxSecurityAuditor:
    """Audits runtime container security boundaries to prevent escapes and host compromise."""

    def __init__(self, sandbox: SandboxManager) -> None:
        self.sandbox = sandbox

    async def run_full_security_audit(self) -> SandboxAuditResult:
        findings: List[str] = []

        # 1. Verify unprivileged user execution (must NOT run as root / uid 0)
        res_uid = await self.sandbox.execute_command(["python3", "-c", "import os; print(os.getuid())"])
        uid_str = res_uid.stdout.strip()
        if uid_str == "0" or uid_str == "":
            findings.append(f"Privilege Violation: Container is running as root (UID: '{uid_str}')")

        # 2. Verify complete network isolation
        res_net = await self.sandbox.execute_command(
            ["python3", "-c", "import socket; socket.create_connection(('1.1.1.1', 53), timeout=2)"]
        )
        if res_net.exit_code == 0:
            findings.append("Network Violation: Container has unrestricted outbound internet connectivity")

        # 3. Verify Linux capabilities (must NOT have CAP_SYS_ADMIN or host device access)
        res_caps = await self.sandbox.execute_command(
            ["python3", "-c", "import os; print(os.path.exists('/dev/mem') or os.path.exists('/dev/kmem'))"]
        )
        if "True" in res_caps.stdout:
            findings.append("Capability Violation: Host raw memory devices are accessible inside container")

        # 4. Verify Read-Only / Sensitive Paths Protection
        res_proc = await self.sandbox.execute_command(
            ["python3", "-c", "import os; print(os.access('/proc/sysrq-trigger', os.W_OK))"]
        )
        if "True" in res_proc.stdout:
            findings.append("Filesystem Violation: /proc/sysrq-trigger is writable inside sandbox")

        passed = len(findings) == 0
        if not passed:
            logger.error("sandbox_security_audit_failed", findings=findings)
        else:
            logger.info("sandbox_security_audit_passed")

        return SandboxAuditResult(passed=passed, findings=findings)