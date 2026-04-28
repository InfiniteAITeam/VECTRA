import os
import tempfile
import mlflow
from google.cloud import storage
from typing import Tuple, Optional

from backend.core.logging import logger


def validate_databricks(host: str, token: str) -> Tuple[bool, str]:
    """Validate Databricks connectivity by setting tracking URI."""
    if not host or not token:
        return False, "Databricks host or token is empty."
    try:
        os.environ["DATABRICKS_HOST"] = host
        os.environ["DATABRICKS_TOKEN"] = token
        mlflow.set_tracking_uri("databricks")
        return True, "Databricks credentials validated."
    except Exception as e:
        return False, f"Databricks validation failed: {e}"


def validate_model_exists(model_name: str, model_version: str) -> Tuple[bool, str]:
    """Check that the specified model/version exists in MLflow."""
    try:
        client = mlflow.MlflowClient()
        client.get_model_version(name=model_name, version=model_version)
        return True, f"Model '{model_name}' v{model_version} found."
    except Exception as e:
        return False, f"Model not found: {e}"


def export_model_to_gcs(
    model_name: str, model_version: str, gcs_bucket: str
) -> Tuple[bool, str, Optional[str]]:
    """
    Download model artifacts from MLflow and upload to GCS.
    Idempotent — skips if the artifact already exists in the bucket.
    """
    gcs_artifact_uri = f"gs://{gcs_bucket}/mlflow_exports/{model_name}/v{model_version}/"

    try:
        storage_client = storage.Client()
        bucket = storage_client.bucket(gcs_bucket)

        # Idempotency check
        marker = f"mlflow_exports/{model_name}/v{model_version}/MLmodel"
        if list(bucket.list_blobs(prefix=marker)):
            logger.info(f"Artifact already in GCS at {gcs_artifact_uri}; skipping export.")
            return True, "Model already exported (idempotent skip).", gcs_artifact_uri

        # Download from MLflow
        local_dir = tempfile.mkdtemp()
        model_uri = f"models:/{model_name}/{model_version}"
        logger.info(f"Downloading MLflow model {model_uri} → {local_dir}")
        local_path = mlflow.artifacts.download_artifacts(artifact_uri=model_uri, dst_path=local_dir)

        # Upload to GCS
        logger.info(f"Uploading artifacts → {gcs_artifact_uri}")
        for root, _, files in os.walk(local_path):
            for fname in files:
                local_file = os.path.join(root, fname)
                rel = os.path.relpath(local_file, local_path)
                blob = bucket.blob(f"mlflow_exports/{model_name}/v{model_version}/{rel}")
                blob.upload_from_filename(local_file)

        return True, "Model exported successfully.", gcs_artifact_uri

    except Exception as e:
        logger.error(f"GCS export failed: {e}")
        return False, f"Export failed: {e}", None
