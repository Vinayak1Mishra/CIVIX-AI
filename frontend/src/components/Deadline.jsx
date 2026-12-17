import React from 'react';
import { Clock } from 'lucide-react';
import { deadline } from '../lib/format';

export default function Deadline({ at, status }) {
  if (['resolved', 'rejected', 'verification_pending'].includes(status)) return null;
  const d = deadline(at);
  if (!d) return null;
  return (
    <span className={`inline-flex items-center gap-1 text-xs font-semibold whitespace-nowrap ${d.late ? 'text-red-700' : d.soon ? 'text-amber-700' : 'text-gray-600'}`}>
      <Clock className="h-3.5 w-3.5" /> {d.text}
    </span>
  );
}
