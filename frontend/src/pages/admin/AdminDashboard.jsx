import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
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
  Cpu,
  ArrowRight,
  ShieldCheck,
  Sparkles
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  Legend
} from 'recharts';

const PIE_COLORS = ['#10b981', '#3b82f6', '#f59e0b', '#ef4444', '#8b5cf6', '#6b7280'];

export default function AdminDashboard() {
  const [stats, setStats] = useState(null);
  const [mapComplaints, setMapComplaints] = useState([]);
  const [hotspots, setHotspots] = useState([]);
  const [trendData, setTrendData] = useState([]);
  const [categoryData, setCategoryData] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadDashboardData() {
      try {
        const [statsRes, mapRes, hsRes, overviewRes, alertsRes] = await Promise.all([
          api.get('/api/admin/dashboard'),
          api.get('/api/map/complaints'),
          api.get('/api/map/hotspots'),
          api.get('/api/analytics/overview?days=30'),
          api.get('/api/admin/anomaly-alerts'),
        ]);

        setStats(statsRes.data);
        setMapComplaints(mapRes.data || []);
        setHotspots(hsRes.data || []);
        setAlerts(alertsRes.data || []);

        if (overviewRes.data) {
          setTrendData(overviewRes.data.daily_trend || []);
          const cats = overviewRes.data.by_category || {};
          setCategoryData(Object.keys(cats).map(k => ({ name: k, value: cats[k] })));
        }
      } catch (err) {
        console.error('Failed to load dashboard:', err);
      } finally {
        setLoading(false);
      }
    }
    loadDashboardData();
  }, []);

  const handleAcknowledgeAlert = async (alertId) => {
    try {
      await api.post(`/api/admin/anomaly-alerts/${alertId}/acknowledge`);
      setAlerts(prev => prev.filter(a => a.id !== alertId));
    } catch (err) {
      console.error(err);
    }
  };

  if (loading) return <LoadingSpinner size="lg" className="py-24" />;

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
          <p className="text-xs text-slate-400 mt-1">
            Real-time complaint tracking, AI before/after verification, and predictive waste monitoring.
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
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatsCard
          title="Total Complaints"
          value={stats?.total_complaints || 0}
          icon={FileText}
          description="Cumulative registered reports"
        />
        <StatsCard
          title="Pending Resolution"
          value={stats?.pending || 0}
          icon={Clock}
          color="amber"
          description="Under review, assigned or cleaning"
        />
        <StatsCard
          title="Cleaned & Approved"
          value={stats?.resolved || 0}
          icon={CheckCircle2}
          color="emerald"
          description="Map markers turned Green"
        />
        <StatsCard
          title="Overdue Tasks (SLA)"
          value={stats?.overdue_complaints || 0}
          icon={AlertTriangle}
          color="red"
          description="Exceeded SLA response deadline"
        />
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatsCard
          title="Verification Pending"
          value={stats?.verification_pending || 0}
          icon={Sparkles}
          color="orange"
          description="Worker proof submitted"
        />
        <StatsCard
          title="Active Sanitation Workers"
          value={stats?.active_workers || 0}
          icon={Users}
          description="Field workforce deployed"
        />
        <StatsCard
          title="DBSCAN Hotspots"
          value={hotspots.length}
          icon={MapPin}
          color="purple"
          description="Persistent dumping clusters"
        />
        <StatsCard
          title="Rejected / Non-Garbage"
          value={stats?.rejected || 0}
          icon={XCircle}
          color="gray"
          description="AI or admin rejected"
        />
      </div>

      {/* Anomaly Alerts Alert Strip */}
      {alerts.length > 0 && (
        <div className="bg-red-50 border border-red-200 rounded-3xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-red-900 text-sm flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-red-600 animate-pulse" />
              Active Statistical Anomaly Spikes ({alerts.length})
            </h3>
            <span className="text-[11px] text-red-600 font-semibold">Identified via rolling z-score baseline</span>
          </div>

          <div className="space-y-2">
            {alerts.map((al) => (
              <div key={al.id} className="bg-white p-3.5 rounded-2xl border border-red-100 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs">
                <div>
                  <p className="font-bold text-gray-900">
                    <span className="text-red-600 font-mono font-black uppercase mr-2">[{al.alert_type}]</span>
                    {al.alert_message}
                  </p>
                  <p className="text-gray-500 text-[11px] mt-0.5">{al.recommended_action}</p>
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
      <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h3 className="font-bold text-gray-900 text-base flex items-center gap-2">
              <MapPin className="h-4 w-4 text-emerald-600" />
              Live City-Wide Waste GIS Map
            </h3>
            <p className="text-xs text-gray-500">
              Red markers = Awaiting cleaning | Orange = In progress/Verifying | Green = Cleaned & Approved
            </p>
          </div>

          <Link
            to="/admin/map"
            className="text-xs font-bold text-emerald-600 hover:text-emerald-700 flex items-center gap-1"
          >
            <span>Open Advanced GIS Map Controls</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        <ComplaintMap
          complaints={mapComplaints}
          hotspots={hotspots}
          height="450px"
          center={[12.9352, 77.6245]}
          zoom={12}
        />
      </div>

      {/* Analytics Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Trend Area Chart */}
        <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-gray-900 text-sm flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-emerald-600" />
              Daily Complaint Influx Trend (30 Days)
            </h3>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trendData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <defs>
                  <linearGradient id="complaintGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <XAxis dataKey="date" tick={{ fontSize: 10 }} tickLine={false} />
                <YAxis tick={{ fontSize: 10 }} tickLine={false} />
                <Tooltip contentStyle={{ fontSize: '11px', borderRadius: '12px' }} />
                <Area type="monotone" dataKey="count" stroke="#059669" strokeWidth={2} fillOpacity={1} fill="url(#complaintGrad)" name="Complaints" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Waste Category Breakdown */}
        <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
          <h3 className="font-bold text-gray-900 text-sm flex items-center gap-2">
            <FileText className="h-4 w-4 text-emerald-600" />
            Waste Category Distribution
          </h3>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={categoryData}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={80}
                  paddingAngle={4}
                  dataKey="value"
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  labelLine={false}
                >
                  {categoryData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ fontSize: '11px', borderRadius: '12px' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
