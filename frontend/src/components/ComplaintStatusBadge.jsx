import React from 'react';

const STATUS_CONFIG = {
  registered: { label: 'Registered', bg: 'bg-red-100', text: 'text-red-800', border: 'border-red-200' },
  pending_review: { label: 'Approved', bg: 'bg-red-100', text: 'text-red-800', border: 'border-red-200' },
  assigned: { label: 'Worker Assigned', bg: 'bg-amber-100', text: 'text-amber-800', border: 'border-amber-200' },
  in_progress: { label: 'Cleaning In Progress', bg: 'bg-orange-100', text: 'text-orange-800', border: 'border-orange-200' },
  verification_pending: { label: 'Verification Pending', bg: 'bg-orange-100', text: 'text-orange-800', border: 'border-orange-200' },
  resolved: { label: 'Cleaned & Resolved', bg: 'bg-emerald-100', text: 'text-emerald-800', border: 'border-emerald-200' },
  rejected: { label: 'Rejected', bg: 'bg-gray-100', text: 'text-gray-700', border: 'border-gray-300' },
  reopened: { label: 'Reopened', bg: 'bg-purple-100', text: 'text-purple-800', border: 'border-purple-200' },
};

const SEVERITY_CONFIG = {
  critical: 'bg-red-600 text-white',
  high: 'bg-orange-700 text-white',
  medium: 'bg-amber-200 text-amber-950',
  low: 'bg-blue-600 text-white',
};

export function StatusBadge({ status }) {
  const norm = (status || '').toLowerCase();
  const cfg = STATUS_CONFIG[norm] || { label: status || 'Unknown', bg: 'bg-gray-100', text: 'text-gray-700', border: 'border-gray-200' };

  return (
    <span className={`inline-flex items-center whitespace-nowrap px-2.5 py-0.5 rounded-full text-xs font-semibold border ${cfg.bg} ${cfg.text} ${cfg.border}`}>
      {cfg.label}
    </span>
  );
}

export function SeverityBadge({ severity }) {
  const norm = (severity || '').toLowerCase();
  if (!norm) return null;
  const badgeCls = SEVERITY_CONFIG[norm] || 'bg-gray-500 text-white';

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-bold uppercase tracking-wider ${badgeCls}`}>
      {norm}
    </span>
  );
}
