import React from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import StatsCard from '../../components/StatsCard';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import EmptyState from '../../components/EmptyState';
import LoadingSpinner from '../../components/LoadingSpinner';
import LoadError from '../../components/LoadError';
import { useLoad } from '../../lib/useLoad';
import { formatDate } from '../../lib/format';
import { pinColor } from '../../lib/options';
import ComplaintMap from '../../components/ComplaintMap';
import {
  PlusCircle,
  FileText,
  Clock,
  CheckCircle2,
  ArrowRight,
  MapPin,
  Calendar
} from 'lucide-react';

export default function CitizenDashboard() {
  const { user } = useAuth();
  const { data, loading, error, reload } = useLoad(async () => (await api.get('/api/complaints/my?limit=100')).data);

  if (loading && !data) return <LoadingSpinner size="lg" className="py-24" />;
  if (error) return <LoadError message={error} onRetry={reload} />;

  const { items: complaints, total, counts } = data;
  const resolved = counts.resolved || 0;
  const pending = total - resolved - (counts.rejected || 0);

  const mapMarkers = complaints.map((c) => ({ ...c, lat: c.latitude, lon: c.longitude, color: pinColor(c.status) }));

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="bg-gradient-to-r from-emerald-700 to-emerald-900 rounded-3xl p-6 sm:p-8 text-white shadow-md relative overflow-hidden">
        <div className="relative z-10 max-w-xl">
          <p className="text-emerald-200 text-xs font-bold uppercase tracking-wider mb-1">Citizen Portal</p>
          <h2 className="text-2xl sm:text-3xl font-black tracking-tight">
            Welcome, {user?.full_name || 'Citizen'}!
          </h2>
          <p className="mt-2 text-emerald-100 text-sm leading-relaxed">
            Report public waste dumping, follow the cleanup live, and verify resolution with AI vision.
          </p>

          <div className="mt-6">
            <Link
              to="/citizen/complaints/new"
              className="inline-flex items-center gap-2 bg-white text-emerald-900 font-extrabold px-5 py-3 rounded-xl shadow-lg hover:bg-emerald-50 transition-all text-sm"
            >
              <PlusCircle className="h-4 w-4 text-emerald-600" />
              <span>Report Garbage Dumping</span>
            </Link>
          </div>
        </div>
      </div>

      {/* KPI Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatsCard
          title="Total Reports Submitted"
          value={total}
          icon={FileText}
          description="All complaints you have sent"
        />
        <StatsCard
          title="Pending / In Progress"
          value={pending}
          icon={Clock}
          color="amber"
          description="Awaiting cleanup or verification"
        />
        <StatsCard
          title="Cleaned & Verified"
          value={resolved}
          icon={CheckCircle2}
          color="emerald"
          description="Approved by an administrator"
        />
      </div>

      {/* Geographic Map of Citizen's Complaints */}
      {complaints.length > 0 && (
        <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-gray-900 text-base flex items-center gap-2">
              <MapPin className="h-4 w-4 text-emerald-600" />
              My Reported Locations Map
            </h3>
            <span className="text-xs text-gray-500 font-medium">{complaints.length} locations mapped</span>
          </div>
          <ComplaintMap
            complaints={mapMarkers}
            height="320px"
            renderAction={(c) => <Link to={`/citizen/complaints/${c.id}`} className="font-bold">Details</Link>}
          />
        </div>
      )}

      {/* Recent Complaints Table */}
      <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-bold text-gray-900 text-base flex items-center gap-2">
            <FileText className="h-4 w-4 text-emerald-600" />
            Recent Complaint Records
          </h3>
          <Link to="/citizen/complaints" className="text-xs font-bold text-emerald-600 hover:text-emerald-700 flex items-center gap-1">
            <span>View All</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {complaints.length === 0 ? (
          <EmptyState
            title="No complaints submitted yet"
            description="Have you spotted uncollected garbage or illegal dumping in your neighbourhood? Submit a report now."
            action={
              <Link to="/citizen/complaints/new" className="mt-2 inline-flex items-center gap-1 text-sm font-bold text-emerald-600 hover:text-emerald-800">
                <PlusCircle className="h-4 w-4" /> Submit First Complaint
              </Link>
            }
          />
        ) : (
          <div className="divide-y divide-gray-100 overflow-x-auto">
            {complaints.slice(0, 5).map((comp) => (
              <div key={comp.id} className="py-3.5 flex items-center justify-between gap-4 hover:bg-slate-50/60 rounded-xl px-2 transition-colors">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2 mb-1">
                    <span className="font-mono text-xs font-bold text-slate-900">{comp.complaint_id}</span>
                    <StatusBadge status={comp.status} />
                    <SeverityBadge severity={comp.severity} />
                  </div>
                  <p className="text-sm font-semibold text-gray-800 truncate">{comp.title}</p>
                  <p className="text-xs text-gray-500 flex flex-wrap items-center gap-x-3 gap-y-0.5 mt-0.5">
                    <span className="flex items-center gap-1"><MapPin className="h-3 w-3" /> {comp.address || 'Location provided'}</span>
                    <span className="flex items-center gap-1"><Calendar className="h-3 w-3" /> {formatDate(comp.created_at)}</span>
                  </p>
                </div>

                <Link
                  to={`/citizen/complaints/${comp.id}`}
                  className="shrink-0 text-xs font-bold text-emerald-700 bg-emerald-50 hover:bg-emerald-100 px-3 py-1.5 rounded-lg transition-colors"
                >
                  Details
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
