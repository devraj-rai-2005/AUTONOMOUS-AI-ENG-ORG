import asyncio
import time
from collections import defaultdict
from typing import Any, Dict, Set

from langgraph.types import Command
from opentelemetry.trace import Status, StatusCode
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.logging import logger
from app.core.telemetry import tracer
from app.engine.checkpointer import checkpointer_manager
from app.engine.graph import build_engineering_graph
from app.engine.state import EngineeringOrgState
from app.models.project import EngineeringTask
from app.models.workflow import WorkflowRun
from app.observability.metrics import (
    GRAPH_NODE_DURATION,
    GRAPH_WORKFLOW_RUNS,
    SELF_HEALING_ATTEMPTS,
)


class WorkflowExecutionBus:
    """Manages background graph task threads, event queues, and real-time SSE broadcasts."""

    def __init__(self) -> None:
        self.subscribers: Dict[str, Set[asyncio.Queue]] = defaultdict(set)
        self.active_tasks: Dict[str, asyncio.Task] = {}

    def subscribe(self, task_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self.subscribers[task_id].add(q)
        return q

    def unsubscribe(self, task_id: str, q: asyncio.Queue) -> None:
        self.subscribers[task_id].discard(q)
        if not self.subscribers[task_id]:
            self.subscribers.pop(task_id, None)

    async def broadcast_event(self, task_id: str, event_data: Dict[str, Any]) -> None:
        for queue in list(self.subscribers.get(task_id, [])):
            await queue.put(event_data)

    async def run_workflow(
        self,
        task_id: str,
        initial_state: EngineeringOrgState | None = None,
        resume_command: Command | None = None,
    ) -> None:
        """Executes or resumes a LangGraph thread with telemetry and real-time SSE publishing."""
        thread_config = {"configurable": {"thread_id": task_id}}

        with tracer.start_as_current_span(f"workflow_run_{task_id}") as root_span:
            root_span.set_attribute("task.id", task_id)

            try:
                async with checkpointer_manager.get_checkpointer() as checkpointer:
                    graph = build_engineering_graph(checkpointer=checkpointer)
                    input_payload = resume_command if resume_command is not None else initial_state

                    async for step_event in graph.astream(
                        input_payload, config=thread_config, stream_mode="updates"
                    ):
                        if not isinstance(step_event, dict):
                            continue

                        for node_name, updates in step_event.items():
                            # LangGraph emits tuple for interrupts - skip state sync for this marker
                            if node_name == "__interrupt__" or not isinstance(updates, dict):
                                continue

                            node_start = time.perf_counter()

                            with tracer.start_as_current_span(f"node_{node_name}") as node_span:
                                node_span.set_attribute("node.name", node_name)
                                node_span.set_attribute("task.id", task_id)

                                status_val = updates.get("workflow_status", "running")
                                node_span.set_attribute("node.status", str(status_val))
                                logger.info("graph_node_transition", node=node_name, task_id=task_id)

                                if node_name == "repair":
                                    failure_cls = updates.get("failure_reason", "unknown")
                                    SELF_HEALING_ATTEMPTS.labels(
                                        failure_classification=str(failure_cls)
                                    ).inc()

                                await self.broadcast_event(
                                    task_id,
                                    {
                                        "type": "node_update",
                                        "node": node_name,
                                        "status": status_val,
                                        "event_logs": [
                                            log.model_dump() if hasattr(log, "model_dump") else log
                                            for log in updates.get("event_logs", [])
                                        ],
                                    },
                                )

                                await self._sync_state_to_db(task_id, node_name, updates)

                                duration = time.perf_counter() - node_start
                                GRAPH_NODE_DURATION.labels(
                                    node_name=node_name,
                                    workflow_status=str(status_val),
                                ).observe(duration)

                    # Inspect if graph suspended at an interrupt breakpoint
                    state_snapshot = await graph.aget_state(thread_config)
                    if state_snapshot.next:
                        next_node = state_snapshot.next[0]
                        logger.info("workflow_interrupted", next_node=next_node, task_id=task_id)
                        root_span.set_attribute("workflow.status", "interrupted")
                        GRAPH_WORKFLOW_RUNS.labels(status="interrupted").inc()

                        # Update DB status for human gate
                        gate_status = (
                            "waiting_plan_approval"
                            if "wait_plan_approval" in state_snapshot.next
                            else "waiting_release_approval"
                        )
                        await self._sync_state_to_db(
                            task_id, next_node, {"workflow_status": gate_status}
                        )

                        await self.broadcast_event(
                            task_id,
                            {
                                "type": "interrupt",
                                "node": next_node,
                                "status": gate_status,
                                "interrupt_payload": state_snapshot.values.get("architecture_plan"),
                            },
                        )
                    else:
                        root_span.set_attribute("workflow.status", "completed")
                        GRAPH_WORKFLOW_RUNS.labels(status="completed").inc()

            except Exception as ex:
                root_span.record_exception(ex)
                root_span.set_status(Status(StatusCode.ERROR, str(ex)))
                GRAPH_WORKFLOW_RUNS.labels(status="failed").inc()

                logger.error(
                    "workflow_execution_fatal_error", task_id=task_id, error=str(ex), exc_info=True
                )
                await self.broadcast_event(
                    task_id,
                    {"type": "error", "message": f"Execution halted: {str(ex)}"},
                )
                raise

    async def _sync_state_to_db(self, task_id: str, current_node: str, updates: Dict[str, Any]) -> None:
        async with AsyncSessionLocal() as session:
            stmt = select(EngineeringTask).where(EngineeringTask.id == task_id)
            result = await session.execute(stmt)
            task = result.scalar_one_or_none()
            if not task:
                return

            if "workflow_status" in updates:
                task.status = str(updates["workflow_status"])
            if "architecture_plan" in updates:
                plan_val = updates["architecture_plan"]
                task.architecture_plan = (
                    plan_val.model_dump_json() if hasattr(plan_val, "model_dump_json") else str(plan_val)
                )
            if "uncommitted_diff" in updates:
                task.uncommitted_diff = updates["uncommitted_diff"]
            if "final_pr_url" in updates:
                task.pull_request_url = updates["final_pr_url"]
            if "failure_reason" in updates:
                task.failure_reason = updates["failure_reason"]
            if "retry_count" in updates:
                task.retry_count = updates["retry_count"]

            run_stmt = select(WorkflowRun).where(WorkflowRun.checkpoint_thread_id == task_id)
            run_res = await session.execute(run_stmt)
            run = run_res.scalar_one_or_none()

            if run:
                run.current_node = current_node
                run.status = task.status
            else:
                session.add(
                    WorkflowRun(
                        task_id=task.id,
                        checkpoint_thread_id=task_id,
                        current_node=current_node,
                        status=task.status,
                    )
                )

            await session.commit()


workflow_bus = WorkflowExecutionBus()