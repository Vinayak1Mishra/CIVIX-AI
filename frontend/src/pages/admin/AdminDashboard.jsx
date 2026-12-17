import React, { useEffect } from 'react';
import { Link } from 'react-router-dom';
import api, { errorText } from '../../services/api';
import { useUI } from '../../context/UIContext';
import { useLoad } from '../../lib/useLoad';
import LoadError from '../../components/LoadError';
import { CategoryDonut, TrendChart } from '../../components/Charts';
import StatsCard from '../../components/StatsCard';
import ComplaintMap from '../../components/ComplaintMap';
import LoadingSpinner from '../../components/LoadingSpinner';
import {
  FileText,
  Clock,
  CheckCircle2,
  XCircle,
  Users,
  AlertTriangle,
  MapPin,
  TrendingUp,
  ArrowRight,
  Sparkles
} from 'lucide-react';
export default function AdminDashboard() {
  const { toast } = useUI();
  const { data, loading, error, reload, setData } = useLoad(async () => {
    const [stats, map, spots, overview, alerts] = await Promise.all([
      api.get('/api/admin/dashboard'),
      api.get('/api/map/complaints'),
      api.get('/api/map/hotspots'),
      api.get('/api/analytics/overview?days=30'),
      api.get('/api/admin/anomaly-alerts'),
    ]);
    return { stats: stats.data, map: map.data, hotspots: spots.data, overview: overview.data, alerts: alerts.data };
  });

  useEffect(() => {
    window.addEventListener('civix:notification', reload);
    return () => window.removeEventListener('civix:notification', reload);
  }, [reload]);

  const handleAcknowledgeAlert = async (alertId) => {
    try {
      await api.post(`/api/admin/anomaly-alerts/${alertId}/acknowledge`);
      setData((d) => ({ ...d, alerts: d.alerts.filter((a) => a.id !== alertId) }));
      toast('Alert acknowledged.');
    } catch (err) {
      toast(errorText(err), 'error');
    }
  };

  if (loading && !data) return <LoadingSpinner size="lg" className="py-24" />;
  if (error && !data) return <LoadError message={error} onRetry={reload} />;

  const { stats, map: mapComplaints, hotspots, overview, alerts } = data;

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-slate-900 text-white p-6 rounded-3xl shadow-md border border-slate-800">
        <div>
          <span className="text-[11px] font-bold text-emerald-400 uppercase tracking-widest bg-slate-800 px-3 py-1 rounded-full border border-slate-700">
            Municipal Command Console
          </span>
          <h1 className="text-2xl sm:text-3xl font-black tracking-tight mt-2 text-white">
            Smart Garbage Resolution & Analytics
          </h1>
          <p className="text-sm text-slate-300 mt-1">
            Live complaint tracking, AI before/after verification, and predictive waste monitoring.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Link
            to="/admin/complaints"
            className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-bold transition-colors flex items-center gap-1.5 shadow-sm"
          >
            <span>Review Queue</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
          <Link
            to="/admin/map"
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl text-xs font-bold transition-colors border border-slate-700"
          >
            Full GIS Map
          </Link>
        </div>
      </div>

      {/* KPI Stats Row (Module 04 requirements) */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <StatsCard
          title="Total Complaints"
          to="/admin/complaints"
          value={stats.total_complaints}
          icon={FileText}
          description="All reports so far"
        />
        <StatsCard
          title="Pending Resolution"
          value={stats.pending}
          icon={Clock}
          color="amber"
          description="In review, assigned or cleaning"
        />
        <StatsCard
          title="Cleaned & Approved"
          to="/admin/complaints?status=resolved"
          value={stats.resolved}
          icon={CheckCircle2}
          color="emerald"
          description="Green pins on the map"
        />
        <StatsCard
          title="Overdue Tasks (SLA)"
          to="/admin/complaints?overdue=true"
          value={stats.overdue_complaints}
          icon={AlertTriangle}
          color="red"
          description="Open past their deadline"
        />
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <StatsCard
          title="Verification Pending"
          to="/admin/complaints?status=verification_pending"
          value={stats.verification_pending}
          icon={Sparkles}
          color="orange"
          description="Cleaning photos to check"
        />
        <StatsCard
          title="Active Sanitation Workers"
          to="/admin/workers"
          value={stats.active_workers}
          icon={Users}
          description="Accounts that can take tasks"
        />
        <StatsCard
          title="DBSCAN Hotspots"
          to="/admin/map"
          value={hotspots.length}
          icon={MapPin}
          color="purple"
          description="Places where dumping returns"
        />
        <StatsCard
          title="Rejected / Non-Garbage"
          to="/admin/complaints?status=rejected"
          value={stats.rejected}
          icon={XCircle}
          color="gray"
          description="Closed without cleaning"
        />
      </div>

      {/* Anomaly Alerts Alert Strip */}
      {alerts.length > 0 && (
        <div className="bg-red-50 border border-red-200 rounded-3xl p-4 sm:p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-red-900 text-sm flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-red-600 animate-pulse" />
              Complaint Surges ({alerts.length})
            </h3>
            <span className="hidden sm:inline text-xs text-red-800 font-medium">Compared with each ward's 14-day average</span>
          </div>

          <div className="space-y-2">
            {alerts.map((al) => (
              <div key={al.id} className="bg-white p-3.5 rounded-2xl border border-red-100 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-sm">
                <div>
                  <p className="font-bold text-gray-900">
                    {al.area_name}: {al.current_count} complaints in 2 days, usually about {al.historical_avg} per day
                  </p>
                  <p className="text-gray-600 text-xs mt-0.5">{al.recommended_action}</p>
                </div>
                <button
                  onClick={() => handleAcknowledgeAlert(al.id)}
                  className="shrink-0 px-3 py-1 bg-red-100 hover:bg-red-200 text-red-800 rounded-lg text-xs font-bold transition-colors"
                >
                  Acknowledge
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Prominent GIS Map Display */}
      <div className="bg-white p-4 sm:p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h3 className="font-bold text-gray-900 text-base flex items-center gap-2">
              <MapPin className="h-4 w-4 text-emerald-600" />
              Live City-Wide Waste GIS Map
            </h3>
            <p className="text-xs text-gray-500">
              The newest 500 complaints and the current hotspots
            </p>
          </div>

          <Link
            to="/admin/map"
            className="text-xs font-bold text-emerald-600 hover:text-emerald-700 flex items-center gap-1"
          >
            <span>Open full map</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        <ComplaintMap
          complaints={mapComplaints}
          hotspots={hotspots}
          height="clamp(320px, 50vh, 460px)"
          renderAction={(c) => <Link to={`/admin/complaints?focus=${c.id}`} className="font-bold">Inspect</Link>}
        />
      </div>

      {/* Analytics Charts Row */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Trend Area Chart */}
        <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-gray-900 text-base flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-emerald-600" />
              Complaints per Day, Last 30 Days
            </h3>
          </div>

          <TrendChart data={overview.daily_trend} />
        </div>

        {/* Waste Category Breakdown */}
        <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
          <h3 className="font-bold text-gray-900 text-base flex items-center gap-2">
            <FileText className="h-4 w-4 text-emerald-600" />
            Waste Categories, Last 30 Days
          </h3>

          <CategoryDonut counts={overview.by_category} />
        </div>
      </div>
    </div>
  );
}
