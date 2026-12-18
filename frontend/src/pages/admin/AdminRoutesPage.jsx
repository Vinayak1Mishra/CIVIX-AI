import React, { useState, useEffect } from 'react';
import { useUI } from '../../context/UIContext';
import { useLoad } from '../../lib/useLoad';
import LoadError from '../../components/LoadError';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import api, { errorText } from '../../services/api';
import LoadingSpinner from '../../components/LoadingSpinner';
import ComplaintMap from '../../components/ComplaintMap';
import {
  Navigation,
  Shuffle
} from 'lucide-react';

export default function AdminRoutesPage() {
  const { toast } = useUI();
  const [selectedWorkerId, setSelectedWorkerId] = useState('');
  const [selectedComplaintIds, setSelectedComplaintIds] = useState([]);
  const [assign, setAssign] = useState(true);
  const [routeResult, setRouteResult] = useState(null);
  const [optimizing, setOptimizing] = useState(false);

  const { data, loading, error, reload } = useLoad(async () => {
    const [w, c] = await Promise.all([api.get('/api/admin/workers'), api.get('/api/admin/complaints?limit=100&open_only=true&sort=severity')]);
    return { workers: w.data, complaints: c.data.items };
  });
  const workers = data?.workers || [];
  const complaints = data?.complaints || [];

  useEffect(() => {
    if (!data) return;
    setSelectedWorkerId((id) => id || data.workers[0]?.id || '');
    setSelectedComplaintIds((ids) => (ids.length ? ids.filter((i) => data.complaints.some((c) => c.id === i)) : data.complaints.slice(0, 5).map((c) => c.id)));
  }, [data]);

  const handleToggleComplaint = (id) => {
    setSelectedComplaintIds(prev =>
      prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]
    );
  };

  const handleOptimizeRoute = async () => {
    setOptimizing(true);
    try {
      const res = await api.post('/api/routes/optimize', { worker_id: selectedWorkerId, complaint_ids: selectedComplaintIds, assign });
      setRouteResult(res.data);
      const name = workers.find((w) => w.id === selectedWorkerId)?.full_name;
      toast(`The route was sent to ${name}.${res.data.assigned.length ? ` ${res.data.assigned.length} complaints were assigned.` : ''}`);
      reload();
    } catch (err) {
      toast(errorText(err), 'error');
    } finally {
      setOptimizing(false);
    }
  };

  if (loading && !data) return <LoadingSpinner size="lg" className="py-24" />;
  if (error && !data) return <LoadError message={error} onRetry={reload} />;

  // Map markers for the route
  const stops = routeResult?.route || [];
  const routeMarkers = stops.map((r) => {
    const c = complaints.find((x) => x.complaint_id === r.complaint_id);
    return { id: r.complaint_id, complaint_id: r.complaint_id, number: r.stop_order, lat: r.lat, lon: r.lon, color: 'green', status: c?.status || 'assigned', severity: r.priority, title: c?.title || `Stop ${r.stop_order}`, address: r.address };
  });
  const line = routeResult && [...(routeResult.start ? [routeResult.start] : []), ...stops].map((p) => [p.lat, p.lon]);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-black text-gray-900 tracking-tight flex items-center gap-2">
          <Navigation className="h-6 w-6 text-emerald-600" />
          Intelligent Route Sequence Optimization
        </h2>
        <p className="text-sm text-gray-500 mt-0.5">
          Finds the shortest order to visit several complaints (Google OR-Tools) and sends it to the worker.
        </p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Configuration Panel */}
        <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
          <h3 className="font-bold text-gray-900 text-base">
            Worker and Stops
          </h3>

          <div>
            <label htmlFor="worker" className="block text-xs font-semibold text-gray-700 mb-1">Worker</label>
            <select
              id="worker"
              value={selectedWorkerId}
              onChange={e => setSelectedWorkerId(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 text-xs font-medium bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
            >
              {workers.map(w => (
                <option key={w.id} value={w.id}>
                  {w.full_name} ({w.active_tasks || 0} open tasks)
                </option>
              ))}
            </select>
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <p className="text-xs font-semibold text-gray-700">Stops ({selectedComplaintIds.length} of at most 25)</p>
              <div className="flex gap-3 text-xs font-bold text-emerald-800">
                <button type="button" onClick={() => setSelectedComplaintIds(complaints.slice(0, 5).map((c) => c.id))} className="hover:underline">5 most severe</button>
                <button type="button" onClick={() => setSelectedComplaintIds([])} className="hover:underline">Clear</button>
              </div>
            </div>

            <div className="max-h-80 overflow-y-auto space-y-2 p-0.5">
              {complaints.length === 0 ? (
                <p className="text-sm text-gray-600">Nothing is waiting to be cleaned.</p>
              ) : (
                complaints.map(c => {
                  const isChecked = selectedComplaintIds.includes(c.id);
                  return (
                    <label
                      key={c.id}
                      className={`p-2.5 rounded-xl border text-xs cursor-pointer transition-colors flex items-center justify-between gap-3 ${isChecked ? 'bg-emerald-50 border-emerald-400' : 'bg-white border-gray-200 hover:border-gray-400'}`}
                    >
                      <span className="min-w-0">
                        <span className="flex flex-wrap items-center gap-1.5 font-bold text-gray-900">{c.complaint_id} <SeverityBadge severity={c.severity} /></span>
                        <span className="block text-gray-600 truncate mt-1">{c.address || c.title}</span>
                        <span className="block mt-1"><StatusBadge status={c.status} /></span>
                      </span>
                      <input type="checkbox" checked={isChecked} onChange={() => handleToggleComplaint(c.id)} className="h-4 w-4 accent-emerald-600 shrink-0" />
                    </label>
                  );
                })
              )}
            </div>
          </div>

          <label className="flex items-start gap-2 text-sm text-gray-700 cursor-pointer">
            <input type="checkbox" checked={assign} onChange={(e) => setAssign(e.target.checked)} className="mt-0.5 h-4 w-4 accent-emerald-600" />
            Also assign these complaints to this worker
          </label>

          <button
            onClick={handleOptimizeRoute}
            disabled={optimizing || !selectedWorkerId || selectedComplaintIds.length === 0 || selectedComplaintIds.length > 25}
            className="w-full py-3 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl font-bold text-sm shadow-md transition-colors flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <Shuffle className={`h-4 w-4 ${optimizing ? 'animate-spin' : ''}`} />
            <span>{optimizing ? 'Finding the shortest route…' : 'Plan and Send Route'}</span>
          </button>
        </div>

        {/* Results & Route Map */}
        <div className="xl:col-span-2 space-y-4">
          {routeResult ? (
            <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-3">
                <div>
                  <h3 className="text-lg font-black text-gray-900">Best Visiting Order</h3>
                  <p className="text-sm text-gray-600">
                    {routeResult.start ? `Starts at the worker's last site (${routeResult.start_from}).` : 'The worker has no earlier site, so the route starts at the best first stop.'}
                  </p>
                </div>
              </div>

              <dl className="grid grid-cols-3 gap-3">
                {[
                  ['Distance', `${routeResult.total_distance_km} km`],
                  ['Time', `${Math.floor(routeResult.estimated_minutes / 60)} h ${routeResult.estimated_minutes % 60} min`],
                  ['Saved', `${Math.max(0, routeResult.unoptimized_distance_km - routeResult.total_distance_km).toFixed(1)} km`],
                ].map(([k, v]) => (
                  <div key={k} className="bg-slate-50 px-3 py-2 rounded-xl border border-slate-200">
                    <dt className="text-xs text-gray-600">{k}</dt>
                    <dd className="font-bold text-slate-900 text-sm sm:text-base">{v}</dd>
                  </div>
                ))}
              </dl>

              <ol className="grid sm:grid-cols-2 gap-2">
                {stops.map((stop) => (
                  <li key={stop.stop_order} className="flex items-center gap-3 p-2.5 bg-slate-50 rounded-xl border border-slate-200 text-sm">
                    <span className="h-7 w-7 rounded-full bg-emerald-600 text-white font-bold text-xs flex items-center justify-center shrink-0">{stop.stop_order}</span>
                    <span className="min-w-0 flex-1">
                      <span className="block font-semibold text-gray-900 truncate">{stop.address || stop.complaint_id}</span>
                      <span className="block text-xs text-gray-600">{stop.complaint_id}{stop.leg_km > 0 && ` · ${stop.leg_km} km from the previous point`}</span>
                    </span>
                  </li>
                ))}
              </ol>

              {/* Map of Route Stops */}
              <ComplaintMap
                complaints={routeMarkers}
                line={line}
                start={routeResult.start}
                legend={false}
                height="380px"
              />
              <p className="text-xs text-gray-600">Distances are straight lines between points; roads are longer. Time assumes 30 km/h and 20 minutes of cleaning per stop.</p>
            </div>
          ) : (
            <div className="bg-white p-12 rounded-3xl border border-gray-200/80 shadow-sm text-center text-gray-600 space-y-3">
              <Navigation className="h-12 w-12 text-gray-500 mx-auto" />
              <p className="text-base font-bold text-gray-800">No route planned yet</p>
              <p className="text-sm max-w-sm mx-auto">
                Choose a worker and the places to clean, then plan the route.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
