import React from 'react';
import { Outlet, NavLink, useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import NotificationBell from '../components/NotificationBell';
import {
  LayoutDashboard,
  PlusCircle,
  FileText,
  MessageSquare,
  LogOut,
  Recycle,
  ShieldCheck,
  User as UserIcon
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
    { to: '/citizen/complaints/new', label: 'Submit Complaint', icon: PlusCircle },
    { to: '/citizen/complaints', label: 'My Complaints', icon: FileText },
    { to: '/citizen/chatbot', label: 'AI Civic Assistant', icon: MessageSquare },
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
                <span className="ml-2 text-[10px] font-bold uppercase bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full">Citizen Portal</span>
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
                <p className="text-xs text-gray-400 mt-0.5">{user?.email}</p>
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
              title="Logout"
            >
              <LogOut className="h-5 w-5" />
            </button>
          </div>
        </div>
      </header>

      {/* Main Container with Sidebar + Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 w-full flex-1 flex flex-col md:flex-row gap-6">
        {/* Sidebar Nav */}
        <aside className="w-full md:w-64 shrink-0">
          <nav className="bg-white p-3 rounded-2xl border border-gray-200/80 shadow-sm space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3.5 py-2.5 rounded-xl font-medium text-sm transition-all ${
                      isActive
                        ? 'bg-emerald-600 text-white shadow-sm'
                        : 'text-gray-600 hover:text-emerald-700 hover:bg-emerald-50'
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </nav>

          <div className="mt-4 p-4 bg-emerald-50 rounded-2xl border border-emerald-100/80 text-xs text-emerald-800">
            <p className="font-bold flex items-center gap-1.5 mb-1">
              <ShieldCheck className="h-4 w-4 text-emerald-600" />
              Verified Smart City
            </p>
            <p className="text-emerald-700 text-[11px] leading-relaxed">
              Every photograph submitted is validated with YOLO computer vision and assigned an official tracking code.
            </p>
          </div>
        </aside>

        {/* Content Outlet */}
        <main className="flex-1 min-w-0">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
