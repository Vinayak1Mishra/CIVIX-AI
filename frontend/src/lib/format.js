// The server stores times in UTC without saying so; adding "Z" makes the browser show local time.
export function toDate(value) {
  if (!value) return null;
  const text = String(value);
  const d = new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(text) ? text : `${text}Z`);
  return Number.isNaN(d.getTime()) ? null : d;
}

export const formatDate = (v) =>
  toDate(v)?.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) ?? '';

export const formatDateTime = (v) =>
  toDate(v)?.toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit', hour12: true }) ?? '';

// Plain calendar dates ("2026-12-19") are not moments in time, so they must not shift with the time zone
export const formatDay = (v, options = { day: 'numeric', month: 'short' }) =>
  v ? new Date(`${v}T00:00:00`).toLocaleDateString('en-IN', options) : '';

const duration = (ms) => {
  const minutes = Math.round(Math.abs(ms) / 60000);
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.round(minutes / 60);
  if (hours < 48) return `${hours} h`;
  return `${Math.round(hours / 24)} days`;
};

export function timeAgo(v) {
  const d = toDate(v);
  if (!d) return '';
  const ms = Date.now() - d.getTime();
  return ms < 60000 ? 'just now' : `${duration(ms)} ago`;
}

export function deadline(v) {
  const d = toDate(v);
  if (!d) return null;
  const left = d.getTime() - Date.now();
  return { late: left < 0, soon: left >= 0 && left < 3 * 3600e3, text: left < 0 ? `${duration(left)} late` : `${duration(left)} left` };
}

export const percent = (v, digits = 0) => (v === null || v === undefined ? '—' : `${(v * 100).toFixed(digits)}%`);
export const points = (v, digits = 1) => (v === null || v === undefined ? '—' : `${Number(v).toFixed(digits)}%`);
export const hours = (v) => (v === null || v === undefined ? '—' : `${v} h`);
