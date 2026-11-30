import React, { useState, useEffect } from 'react';
import { MapContainer, TileLayer, Marker, useMapEvents, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Navigation, MapPin } from 'lucide-react';

// Fix Leaflet's default marker icon path issue in Vite
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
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
      map.setView([lat, lng], 16);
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
      alert('Geolocation is not supported by your browser');
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        handleSelect(pos.coords.latitude, pos.coords.longitude);
      },
      (err) => {
        setLocating(false);
        alert('Could not retrieve GPS location: ' + err.message);
      },
      { timeout: 10000, enableHighAccuracy: true }
    );
  };

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <label className="block text-sm font-medium text-gray-700 flex items-center gap-1.5">
          <MapPin className="h-4 w-4 text-emerald-600" />
          Location (Click on map to mark exact spot)
        </label>
        <button
          type="button"
          onClick={handleUseCurrentLocation}
          disabled={locating}
          className="inline-flex items-center gap-1.5 text-xs text-emerald-700 bg-emerald-50 hover:bg-emerald-100 px-2.5 py-1 rounded-md font-medium transition-colors"
        >
          <Navigation className={`h-3.5 w-3.5 ${locating ? 'animate-spin' : ''}`} />
          {locating ? 'Locating...' : 'Use My GPS Location'}
        </button>
      </div>

      <div className="h-64 w-full rounded-xl overflow-hidden border border-gray-200 shadow-inner relative z-0">
        <MapContainer
          center={position}
          zoom={14}
          scrollWheelZoom={true}
          style={{ height: '100%', width: '100%' }}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <Marker position={position} />
          <MapClickHandler onLocationSelect={handleSelect} />
          <RecenterMap lat={position[0]} lng={position[1]} />
        </MapContainer>
      </div>

      <div className="flex gap-4 text-xs text-gray-500 font-mono bg-gray-50 p-2 rounded-lg border border-gray-200">
        <span>Lat: <strong className="text-gray-800">{position[0]?.toFixed(6)}</strong></span>
        <span>Lon: <strong className="text-gray-800">{position[1]?.toFixed(6)}</strong></span>
      </div>
    </div>
  );
}
