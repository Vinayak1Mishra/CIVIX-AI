import React, { Suspense, useEffect, useState } from 'react';
import { Outlet, useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';
import NotificationBell from '../components/NotificationBell';
import PortalNav from '../components/PortalNav';
import {
  LayoutDashboard,
  ClipboardList,
  Map,
  Users,
  LineChart,
  Navigation,
  AlertTriangle,
  LogOut,
  Recycle,
  Cpu
} from 'lucide-react';

const PARTS = [
  ['garbage_detection', 'Computer vision', 'YOLOv8'],
  ['forecasting', 'Forecasting', 'XGBoost'],
  ['hotspot_detection', 'Hotspots', 'DBSCAN'],
  ['route_optimization', 'Routing', 'Route solver'],
];

export default function AdminLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [status, setStatus] = useState(null);
  const allWorking = status?.ai_mode === 'real';

  useEffect(() => {
    api.get('/api/ai/status').then((res) => setStatus(res.data)).catch(() => setStatus(null));
  }, []);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const navItems = [
    { to: '/admin/dashboard', label: 'Overview Dashboard', short: 'Overview', icon: LayoutDashboard },
    { to: '/admin/complaints', label: 'Complaints Queue', short: 'Complaints', icon: ClipboardList },
    { to: '/admin/map', label: 'GIS Map & Heatmaps', short: 'Map', icon: Map },
    { to: '/admin/workers', label: 'Worker Allocation', short: 'Workers', icon: Users },
    { to: '/admin/analytics', label: 'Predictive Analytics', short: 'Analytics', icon: LineChart },
    { to: '/admin/routes', label: 'Route Optimization', short: 'Routes', icon: Navigation },
    { to: '/admin/alerts', label: 'Anomaly Spikes', short: 'Alerts', icon: AlertTriangle },
  ];

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col font-sans">
      {/* Enterprise Header */}
      <header className="bg-slate-900 text-white sticky top-0 z-30 shadow-md">
        <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Link to="/" className="flex items-center gap-2.5">
              <div className="bg-emerald-500 text-slate-900 p-2 rounded-xl font-bold shadow-sm">
                <Recycle className="h-5 w-5" />
              </div>
              <div>
                <span className="font-black text-xl tracking-tight text-white">CIVIX AI</span>
                <span className="ml-2 hidden lg:inline text-[11px] font-bold uppercase bg-slate-800 text-emerald-400 border border-slate-700 px-2 py-0.5 rounded-full">
                  Admin Command Console
                </span>
              </div>
            </Link>
          </div>

          <div className="flex items-center gap-4">
            {status && (
              <div className="hidden sm:flex items-center gap-1.5 px-3 py-1 rounded-full bg-slate-800 border border-slate-700 text-xs text-slate-300">
                <Cpu className={`h-3.5 w-3.5 ${allWorking ? 'text-emerald-400' : 'text-amber-400'}`} />
                <span>AI Engine: <strong className={allWorking ? 'text-emerald-400' : 'text-amber-400'}>{allWorking ? 'YOLOv8 + XGBoost' : 'Partly available'}</strong></span>
              </div>
            )}

            <NotificationBell className="text-slate-300 hover:text-white hover:bg-slate-800" />

            <div className="flex items-center gap-2 pl-3 border-l border-slate-700 text-sm">
              <div className="h-8 w-8 rounded-full bg-emerald-600 text-white flex items-center justify-center font-bold">
                {user?.full_name ? user.full_name[0].toUpperCase() : 'A'}
              </div>
              <div className="hidden md:block">
                <p className="font-semibold text-white leading-none">{user?.full_name || 'Administrator'}</p>
                <p className="text-xs text-slate-400 mt-0.5">Municipal Authority</p>
              </div>
            </div>

            <button
              onClick={handleLogout}
              className="p-2 text-slate-400 hover:text-red-400 hover:bg-slate-800 rounded-lg transition-colors"
              title="Sign out" aria-label="Sign out"
            >
              <LogOut className="h-5 w-5" />
            </button>
          </div>
        </div>
      </header>

      {/* Main workspace */}
      <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 py-4 md:py-6 w-full flex-1 flex flex-col md:flex-row gap-4 md:gap-6">
        {/* Navigation Sidebar */}
        <aside className="w-full md:w-60 lg:w-64 shrink-0">
          <PortalNav items={navItems} active="bg-slate-900 text-white shadow-sm" idle="text-slate-600 hover:text-slate-900 hover:bg-slate-100" />

          {status && (
            <div className="hidden md:block mt-4 p-4 bg-slate-900 text-slate-300 rounded-2xl text-xs space-y-2 border border-slate-800">
              <p className="font-bold text-white text-xs uppercase tracking-wider">System Status</p>
              <div className="flex justify-between gap-2">
                <span className="text-slate-300">Database</span>
                <span className="text-emerald-400 font-semibold">{status.database}</span>
              </div>
              {PARTS.map(([key, label, name]) => {
                const ok = status.components[key]?.mode === 'real';
                return (
                  <div key={key} className="flex justify-between gap-2">
                    <span className="text-slate-300">{label}</span>
                    <span className={`font-semibold ${ok ? 'text-emerald-400' : 'text-amber-400'}`}>{ok ? name : 'Unavailable'}</span>
                  </div>
                );
              })}
            </div>
          )}
        </aside>

        {/* Content Outlet */}
        <main className="flex-1 min-w-0">
          <Suspense fallback={<LoadingSpinner size="lg" className="py-24" />}><Outlet /></Suspense>
        </main>
      </div>
    </div>
  );
}
