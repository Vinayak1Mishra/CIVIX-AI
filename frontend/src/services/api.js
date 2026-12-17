import axios from 'axios';

export const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
export const TOKEN_KEY = 'civix_token';

// Checking a photo can take a while on a small server
const api = axios.create({ baseURL: API_BASE, timeout: 90000 });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    // A wrong password on the sign-in page is also a 401: that page shows its own message
    if (err.response?.status === 401 && !err.config?.url?.includes('/api/auth/login')) {
      localStorage.removeItem(TOKEN_KEY);
      window.dispatchEvent(new Event('civix:signed-out'));
    }
    return Promise.reject(err);
  }
);

/** A sentence that can be shown to the user. */
export function errorText(err, fallback = 'Something went wrong. Please try again.') {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length) {
    const { loc, msg } = detail[0];
    const field = String(loc?.[loc.length - 1] ?? '').replace(/_/g, ' ');
    const text = msg.replace(/^Value error, /, '').replace('String should have', 'must have');
    return `${field ? `${field[0].toUpperCase()}${field.slice(1)}: ` : ''}${text}`;
  }
  if (err?.code === 'ECONNABORTED') return 'The server took too long to answer. Please try again.';
  if (!err?.response) return 'Cannot reach the server. Check that it is running and you are online.';
  return fallback;
}

/** Full address of an uploaded photo. */
export const photoUrl = (path) => (path ? (path.startsWith('/') ? API_BASE + path : path) : '');

export const socketUrl = () => `${(API_BASE || window.location.origin).replace(/^http/, 'ws')}/ws/notifications`;

export default api;
