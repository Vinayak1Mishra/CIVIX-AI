import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import EmptyState from '../../components/EmptyState';
import LoadingSpinner from '../../components/LoadingSpinner';
import LoadError from '../../components/LoadError';
import { useLoad } from '../../lib/useLoad';
import { formatDate } from '../../lib/format';
import { photoUrl } from '../../services/api';
import {
  Search,
  PlusCircle,
  MapPin,
  ArrowRight
} from 'lucide-react';

export default function MyComplaintsPage() {
  // Loads everything, 100 at a time, so search and tabs cover the whole history
  const { data, loading, error, reload } = useLoad(async () => {
    const all = [];
    for (;;) {
      const { data: page } = await api.get(`/api/complaints/my?limit=100&skip=${all.length}`);
      all.push(...page.items);
      if (!page.items.length || all.length >= page.total) return all;
    }
  });
  const complaints = data || [];
  const [activeTab, setActiveTab] = useState('all');
  const [search, setSearch] = useState('');

  const filtered = complaints.filter(c => {
    const matchesSearch =
      c.title.toLowerCase().includes(search.toLowerCase()) ||
      c.complaint_id.toLowerCase().includes(search.toLowerCase()) ||
      (c.address && c.address.toLowerCase().includes(search.toLowerCase()));

    if (!matchesSearch) return false;

    if (activeTab === 'pending') {
      return !['resolved', 'rejected'].includes(c.status);
    }
    if (activeTab === 'resolved') {
      return c.status === 'resolved';
    }
    if (activeTab === 'rejected') {
      return c.status === 'rejected';
    }
    return true;
  });

  if (loading && !data) return <LoadingSpinner size="lg" className="py-24" />;
  if (error) return <LoadError message={error} onRetry={reload} />;

  const count = (test) => complaints.filter((c) => test(c.status)).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-gray-900 tracking-tight">My Complaint History</h2>
          <p className="text-sm text-gray-500 mt-0.5">
            Track status transitions, worker cleanups, and AI verification for your reports.
          </p>
        </div>

        <Link
          to="/citizen/complaints/new"
          className="inline-flex items-center gap-2 bg-emerald-600 hover:bg-emerald-700 text-white font-bold px-4 py-2.5 rounded-xl shadow-sm text-sm transition-colors shrink-0"
        >
          <PlusCircle className="h-4 w-4" />
          <span>New Complaint</span>
        </Link>
      </div>

      {/* Controls: Search and Status Tabs */}
      <div className="flex flex-col lg:flex-row gap-3 justify-between items-stretch lg:items-center">
        <div className="flex gap-1 p-1 bg-gray-200/70 rounded-xl overflow-x-auto no-scrollbar">
          {[
            { id: 'all', label: `All (${complaints.length})` },
            { id: 'pending', label: `In Progress (${count((s) => !['resolved', 'rejected'].includes(s))})` },
            { id: 'resolved', label: `Cleaned (${count((s) => s === 'resolved')})` },
            { id: 'rejected', label: `Rejected (${count((s) => s === 'rejected')})` },
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold whitespace-nowrap transition-colors ${
                activeTab === tab.id
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-500 hover:text-gray-900'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="relative w-full lg:w-64">
          <Search className="h-4 w-4 absolute left-3 top-2.5 text-gray-500" />
          <input
            type="text"
            value={search}
            onChange={e => setSearch(e.target.value)}
            aria-label="Search my complaints"
            placeholder="Search ID, title or area"
            className="w-full pl-9 pr-3 py-1.5 rounded-xl border border-gray-300 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-500"
          />
        </div>
      </div>

      {/* Complaint List */}
      {filtered.length === 0 ? (
        <EmptyState
          title={complaints.length ? 'No complaints match this filter' : 'No complaints submitted yet'}
          description={complaints.length ? 'Try another tab or different words.' : 'Seen garbage that was not collected? Send your first report.'}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filtered.map(comp => (
            <div
              key={comp.id}
              className="bg-white p-5 rounded-3xl border border-gray-200/80 shadow-sm hover:shadow-md transition-shadow flex flex-col justify-between"
            >
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <span className="font-mono text-xs font-bold text-slate-900 bg-slate-100 px-2.5 py-0.5 rounded-md">
                    {comp.complaint_id}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <SeverityBadge severity={comp.severity} />
                    <StatusBadge status={comp.status} />
                  </div>
                </div>

                <div className="flex gap-3 mb-3">
                  <div className="min-w-0 flex-1">
                    <h3 className="font-bold text-gray-900 text-sm mb-1 line-clamp-2">{comp.title}</h3>
                    <p className="text-xs text-gray-600 line-clamp-2">{comp.description}</p>
                  </div>
                  {comp.images[0] && (
                    <img src={photoUrl(comp.images[0].file_path)} alt="" loading="lazy" onError={(e) => { e.target.style.display = 'none'; }} className="h-16 w-16 rounded-xl object-cover border border-gray-200 shrink-0" />
                  )}
                </div>
              </div>

              <div className="pt-3 border-t border-gray-100 flex items-center justify-between gap-2 text-xs text-gray-500">
                <span className="flex items-center gap-1 font-medium text-gray-600 min-w-0">
                  <MapPin className="h-3 w-3 text-emerald-600 shrink-0" />
                  <span className="truncate">{comp.address || 'Location on map'}</span>
                  <span className="shrink-0">· {formatDate(comp.created_at)}</span>
                </span>

                <Link
                  to={`/citizen/complaints/${comp.id}`}
                  className="shrink-0 font-bold text-emerald-700 hover:text-emerald-800 flex items-center gap-1 hover:underline"
                >
                  <span>Track Status</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
