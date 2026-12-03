# /opt/bmas/daemon/src/routes/tasks.py
"""Task REST endpoints — list, detail, debate, cost, logs, config probe."""

import logging
from datetime import datetime

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

import database as db
import edge_access
from auth import require_api_key
from config import (
    BLACKBOARD_V2,
    BMAS_API_KEY,
    COORDINATION_VARIANT,
    STORAGE_MAX_TASK_OUTPUT_MB,
    STORAGE_MAX_UPLOAD_MB,
)

logger = logging.getLogger("bmas.tasks")

router = APIRouter()


class TaskArchiveRequest(BaseModel):
    """Archive or restore a bounded task selection."""

    model_config = ConfigDict(extra="forbid")
    task_ids: list[str]
    archived: bool = True


@router.get("/config/active")
async def get_active_config():
    """Return the daemon's active coordination variant and build flags.

    Used by the eval A/B harness (Phase E) to verify which arm is running
    before submitting benchmark items. Read-only; exposes only config that
    is already visible in daemon startup logs.
    """
    return {
        "variant": COORDINATION_VARIANT,
        "blackboard_v2": BLACKBOARD_V2,
    }


@router.get("/tasks")
async def list_tasks_endpoint(
    limit: int = 50,
    offset: int = 0,
    status: str | None = None,
    search: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    min_cost: float | None = None,
    max_cost: float | None = None,
    archived: str = "exclude",
    sort: str = "created-desc",
):
    """List task history with pagination and operator filters."""
    limit = min(max(limit, 1), 200)
    offset = max(offset, 0)

    if status and status not in (
        "pending",
        "running",
        "completed",
        "failed",
        "cancelled",
        "attention",
    ):
        return JSONResponse(
            {"error": f"Invalid status: {status}"},
            status_code=400,
        )
    if archived not in ("exclude", "include", "only"):
        return JSONResponse({"error": f"Invalid archived filter: {archived}"}, status_code=400)
    allowed_sorts = {
        "created-desc",
        "created-asc",
        "duration-desc",
        "duration-asc",
        "cost-desc",
        "cost-asc",
        "status",
        "activity-desc",
    }
    if sort not in allowed_sorts:
        return JSONResponse({"error": f"Invalid sort: {sort}"}, status_code=400)

    for label, value in (("date_from", date_from), ("date_to", date_to)):
        if value:
            try:
                datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return JSONResponse(
                    {"error": f"Invalid {label}: use an ISO-8601 timestamp"},
                    status_code=400,
                )
    if min_cost is not None and min_cost < 0:
        return JSONResponse({"error": "min_cost cannot be negative"}, status_code=400)
    if max_cost is not None and max_cost < 0:
        return JSONResponse({"error": "max_cost cannot be negative"}, status_code=400)
    if min_cost is not None and max_cost is not None and min_cost > max_cost:
        return JSONResponse(
            {"error": "min_cost cannot exceed max_cost"},
            status_code=400,
        )

    filters = {
        "status": status,
        "search": search.strip() if search else None,
        "date_from": date_from,
        "date_to": date_to,
        "min_cost": min_cost,
        "max_cost": max_cost,
        "archived": archived,
    }
    tasks = await db.list_tasks(limit=limit, offset=offset, sort=sort, **filters)
    total = await db.count_tasks(**filters)
    grand_total = await db.count_tasks(archived="exclude")

    return {
        "tasks": tasks,
        "total": total,
        "grand_total": grand_total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/tasks/analytics")
async def get_task_analytics_endpoint():
    """Return complete task aggregates."""
    return await db.get_task_analytics()


@router.post("/tasks/archive")
async def archive_tasks_endpoint(body: TaskArchiveRequest, request: Request):
    """Archive terminal tasks or restore archived tasks."""
    require_api_key(request, BMAS_API_KEY)
    if not body.task_ids or len(body.task_ids) > 200:
        return JSONResponse(
            {"error": "Select between 1 and 200 tasks"},
            status_code=422,
        )
    archived, rejected = await db.archive_tasks(body.task_ids, body.archived)
    return {"updated": archived, "rejected": rejected}


@router.get("/tasks/{task_id}")
async def get_task_detail(task_id: str):
    """Full task detail including sub-tasks."""
    edge_access.authorize_read("task", task_id, task_id=task_id)
    task = await db.get_task(task_id)
    if not task:
        return JSONResponse({"error": "Task not found"}, status_code=404)

    sub_tasks = await db.get_sub_tasks(task_id)
    board_meta = await db.get_board_meta(task_id)
    task["effective_configuration"] = board_meta.get("effective_configuration")
    task["submission_overrides"] = board_meta.get("submission_overrides")
    task["execution_snapshot"] = board_meta.get("execution_snapshot")
    task["execution_snapshot_checksum"] = board_meta.get("execution_snapshot_checksum")
    task["benchmark"] = board_meta.get("benchmark")
    task["event_delivery"] = await db.get_event_delivery_health(task_id)
    task["storage"] = {
        "input_bytes": await db.get_task_files_total_bytes(task_id),
        "output_bytes": await db.get_task_artifacts_total_bytes(task_id),
        "max_upload_mb": STORAGE_MAX_UPLOAD_MB,
        "max_output_mb": STORAGE_MAX_TASK_OUTPUT_MB,
    }
    return {"task": task, "sub_tasks": sub_tasks}


@router.get("/tasks/{task_id}/operator-actions")
async def get_task_operator_actions_endpoint(task_id: str, limit: int = 200):
    """Return durable operator requests and outcomes for one task."""
    if not await db.get_task(task_id):
        return JSONResponse({"error": "Task not found"}, status_code=404)
    return {
        "events": await db.get_task_operator_actions(task_id, limit=limit),
    }


@router.get("/tasks/{task_id}/debate")
async def get_task_debate(task_id: str):
    """Fetch debate entries for a task."""
    task = await db.get_task(task_id)
    if not task:
        return JSONResponse({"error": "Task not found"}, status_code=404)

    entries = await db.get_debate(task_id)
    return {"entries": entries}


@router.get("/tasks/{task_id}/board")
async def get_task_board(task_id: str):
    """Fetch the durable board snapshot for a task.

    Reads SQLite first because SQLite owns the durable board. Redis remains a
    compatibility fallback for legacy tasks that only have an old projection.

    Returns {entries: [...], meta: {...}}.  Entries carry full envelope
    fields (type, author, body, refs, confidence, salience, status, round)
    ordered by sequence.
    """
    import re

    if not re.match(r"^[a-zA-Z0-9_-]{1,64}$", task_id):
        return JSONResponse({"error": "Invalid task_id"}, status_code=400)

    task = await db.get_task(task_id)
    if not task:
        return JSONResponse({"error": "Task not found"}, status_code=404)

    try:
        entries = await db.get_board_entries(task_id)
        meta = await db.get_board_meta(task_id)
    except Exception:
        logger.exception("Failed to read board snapshot from SQLite for %s", task_id)
        return JSONResponse(
            {"error": "Failed to read board snapshot"},
            status_code=503,
        )

    if entries or meta:
        for entry in entries:
            entry_id = str(entry.get("id", ""))
            tail = entry_id.rsplit("-", 1)[-1]
            entry["seq"] = int(tail) if tail.isdigit() else 0
        entries.sort(
            key=lambda entry: (
                int(entry.get("seq", 0)),
                str(entry.get("id", "")),
            )
        )
        return {"entries": entries, "meta": meta}

    # Databases from before the durable board migration can contain only the
    # old Redis projection. Preserve that read path until those tasks migrate.
    try:
        from app import app

        return await app.state.orchestrator.bb.get_board_snapshot(task_id)
    except Exception:
        logger.exception("Failed to read board snapshot from Redis fallback for %s", task_id)
        return JSONResponse(
            {"error": "Failed to read board snapshot"},
            status_code=503,
        )


@router.get("/tasks/{task_id}/cost")
async def get_task_cost_endpoint(task_id: str):
    """Per-task cost breakdown by model and phase."""
    task = await db.get_task(task_id)
    if not task:
        return JSONResponse({"error": "Task not found"}, status_code=404)

    summary = await db.get_task_cost_summary(task_id)
    return summary


@router.get("/tasks/{task_id}/logs")
async def get_task_logs_endpoint(task_id: str, limit: int = 500, offset: int = 0):
    """Archived log entries for a task with pagination."""
    task = await db.get_task(task_id)
    if not task:
        return JSONResponse({"error": "Task not found"}, status_code=404)

    limit = min(max(limit, 1), 1000)
    offset = max(offset, 0)

    entries = await db.get_task_logs(task_id, limit=limit, offset=offset)
    total = await db.count_task_logs(task_id)
    return {"entries": entries, "total": total}


# ── Phase 1: Trace & Turn read endpoints ─────────────────────────────


@router.get("/tasks/{task_id}/trace")
async def get_task_traces_endpoint(task_id: str, limit: int = 200, offset: int = 0):
    """Fetch agent trace events for a task (paginated).

    Returns traces ordered by turn_id + seq.
    """
    task = await db.get_task(task_id)
    if not task:
        return JSONResponse({"error": "Task not found"}, status_code=404)

    limit = min(max(limit, 1), 1000)
    offset = max(offset, 0)

    traces = await db.get_task_traces(task_id, limit=limit, offset=offset)
    return {"traces": traces, "total": len(traces)}


@router.get("/tasks/{task_id}/turns")
async def get_task_turns_endpoint(task_id: str):
    """Fetch all turn records for a task, ordered by round_no."""
    task = await db.get_task(task_id)
    if not task:
        return JSONResponse({"error": "Task not found"}, status_code=404)

    turns = await db.get_turns(task_id)
    return {"turns": turns}
