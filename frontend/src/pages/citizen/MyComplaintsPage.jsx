import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import EmptyState from '../../components/EmptyState';
import LoadingSpinner from '../../components/LoadingSpinner';
import {
  FileText,
  Search,
  Filter,
  PlusCircle,
  MapPin,
  Calendar,
  ArrowRight
} from 'lucide-react';

export default function MyComplaintsPage() {
  const [complaints, setComplaints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('all');
  const [search, setSearch] = useState('');

  useEffect(() => {
    async function fetchComplaints() {
      try {
        const res = await api.get('/api/complaints/my?limit=50');
        setComplaints(res.data.items || []);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    fetchComplaints();
  }, []);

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

  if (loading) return <LoadingSpinner size="lg" className="py-24" />;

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
      <div className="flex flex-col sm:flex-row gap-4 justify-between items-stretch sm:items-center">
        <div className="flex gap-2 p-1 bg-gray-100 rounded-xl">
          {[
            { id: 'all', label: `All (${complaints.length})` },
            { id: 'pending', label: 'In Progress' },
            { id: 'resolved', label: 'Cleaned' },
            { id: 'rejected', label: 'Rejected' },
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                activeTab === tab.id
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-500 hover:text-gray-900'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-64">
          <Search className="h-4 w-4 absolute left-3 top-2.5 text-gray-400" />
          <input
            type="text"
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search ID or area..."
            className="w-full pl-9 pr-3 py-1.5 rounded-xl border border-gray-300 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-500"
          />
        </div>
      </div>

      {/* Complaint List */}
      {filtered.length === 0 ? (
        <EmptyState
          title="No complaints match this filter"
          description="Try switching tabs or searching with different keywords."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filtered.map(comp => (
            <div
              key={comp.id}
              className="bg-white p-5 rounded-3xl border border-gray-200/80 shadow-sm hover:shadow-md transition-shadow flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="font-mono text-xs font-bold text-slate-900 bg-slate-100 px-2.5 py-0.5 rounded-md">
                    {comp.complaint_id}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <SeverityBadge severity={comp.severity} />
                    <StatusBadge status={comp.status} />
                  </div>
                </div>

                <h3 className="font-bold text-gray-900 text-sm mb-1.5 line-clamp-1">{comp.title}</h3>
                <p className="text-xs text-gray-500 line-clamp-2 mb-3">{comp.description}</p>
              </div>

              <div className="pt-3 border-t border-gray-100 flex items-center justify-between text-xs text-gray-400">
                <span className="flex items-center gap-1 font-medium text-gray-600 truncate max-w-[180px]">
                  <MapPin className="h-3 w-3 text-emerald-600 shrink-0" />
                  {comp.address || 'Location on map'}
                </span>

                <Link
                  to={`/citizen/complaints/${comp.id}`}
                  className="font-bold text-emerald-600 hover:text-emerald-700 flex items-center gap-1 hover:underline"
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
