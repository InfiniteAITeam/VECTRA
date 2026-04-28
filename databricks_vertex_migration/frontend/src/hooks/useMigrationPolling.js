import { useState, useEffect, useRef, useCallback } from 'react';
import { getMigrationStatus } from '../api/migrationApi';

/**
 * Custom hook that polls the migration status endpoint every `interval` ms.
 * Returns { status, steps, error, stateValues, isPolling }.
 */
export default function useMigrationPolling(migrationId, interval = 2000) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [isPolling, setIsPolling] = useState(false);
  const timerRef = useRef(null);

  const poll = useCallback(async () => {
    if (!migrationId) return;
    try {
      const res = await getMigrationStatus(migrationId);
      setData(res);
      setError(null);

      // Stop polling when workflow reaches a terminal state
      if (res.overall_status === 'COMPLETED' || res.overall_status === 'FAILED') {
        setIsPolling(false);
      }
    } catch (err) {
      // 404 means the state hasn't been written yet — keep polling
      if (err.response?.status !== 404) {
        setError(err.message);
      }
    }
  }, [migrationId]);

  // Start/stop polling when migrationId changes
  useEffect(() => {
    if (!migrationId) return;
    setIsPolling(true);
    setData(null);
    setError(null);

    // Initial poll
    poll();

    timerRef.current = setInterval(poll, interval);
    return () => clearInterval(timerRef.current);
  }, [migrationId, interval, poll]);

  // Clear interval when polling stops
  useEffect(() => {
    if (!isPolling && timerRef.current) {
      clearInterval(timerRef.current);
    }
  }, [isPolling]);

  // Resume polling (e.g. after approval)
  const resumePolling = useCallback(() => {
    setIsPolling(true);
    timerRef.current = setInterval(poll, interval);
  }, [poll, interval]);

  return {
    overallStatus: data?.overall_status ?? null,
    steps: data?.steps ?? [],
    stateValues: data?.state_values ?? {},
    error: data?.error ?? error,
    isPolling,
    resumePolling,
  };
}
