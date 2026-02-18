import { getAccessToken, refreshAccessToken, clearTokens } from './auth';

const BASE = '/api';

let isRefreshing = false;
let refreshPromise = null;

async function request(path, options = {}) {
  const token = getAccessToken();
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  let res = await fetch(`${BASE}${path}`, { ...options, headers });

  // If 401, try refreshing the token once
  if (res.status === 401 && token) {
    try {
      // Deduplicate concurrent refresh attempts
      if (!isRefreshing) {
        isRefreshing = true;
        refreshPromise = refreshAccessToken();
      }
      await refreshPromise;
      isRefreshing = false;
      refreshPromise = null;

      // Retry with new token
      const newToken = getAccessToken();
      headers['Authorization'] = `Bearer ${newToken}`;
      res = await fetch(`${BASE}${path}`, { ...options, headers });
    } catch {
      isRefreshing = false;
      refreshPromise = null;
      clearTokens();
      window.location.href = '/login';
      throw new Error('Session expired. Please log in again.');
    }
  }

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Request failed: ${res.status}`);
  }
  if (res.status === 204) return null;
  return res.json();
}

// Profile
export const getProfile = () => request('/profile');
export const updateProfile = (data) => request('/profile', { method: 'PUT', body: JSON.stringify(data) });

// Plans
export const getPlans = (activeOnly = false) => request(`/plans?active_only=${activeOnly}`);
export const createPlan = (data) => request('/plans', { method: 'POST', body: JSON.stringify(data) });
export const getPlan = (id) => request(`/plans/${id}`);
export const updatePlan = (id, data) => request(`/plans/${id}`, { method: 'PUT', body: JSON.stringify(data) });
export const archivePlan = (id) => request(`/plans/${id}`, { method: 'DELETE' });

// Plan chat
export const planChat = (messages, planId = null) =>
  request('/plans/chat', { method: 'POST', body: JSON.stringify({ messages, plan_id: planId }) });
export const extractPlan = (messages) =>
  request('/plans/extract', { method: 'POST', body: JSON.stringify({ messages }) });
export const generateExamples = (planName, planDescription) =>
  request('/plans/examples', { method: 'POST', body: JSON.stringify({ plan_name: planName, plan_description: planDescription }) });

// Workouts
export const generateWorkout = (planId, userContext = '') =>
  request('/workouts/generate', { method: 'POST', body: JSON.stringify({ plan_id: planId, user_context: userContext }) });
export const queueWorkout = (data) =>
  request('/workouts/queue', { method: 'POST', body: JSON.stringify(data) });
export const getWorkout = (id) => request(`/workouts/${id}`);
export const getQueuedWorkout = (planId) => request(`/workouts/queued/${planId}`);
export const parseWorkoutLog = (text, plannedExercises = []) =>
  request('/workouts/parse', { method: 'POST', body: JSON.stringify({ text, planned_exercises: plannedExercises }) });
export const completeWorkout = (sessionId, data) =>
  request(`/workouts/${sessionId}/complete`, { method: 'POST', body: JSON.stringify(data) });
export const createAdhocWorkout = (data) =>
  request('/workouts/adhoc', { method: 'POST', body: JSON.stringify(data) });
export const generateFeedback = (sessionId) =>
  request('/workouts/feedback', { method: 'POST', body: JSON.stringify({ session_id: sessionId }) });
export const deleteWorkout = (id) => request(`/workouts/${id}`, { method: 'DELETE' });

// Import (history page)
export const parseImportText = (text) =>
  request('/workouts/parse-import', { method: 'POST', body: JSON.stringify({ text }) });
export const importWorkoutsBatch = (workouts, planId) =>
  request('/workouts/import-batch', { method: 'POST', body: JSON.stringify({ workouts, plan_id: planId }) });

// History
export const getHistory = (params = {}) => {
  const qs = new URLSearchParams();
  if (params.start_date) qs.set('start_date', params.start_date);
  if (params.end_date) qs.set('end_date', params.end_date);
  if (params.status) qs.set('status', params.status);
  if (params.plan_id) qs.set('plan_id', params.plan_id);
  if (params.limit) qs.set('limit', params.limit);
  return request(`/history?${qs.toString()}`);
};
export const getSessionDetail = (id) => request(`/history/${id}`);

// Dev tools
export const exportData = () => request('/dev/export', { method: 'POST' });
export const validateImport = (data) =>
  request('/dev/validate-import', { method: 'POST', body: JSON.stringify({ data }) });
export const importData = (data, conflictResolutions = {}) =>
  request('/dev/import', { method: 'POST', body: JSON.stringify({ data, conflict_resolutions: conflictResolutions }) });
export const simulateRollout = (planId, numWorkouts, startDate) =>
  request('/dev/simulate', { method: 'POST', body: JSON.stringify({ plan_id: planId, num_workouts: numWorkouts, start_date: startDate }) });
