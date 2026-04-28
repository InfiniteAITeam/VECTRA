from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from sqlalchemy.sql import func

from backend.db.engine import Base


class AuditLog(Base):
    """Stores the final migration audit trail."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    migration_id = Column(String(64), index=True, nullable=False)
    model_name = Column(String(256), nullable=False)
    model_version = Column(String(32), nullable=False)
    gcs_artifact_uri = Column(String(512), nullable=True)
    vertex_model_id = Column(String(512), nullable=True)
    vertex_endpoint_id = Column(String(512), nullable=True)
    status = Column(String(32), nullable=False)
    error_message = Column(Text, nullable=True)
    latency_seconds = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
