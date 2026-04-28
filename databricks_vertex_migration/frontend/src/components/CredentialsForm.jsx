import React, { useState } from 'react';

const INITIAL = {
  databricks_host: '',
  databricks_token: '',
  model_name: '',
  model_version: '',
  gcp_project: '',
  gcp_region: 'us-central1',
  gcs_bucket: '',
  gcp_service_account_json: null,
};

export default function CredentialsForm({ onSubmit, isLoading }) {
  const [form, setForm] = useState(INITIAL);

  const set = (key) => (e) =>
    setForm((prev) => ({ ...prev, [key]: e.target.value }));

  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmit(form);
  };

  const isValid =
    form.databricks_host &&
    form.databricks_token &&
    form.model_name &&
    form.model_version &&
    form.gcp_project &&
    form.gcs_bucket;

  return (
    <form onSubmit={handleSubmit}>
      {/* ── Databricks Credentials ── */}
      <div className="card" style={{ marginBottom: 24 }}>
        <div className="card-title">
          <span className="icon db">⚡</span>
          Databricks Credentials
        </div>

        <div className="form-grid">
          <div className="form-group">
            <label className="form-label">Workspace Host URL</label>
            <input
              id="databricks-host"
              className="form-input"
              placeholder="https://adb-xxxxx.azuredatabricks.net"
              value={form.databricks_host}
              onChange={set('databricks_host')}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Personal Access Token</label>
            <input
              id="databricks-token"
              className="form-input"
              type="password"
              placeholder="dapi••••••••••••"
              value={form.databricks_token}
              onChange={set('databricks_token')}
              required
            />
          </div>
        </div>
      </div>

      {/* ── Model Details ── */}
      <div className="card" style={{ marginBottom: 24 }}>
        <div className="card-title">
          <span className="icon model">🤖</span>
          MLflow Model
        </div>

        <div className="form-grid">
          <div className="form-group">
            <label className="form-label">Registered Model Name</label>
            <input
              id="model-name"
              className="form-input"
              placeholder="my-classification-model"
              value={form.model_name}
              onChange={set('model_name')}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Model Version</label>
            <input
              id="model-version"
              className="form-input"
              placeholder="1"
              value={form.model_version}
              onChange={set('model_version')}
              required
            />
          </div>
        </div>
      </div>

      {/* ── GCP / Vertex AI ── */}
      <div className="card" style={{ marginBottom: 32 }}>
        <div className="card-title">
          <span className="icon gcp">☁️</span>
          Google Cloud &amp; Vertex AI
        </div>

        <div className="form-grid">
          <div className="form-group">
            <label className="form-label">GCP Project ID</label>
            <input
              id="gcp-project"
              className="form-input"
              placeholder="my-gcp-project-123"
              value={form.gcp_project}
              onChange={set('gcp_project')}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Region</label>
            <input
              id="gcp-region"
              className="form-input"
              placeholder="us-central1"
              value={form.gcp_region}
              onChange={set('gcp_region')}
            />
          </div>
          <div className="form-group full">
            <label className="form-label">GCS Staging Bucket</label>
            <input
              id="gcs-bucket"
              className="form-input"
              placeholder="my-migration-bucket"
              value={form.gcs_bucket}
              onChange={set('gcs_bucket')}
              required
            />
          </div>
        </div>
      </div>

      {/* ── Submit ── */}
      <div style={{ display: 'flex', justifyContent: 'center' }}>
        <button
          id="btn-migrate"
          type="submit"
          className="btn btn-primary"
          disabled={!isValid || isLoading}
        >
          {isLoading ? (
            <>
              <span className="spinner" /> Initiating…
            </>
          ) : (
            <>🚀 Start Migration</>
          )}
        </button>
      </div>
    </form>
  );
}
