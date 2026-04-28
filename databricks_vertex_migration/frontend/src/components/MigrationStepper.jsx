import React from 'react';
import StepCard from './StepCard';

export default function MigrationStepper({ steps, overallStatus, stateValues }) {
  const statusBadge = {
    QUEUED:               { cls: 'badge-info',    text: 'Queued' },
    RUNNING:              { cls: 'badge-running',  text: 'Running' },
    WAITING_FOR_APPROVAL: { cls: 'badge-warning',  text: 'Awaiting Approval' },
    COMPLETED:            { cls: 'badge-success',  text: 'Completed' },
    FAILED:               { cls: 'badge-danger',   text: 'Failed' },
  };

  const badge = statusBadge[overallStatus] ?? statusBadge.RUNNING;

  return (
    <div className="card">
      <div className="card-title" style={{ justifyContent: 'space-between' }}>
        <span style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span className="icon model">📊</span>
          Pipeline Progress
        </span>
        <span className={`badge ${badge.cls}`}>{badge.text}</span>
      </div>

      <div className="stepper">
        {steps.map((step) => (
          <StepCard key={step.name} step={step} />
        ))}
      </div>

      {/* ── Result details after completion ── */}
      {overallStatus === 'COMPLETED' && stateValues && (
        <>
          <div className="divider" />
          <div className="detail-grid">
            <div className="detail-item">
              <div className="detail-label">Vertex Model ID</div>
              <div className="detail-value">
                {stateValues.vertex_model_id ?? '—'}
              </div>
            </div>
            <div className="detail-item">
              <div className="detail-label">Vertex Endpoint ID</div>
              <div className="detail-value">
                {stateValues.vertex_endpoint_id ?? '—'}
              </div>
            </div>
            <div className="detail-item">
              <div className="detail-label">GCS Artifact URI</div>
              <div className="detail-value">
                {stateValues.gcs_artifact_uri ?? '—'}
              </div>
            </div>
            <div className="detail-item">
              <div className="detail-label">Status</div>
              <div className="detail-value" style={{ color: 'var(--success)' }}>
                Migration Successful ✓
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
