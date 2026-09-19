from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()


def setup_telemetry() -> None:
    """Initializes OpenTelemetry TracerProvider with OTLP and debug exporters."""
    resource = Resource.create({
        "service.name": "ai-eng-org-backend",
        "service.namespace": "ai-agents",
        "service.version": "0.1.0",
        "deployment.environment": settings.ENVIRONMENT,
    })

    provider = TracerProvider(resource=resource)

    # In development or debug mode, log spans locally if OTLP is not reachable
    if settings.DEBUG:
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))

    try:
        # Standard OTLP gRPC Exporter (e.g., localhost:4317 or collector:4317)
        otlp_exporter = OTLPSpanExporter(insecure=True)
        provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
    except Exception as ex:
        logger.warn("otlp_exporter_init_skipped", reason=str(ex))

    trace.set_tracer_provider(provider)
    logger.info("opentelemetry_tracing_initialized")


tracer = trace.get_tracer("ai_eng_org.orchestrator")