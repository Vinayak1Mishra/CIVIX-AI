import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import api, { errorText } from '../../services/api';
import { useUI } from '../../context/UIContext';
import { useLoad } from '../../lib/useLoad';
import { CATEGORIES, SEVERITIES, STATUSES } from '../../lib/options';
import ComplaintMap from '../../components/ComplaintMap';
import LoadError from '../../components/LoadError';
import LoadingSpinner from '../../components/LoadingSpinner';
import { Map, Flame, MapPin, RefreshCcw, Thermometer } from 'lucide-react';

const SELECT = 'px-3 py-2 rounded-xl border border-gray-300 bg-white font-semibold text-gray-700';

function Toggle({ on, onClick, icon: Icon, children, colors }) {
  return (
    <button onClick={onClick} aria-pressed={on} className={`px-3 py-2 rounded-xl font-bold flex items-center gap-1.5 transition-colors border ${on ? colors : 'bg-white text-gray-600 border-gray-300'}`}>
      <Icon className="h-3.5 w-3.5" /> {children}
    </button>
  );
}

export default function AdminMapPage() {
  const { toast } = useUI();
  const [status, setStatus] = useState('');
  const [category, setCategory] = useState('');
  const [severity, setSeverity] = useState('');
  const [layers, setLayers] = useState({ pins: true, hotspots: true, heat: false });
  const [scanning, setScanning] = useState(false);
  const flip = (name) => setLayers((l) => ({ ...l, [name]: !l[name] }));

  const query = new URLSearchParams(Object.entries({ status, category, severity }).filter(([, v]) => v)).toString();
  const { data, loading, error, reload, setData } = useLoad(async () => {
    const [pins, spots, heat] = await Promise.all([
      api.get(`/api/map/complaints?${query}`), api.get('/api/map/hotspots'), api.get('/api/map/heatmap'),
    ]);
    return { pins: pins.data, spots: spots.data, heat: heat.data };
  }, [query]);

  const rescan = async () => {
    setScanning(true);
    try {
      const { data: spots } = await api.post('/api/map/hotspots/refresh');
      setData((d) => ({ ...d, spots }));
      toast(`${spots.length} hotspot${spots.length === 1 ? '' : 's'} found in the last 45 days.`);
    } catch (err) {
      toast(errorText(err), 'error');
    } finally {
      setScanning(false);
    }
  };

  if (error && !data) return <LoadError message={error} onRetry={reload} />;

  return (
    <div className="space-y-4">
      {/* Header & Controls Toolbar */}
      <div className="bg-white p-5 rounded-3xl border border-gray-200 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 className="text-2xl font-black text-gray-900 tracking-tight flex items-center gap-2">
              <Map className="h-5 w-5 text-emerald-600" />
              GIS Waste Map & Hotspot Explorer
            </h2>
            <p className="text-sm text-gray-600 mt-0.5">See where garbage is reported, and where it keeps coming back.</p>
          </div>
          <button onClick={rescan} disabled={scanning} className="self-start shrink-0 px-4 py-2 bg-purple-700 hover:bg-purple-800 text-white rounded-xl text-sm font-bold flex items-center gap-2 disabled:opacity-50">
            <RefreshCcw className={`h-4 w-4 ${scanning ? 'animate-spin' : ''}`} /> Find hotspots again
          </button>
        </div>

        <div className="flex flex-wrap gap-2 items-center text-xs">
          <select aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value)} className={SELECT}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)}
          </select>
          <select aria-label="Category" value={category} onChange={(e) => setCategory(e.target.value)} className={SELECT}>
            <option value="">All categories</option>
            {CATEGORIES.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
          </select>
          <select aria-label="Severity" value={severity} onChange={(e) => setSeverity(e.target.value)} className={SELECT}>
            <option value="">All severities</option>
            {SEVERITIES.map((s) => <option key={s} value={s}>{s[0].toUpperCase() + s.slice(1)}</option>)}
          </select>
          <span className="hidden sm:block w-px h-6 bg-gray-200" />
          <Toggle on={layers.pins} onClick={() => flip('pins')} icon={MapPin} colors="bg-emerald-100 text-emerald-950 border-emerald-300">Pins</Toggle>
          <Toggle on={layers.hotspots} onClick={() => flip('hotspots')} icon={Flame} colors="bg-purple-100 text-purple-950 border-purple-300">Hotspots</Toggle>
          <Toggle on={layers.heat} onClick={() => flip('heat')} icon={Thermometer} colors="bg-orange-100 text-orange-950 border-orange-300">Heatmap</Toggle>
        </div>
      </div>

      {!data ? <LoadingSpinner size="lg" className="py-32" /> : (
        <div className="grid grid-cols-1 xl:grid-cols-4 gap-4">
          <div className={`xl:col-span-3 bg-white p-3 rounded-3xl border border-gray-200/80 shadow-sm ${loading ? 'opacity-70' : ''}`}>
            <ComplaintMap
              complaints={layers.pins ? data.pins : []}
              hotspots={layers.hotspots ? data.spots : []}
              heat={layers.heat ? data.heat : []}
              height="clamp(380px, 68vh, 680px)"
              renderAction={(c) => <Link to={`/admin/complaints?focus=${c.id}`} className="font-bold">Inspect</Link>}
            />
          </div>

          <div className="bg-white p-5 rounded-3xl border border-gray-200/80 shadow-sm">
            <h3 className="font-bold text-gray-900 text-base flex items-center gap-2"><Flame className="h-4 w-4 text-purple-600" /> Hotspots by Risk</h3>
            {data.spots.length === 0 ? (
              <p className="text-sm text-gray-600 mt-3">No place has 3 or more complaints within 300 m in the last 45 days.</p>
            ) : (
              <ol className="mt-3 divide-y divide-gray-100">
                {data.spots.map((h) => (
                  <li key={h.id} className="py-2.5 flex items-center justify-between gap-3 text-sm">
                    <span className="min-w-0">
                      <span className="block font-semibold text-gray-900 truncate">{h.area_name}</span>
                      <span className="block text-xs text-gray-600">{h.hotspot_code} · {h.complaint_count} complaints</span>
                    </span>
                    <span className={`font-bold tabular-nums ${h.risk_score >= 7 ? 'text-red-700' : h.risk_score >= 5 ? 'text-orange-700' : 'text-gray-800'}`}>{h.risk_score.toFixed(1)}</span>
                  </li>
                ))}
              </ol>
            )}
            <p className="text-xs text-gray-600 mt-3 pt-3 border-t border-gray-100">Risk runs from 0 to 10. It combines the number of complaints, how often they come, and how severe they are.</p>
          </div>
        </div>
      )}
    </div>
  );
}
