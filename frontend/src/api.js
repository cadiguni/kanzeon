const API = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

async function request(path, options = {}) {
  const resp = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!resp.ok) throw new Error(`${resp.status} em ${path}`);
  return resp.status === 204 ? null : resp.json();
}

export const api = {
  items: (params) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== "" && v != null));
    return request(`/items?${qs}`);
  },
  categories: () => request("/categories"),
  history: (id) => request(`/items/${id}/history`),
  events: (params) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== "" && v != null));
    return request(`/events?${qs}`);
  },
  settings: () => request("/settings"),
  alerts: () => request("/alerts"),
  createAlert: (body) => request("/alerts", { method: "POST", body: JSON.stringify(body) }),
  deleteAlert: (id) => request(`/alerts/${id}`, { method: "DELETE" }),
  hits: () => request("/alerts/hits"),
  testNotification: () => request("/notifications/test", { method: "POST" }),
  markHitsSeen: () => request("/alerts/hits/seen", { method: "POST" }),
};
