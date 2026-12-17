import React from 'react';
import { Link } from 'react-router-dom';

const COLORS = {
  emerald: 'bg-emerald-50 text-emerald-700',
  red: 'bg-red-50 text-red-700',
  orange: 'bg-orange-50 text-orange-700',
  amber: 'bg-amber-50 text-amber-700',
  blue: 'bg-blue-50 text-blue-700',
  purple: 'bg-purple-50 text-purple-700',
  gray: 'bg-gray-100 text-gray-600',
};

export default function StatsCard({ title, value, icon: Icon, color = 'emerald', description, to }) {
  const body = (
    <>
      <div className="flex items-start justify-between gap-2 mb-2">
        <span className="text-sm text-gray-600 font-medium leading-snug">{title}</span>
        {Icon && (
          <div className={`p-2 rounded-lg shrink-0 ${COLORS[color] || COLORS.gray}`}>
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
      <p className="text-3xl font-bold text-gray-900 tabular-nums">{value}</p>
      {description && <p className="text-xs text-gray-500 mt-1">{description}</p>}
    </>
  );
  return to
    ? <Link to={to} className="card block hover:border-emerald-300 transition-colors">{body}</Link>
    : <div className="card">{body}</div>;
}
