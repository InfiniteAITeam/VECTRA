"""Workflow node implementations for the LangGraph migration pipeline."""

import time
from backend.core.logging import logger
from backend.integrations.databricks import (
    validate_databricks,
    validate_model_exists,
    export_model_to_gcs,
)
from backend.integrations.vertex import validate_gcp, deploy_to_vertex
from backend.db.engine import SessionLocal
from backend.db.models import AuditLog
from backend.workflow.state import MigrationState


# ─────────────────────────── 1. Validation ──────────────────────────────


def validate_node(state: MigrationState) -> dict:
    """Validates Databricks auth, model existence, and GCP credentials."""
    mid = state["migration_id"]
    logger.info("Validation started", extra={"migration_id": mid, "step": "validate"})

    # Databricks
    ok, msg = validate_databricks(state["databricks_host"], state["databricks_token"])
    if not ok:
        return {
            "validation_status": "FAILED",
            "validation_message": msg,
            "error": msg,
            "current_step": "validate",
            "completed_steps": state.get("completed_steps", []),
        }

    # Model
    ok, msg = validate_model_exists(state["model_name"], state["model_version"])
    if not ok:
        return {
            "validation_status": "FAILED",
            "validation_message": msg,
            "error": msg,
            "current_step": "validate",
            "completed_steps": state.get("completed_steps", []),
        }

    # GCP
    ok, msg = validate_gcp(state["gcp_project"])
    if not ok:
        return {
            "validation_status": "FAILED",
            "validation_message": msg,
            "error": msg,
            "current_step": "validate",
            "completed_steps": state.get("completed_steps", []),
        }

    logger.info("Validation passed", extra={"migration_id": mid})
    return {
        "validation_status": "SUCCESS",
        "validation_message": "All validations passed.",
        "current_step": "export",
        "completed_steps": state.get("completed_steps", []) + ["validate"],
    }


# ─────────────────────────── 2. Export ──────────────────────────────────


def export_node(state: MigrationState) -> dict:
    """Exports model artifacts from MLflow to GCS."""
    mid = state["migration_id"]
    logger.info("Export started", extra={"migration_id": mid, "step": "export"})

    if state.get("error"):
        return state

    ok, msg, gcs_uri = export_model_to_gcs(
        state["model_name"], state["model_version"], state["gcs_bucket"]
    )
    if not ok:
        return {
            "export_status": "FAILED",
            "error": msg,
            "current_step": "export",
            "completed_steps": state.get("completed_steps", []),
        }

    logger.info("Export completed", extra={"migration_id": mid, "gcs_uri": gcs_uri})
    return {
        "export_status": "SUCCESS",
        "gcs_artifact_uri": gcs_uri,
        "current_step": "approve",
        "completed_steps": state.get("completed_steps", []) + ["export"],
    }


# ─────────────────────────── 3. HITL ───────────────────────────────────


def hitl_node(state: MigrationState) -> dict:
    """Placeholder node — graph interrupts BEFORE this node for approval."""
    mid = state["migration_id"]
    logger.info(
        "HITL node reached",
        extra={"migration_id": mid, "approved": state.get("is_approved")},
    )
    return {
        "current_step": "deploy" if state.get("is_approved") else "approve",
        "completed_steps": state.get("completed_steps", []) + ["approve"],
    }


# ─────────────────────────── 4. Deploy ─────────────────────────────────


def deploy_node(state: MigrationState) -> dict:
    """Deploys the model to Vertex AI."""
    mid = state["migration_id"]
    logger.info("Deployment started", extra={"migration_id": mid, "step": "deploy"})

    if state.get("error") or not state.get("is_approved"):
        logger.info("Deployment skipped (error or not approved)", extra={"migration_id": mid})
        return {
            "deploy_status": "SKIPPED",
            "current_step": "audit",
            "completed_steps": state.get("completed_steps", []),
        }

    ok, msg, model_id, endpoint_id = deploy_to_vertex(
        state["gcs_artifact_uri"],
        state["model_name"],
        state["model_version"],
        state["gcp_project"],
        state["gcp_region"],
    )
    if not ok:
        return {
            "deploy_status": "FAILED",
            "error": msg,
            "current_step": "deploy",
            "completed_steps": state.get("completed_steps", []),
        }

    logger.info("Deployment completed", extra={"migration_id": mid})
    return {
        "deploy_status": "SUCCESS",
        "vertex_model_id": model_id,
        "vertex_endpoint_id": endpoint_id,
        "current_step": "audit",
        "completed_steps": state.get("completed_steps", []) + ["deploy"],
    }


# ─────────────────────────── 5. Audit ──────────────────────────────────


def audit_node(state: MigrationState) -> dict:
    """Writes the final audit record to PostgreSQL."""
    mid = state["migration_id"]
    logger.info("Audit logging started", extra={"migration_id": mid, "step": "audit"})

    db = SessionLocal()
    try:
        final_status = (
            "SUCCESS"
            if not state.get("error") and state.get("deploy_status") == "SUCCESS"
            else "FAILED"
        )
        entry = AuditLog(
            migration_id=mid,
            model_name=state["model_name"],
            model_version=state["model_version"],
            gcs_artifact_uri=state.get("gcs_artifact_uri"),
            vertex_model_id=state.get("vertex_model_id"),
            vertex_endpoint_id=state.get("vertex_endpoint_id"),
            status=final_status,
            error_message=state.get("error"),
            latency_seconds=0.0,
        )
        db.add(entry)
        db.commit()
        logger.info("Audit log saved", extra={"migration_id": mid, "status": final_status})
        return {
            "audit_logged": True,
            "current_step": "complete",
            "completed_steps": state.get("completed_steps", []) + ["audit"],
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Audit log failed: {e}", extra={"migration_id": mid})
        return {"error": f"Audit failed: {e}"}
    finally:
        db.close()
