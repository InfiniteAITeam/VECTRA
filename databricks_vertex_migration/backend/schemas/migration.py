from pydantic import BaseModel, Field
from typing import Optional, List


# ──────────────────────────────── Requests ─────────────────────────────────


class MigrationStartRequest(BaseModel):
    """Payload sent by the UI to kick off a migration."""

    # Databricks
    databricks_host: str = Field(..., description="Databricks workspace URL")
    databricks_token: str = Field(..., description="Databricks personal access token")
    model_name: str = Field(..., description="Registered model name in MLflow")
    model_version: str = Field(..., description="Model version to migrate")

    # GCP / Vertex AI
    gcp_project: str = Field(..., description="Google Cloud project ID")
    gcp_region: str = Field(default="us-central1", description="GCP region")
    gcs_bucket: str = Field(..., description="GCS bucket for staging artifacts")
    gcp_service_account_json: Optional[str] = Field(
        None, description="Base64-encoded GCP service account JSON (optional)"
    )


class ApprovalRequest(BaseModel):
    approved: bool = Field(..., description="Whether the deployment is approved")
    comments: Optional[str] = Field(None, description="Reviewer comments")


# ──────────────────────────────── Responses ─────────────────────────────────


class StepStatus(BaseModel):
    """Status of one workflow step, consumed by the UI stepper."""
    name: str
    label: str
    status: str  # "pending" | "running" | "success" | "failed" | "waiting"
    message: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None


class MigrationResponse(BaseModel):
    migration_id: str
    status: str
    message: str


class MigrationStatusResponse(BaseModel):
    migration_id: str
    overall_status: str
    steps: List[StepStatus]
    state_values: Optional[dict] = None
    error: Optional[str] = None
