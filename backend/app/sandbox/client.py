import docker
from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()


class DockerClientFactory:
    """Manages Docker daemon connection pool."""
    _client: docker.DockerClient | None = None

    @classmethod
    def get_client(cls) -> docker.DockerClient:
        if cls._client is None:
            try:
                cls._client = docker.DockerClient(base_url=settings.SANDBOX_DOCKER_HOST)
                cls._client.ping()
                logger.info("docker_sandbox_daemon_connected", host=settings.SANDBOX_DOCKER_HOST)
            except Exception as ex:
                logger.error("docker_daemon_connection_failed", error=str(ex))
                raise RuntimeError(f"Failed to connect to Docker daemon: {str(ex)}") from ex
        return cls._client