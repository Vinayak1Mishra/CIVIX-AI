import React, { Suspense } from 'react';
import { Outlet, NavLink, useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import LoadingSpinner from '../components/LoadingSpinner';
import NotificationBell from '../components/NotificationBell';
import {
  Truck,
  CheckCircle2,
  BarChart2,
  LogOut
} from 'lucide-react';

export default function WorkerLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      {/* Worker Header */}
      <header className="bg-emerald-800 text-white sticky top-0 z-30 shadow-sm">
        <div className="max-w-4xl mx-auto px-4 h-16 flex items-center justify-between">
          <Link to="/worker/dashboard" className="flex items-center gap-2">
            <div className="bg-white text-emerald-800 p-2 rounded-xl">
              <Truck className="h-5 w-5" />
            </div>
            <div>
              <span className="font-extrabold text-lg tracking-tight">CIVIX Field Squad</span>
              <span className="ml-2 hidden sm:inline text-[11px] font-bold uppercase bg-emerald-900 text-emerald-200 px-2 py-0.5 rounded-full">Worker Portal</span>
            </div>
          </Link>

          <div className="flex items-center gap-3">
            <NotificationBell className="text-emerald-100 hover:text-white hover:bg-emerald-700" />
            <div className="text-right hidden sm:block">
              <p className="text-sm font-semibold leading-tight">{user?.full_name || 'Sanitation Worker'}</p>
              <p className="text-xs text-emerald-100">Field Operative</p>
            </div>
            <button
              onClick={handleLogout}
              className="p-2 text-emerald-100 hover:text-white hover:bg-emerald-700 rounded-lg transition-colors"
              title="Sign out" aria-label="Sign out"
            >
              <LogOut className="h-5 w-5" />
            </button>
          </div>
        </div>
      </header>

      {/* Worker Navigation Tabs */}
      <div className="bg-white border-b border-gray-200 sticky top-16 z-20">
        <div className="max-w-4xl mx-auto px-4 flex gap-1 sm:gap-4 overflow-x-auto no-scrollbar">
          <NavLink
            to="/worker/dashboard"
            end
            className={({ isActive }) =>
              `py-3 px-3 text-sm font-semibold whitespace-nowrap flex items-center gap-2 border-b-2 transition-colors ${
                isActive
                  ? 'border-emerald-600 text-emerald-700'
                  : 'border-transparent text-gray-500 hover:text-gray-800'
              }`
            }
          >
            <Truck className="h-4 w-4" />
            <span>Dashboard</span>
          </NavLink>

          <NavLink
            to="/worker/tasks"
            className={({ isActive }) =>
              `py-3 px-3 text-sm font-semibold whitespace-nowrap flex items-center gap-2 border-b-2 transition-colors ${
                isActive
                  ? 'border-emerald-600 text-emerald-700'
                  : 'border-transparent text-gray-500 hover:text-gray-800'
              }`
            }
          >
            <CheckCircle2 className="h-4 w-4" />
            <span>My Tasks</span>
          </NavLink>

          <NavLink
            to="/worker/performance"
            className={({ isActive }) =>
              `py-3 px-3 text-sm font-semibold whitespace-nowrap flex items-center gap-2 border-b-2 transition-colors ${
                isActive
                  ? 'border-emerald-600 text-emerald-700'
                  : 'border-transparent text-gray-500 hover:text-gray-800'
              }`
            }
          >
            <BarChart2 className="h-4 w-4" />
            <span>My Metrics</span>
          </NavLink>
        </div>
      </div>

      {/* Main Content Area */}
      <main className="max-w-4xl mx-auto px-4 py-6 w-full flex-1">
        <Suspense fallback={<LoadingSpinner size="lg" className="py-24" />}><Outlet /></Suspense>
      </main>
    </div>
  );
}
