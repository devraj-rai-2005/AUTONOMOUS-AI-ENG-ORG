from typing import Optional
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.checkpoint.base import BaseCheckpointSaver

from app.engine.state import EngineeringOrgState
from app.engine.nodes import (
    analyze_requirements_node,
    repository_intelligence_node,
    architecture_node,
    wait_plan_approval_node,
    implement_node,
    test_execution_node,
    repair_node,
    security_review_node,
    code_review_node,
    wait_release_approval_node,
    git_release_node,
    abort_failure_node,
)
from app.engine.router import (
    route_after_architecture,
    route_after_testing,
    route_after_review,
)


def build_engineering_graph(checkpointer: Optional[BaseCheckpointSaver] = None) -> CompiledStateGraph:
    """Builds and compiles the production autonomous engineering organization graph."""
    builder = StateGraph(EngineeringOrgState)

    # 1. Register Nodes
    builder.add_node("analyze_requirements", analyze_requirements_node)
    builder.add_node("repository_intelligence", repository_intelligence_node)
    builder.add_node("architecture", architecture_node)
    builder.add_node("wait_plan_approval", wait_plan_approval_node)
    builder.add_node("implement", implement_node)
    builder.add_node("test_execution", test_execution_node)
    builder.add_node("repair", repair_node)
    builder.add_node("security_review", security_review_node)
    builder.add_node("code_review", code_review_node)
    builder.add_node("wait_release_approval", wait_release_approval_node)
    builder.add_node("git_release", git_release_node)
    builder.add_node("abort_failure", abort_failure_node)

    # 2. Sequential & Branching Edges
    builder.add_edge(START, "analyze_requirements")
    builder.add_edge("analyze_requirements", "repository_intelligence")
    builder.add_edge("repository_intelligence", "architecture")

    builder.add_conditional_edges(
        "architecture",
        route_after_architecture,
        {
            "wait_plan_approval": "wait_plan_approval",
            "implement": "implement",
        },
    )

    builder.add_edge("wait_plan_approval", "implement")
    builder.add_edge("implement", "test_execution")

    builder.add_conditional_edges(
        "test_execution",
        route_after_testing,
        {
            "security_review": "security_review",
            "repair": "repair",
            "abort_failure": "abort_failure",
        },
    )

    builder.add_edge("repair", "test_execution")
    builder.add_edge("security_review", "code_review")

    builder.add_conditional_edges(
        "code_review",
        route_after_review,
        {
            "wait_release_approval": "wait_release_approval",
            "repair": "repair",
            "abort_failure": "abort_failure",
        },
    )

    builder.add_edge("wait_release_approval", "git_release")
    builder.add_edge("git_release", END)
    builder.add_edge("abort_failure", END)

    return builder.compile(
        checkpointer=checkpointer,
        interrupt_before=["wait_plan_approval", "wait_release_approval"],
    )
