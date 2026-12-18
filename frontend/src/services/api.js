import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_FESTIVEGUARD_API_URL || "http://127.0.0.1:8000/api/v1",
  timeout: 10000,
});

export const getDashboardSummary = (projectId) =>
  api.get("/dashboard/summary", { params: projectId ? { project_id: projectId } : {} }).then(r => r.data);

export const getRecentEvents = (projectId, endpoint) =>
  api.get("/dashboard/recent-events", {
    params: { limit: 100, ...(projectId ? { project_id: projectId } : {}), ...(endpoint ? { endpoint } : {}) },
  }).then(r => r.data);

export const getEvents = (params = {}) => api.get("/events/", { params }).then(r => r.data);
export const getEvent = (id) => api.get(`/events/${id}`).then(r => r.data);
export const getProjects = () => api.get("/projects/").then(r => r.data);
export const getIncidents = (status = "all", projectId, isManualRefresh = false) =>
  api.get("/incidents/", {
    params: {
      status,
      ...(projectId ? { project_id: projectId } : {}),
      ...(isManualRefresh ? { _refresh: Date.now() } : {}),
    },
  }).then(r => r.data);
export const getIncident = (id) => api.get(`/incidents/${id}`).then(r => r.data);
export const resolveIncident = (id) => api.post(`/incidents/${id}/resolve`).then(r => r.data);
export const reopenIncident = (id) => api.post(`/incidents/${id}/reopen`).then(r => r.data);
export const getDiagnostics = (id) => api.get(`/diagnostics/incidents/${id}`).then(r => r.data);
export const getReplayPreview = (eventId) => api.get(`/replay/${eventId}`).then(r => r.data);
export const executeReplay = (eventId, targetBaseUrl) =>
  api.post(`/replay/${eventId}`, { target_base_url: targetBaseUrl }).then(r => r.data);

export default api;