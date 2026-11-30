import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import LoadingSpinner from '../../components/LoadingSpinner';
import ComplaintMap from '../../components/ComplaintMap';
import {
  Navigation,
  Truck,
  CheckCircle,
  Clock,
  Sparkles,
  MapPin,
  ArrowRight,
  Shuffle
} from 'lucide-react';

export default function AdminRoutesPage() {
  const [workers, setWorkers] = useState([]);
  const [complaints, setComplaints] = useState([]);
  const [selectedWorkerId, setSelectedWorkerId] = useState('');
  const [selectedComplaintIds, setSelectedComplaintIds] = useState([]);
  const [routeResult, setRouteResult] = useState(null);
  const [optimizing, setOptimizing] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      try {
        const [wRes, cRes] = await Promise.all([
          api.get('/api/admin/workers'),
          api.get('/api/admin/complaints?limit=30')
        ]);
        setWorkers(wRes.data || []);
        if (wRes.data?.length > 0) setSelectedWorkerId(wRes.data[0].id);

        const unres = (cRes.data.items || []).filter(c => !['resolved', 'rejected'].includes(c.status));
        setComplaints(unres);
        // Pre-select first 4 complaints
        setSelectedComplaintIds(unres.slice(0, 4).map(c => c.id));
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  const handleToggleComplaint = (id) => {
    setSelectedComplaintIds(prev =>
      prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]
    );
  };

  const handleOptimizeRoute = async () => {
    if (!selectedWorkerId || selectedComplaintIds.length === 0) {
      alert('Please select a worker and at least one complaint location.');
      return;
    }

    setOptimizing(true);
    try {
      const res = await api.post('/api/routes/optimize', {
        worker_id: selectedWorkerId,
        complaint_ids: selectedComplaintIds
      });
      setRouteResult(res.data);
    } catch (err) {
      alert('Route optimization error: ' + (err.response?.data?.detail || err.message));
    } finally {
      setOptimizing(false);
    }
  };

  if (loading) return <LoadingSpinner size="lg" className="py-24" />;

  // Map markers for the route
  const routeMarkers = (routeResult?.route || []).map(r => ({
    id: r.complaint_id,
    complaint_id: `Stop #${r.stop_order}: ${r.complaint_id}`,
    lat: r.lat,
    lon: r.lon,
    status: 'assigned',
    color: 'orange',
    title: `Stop ${r.stop_order}`,
    address: `Stop order: ${r.stop_order} | Priority: ${r.priority || 'medium'}`
  }));

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-black text-gray-900 tracking-tight flex items-center gap-2">
          <Navigation className="h-6 w-6 text-emerald-600" />
          Intelligent Route Sequence Optimization
        </h2>
        <p className="text-sm text-gray-500 mt-0.5">
          Calculates optimal vehicle visiting sequence using Google OR-Tools constraint routing.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Configuration Panel */}
        <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
          <h3 className="font-bold text-gray-900 text-sm uppercase tracking-wider text-xs">
            1. Select Worker & Locations
          </h3>

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Assigned Worker Squad</label>
            <select
              value={selectedWorkerId}
              onChange={e => setSelectedWorkerId(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 text-xs font-medium bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
            >
              {workers.map(w => (
                <option key={w.id} value={w.id}>
                  {w.full_name} ({w.active_tasks || 0} active tasks)
                </option>
              ))}
            </select>
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="block text-xs font-semibold text-gray-700">
                Target Complaints ({selectedComplaintIds.length} selected)
              </label>
              <button
                type="button"
                onClick={() => setSelectedComplaintIds(complaints.slice(0, 6).map(c => c.id))}
                className="text-[11px] text-emerald-600 hover:underline font-bold"
              >
                Select First 6
              </button>
            </div>

            <div className="max-h-60 overflow-y-auto space-y-2 pr-1">
              {complaints.length === 0 ? (
                <p className="text-xs text-gray-400">No unresolved complaints available.</p>
              ) : (
                complaints.map(c => {
                  const isChecked = selectedComplaintIds.includes(c.id);
                  return (
                    <div
                      key={c.id}
                      onClick={() => handleToggleComplaint(c.id)}
                      className={`p-2.5 rounded-xl border text-xs cursor-pointer transition-colors flex items-center justify-between ${
                        isChecked ? 'bg-emerald-50/70 border-emerald-300' : 'bg-slate-50 border-gray-200'
                      }`}
                    >
                      <div>
                        <p className="font-bold text-gray-800">{c.complaint_id}</p>
                        <p className="text-[10px] text-gray-500 truncate max-w-[170px]">{c.address || c.title}</p>
                      </div>
                      <input
                        type="checkbox"
                        checked={isChecked}
                        onChange={() => {}} // handled by parent div
                        className="rounded text-emerald-600 h-4 w-4"
                      />
                    </div>
                  );
                })
              )}
            </div>
          </div>

          <button
            onClick={handleOptimizeRoute}
            disabled={optimizing || selectedComplaintIds.length === 0}
            className="w-full py-3 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl font-bold text-xs shadow-md transition-colors flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <Shuffle className={`h-4 w-4 ${optimizing ? 'animate-spin' : ''}`} />
            <span>{optimizing ? 'Computing Optimal VRP Sequence...' : 'Compute Optimal Route Plan'}</span>
          </button>
        </div>

        {/* Results & Route Map */}
        <div className="lg:col-span-2 space-y-4">
          {routeResult ? (
            <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-3">
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full">
                    Optimization Result: {routeResult.method}
                  </span>
                  <h3 className="text-base font-black text-gray-900 mt-1">Recommended Visiting Order</h3>
                </div>

                <div className="flex gap-3 text-xs font-mono">
                  <div className="bg-slate-50 px-3 py-1.5 rounded-xl border border-slate-200">
                    <span className="text-gray-400">Total Distance: </span>
                    <strong className="text-slate-900">{routeResult.total_distance_km} km</strong>
                  </div>
                  <div className="bg-slate-50 px-3 py-1.5 rounded-xl border border-slate-200">
                    <span className="text-gray-400">Est. Time: </span>
                    <strong className="text-slate-900">{routeResult.estimated_minutes} min</strong>
                  </div>
                </div>
              </div>

              {/* Step Sequence Pills */}
              <div className="flex gap-2 overflow-x-auto pb-2">
                {(routeResult.route || []).map((stop) => (
                  <div key={stop.stop_order} className="p-3 bg-slate-50 rounded-2xl border border-slate-200 shrink-0 w-36 text-xs">
                    <span className="inline-flex items-center justify-center h-5 w-5 rounded-full bg-emerald-600 text-white font-bold text-[10px] mb-1">
                      {stop.stop_order}
                    </span>
                    <p className="font-bold text-gray-900 truncate">{stop.complaint_id}</p>
                    <p className="text-[10px] text-gray-400">Lat: {stop.lat.toFixed(4)}</p>
                  </div>
                ))}
              </div>

              {/* Map of Route Stops */}
              <ComplaintMap
                complaints={routeMarkers}
                height="320px"
                center={routeMarkers[0] ? [routeMarkers[0].lat, routeMarkers[0].lon] : [12.9352, 77.6245]}
                zoom={13}
              />
            </div>
          ) : (
            <div className="bg-white p-12 rounded-3xl border border-gray-200/80 shadow-sm text-center text-gray-400 space-y-3">
              <Navigation className="h-12 w-12 text-gray-300 mx-auto" />
              <p className="text-sm font-semibold text-gray-600">No active route computed yet</p>
              <p className="text-xs max-w-sm mx-auto">
                Select target complaints and click "Compute Optimal Route Plan" to generate the minimum-distance visiting sequence.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
