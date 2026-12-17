import React, { Suspense } from 'react';
import { Outlet, useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import LoadingSpinner from '../components/LoadingSpinner';
import NotificationBell from '../components/NotificationBell';
import PortalNav from '../components/PortalNav';
import {
  LayoutDashboard,
  PlusCircle,
  FileText,
  MessageSquare,
  LogOut,
  Recycle,
  ShieldCheck
} from 'lucide-react';

export default function CitizenLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const navItems = [
    { to: '/citizen/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/citizen/complaints/new', label: 'Submit Complaint', short: 'Report', icon: PlusCircle },
    { to: '/citizen/complaints', label: 'My Complaints', icon: FileText, end: true },
    { to: '/citizen/chatbot', label: 'AI Civic Assistant', short: 'Assistant', icon: MessageSquare },
  ];

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      {/* Top Navigation Bar */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Link to="/" className="flex items-center gap-2">
              <div className="bg-emerald-600 text-white p-2 rounded-xl shadow-sm">
                <Recycle className="h-5 w-5" />
              </div>
              <div>
                <span className="font-extrabold text-lg text-emerald-900 tracking-tight">CIVIX AI</span>
                <span className="ml-2 hidden sm:inline text-[11px] font-bold uppercase bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full">Citizen Portal</span>
              </div>
            </Link>
          </div>

          <div className="flex items-center gap-4">
            <NotificationBell />
            <div className="flex items-center gap-2 pl-3 border-l border-gray-200 text-sm">
              <div className="h-8 w-8 rounded-full bg-emerald-100 text-emerald-800 flex items-center justify-center font-bold">
                {user?.full_name ? user.full_name[0].toUpperCase() : 'C'}
              </div>
              <div className="hidden md:block">
                <p className="font-semibold text-gray-800 leading-none">{user?.full_name || 'Citizen'}</p>
                <p className="text-xs text-gray-500 mt-0.5">{user?.email}</p>
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="p-2 text-gray-500 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
              title="Sign out" aria-label="Sign out"
            >
              <LogOut className="h-5 w-5" />
            </button>
          </div>
        </div>
      </header>

      {/* Main Container with Sidebar + Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 md:py-6 w-full flex-1 flex flex-col md:flex-row gap-4 md:gap-6">
        {/* Sidebar Nav */}
        <aside className="w-full md:w-60 lg:w-64 shrink-0">
          <PortalNav items={navItems} active="bg-emerald-600 text-white shadow-sm" idle="text-gray-600 hover:text-emerald-700 hover:bg-emerald-50" />

          <div className="hidden md:block mt-4 p-4 bg-emerald-50 rounded-2xl border border-emerald-100/80 text-xs text-emerald-800">
            <p className="font-bold flex items-center gap-1.5 mb-1">
              <ShieldCheck className="h-4 w-4 text-emerald-600" />
              AI-checked reports
            </p>
            <p className="text-emerald-700 text-[11px] leading-relaxed">
              Every photo is checked by a YOLOv8 model and every report gets its own tracking code.
            </p>
          </div>
        </aside>

        {/* Content Outlet */}
        <main className="flex-1 min-w-0">
          <Suspense fallback={<LoadingSpinner size="lg" className="py-24" />}><Outlet /></Suspense>
        </main>
      </div>
    </div>
  );
}
