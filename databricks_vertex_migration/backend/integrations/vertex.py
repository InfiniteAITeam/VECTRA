from google.cloud import aiplatform, storage
from typing import Tuple, Optional

from backend.core.logging import logger


def validate_gcp(gcp_project: str) -> Tuple[bool, str]:
    """Verify GCP credentials by creating a Storage client."""
    try:
        storage.Client(project=gcp_project)
        return True, "GCP credentials validated."
    except Exception as e:
        return False, f"GCP validation failed: {e}"


def deploy_to_vertex(
    gcs_artifact_uri: str,
    model_name: str,
    model_version: str,
    gcp_project: str,
    gcp_region: str,
) -> Tuple[bool, str, Optional[str], Optional[str]]:
    """Register model in Vertex AI and deploy to an endpoint (idempotent)."""
    try:
        aiplatform.init(project=gcp_project, location=gcp_region)
        display_name = f"{model_name}-v{model_version}"

        # Model registration (idempotent)
        existing = aiplatform.Model.list(filter=f'display_name="{display_name}"')
        if existing:
            logger.info(f"Model {display_name} already registered in Vertex AI.")
            vertex_model = existing[0]
        else:
            logger.info(f"Uploading model {display_name} to Vertex AI.")
            serving_image = (
                "us-docker.pkg.dev/vertex-ai/prediction/sklearn-cpu.1-0:latest"
            )
            vertex_model = aiplatform.Model.upload(
                display_name=display_name,
                artifact_uri=gcs_artifact_uri,
                serving_container_image_uri=serving_image,
            )

        # Endpoint creation (idempotent)
        endpoint_name = f"{model_name}-endpoint"
        endpoints = aiplatform.Endpoint.list(filter=f'display_name="{endpoint_name}"')
        if endpoints:
            logger.info(f"Endpoint {endpoint_name} already exists.")
            endpoint = endpoints[0]
        else:
            logger.info(f"Creating endpoint {endpoint_name}.")
            endpoint = aiplatform.Endpoint.create(display_name=endpoint_name)

        # Deploy
        logger.info(f"Deploying model to endpoint {endpoint.name}")
        endpoint.deploy(
            model=vertex_model,
            deployed_model_display_name=display_name,
            machine_type="n1-standard-4",
            min_replica_count=1,
            max_replica_count=1,
        )

        return (
            True,
            "Deployed to Vertex AI successfully.",
            vertex_model.resource_name,
            endpoint.resource_name,
        )

    except Exception as e:
        logger.error(f"Vertex AI deployment failed: {e}")
        return False, f"Deployment failed: {e}", None, None
