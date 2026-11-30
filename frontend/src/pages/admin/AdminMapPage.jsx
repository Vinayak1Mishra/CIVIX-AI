import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import ComplaintMap from '../../components/ComplaintMap';
import LoadingSpinner from '../../components/LoadingSpinner';
import {
  Map,
  Filter,
  Layers,
  Flame,
  CheckCircle,
  Clock,
  AlertTriangle
} from 'lucide-react';

export default function AdminMapPage() {
  const [complaints, setComplaints] = useState([]);
  const [hotspots, setHotspots] = useState([]);
  const [loading, setLoading] = useState(true);

  // Filters
  const [statusFilter, setStatusFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [showHotspots, setShowHotspots] = useState(true);

  const loadMapData = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (statusFilter) params.append('status', statusFilter);
      if (categoryFilter) params.append('category', categoryFilter);
      if (severityFilter) params.append('severity', severityFilter);

      const [compRes, hsRes] = await Promise.all([
        api.get(`/api/map/complaints?${params.toString()}`),
        api.get('/api/map/hotspots')
      ]);

      setComplaints(compRes.data || []);
      setHotspots(hsRes.data || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMapData();
  }, [statusFilter, categoryFilter, severityFilter]);

  return (
    <div className="space-y-4">
      {/* Header & Controls Toolbar */}
      <div className="bg-white p-5 rounded-3xl border border-gray-200 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-black text-gray-900 tracking-tight flex items-center gap-2">
            <Map className="h-5 w-5 text-emerald-600" />
            GIS Waste Map & Hotspot Explorer
          </h2>
          <p className="text-xs text-gray-500 mt-0.5">
            Geographic complaint marker layers and automated DBSCAN recurrence clusters.
          </p>
        </div>

        {/* Filter dropdowns */}
        <div className="flex flex-wrap gap-2 items-center text-xs">
          <select
            value={statusFilter}
            onChange={e => setStatusFilter(e.target.value)}
            className="px-3 py-1.5 rounded-xl border border-gray-300 bg-white focus:outline-none font-semibold text-gray-700"
          >
            <option value="">All Statuses (Red/Orange/Green)</option>
            <option value="registered">Awaiting Clean (Red)</option>
            <option value="assigned">Assigned / Cleaning (Orange)</option>
            <option value="verification_pending">Verifying (Orange)</option>
            <option value="resolved">Resolved & Approved (Green)</option>
          </select>

          <select
            value={categoryFilter}
            onChange={e => setCategoryFilter(e.target.value)}
            className="px-3 py-1.5 rounded-xl border border-gray-300 bg-white focus:outline-none font-semibold text-gray-700"
          >
            <option value="">All Categories</option>
            <option value="plastic">Plastic</option>
            <option value="organic">Organic</option>
            <option value="paper">Paper</option>
            <option value="metal">Metal</option>
            <option value="construction">Construction</option>
            <option value="mixed">Mixed</option>
          </select>

          <select
            value={severityFilter}
            onChange={e => setSeverityFilter(e.target.value)}
            className="px-3 py-1.5 rounded-xl border border-gray-300 bg-white focus:outline-none font-semibold text-gray-700"
          >
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>

          <button
            onClick={() => setShowHotspots(!showHotspots)}
            className={`px-3 py-1.5 rounded-xl font-bold flex items-center gap-1.5 transition-colors border ${
              showHotspots
                ? 'bg-purple-100 text-purple-900 border-purple-300'
                : 'bg-white text-gray-600 border-gray-300'
            }`}
          >
            <Flame className="h-3.5 w-3.5 text-purple-600" />
            <span>Hotspots {showHotspots ? 'ON' : 'OFF'}</span>
          </button>
        </div>
      </div>

      {/* Map Card */}
      {loading ? (
        <LoadingSpinner size="lg" className="py-32" />
      ) : (
        <div className="bg-white p-3 rounded-3xl border border-gray-200/80 shadow-sm">
          <ComplaintMap
            complaints={complaints}
            hotspots={showHotspots ? hotspots : []}
            height="620px"
            center={[12.9352, 77.6245]}
            zoom={12}
          />
        </div>
      )}
    </div>
  );
}
