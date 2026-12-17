import React, { useState } from 'react';
import api, { errorText } from '../../services/api';
import { useUI } from '../../context/UIContext';
import { useLoad } from '../../lib/useLoad';
import { formatDateTime } from '../../lib/format';
import LoadError from '../../components/LoadError';
import LoadingSpinner from '../../components/LoadingSpinner';
import {
  AlertTriangle,
  CheckCircle,
  RefreshCcw
} from 'lucide-react';

export default function AdminAlertsPage() {
  const { toast } = useUI();
  const [past, setPast] = useState(false);
  const [scanning, setScanning] = useState(false);
  const { data, loading, error, reload, setData } = useLoad(
    async () => (await api.get(`/api/admin/anomaly-alerts?acknowledged=${past}`)).data, [past]);
  const alerts = data || [];

  const handleAcknowledge = async (id) => {
    try {
      await api.post(`/api/admin/anomaly-alerts/${id}/acknowledge`);
      setData((list) => list.filter((a) => a.id !== id));
      toast('Alert acknowledged.');
    } catch (err) {
      toast(errorText(err), 'error');
    }
  };

  const scan = async () => {
    setScanning(true);
    try {
      const { data: found } = await api.post('/api/admin/anomaly-scan');
      toast(found.new_alerts ? `${found.new_alerts} new surge${found.new_alerts === 1 ? '' : 's'} found.` : 'No new surges found.', 'info');
      reload();
    } catch (err) {
      toast(errorText(err), 'error');
    } finally {
      setScanning(false);
    }
  };

  if (loading && !data) return <LoadingSpinner size="lg" className="py-24" />;
  if (error) return <LoadError message={error} onRetry={reload} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-gray-900 tracking-tight flex items-center gap-2">
            <AlertTriangle className="h-6 w-6 text-red-600" />
            Complaint Surge & Anomaly Alerts
          </h2>
          <p className="text-sm text-gray-500 mt-0.5">
            A ward is flagged when its last 2 days are far above its own 14-day average (z-score of 2.2 or more). Checked after every new complaint.
          </p>
        </div>

        <button onClick={scan} disabled={scanning} className="self-start sm:self-auto shrink-0 px-4 py-2 bg-slate-900 hover:bg-slate-700 text-white rounded-xl text-sm font-bold flex items-center gap-2 disabled:opacity-50">
          <RefreshCcw className={`h-4 w-4 ${scanning ? 'animate-spin' : ''}`} /> Check now
        </button>
      </div>

      <div className="flex gap-1 p-1 bg-gray-200/80 rounded-xl w-fit text-xs font-bold">
        {[[false, 'Active'], [true, 'Acknowledged']].map(([value, text]) => (
          <button key={text} onClick={() => setPast(value)} aria-pressed={past === value} className={`px-3 py-1.5 rounded-lg transition-colors ${past === value ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-600 hover:text-gray-900'}`}>{text}</button>
        ))}
      </div>

      {alerts.length === 0 ? (
        <div className="bg-white p-12 rounded-3xl border border-gray-200 shadow-sm text-center">
          <div className="h-16 w-16 bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center mx-auto mb-4">
            <CheckCircle className="h-8 w-8" />
          </div>
          <h3 className="text-lg font-bold text-gray-800">{past ? 'No acknowledged alerts yet' : 'All wards look normal'}</h3>
          <p className="text-sm text-gray-600 max-w-sm mx-auto mt-1">
            {past ? 'Alerts you acknowledge are kept here.' : 'No ward has more complaints than usual right now.'}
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
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-bold text-red-800 bg-red-50 border border-red-200 px-2.5 py-0.5 rounded-md">Surge</span>
                  <h4 className="font-bold text-gray-900 text-base">{al.area_name}</h4>
                  <span className="text-xs text-gray-500">
                    {formatDateTime(al.created_at)}
                  </span>
                </div>

                <p className="text-sm text-gray-700 leading-relaxed max-w-2xl">
                  {al.alert_message}
                </p>

                <div className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-gray-600 pt-1">
                  <span>Usual: <strong className="text-gray-800">{al.historical_avg} per day</strong></span>
                  <span>Last 2 days: <strong className="text-red-600 font-bold">{al.current_count}</strong></span>
                  <span>z-score: <strong className="text-red-700 font-bold">{al.anomaly_score}</strong></span>
                </div>

                {al.recommended_action && (
                  <p className="text-sm text-emerald-900 bg-emerald-50/70 p-2.5 rounded-xl border border-emerald-100 font-medium">
                    {al.recommended_action}
                  </p>
                )}
              </div>

              {!past && (
                <button
                  onClick={() => handleAcknowledge(al.id)}
                  className="shrink-0 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-xl text-xs font-bold shadow-sm transition-colors flex items-center gap-1.5"
                >
                  <CheckCircle className="h-4 w-4" />
                  <span>Acknowledge Alert</span>
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
