import React, { useState } from 'react';
import Layout from './components/Layout';
import CredentialsForm from './components/CredentialsForm';
import MigrationStepper from './components/MigrationStepper';
import ApprovalDialog from './components/ApprovalDialog';
import useMigrationPolling from './hooks/useMigrationPolling';
import { startMigration, approveMigration } from './api/migrationApi';

export default function App() {
  const [migrationId, setMigrationId] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [showApproval, setShowApproval] = useState(false);

  const {
    overallStatus,
    steps,
    stateValues,
    error,
    resumePolling,
  } = useMigrationPolling(migrationId);

  // Show approval dialog when workflow hits HITL gate
  React.useEffect(() => {
    if (overallStatus === 'WAITING_FOR_APPROVAL') {
      setShowApproval(true);
    }
  }, [overallStatus]);

  // ── Handlers ──

  const handleStart = async (formData) => {
    setSubmitting(true);
    try {
      const res = await startMigration(formData);
      setMigrationId(res.migration_id);
    } catch (err) {
      alert('Failed to start migration: ' + (err.response?.data?.detail || err.message));
    } finally {
      setSubmitting(false);
    }
  };

  const handleApprove = async (id, comments) => {
    await approveMigration(id, true, comments);
    setShowApproval(false);
    resumePolling();
  };

  const handleReject = async (id, comments) => {
    await approveMigration(id, false, comments);
    setShowApproval(false);
    resumePolling();
  };

  const handleReset = () => {
    setMigrationId(null);
    setShowApproval(false);
  };

  return (
    <Layout>
      {/* ── Page Header ── */}
      <div className="page-header">
        <h1>Databricks → Vertex AI</h1>
        <p>
          Seamlessly migrate your MLflow models to Google Cloud Vertex AI
          with full pipeline visibility and human-in-the-loop approval.
        </p>
      </div>

      {/* ── Before migration starts: show the form ── */}
      {!migrationId && (
        <CredentialsForm onSubmit={handleStart} isLoading={submitting} />
      )}

      {/* ── After migration starts: show the stepper ── */}
      {migrationId && (
        <div style={{ maxWidth: 640, margin: '0 auto' }}>
          <MigrationStepper
            steps={steps}
            overallStatus={overallStatus}
            stateValues={stateValues}
          />

          {/* ── "New Migration" button after completion ── */}
          {(overallStatus === 'COMPLETED' || overallStatus === 'FAILED') && (
            <div style={{ textAlign: 'center', marginTop: 32 }}>
              <button className="btn btn-outline" onClick={handleReset}>
                ← Start New Migration
              </button>
            </div>
          )}
        </div>
      )}

      {/* ── HITL Approval Dialog ── */}
      {showApproval && (
        <ApprovalDialog
          migrationId={migrationId}
          onApprove={handleApprove}
          onReject={handleReject}
          onClose={() => setShowApproval(false)}
        />
      )}
    </Layout>
  );
}
