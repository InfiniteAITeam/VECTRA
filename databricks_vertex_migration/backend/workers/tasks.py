"""Celery tasks that execute the LangGraph workflow asynchronously."""

from backend.celery_app import celery_app
from backend.workflow.graph import workflow
from backend.db.checkpoint import get_checkpointer
from backend.core.logging import logger


@celery_app.task(name="run_migration_workflow", bind=True)
def run_migration_workflow(self, migration_id: str, state_input: dict | None, thread_id: str):
    """
    Execute or resume the compiled LangGraph migration workflow.

    * First call (state_input != None): starts the graph from scratch.
    * Resume call  (state_input == None): resumes from the last checkpoint
      (after HITL approval).
    """
    logger.info(
        "Worker received task",
        extra={"migration_id": migration_id, "thread_id": thread_id, "celery_id": self.request.id},
    )

    checkpointer = get_checkpointer()
    compiled = workflow.compile(checkpointer=checkpointer, interrupt_before=["hitl_node"])
    config = {"configurable": {"thread_id": thread_id}}

    try:
        for event in compiled.stream(state_input, config=config, stream_mode="values"):
            logger.info("Graph state update", extra={"migration_id": migration_id, "event": str(event)[:500]})

        state = compiled.get_state(config)
        if state.next:
            logger.info(f"Graph interrupted at {state.next}; awaiting HITL.", extra={"migration_id": migration_id})
        else:
            logger.info("Graph completed.", extra={"migration_id": migration_id})

        return {"status": "OK", "migration_id": migration_id}

    except Exception as e:
        logger.error(f"Workflow failed: {e}", extra={"migration_id": migration_id})
        return {"status": "FAILED", "migration_id": migration_id, "error": str(e)}
