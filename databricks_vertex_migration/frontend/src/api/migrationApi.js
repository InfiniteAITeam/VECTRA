import axios from 'axios';

const api = axios.create({
  baseURL: '/api/migration',
  headers: { 'Content-Type': 'application/json' },
});

export async function startMigration(payload) {
  const { data } = await api.post('/start', payload);
  return data;
}

export async function getMigrationStatus(migrationId) {
  const { data } = await api.get(`/${migrationId}`);
  return data;
}

export async function approveMigration(migrationId, approved, comments = '') {
  const { data } = await api.post(`/${migrationId}/approve`, { approved, comments });
  return data;
}
