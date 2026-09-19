from prometheus_client import (
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)

# Custom isolated registry to prevent collision with default client collectors
METRICS_REGISTRY = CollectorRegistry()

# 1. Graph & Node Lifecycles
GRAPH_NODE_DURATION = Histogram(
    "ai_eng_graph_node_duration_seconds",
    "Time spent executing individual LangGraph nodes",
    ["node_name", "workflow_status"],
    registry=METRICS_REGISTRY,
    buckets=(0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0),
)

GRAPH_WORKFLOW_RUNS = Counter(
    "ai_eng_workflow_runs_total",
    "Total autonomous workflows triggered",
    ["status"],
    registry=METRICS_REGISTRY,
)

# 2. Self-Healing & Debugging Loop Metrics
SELF_HEALING_ATTEMPTS = Counter(
    "ai_eng_self_healing_attempts_total",
    "Total self-healing repair iterations triggered",
    ["failure_classification"],
    registry=METRICS_REGISTRY,
)

SELF_HEALING_OUTCOME = Counter(
    "ai_eng_self_healing_outcome_total",
    "Outcomes of self-healing operations",
    ["outcome"],  # "resolved" vs "exhausted"
    registry=METRICS_REGISTRY,
)

# 3. Model Token Usage & Cost
LLM_TOKEN_USAGE = Counter(
    "ai_eng_llm_token_usage_total",
    "Total LLM tokens processed across agents",
    ["agent_role", "model_name", "token_type"],  # token_type: "prompt" or "completion"
    registry=METRICS_REGISTRY,
)

LLM_ESTIMATED_COST = Counter(
    "ai_eng_llm_cost_dollars_total",
    "Total estimated USD cost incurred across LLM invocations",
    ["agent_role", "model_name"],
    registry=METRICS_REGISTRY,
)

# 4. Sandbox Execution Metrics
SANDBOX_EXECUTION_DURATION = Histogram(
    "ai_eng_sandbox_execution_seconds",
    "Time spent running test/lint commands inside Docker sandbox",
    ["command", "exit_code"],
    registry=METRICS_REGISTRY,
    buckets=(1.0, 5.0, 15.0, 30.0, 60.0, 120.0, 300.0),
)

SANDBOX_ACTIVE_CONTAINERS = Gauge(
    "ai_eng_sandbox_active_containers",
    "Number of active task sandbox containers currently running",
    registry=METRICS_REGISTRY,
)