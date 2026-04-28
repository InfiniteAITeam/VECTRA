from typing import Optional, TypedDict


class MigrationState(TypedDict, total=False):
    """LangGraph state schema for the migration workflow."""

    # ── Identity ──
    migration_id: str
    model_name: str
    model_version: str
    gcs_bucket: str
    gcp_project: str
    gcp_region: str

    # ── Credentials (passed per-request) ──
    databricks_host: str
    databricks_token: str
    gcp_service_account_json: Optional[str]

    # ── Validation ──
    validation_status: str
    validation_message: str

    # ── Export ──
    gcs_artifact_uri: Optional[str]
    export_status: str

    # ── HITL Approval ──
    is_approved: bool
    approval_comments: Optional[str]

    # ── Deployment ──
    vertex_model_id: Optional[str]
    vertex_endpoint_id: Optional[str]
    deploy_status: str

    # ── Audit ──
    audit_logged: bool

    # ── Error ──
    error: Optional[str]

    # ── Step tracking (for UI) ──
    current_step: str
    completed_steps: list[str]
