import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import LoadingSpinner from '../../components/LoadingSpinner';
import EmptyState from '../../components/EmptyState';
import LoadError from '../../components/LoadError';
import Deadline from '../../components/Deadline';
import { useLoad } from '../../lib/useLoad';
import {
  MapPin,
  ArrowRight
} from 'lucide-react';

export default function WorkerTasksPage() {
  const { data, loading, error, reload } = useLoad(async () => (await api.get('/api/worker/tasks')).data);
  const tasks = data || [];
  const [filterTab, setFilterTab] = useState('all');
  const count = (...statuses) => tasks.filter((t) => statuses.includes(t.status)).length;

  const filtered = tasks.filter(t => {
    if (filterTab === 'assigned') return t.status === 'assigned';
    if (filterTab === 'in_progress') return t.status === 'in_progress';
    if (filterTab === 'completed') return ['verification_pending', 'resolved'].includes(t.status);
    return true;
  });

  if (loading && !data) return <LoadingSpinner size="lg" className="py-24" />;
  if (error && !data) return <LoadError message={error} onRetry={reload} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-black text-gray-900 tracking-tight">Assigned Cleaning Tasks</h2>
          <p className="text-sm text-gray-500 mt-0.5">
            Review your allocated complaint orders, navigate to coordinates, and submit proof.
          </p>
        </div>
        <span className="text-xs font-mono font-bold bg-emerald-100 text-emerald-800 px-3 py-1 rounded-full self-start sm:self-auto">
          {tasks.length} Total Assignments
        </span>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 p-1 bg-gray-200/80 rounded-xl w-fit max-w-full overflow-x-auto no-scrollbar text-xs font-bold">
        {[
          { id: 'all', label: `All (${tasks.length})` },
          { id: 'assigned', label: `To Start (${count('assigned')})` },
          { id: 'in_progress', label: `In Progress (${count('in_progress')})` },
          { id: 'completed', label: `Submitted (${count('verification_pending', 'resolved')})` },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setFilterTab(tab.id)}
            className={`px-3 py-1.5 rounded-lg whitespace-nowrap transition-colors ${
              filterTab === tab.id
                ? 'bg-white text-gray-900 shadow-sm'
                : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {filtered.length === 0 ? (
        <EmptyState title="No tasks found for this filter" />
      ) : (
        <div className="space-y-3">
          {filtered.map(t => (
            <div
              key={t.assignment_id || t.complaint_id}
              className="bg-white p-5 rounded-3xl border border-gray-200/80 shadow-sm hover:shadow-md transition-shadow flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-bold bg-slate-100 text-slate-800 px-2.5 py-0.5 rounded-md">
                    {t.complaint_id}
                  </span>
                  <StatusBadge status={t.status} />
                  <SeverityBadge severity={t.severity} />
                  <Deadline at={t.deadline_at} status={t.status} />
                  <span className="text-[11px] uppercase font-bold text-gray-500 bg-gray-100 px-2 py-0.5 rounded">
                    {t.waste_category}
                  </span>
                </div>

                <h3 className="font-bold text-gray-900 text-base">{t.title}</h3>
                <p className="text-xs text-gray-500 line-clamp-1">{t.description}</p>

                <p className="text-xs text-emerald-800 font-medium flex items-center gap-1 mt-1">
                  <MapPin className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                  <span>{t.address || `${t.latitude}, ${t.longitude}`}</span>
                </p>
              </div>

              <Link
                to={`/worker/tasks/${t.complaint_db_id || t.complaint_id}`}
                className="shrink-0 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded-xl text-xs transition-colors flex items-center justify-center gap-1.5 shadow-sm"
              >
                <span>View Task Details</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
