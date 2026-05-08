let BASE_URL = 'http://127.0.0.1:8000';
export function setBase(url) { BASE_URL = (url || '').replace(/\/$/, ''); }
async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      detail = data.detail || data.message || JSON.stringify(data);
    } catch {}
    throw new Error(detail);
  }
  return res.json();
}
export const api = {
  ping: () => request('/'),
  listLeads: () => request('/leads'),
  getLead: id => request(`/leads/${id}`),
  analyzeLead: id => request(`/leads/${id}/analyze`, { method: 'POST' }),
  processLead: id => request(`/leads/${id}/process`, { method: 'POST' }),
  chat: (lead_id, message) => request('/chat', { method: 'POST', body: JSON.stringify({ lead_id, message }) }),
  toggleAI: (id, ai_paused) =>
    request(`/leads/${id}/toggle-ai`, {
      method: 'POST',
      body: typeof ai_paused === 'boolean' ? JSON.stringify({ ai_paused }) : undefined,
    }),
  salesMsg: (id, message) => request(`/leads/${id}/sales-msg`, { method: 'POST', body: JSON.stringify({ message }) }),
  clearChatHistory: id => request(`/leads/${id}/clear-history`, { method: 'POST' }),
};

