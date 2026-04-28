"""Service layer — orchestrates state queries and step-status derivation."""

from typing import List

from backend.db.checkpoint import get_checkpointer
from backend.workflow.graph import workflow
from backend.schemas.migration import StepStatus


# The ordered list of pipeline steps the UI will render.
STEP_DEFINITIONS = [
    {"name": "validate", "label": "Credential Validation"},
    {"name": "export",   "label": "Export to GCS"},
    {"name": "approve",  "label": "Human Approval"},
    {"name": "deploy",   "label": "Deploy to Vertex AI"},
    {"name": "audit",    "label": "Audit Logging"},
]


def derive_steps(state_values: dict, pending_nodes: tuple | None) -> List[StepStatus]:
    """
    Build a list of StepStatus objects from the LangGraph state
    so the React stepper can render each step correctly.
    """
    completed = state_values.get("completed_steps", [])
    current = state_values.get("current_step", "")
    error = state_values.get("error")

    # Check if we're paused at HITL
    waiting_for_approval = pending_nodes and "hitl_node" in pending_nodes

    steps: List[StepStatus] = []
    for defn in STEP_DEFINITIONS:
        name = defn["name"]

        if name in completed:
            status = "success"
            msg = None
        elif name == "approve" and waiting_for_approval:
            status = "waiting"
            msg = "Waiting for manual approval."
        elif name == current and error:
            status = "failed"
            msg = error
        elif name == current:
            status = "running"
            msg = None
        else:
            status = "pending"
            msg = None

        steps.append(
            StepStatus(name=name, label=defn["label"], status=status, message=msg)
        )

    return steps


def get_compiled_graph():
    """Compile the workflow with the checkpointer attached."""
    checkpointer = get_checkpointer()
    return workflow.compile(checkpointer=checkpointer, interrupt_before=["hitl_node"])
