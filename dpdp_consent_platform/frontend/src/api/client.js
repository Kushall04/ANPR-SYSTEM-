const API_BASE = import.meta.env.VITE_API_BASE || '';

export async function api(url, options = {}) {
  const res = await fetch(`${API_BASE}${url}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || 'Request failed');
  return data;
}

export function formatDate(value) {
  if (!value) return '-';
  return new Date(value).toLocaleString();
}
