import React, { useEffect, useMemo, useState } from 'react';
import { Circle, MapContainer, Marker, Polyline, Popup, TileLayer, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Flame, Layers } from 'lucide-react';
import { StatusBadge, SeverityBadge } from './ComplaintStatusBadge';

const PIN_COLORS = {
  red: '#dc2626',     // Waiting to be cleaned
  orange: '#ea580c',  // Being cleaned / checked
  green: '#16a34a',   // Resolved & verified
  gray: '#6b7280',    // Rejected
  blue: '#1d4ed8',    // Worker's starting point
};

// Pins that need action stay on top of finished ones at the same place
const LAYER = { red: 3000, orange: 2000, green: 1000 };

const pinCache = {};
function pin(color, number) {
  const key = `${color}-${number ?? ''}`;
  pinCache[key] ??= L.divIcon({
    className: 'custom-pin-marker',
    html: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="32" height="32">
      <path fill="${PIN_COLORS[color] || PIN_COLORS.red}" stroke="#fff" stroke-width="1" d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7z"/>
      ${number ? `<text x="12" y="11.8" text-anchor="middle" font-size="8" font-weight="800" fill="#fff">${Number(number)}</text>` : '<circle cx="12" cy="9" r="2.5" fill="#fff"/>'}
    </svg>`,
    iconSize: [32, 32],
    iconAnchor: [16, 31],
    popupAnchor: [0, -28],
  });
  return pinCache[key];
}

/** Shows everything on the map whenever the set of points changes. */
function FitToPoints({ points }) {
  const map = useMap();
  const key = points.map((p) => p.join()).join('|');
  useEffect(() => {
    if (points.length === 1) map.setView(points[0], 15);
    else if (points.length > 1) map.fitBounds(points, { padding: [40, 40], maxZoom: 15 });
  }, [key, map]);
  return null;
}

function HeatLayer({ points }) {
  const map = useMap();
  useEffect(() => {
    if (!points.length) return undefined;
    let layer, gone = false;
    import('leaflet.heat').then(({ HeatLayer: Heat }) => {
      if (gone) return;
      layer = new Heat(points.map((p) => [p.lat, p.lng, p.intensity]), {
        radius: 32, blur: 22, max: 2, minOpacity: 0.3,
        gradient: { 0.2: '#fde68a', 0.5: '#f59e0b', 0.75: '#ea580c', 1: '#b91c1c' },
      }).addTo(map);
    });
    return () => {
      gone = true;
      if (layer) map.removeLayer(layer);
    };
  }, [points, map]);
  return null;
}

const LEGEND = [
  ['red', 'Waiting to be cleaned'],
  ['orange', 'Cleaning or checking'],
  ['green', 'Cleaned and approved'],
  ['gray', 'Rejected'],
];

export default function ComplaintMap({
  complaints = [],
  hotspots = [],
  heat = [],
  line = null,
  start = null,
  legend = true,
  height = '500px',
  center = [12.9352, 77.6245],
  zoom = 12,
  renderAction,
}) {
  const [legendOpen, setLegendOpen] = useState(() => window.innerWidth >= 640);
  const points = useMemo(() => {
    const list = complaints.filter((c) => c.lat && c.lon).map((c) => [c.lat, c.lon]);
    if (start) list.push([start.lat, start.lon]);
    return list.length ? list : hotspots.map((h) => [h.lat, h.lon]);
  }, [complaints, hotspots, start]);

  const used = new Set(complaints.map((c) => c.color));

  return (
    <div className="relative isolate w-full rounded-2xl overflow-hidden border border-gray-200 shadow-sm" style={{ height }}>
      {legend && (
        <div className="absolute top-3 right-3 z-[1000] bg-white/95 backdrop-blur-sm rounded-xl shadow-md border border-gray-200 text-xs font-medium">
          <button type="button" onClick={() => setLegendOpen(!legendOpen)} aria-expanded={legendOpen} className="flex items-center gap-1.5 px-3 py-2 font-bold text-gray-800">
            <Layers className="h-3.5 w-3.5" /> Legend
          </button>
          {legendOpen && (
            <ul className="px-3 pb-3 space-y-1.5 text-gray-700">
              {LEGEND.filter(([c]) => c !== 'gray' || used.has('gray')).map(([color, text]) => (
                <li key={color} className="flex items-center gap-2">
                  <span className="h-3 w-3 rounded-full shrink-0" style={{ background: PIN_COLORS[color] }} />{text}
                </li>
              ))}
              {hotspots.length > 0 && (
                <li className="flex items-center gap-2 pt-1.5 border-t border-gray-100">
                  <span className="h-3 w-3 rounded-full bg-purple-300 border-2 border-purple-600 shrink-0" />
                  Hotspots ({hotspots.length})
                </li>
              )}
            </ul>
          )}
        </div>
      )}

      <MapContainer center={center} zoom={zoom} scrollWheelZoom style={{ height: '100%', width: '100%' }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <FitToPoints points={points} />
        {heat.length > 0 && <HeatLayer points={heat} />}
        {line && <Polyline positions={line} pathOptions={{ color: '#047857', weight: 4, opacity: 0.85, dashArray: '2 8', lineCap: 'round' }} />}

        {hotspots.map((hs) => (
          <Circle
            key={hs.id}
            center={[hs.lat, hs.lon]}
            radius={hs.radius_meters || 250}
            pathOptions={{ color: '#7c3aed', fillColor: '#a855f7', fillOpacity: 0.22, weight: 2 }}
          >
            <Popup>
              <div className="text-xs space-y-1">
                <p className="font-bold text-purple-900 flex items-center gap-1">
                  <Flame className="h-3.5 w-3.5 text-purple-600" /> {hs.hotspot_code} · {hs.area_name}
                </p>
                <p className="text-gray-700"><strong>{hs.complaint_count}</strong> complaints in 45 days</p>
                <p className="text-gray-700">Risk score: <strong className="text-red-700">{hs.risk_score} / 10</strong></p>
              </div>
            </Popup>
          </Circle>
        ))}

        {start && (
          <Marker position={[start.lat, start.lon]} icon={pin('blue')}>
            <Popup><p className="text-xs font-bold">Start: worker's last location</p></Popup>
          </Marker>
        )}

        {complaints.map((c) => (c.lat && c.lon ? (
          <Marker key={c.id} position={[c.lat, c.lon]} icon={pin(c.color, c.number)} title={c.complaint_id} zIndexOffset={LAYER[c.color] || 0}>
            <Popup>
              <div className="w-52 text-xs space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-gray-900">{c.complaint_id}</span>
                  <SeverityBadge severity={c.severity} />
                </div>
                <p className="font-medium text-gray-800 line-clamp-2">{c.title}</p>
                {c.address && <p className="text-gray-600 line-clamp-2">{c.address}</p>}
                <div className="flex items-center justify-between gap-2 pt-2 border-t border-gray-100">
                  <StatusBadge status={c.status} />
                  {renderAction?.(c)}
                </div>
              </div>
            </Popup>
          </Marker>
        ) : null))}
      </MapContainer>
    </div>
  );
}
