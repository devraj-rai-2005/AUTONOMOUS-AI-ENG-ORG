from typing import Literal
from app.engine.state import (
    EngineeringOrgState,
    HumanDecision,
    WorkflowStatus,
)
from app.core.logging import logger


def route_after_architecture(
    state: EngineeringOrgState,
) -> Literal["wait_plan_approval", "implement"]:
    """Routes to approval if plan isn't pre-approved, otherwise skips to implementation."""
    decision = state.get("plan_approval")
    if decision == HumanDecision.APPROVED:
        logger.info("plan_already_approved_proceeding", task_id=state["task_id"])
        return "implement"

    logger.info("interrupting_for_plan_approval", task_id=state["task_id"])
    return "wait_plan_approval"


def route_after_testing(
    state: EngineeringOrgState,
) -> Literal["security_review", "repair", "abort_failure"]:
    """
    Evaluates test results:
    - PASS -> Security review
    - FAIL with retries remaining -> Repair loop
    - FAIL with retries exhausted -> Abort to failure state
    """
    test_result = state.get("test_results")
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)

    if test_result and test_result.passed:
        logger.info("tests_passed_routing_to_security", task_id=state["task_id"])
        return "security_review"

    if retry_count < max_retries:
        logger.warn(
            "tests_failed_routing_to_repair",
            task_id=state["task_id"],
            attempt=retry_count + 1,
            max_retries=max_retries,
        )
        return "repair"

    logger.error(
        "retries_exhausted_aborting_workflow",
        task_id=state["task_id"],
        retry_count=retry_count,
        max_retries=max_retries,
    )
    return "abort_failure"



def route_after_review(
    state: EngineeringOrgState,
) -> Literal["wait_release_approval", "repair", "abort_failure"]:
    """
    Evaluates review and security findings:
    - Approved and clean -> Proceed to release approval
    - Failed with retries remaining -> Repair loop
    - Failed with retries exhausted -> Abort to failure state
    """
    security_findings = state.get("security_findings", [])
    has_critical = any(
        f.severity.upper() in ["CRITICAL", "HIGH"] for f in security_findings
    )
    code_review_approved = state.get("code_review_approved", True)

    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 4)

    is_rejected = has_critical or not code_review_approved

    if is_rejected:
        if retry_count < max_retries:
            logger.warn(
                "review_gate_failed_triggering_repair",
                task_id=state["task_id"],
                has_critical_security=has_critical,
                code_review_approved=code_review_approved,
                retry_count=retry_count + 1,
                max_retries=max_retries,
            )
            return "repair"
        else:
            logger.error(
                "review_gate_failed_retries_exhausted_aborting",
                task_id=state["task_id"],
                retry_count=retry_count,
                max_retries=max_retries,
            )
            return "abort_failure"

    return "wait_release_approval"