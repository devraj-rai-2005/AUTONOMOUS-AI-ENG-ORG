import json
from collections.abc import AsyncGenerator
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from app.services.runner import workflow_bus

router = APIRouter(prefix="/tasks", tags=["Streaming"])


@router.get("/{task_id}/stream")
async def stream_task_events(task_id: str) -> StreamingResponse:
    """Streams graph node updates, agent activity logs, and approval interrupts via SSE."""
    queue = workflow_bus.subscribe(task_id)

    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            # Yield initial connection ping
            yield f"data: {json.dumps({'type': 'connected', 'task_id': task_id})}\n\n"

            while True:
                event = await queue.get()
                yield f"data: {json.dumps(event)}\n\n"
                queue.task_done()
        finally:
            workflow_bus.unsubscribe(task_id, queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )