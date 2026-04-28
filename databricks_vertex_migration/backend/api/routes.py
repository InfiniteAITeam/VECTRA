"""FastAPI route definitions for the migration API."""

import uuid

from fastapi import APIRouter, HTTPException

from backend.core.logging import logger
from backend.schemas.migration import (
    MigrationStartRequest,
    ApprovalRequest,
    MigrationResponse,
    MigrationStatusResponse,
)
from backend.services.migration_service import derive_steps, get_compiled_graph
from backend.workers.tasks import run_migration_workflow

router = APIRouter(prefix="/api/migration", tags=["Migration"])


# ───────────────────────── POST /api/migration/start ────────────────────


@router.post("/start", response_model=MigrationResponse)
async def start_migration(req: MigrationStartRequest):
    """Trigger a new migration workflow."""
    migration_id = str(uuid.uuid4())

    initial_state = {
        "migration_id": migration_id,
        "model_name": req.model_name,
        "model_version": req.model_version,
        "gcs_bucket": req.gcs_bucket,
        "gcp_project": req.gcp_project,
        "gcp_region": req.gcp_region,
        "databricks_host": req.databricks_host,
        "databricks_token": req.databricks_token,
        "gcp_service_account_json": req.gcp_service_account_json,
        "is_approved": False,
        "completed_steps": [],
        "current_step": "validate",
    }

    logger.info(
        "Migration start requested",
        extra={"migration_id": migration_id, "model": req.model_name},
    )

    run_migration_workflow.delay(migration_id, initial_state, migration_id)

    return MigrationResponse(
        migration_id=migration_id,
        status="QUEUED",
        message="Migration workflow has been queued.",
    )


# ───────────────────── GET /api/migration/{id} ─────────────────────────


@router.get("/{migration_id}", response_model=MigrationStatusResponse)
async def get_migration_status(migration_id: str):
    """Return the current status of every workflow step."""
    compiled = get_compiled_graph()
    config = {"configurable": {"thread_id": migration_id}}

    try:
        state = compiled.get_state(config)
    except Exception as e:
        logger.error(f"State fetch error: {e}", extra={"migration_id": migration_id})
        raise HTTPException(status_code=500, detail=str(e))

    if not state or not state.values:
        raise HTTPException(status_code=404, detail="Migration not found.")

    vals = state.values
    steps = derive_steps(vals, state.next)

    # Derive overall status
    error = vals.get("error")
    if error:
        overall = "FAILED"
    elif state.next and "hitl_node" in state.next:
        overall = "WAITING_FOR_APPROVAL"
    elif vals.get("audit_logged"):
        overall = "COMPLETED"
    else:
        overall = "RUNNING"

    return MigrationStatusResponse(
        migration_id=migration_id,
        overall_status=overall,
        steps=steps,
        state_values=vals,
        error=error,
    )


# ───────────────── POST /api/migration/{id}/approve ────────────────────


@router.post("/{migration_id}/approve", response_model=MigrationResponse)
async def approve_migration(migration_id: str, req: ApprovalRequest):
    """Approve or reject a migration that is waiting at the HITL gate."""
    compiled = get_compiled_graph()
    config = {"configurable": {"thread_id": migration_id}}

    state = compiled.get_state(config)
    if not state or not state.values:
        raise HTTPException(status_code=404, detail="Migration not found.")

    if not state.next or "hitl_node" not in state.next:
        raise HTTPException(
            status_code=400, detail="Migration is not awaiting approval."
        )

    logger.info(
        "Approval received",
        extra={"migration_id": migration_id, "approved": req.approved},
    )

    # Write approval into the checkpointed state
    compiled.update_state(
        config,
        {"is_approved": req.approved, "approval_comments": req.comments},
    )

    # Resume the graph via Celery
    run_migration_workflow.delay(migration_id, None, migration_id)

    return MigrationResponse(
        migration_id=migration_id,
        status="RESUMED" if req.approved else "REJECTED",
        message="Workflow resumed." if req.approved else "Deployment rejected.",
    )
