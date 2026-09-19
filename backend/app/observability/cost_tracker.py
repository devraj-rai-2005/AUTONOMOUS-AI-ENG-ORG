from dataclasses import dataclass
from typing import Dict, Tuple

# Rates per 1,000,000 tokens (USD): (prompt_cost, completion_cost)
MODEL_PRICING_PER_MILLION: Dict[str, Tuple[float, float]] = {
    # OpenAI Models
    "gpt-4o": (5.00, 15.00),
    "gpt-4o-mini": (0.15, 0.60),
    # Anthropic Models
    "claude-3-5-sonnet-20240620": (3.00, 15.00),
    "claude-3-haiku-20240307": (0.25, 1.25),
}


@dataclass
class TokenCostReport:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost_usd: float


class CostAccountingEngine:
    """Calculates dollar costs incurred by LLM tokens across agent personas."""

    @staticmethod
    def calculate_cost(
        model_name: str,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> TokenCostReport:
        clean_model = model_name.lower().strip()
        # Default to gpt-4o pricing if custom or untracked
        pricing = MODEL_PRICING_PER_MILLION.get(clean_model, (5.00, 15.00))

        prompt_cost = (prompt_tokens / 1_000_000.0) * pricing[0]
        completion_cost = (completion_tokens / 1_000_000.0) * pricing[1]
        total_cost = prompt_cost + completion_cost

        return TokenCostReport(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            estimated_cost_usd=round(total_cost, 6),
        )