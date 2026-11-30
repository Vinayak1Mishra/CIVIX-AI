import React, { useEffect, useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Circle, CircleMarker, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { StatusBadge, SeverityBadge } from './ComplaintStatusBadge';
import { MapPin, Flame, Eye } from 'lucide-react';
import { Link } from 'react-router-dom';

// Custom colored SVG pin markers for Red, Orange, Green, Gray
const createMarkerIcon = (color) => {
  const colorMap = {
    red: '#dc2626',     // Unresolved awaiting cleaning
    orange: '#ea580c',  // In progress / verification
    green: '#16a34a',   // Resolved & verified
    gray: '#6b7280'     // Rejected / inactive
  };
  const hex = colorMap[color] || '#dc2626';

  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="${hex}" width="30" height="30">
      <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/>
    </svg>
  `;

  return L.divIcon({
    className: 'custom-pin-marker',
    html: svg,
    iconSize: [30, 30],
    iconAnchor: [15, 30],
    popupAnchor: [0, -28],
  });
};

const redIcon = createMarkerIcon('red');
const orangeIcon = createMarkerIcon('orange');
const greenIcon = createMarkerIcon('green');
const grayIcon = createMarkerIcon('gray');

export default function ComplaintMap({
  complaints = [],
  hotspots = [],
  showHeatmap = false,
  height = '500px',
  center = [12.9352, 77.6245],
  zoom = 12
}) {
  const getIcon = (color) => {
    switch (color) {
      case 'green': return greenIcon;
      case 'orange': return orangeIcon;
      case 'gray': return grayIcon;
      default: return redIcon;
    }
  };

  return (
    <div className="relative w-full rounded-2xl overflow-hidden border border-gray-200 shadow-sm z-0" style={{ height }}>
      {/* Legend overlay */}
      <div className="absolute top-3 right-3 bg-white/95 backdrop-blur-sm p-3 rounded-xl shadow-md border border-gray-100 z-10 text-xs space-y-1.5 font-medium pointer-events-auto">
        <p className="font-bold text-gray-800 text-[11px] uppercase tracking-wider mb-1">Status Legend</p>
        <div className="flex items-center gap-2">
          <span className="h-3 w-3 rounded-full bg-red-600 shrink-0" />
          <span className="text-gray-700">Awaiting Cleaning (Red)</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="h-3 w-3 rounded-full bg-orange-500 shrink-0" />
          <span className="text-gray-700">In Progress / Review (Orange)</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="h-3 w-3 rounded-full bg-emerald-600 shrink-0" />
          <span className="text-gray-700">Cleaned & Approved (Green)</span>
        </div>
        {hotspots.length > 0 && (
          <div className="flex items-center gap-2 pt-1 border-t border-gray-100">
            <span className="h-3 w-3 rounded-full bg-purple-500/50 border border-purple-600 shrink-0" />
            <span className="text-gray-700">DBSCAN Hotspots ({hotspots.length})</span>
          </div>
        )}
      </div>

      <MapContainer center={center} zoom={zoom} scrollWheelZoom={true} style={{ height: '100%', width: '100%' }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {/* Hotspot Circles */}
        {hotspots.map((hs, i) => (
          <Circle
            key={hs.id || i}
            center={[hs.lat, hs.lon]}
            radius={hs.radius_meters || 250}
            pathOptions={{ color: '#7c3aed', fillColor: '#a855f7', fillOpacity: 0.25, weight: 2 }}
          >
            <Popup>
              <div className="text-xs space-y-1">
                <p className="font-bold text-purple-900 flex items-center gap-1">
                  <Flame className="h-3.5 w-3.5 text-purple-600" />
                  {hs.hotspot_code} - {hs.area_name}
                </p>
                <p className="text-gray-600">Complaints in cluster: <strong>{hs.complaint_count}</strong></p>
                <p className="text-gray-600">Risk Score: <strong className="text-red-600">{hs.risk_score}/10</strong></p>
                <p className="text-gray-500 text-[10px]">Identified by DBSCAN clustering</p>
              </div>
            </Popup>
          </Circle>
        ))}

        {/* Complaint Markers */}
        {complaints.map((c) => {
          if (!c.lat || !c.lon) return null;
          return (
            <Marker key={c.id} position={[c.lat, c.lon]} icon={getIcon(c.color)}>
              <Popup>
                <div className="p-1 max-w-[220px] text-xs space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-gray-900">{c.complaint_id}</span>
                    <SeverityBadge severity={c.severity} />
                  </div>
                  <p className="font-medium text-gray-800 line-clamp-1">{c.title}</p>
                  <p className="text-gray-500 text-[11px] line-clamp-2">{c.address}</p>
                  <div className="flex items-center justify-between pt-1 border-t border-gray-100">
                    <StatusBadge status={c.status} />
                    <span className="text-[10px] text-gray-400 capitalize">{c.waste_category}</span>
                  </div>
                </div>
              </Popup>
            </Marker>
          );
        })}
      </MapContainer>
    </div>
  );
}
