import React, { useState } from 'react';

export default function ApprovalDialog({ migrationId, onApprove, onReject, onClose }) {
  const [comments, setComments] = useState('');
  const [loading, setLoading] = useState(false);

  const handle = async (approved) => {
    setLoading(true);
    try {
      if (approved) {
        await onApprove(migrationId, comments);
      } else {
        await onReject(migrationId, comments);
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="dialog-overlay" onClick={onClose}>
      <div className="dialog" onClick={(e) => e.stopPropagation()}>
        <h2>🔐 Deployment Approval Required</h2>
        <p>
          The model has been exported to GCS successfully. Do you want to proceed
          with deploying it to <strong>Vertex AI</strong>?
        </p>

        <label className="form-label" style={{ marginBottom: 6, display: 'block' }}>
          Comments (optional)
        </label>
        <textarea
          id="approval-comments"
          placeholder="Add any review notes here…"
          value={comments}
          onChange={(e) => setComments(e.target.value)}
        />

        <div className="dialog-actions">
          <button
            id="btn-reject"
            className="btn btn-danger"
            onClick={() => handle(false)}
            disabled={loading}
          >
            ✕ Reject
          </button>
          <button
            id="btn-approve"
            className="btn btn-success"
            onClick={() => handle(true)}
            disabled={loading}
          >
            {loading ? <span className="spinner" /> : '✓ Approve & Deploy'}
          </button>
        </div>
      </div>
    </div>
  );
}
