import React from 'react';

const ICONS = {
  pending: '○',
  running: '◉',
  success: '✓',
  failed:  '✕',
  waiting: '⏸',
};

export default function StepCard({ step }) {
  const { name, label, status, message } = step;

  return (
    <div className={`step-item ${status === 'success' ? 'done' : ''} ${status === 'running' ? 'active' : ''}`}>
      <div className={`step-indicator ${status}`}>
        {status === 'running' ? (
          <span className="spinner" />
        ) : (
          ICONS[status]
        )}
      </div>
      <div className="step-content">
        <div className="step-label">{label}</div>
        {message && (
          <div className={`step-message ${status === 'failed' ? 'error' : ''}`}>
            {message}
          </div>
        )}
        {status === 'running' && !message && (
          <div className="step-message">Processing…</div>
        )}
      </div>
    </div>
  );
}
