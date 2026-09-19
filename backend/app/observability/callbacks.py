from typing import Any, Dict, List
from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.outputs import LLMResult
from app.observability.cost_tracker import CostAccountingEngine
from app.observability.metrics import LLM_ESTIMATED_COST, LLM_TOKEN_USAGE
from app.core.logging import logger


class AgentTelemetryCallbackHandler(AsyncCallbackHandler):
    """Intercepts LLM invocations to record token usage, costs, and span events."""

    def __init__(self, agent_role: str, model_name: str) -> None:
        super().__init__()
        self.agent_role = agent_role
        self.model_name = model_name

    async def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
        """Invoked when an LLM finishes generating output."""
        try:
            llm_output = response.llm_output or {}
            token_usage = llm_output.get("token_usage", {})

            prompt_tokens = token_usage.get("prompt_tokens", 0)
            completion_tokens = token_usage.get("completion_tokens", 0)

            # Record Prometheus Metrics
            if prompt_tokens > 0:
                LLM_TOKEN_USAGE.labels(
                    agent_role=self.agent_role,
                    model_name=self.model_name,
                    token_type="prompt",
                ).inc(prompt_tokens)

            if completion_tokens > 0:
                LLM_TOKEN_USAGE.labels(
                    agent_role=self.agent_role,
                    model_name=self.model_name,
                    token_type="completion",
                ).inc(completion_tokens)

            # Calculate and record estimated cost
            report = CostAccountingEngine.calculate_cost(
                model_name=self.model_name,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )

            LLM_ESTIMATED_COST.labels(
                agent_role=self.agent_role,
                model_name=self.model_name,
            ).inc(report.estimated_cost_usd)

            logger.info(
                "agent_llm_invocation_completed",
                agent=self.agent_role,
                model=self.model_name,
                total_tokens=report.total_tokens,
                cost_usd=report.estimated_cost_usd,
            )
        except Exception as ex:
            logger.warn("telemetry_callback_failed", error=str(ex))