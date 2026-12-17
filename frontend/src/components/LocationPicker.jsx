import React, { useState, useEffect } from 'react';
import { MapContainer, TileLayer, Marker, useMapEvents, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Navigation, MapPin } from 'lucide-react';

const pin = L.divIcon({
  className: 'custom-pin-marker',
  html: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="38" height="38"><path fill="#dc2626" stroke="#fff" stroke-width="1" d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7z"/><circle cx="12" cy="9" r="2.5" fill="#fff"/></svg>`,
  iconSize: [38, 38],
  iconAnchor: [19, 36],
});

function MapClickHandler({ onLocationSelect }) {
  useMapEvents({
    click(e) {
      onLocationSelect(e.latlng.lat, e.latlng.lng);
    },
  });
  return null;
}

function RecenterMap({ lat, lng }) {
  const map = useMap();
  useEffect(() => {
    if (lat && lng) {
      map.setView([lat, lng], Math.max(map.getZoom(), 14));
    }
  }, [lat, lng, map]);
  return null;
}

export default function LocationPicker({ latitude, longitude, onLocationChange }) {
  const defaultPos = [12.9352, 77.6245]; // Bengaluru default
  const [position, setPosition] = useState(
    latitude && longitude ? [latitude, longitude] : defaultPos
  );
  const [locating, setLocating] = useState(false);
  const [problem, setProblem] = useState('');

  useEffect(() => {
    if (latitude && longitude) {
      setPosition([latitude, longitude]);
    }
  }, [latitude, longitude]);

  const handleSelect = (lat, lng) => {
    setPosition([lat, lng]);
    onLocationChange(Number(lat.toFixed(6)), Number(lng.toFixed(6)));
  };

  const handleUseCurrentLocation = () => {
    if (!navigator.geolocation) {
      setProblem('This browser cannot share its location. Tap the map instead.');
      return;
    }
    setLocating(true);
    setProblem('');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        handleSelect(pos.coords.latitude, pos.coords.longitude);
      },
      (err) => {
        setLocating(false);
        setProblem(err.code === 1
          ? 'Location permission is blocked. Allow it in the browser, or tap the map instead.'
          : 'Your location could not be found. Tap the map instead.');
      },
      { timeout: 10000, enableHighAccuracy: true }
    );
  };

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-medium text-gray-700 flex items-center gap-1.5">
          <MapPin className="h-4 w-4 text-emerald-600" />
          Tap the map to mark the exact spot
        </p>
        <button
          type="button"
          onClick={handleUseCurrentLocation}
          disabled={locating}
          className="inline-flex items-center gap-1.5 text-xs text-emerald-700 bg-emerald-50 hover:bg-emerald-100 px-2.5 py-1 rounded-md font-medium transition-colors"
        >
          <Navigation className={`h-3.5 w-3.5 ${locating ? 'animate-spin' : ''}`} />
          {locating ? 'Locating...' : 'Use my location'}
        </button>
      </div>

      {problem && <p role="alert" className="text-xs font-medium text-red-700">{problem}</p>}

      <div className="isolate h-72 w-full rounded-xl overflow-hidden border border-gray-200 shadow-inner relative z-0">
        <MapContainer
          center={position}
          zoom={14}
          scrollWheelZoom={true}
          style={{ height: '100%', width: '100%' }}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <Marker
            position={position}
            icon={pin}
            draggable
            eventHandlers={{ dragend: (e) => handleSelect(e.target.getLatLng().lat, e.target.getLatLng().lng) }}
          />
          <MapClickHandler onLocationSelect={handleSelect} />
          <RecenterMap lat={position[0]} lng={position[1]} />
        </MapContainer>
      </div>

      <div className="flex gap-4 text-xs text-gray-500 font-mono bg-gray-50 p-2 rounded-lg border border-gray-200">
        <span>Lat: <strong className="text-gray-800">{position[0].toFixed(5)}</strong></span>
        <span>Lon: <strong className="text-gray-800">{position[1].toFixed(5)}</strong></span>
      </div>
    </div>
  );
}
