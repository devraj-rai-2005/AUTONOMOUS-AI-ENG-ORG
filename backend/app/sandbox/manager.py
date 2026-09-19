import asyncio
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
import docker
from docker.errors import DockerException, NotFound
from docker.models.containers import Container

from app.core.config import get_settings
from app.core.logging import logger
from app.sandbox.client import DockerClientFactory
from app.sandbox.security import validate_and_sanitize_command

settings = get_settings()


@dataclass
class ExecutionResult:
    exit_code: int
    stdout: str
    stderr: str
    runtime_seconds: float
    timed_out: bool = False


class SandboxManager:
    """
    Manages isolated container lifecycles, execution boundaries,
    resource restrictions, and timeout enforcement.
    """

    def __init__(self, task_id: str, workspace_path: Path) -> None:
        self.task_id = task_id
        self.workspace_path = workspace_path.resolve()
        self.client: docker.DockerClient = DockerClientFactory.get_client()
        self.container_name = f"sandbox_{self.task_id}"
        self._container: Optional[Container] = None

    def ensure_container(self, image: str = "ai-eng-sandbox:3.10") -> Container:
        """Retrieves or spins up an isolated, long-running workspace container."""
        try:
            container = self.client.containers.get(self.container_name)
            if container.status != "running":
                container.start()
            self._container = container
            return container
        except NotFound:
            pass

        logger.info(
            "provisioning_isolated_sandbox",
            task_id=self.task_id,
            container=self.container_name,
            workspace=str(self.workspace_path),
        )

        # Ensure local workspace exists
        self.workspace_path.mkdir(parents=True, exist_ok=True)

        container = self.client.containers.create(
            image=image,
            name=self.container_name,
            command="tail -f /dev/null",  # Keep-alive daemon
            working_dir="/workspace",
            user="1001:1001",             # Run as non-root
            cap_drop=["ALL"],             # Drop all Linux capabilities
            security_opt=["no-new-privileges:true"],
            volumes={
                str(self.workspace_path): {
                    "bind": "/workspace",
                    "mode": "rw",
                }
            },
            # cgroup limits
            mem_limit=settings.SANDBOX_MEM_LIMIT,
            memswap_limit=settings.SANDBOX_MEM_LIMIT,  # Disable swap amplification
            nano_cpus=int(settings.SANDBOX_CPU_QUOTA * 1000),  # quota -> nano_cpus
            pids_limit=128,               # Prevent fork-bomb denial-of-service
            network_mode="none",          # Complete network isolation for test execution
            detach=True,
        )

        container.start()
        self._container = container
        return container

    async def execute_command(
        self,
        command: str | List[str],
        timeout_seconds: Optional[int] = None,
        environment: Optional[dict] = None,
    ) -> ExecutionResult:
        """
        Executes a validated command inside the container with timeout monitoring
        and stream capture.
        """
        sanitized_cmd = validate_and_sanitize_command(command)
        timeout = timeout_seconds or settings.SANDBOX_TIMEOUT_SECONDS

        container = self.ensure_container()
        start_time = time.perf_counter()

        logger.info(
            "executing_sandbox_command",
            task_id=self.task_id,
            command=" ".join(sanitized_cmd),
            timeout=timeout,
        )

        exec_env = {"PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        if environment:
            exec_env.update(environment)

        loop = asyncio.get_running_loop()

        def _run_exec():
            exec_instance = self.client.api.exec_create(
                container=container.id,
                cmd=sanitized_cmd,
                user="1001:1001",
                workdir="/workspace",
                environment=exec_env,
                stdout=True,
                stderr=True,
            )
            output = self.client.api.exec_start(exec_instance["Id"], demux=True)
            info = self.client.api.exec_inspect(exec_instance["Id"])
            return info.get("ExitCode", -1), output

        try:
            exit_code, (raw_stdout, raw_stderr) = await asyncio.wait_for(
                loop.run_in_executor(None, _run_exec),
                timeout=timeout,
            )
            elapsed = time.perf_counter() - start_time

            stdout = (raw_stdout or b"").decode("utf-8", errors="replace")
            stderr = (raw_stderr or b"").decode("utf-8", errors="replace")

            return ExecutionResult(
                exit_code=exit_code,
                stdout=stdout,
                stderr=stderr,
                runtime_seconds=round(elapsed, 3),
                timed_out=False,
            )
        except asyncio.TimeoutError:
            elapsed = time.perf_counter() - start_time
            logger.error("sandbox_command_timeout_exceeded", task_id=self.task_id, elapsed=elapsed)
            # Restart container to kill unresponsive process cleanly
            await loop.run_in_executor(None, container.restart)
            return ExecutionResult(
                exit_code=-1,
                stdout="",
                stderr=f"Execution timed out after {timeout} seconds.",
                runtime_seconds=round(elapsed, 3),
                timed_out=True,
            )

    def cleanup(self) -> None:
        """Stops and forcefully destroys the ephemeral sandbox container."""
        try:
            container = self.client.containers.get(self.container_name)
            container.stop(timeout=2)
            container.remove(v=True, force=True)
            logger.info("sandbox_container_destroyed", container=self.container_name)
        except NotFound:
            pass
        except DockerException as ex:
            logger.warn("sandbox_cleanup_error", error=str(ex))
        finally:
            self._container = None