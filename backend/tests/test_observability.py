import pytest
from app.observability.cost_tracker import CostAccountingEngine
from app.observability.metrics import (
    GRAPH_NODE_DURATION,
    LLM_ESTIMATED_COST,
    LLM_TOKEN_USAGE,
    METRICS_REGISTRY,
    SELF_HEALING_ATTEMPTS,
    generate_latest,
)


def test_cost_accounting_calculations():
    # Model: gpt-4o ($5.00 prompt, $15.00 completion per 1M)
    report = CostAccountingEngine.calculate_cost(
        model_name="gpt-4o",
        prompt_tokens=100_000,       # 0.1M * $5.00 = $0.50
        completion_tokens=20_000,    # 0.02M * $15.00 = $0.30
    )

    assert report.total_tokens == 120_000
    assert report.estimated_cost_usd == 0.80


def test_prometheus_metrics_registry_emission():
    # 1. Trigger metric increments
    SELF_HEALING_ATTEMPTS.labels(failure_classification="unit_test_failure").inc(2)
    LLM_TOKEN_USAGE.labels(agent_role="developer", model_name="gpt-4o", token_type="prompt").inc(500)
    GRAPH_NODE_DURATION.labels(node_name="implement", workflow_status="implementing").observe(4.2)

    # 2. Scrape registry
    raw_metrics = generate_latest(METRICS_REGISTRY).decode("utf-8")

    assert "ai_eng_self_healing_attempts_total" in raw_metrics
    assert 'failure_classification="unit_test_failure"} 2.0' in raw_metrics
    assert "ai_eng_llm_token_usage_total" in raw_metrics
    assert 'agent_role="developer"' in raw_metrics
    assert "ai_eng_graph_node_duration_seconds_bucket" in raw_metrics