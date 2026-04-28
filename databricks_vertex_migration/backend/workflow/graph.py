"""LangGraph StateGraph definition for the migration pipeline."""

from langgraph.graph import StateGraph, START, END

from backend.workflow.state import MigrationState
from backend.workflow.nodes import (
    validate_node,
    export_node,
    hitl_node,
    deploy_node,
    audit_node,
)


# ─── Conditional routers ───────────────────────────────────────────────


def after_validate(state: MigrationState) -> str:
    return "audit_node" if state.get("error") else "export_node"


def after_export(state: MigrationState) -> str:
    return "audit_node" if state.get("error") else "hitl_node"


# ─── Graph construction ────────────────────────────────────────────────


workflow = StateGraph(MigrationState)

workflow.add_node("validate_node", validate_node)
workflow.add_node("export_node", export_node)
workflow.add_node("hitl_node", hitl_node)
workflow.add_node("deploy_node", deploy_node)
workflow.add_node("audit_node", audit_node)

workflow.add_edge(START, "validate_node")
workflow.add_conditional_edges("validate_node", after_validate)
workflow.add_conditional_edges("export_node", after_export)
workflow.add_edge("hitl_node", "deploy_node")
workflow.add_edge("deploy_node", "audit_node")
workflow.add_edge("audit_node", END)

# NOTE: The graph is compiled in workers/tasks.py with
#       interrupt_before=["hitl_node"] and the checkpointer attached.
