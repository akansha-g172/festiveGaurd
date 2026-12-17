import axios from "axios";

const api = axios.create({
  baseURL: "http://127.0.0.1:8000/api/v1",
  timeout: 5000,
});

export const getDashboardSummary = async () => {
  const response = await api.get("/dashboard/summary");
  return response.data;
};

export const getRecentEvents = async () => {
  const response = await api.get("/dashboard/recent-events");
  return response.data;
};

export default api;