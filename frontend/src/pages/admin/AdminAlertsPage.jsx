import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import LoadingSpinner from '../../components/LoadingSpinner';
import EmptyState from '../../components/EmptyState';
import {
  AlertTriangle,
  CheckCircle,
  Bell,
  Activity,
  ArrowRight,
  ShieldAlert,
  Clock
} from 'lucide-react';

export default function AdminAlertsPage() {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchAlerts = async () => {
    try {
      const res = await api.get('/api/admin/anomaly-alerts');
      setAlerts(res.data || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAlerts();
  }, []);

  const handleAcknowledge = async (id) => {
    try {
      await api.post(`/api/admin/anomaly-alerts/${id}/acknowledge`);
      setAlerts(prev => prev.filter(a => a.id !== id));
    } catch (err) {
      alert('Action failed: ' + err.message);
    }
  };

  if (loading) return <LoadingSpinner size="lg" className="py-24" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-gray-900 tracking-tight flex items-center gap-2">
            <AlertTriangle className="h-6 w-6 text-red-600" />
            Complaint Surge & Anomaly Alerts
          </h2>
          <p className="text-sm text-gray-500 mt-0.5">
            Statistical monitoring triggers when daily volume exceeds $z \ge 2.2$ standard deviations from the 14-day rolling baseline.
          </p>
        </div>

        <span className="text-xs font-mono font-bold bg-red-100 text-red-800 px-3 py-1.5 rounded-xl border border-red-200 self-start sm:self-auto">
          {alerts.length} Active Alerts
        </span>
      </div>

      {alerts.length === 0 ? (
        <div className="bg-white p-12 rounded-3xl border border-gray-200 shadow-sm text-center">
          <div className="h-16 w-16 bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center mx-auto mb-4">
            <CheckCircle className="h-8 w-8" />
          </div>
          <h3 className="text-lg font-bold text-gray-800">All Municipal Wards Operating Normally</h3>
          <p className="text-xs text-gray-500 max-w-sm mx-auto mt-1">
            No anomalous spikes or illegal dumping surges detected in the current rolling evaluation window.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {alerts.map(al => (
            <div
              key={al.id}
              className="bg-white p-6 rounded-3xl border-l-4 border-l-red-600 border border-gray-200 shadow-sm flex flex-col md:flex-row items-start md:items-center justify-between gap-4"
            >
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-black uppercase text-red-700 bg-red-50 border border-red-200 px-2.5 py-0.5 rounded-md">
                    {al.alert_type}
                  </span>
                  <h4 className="font-bold text-gray-900 text-base">{al.area_name}</h4>
                  <span className="text-xs text-gray-400">
                    {al.created_at ? new Date(al.created_at).toLocaleString() : ''}
                  </span>
                </div>

                <p className="text-xs text-gray-700 font-medium leading-relaxed max-w-2xl">
                  {al.alert_message}
                </p>

                <div className="flex flex-wrap gap-4 text-xs font-mono text-gray-500 pt-1">
                  <span>Historical Baseline: <strong className="text-gray-800">{al.historical_avg}/day</strong></span>
                  <span>Observed Count: <strong className="text-red-600 font-bold">{al.current_count}</strong></span>
                  <span>Anomaly Score ($z$): <strong className="text-red-700 font-bold">{al.anomaly_score}</strong></span>
                </div>

                {al.recommended_action && (
                  <p className="text-xs text-emerald-800 bg-emerald-50/70 p-2.5 rounded-xl border border-emerald-100 font-medium">
                    Recommended Action: {al.recommended_action}
                  </p>
                )}
              </div>

              <button
                onClick={() => handleAcknowledge(al.id)}
                className="shrink-0 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-xl text-xs font-bold shadow-sm transition-colors flex items-center gap-1.5"
              >
                <CheckCircle className="h-4 w-4" />
                <span>Acknowledge Alert</span>
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
