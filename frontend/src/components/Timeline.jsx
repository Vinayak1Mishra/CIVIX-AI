import React from 'react';
import { formatDateTime } from '../lib/format';

const TITLES = {
  pending_review: 'Approved', assigned: 'Worker assigned', in_progress: 'Cleaning', verification_pending: 'Cleaning photo submitted',
  resolved: 'Resolved', rejected: 'Rejected', reopened: 'Reopened',
};
const DOTS = { resolved: 'bg-emerald-600', rejected: 'bg-gray-500', reopened: 'bg-purple-600', in_progress: 'bg-orange-600', verification_pending: 'bg-orange-600' };

export default function Timeline({ createdAt, history = [] }) {
  const events = [
    { key: 'start', title: 'Reported', at: createdAt, dot: 'bg-red-600' },
    ...history.map((h, i) => ({
      key: i,
      title: h.old_status === 'verification_pending' && h.new_status === 'in_progress' ? 'Sent back for re-cleaning' : TITLES[h.new_status] || h.new_status,
      at: h.changed_at, note: h.notes, by: h.by, dot: DOTS[h.new_status] || 'bg-amber-500',
    })),
  ].reverse();

  return (
    <ol className="space-y-4">
      {events.map((e, i) => (
        <li key={e.key} className="relative pl-6">
          {i < events.length - 1 && <span className="absolute left-[5px] top-4 -bottom-5 w-0.5 bg-gray-200" aria-hidden="true" />}
          <span className={`absolute left-0 top-1.5 h-3 w-3 rounded-full ${e.dot}`} aria-hidden="true" />
          <p className="text-sm font-semibold text-gray-900">{e.title}</p>
          {e.note && <p className="text-sm text-gray-600 break-words">{e.note}</p>}
          <p className="text-xs text-gray-500">{formatDateTime(e.at)}{e.by ? ` · ${e.by}` : ''}</p>
        </li>
      ))}
    </ol>
  );
}
