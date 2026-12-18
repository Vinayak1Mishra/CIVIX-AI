import React from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  Recycle,
  Cpu,
  CheckCircle,
  MapPin,
  TrendingUp,
  Shield,
  Truck,
  ArrowRight,
  PlayCircle,
  Eye,
  Bot
} from 'lucide-react';

export default function LandingPage() {
  const { user } = useAuth();
  const portal = user ? `/${user.role}/dashboard` : null;
  const reportLink = user?.role === 'citizen' ? '/citizen/complaints/new' : portal || '/register';

  const steps = [
    {
      step: '01',
      title: 'Report with Photograph & GPS',
      desc: 'Citizens upload an on-site garbage photo and pin the precise geographic coordinates on an interactive map.',
      icon: MapPin,
      badge: 'Citizen Portal'
    },
    {
      step: '02',
      title: 'AI Detection & Severity Rating',
      desc: 'YOLOv8 detects garbage items, measures how much of the photo they cover, checks for duplicate reports nearby, and gives you a CVX tracking ID.',
      icon: Cpu,
      badge: 'AI Vision Engine'
    },
    {
      step: '03',
      title: 'Field Worker Cleaning & Proof',
      desc: 'Municipal workers receive optimized routes via Google OR-Tools, clean the waste, and upload an after-cleaning verification photograph.',
      icon: Truck,
      badge: 'Worker Portal'
    },
    {
      step: '04',
      title: 'AI Verification & Green Pin',
      desc: 'AI compares before-and-after images. After at least 70% improvement and approval by an administrator, the map pin turns from red to green.',
      icon: CheckCircle,
      badge: 'Admin Console'
    }
  ];

  const features = [
    {
      title: 'YOLOv8 Garbage Detection',
      desc: 'Two object detection models work together: one trained on six waste types, one that recognises the rest of the scene.',
      icon: Eye
    },
    {
      title: 'AI Cleanup Verification',
      desc: 'Before and after photos are compared and scored, and an administrator always makes the final decision.',
      icon: Shield
    },
    {
      title: 'DBSCAN Hotspot Intelligence',
      desc: 'Geographical clustering identifies recurring illegal dumping hotspots and assigns localized risk scores.',
      icon: MapPin
    },
    {
      title: 'XGBoost Demand Forecasting',
      desc: 'Predictive analytics forecast expected garbage complaint surges across city wards for the next 7 days.',
      icon: TrendingUp
    },
    {
      title: 'OR-Tools Route Optimization',
      desc: 'Computes optimal visiting sequences for sanitation vehicles to minimize travel distance and fuel expenditure.',
      icon: Truck
    },
    {
      title: 'Interactive Civic Chatbot',
      desc: 'An assistant that helps citizens check complaint status, understand waste segregation, and request reopenings.',
      icon: Bot
    }
  ];

  return (
    <div className="min-h-screen bg-white text-slate-900 font-sans">
      {/* Top Navbar */}
      <nav className="border-b border-gray-100 bg-white/80 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="bg-emerald-600 text-white p-2.5 rounded-2xl shadow-md">
              <Recycle className="h-6 w-6" />
            </div>
            <div>
              <span className="font-black text-2xl tracking-tight text-emerald-950">CIVIX AI</span>
              <p className="hidden sm:block text-[11px] font-semibold text-emerald-700 tracking-wider uppercase">Smart Waste Resolution</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Link to="/demo" className="hidden sm:block px-3 sm:px-4 py-2 text-sm font-bold text-slate-700 hover:text-emerald-700 hover:bg-emerald-50 rounded-xl transition-colors">Live Demo</Link>
            {portal ? (
              <Link to={portal} className="px-4 sm:px-5 py-2.5 text-sm font-bold bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl shadow-md transition-colors flex items-center gap-1.5 whitespace-nowrap">
                <span>Open my portal</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="px-3 sm:px-4 py-2 text-sm font-bold text-slate-700 hover:text-emerald-700 hover:bg-emerald-50 rounded-xl transition-colors whitespace-nowrap">
                  Sign In
                </Link>
                <Link to="/register" className="px-4 sm:px-5 py-2.5 text-sm font-bold bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl shadow-md transition-colors flex items-center gap-1.5 whitespace-nowrap">
                  <span>Get Started</span>
                  <ArrowRight className="hidden sm:block h-4 w-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="relative overflow-hidden pt-16 pb-24 lg:pt-24 lg:pb-32 bg-gradient-to-b from-emerald-50/50 via-white to-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-emerald-100 border border-emerald-200 text-emerald-800 text-xs font-bold uppercase tracking-wider mb-8">
            <Cpu className="h-3.5 w-3.5 text-emerald-600" />
            7th Sem B.Tech IoT Skill-Based Mini Project (Software Platform)
          </div>

          <h1 className="text-4xl sm:text-6xl font-black text-slate-950 tracking-tight max-w-4xl mx-auto leading-tight sm:leading-none">
            Report Garbage. Track Action. <br />
            <span className="text-emerald-600">Verify Cleanliness.</span> Improve.
          </h1>

          <p className="mt-6 text-lg sm:text-xl text-slate-600 max-w-2xl mx-auto font-normal leading-relaxed">
            AI-powered smart city platform connecting citizens, municipal administrators, and field workers with computer vision garbage detection, before/after cleanup verification, and predictive waste monitoring.
          </p>

          <div className="mt-10 flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link
              to={reportLink}
              className="w-full sm:w-auto px-8 py-4 bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold rounded-2xl shadow-xl hover:shadow-2xl transition-all flex items-center justify-center gap-2 text-base"
            >
              <span>Submit Garbage Complaint</span>
              <ArrowRight className="h-5 w-5" />
            </Link>

            <Link
              to={portal || '/login'}
              className="w-full sm:w-auto px-8 py-4 bg-slate-900 hover:bg-slate-800 text-white font-extrabold rounded-2xl shadow-lg transition-all flex items-center justify-center gap-2 text-base"
            >
              <span>{portal ? 'Go to my dashboard' : 'Municipal Login (Admin / Worker)'}</span>
            </Link>
          </div>

          <div className="mt-5 flex flex-wrap items-center justify-center gap-x-6 gap-y-2">
            <Link to="/demo" className="inline-flex items-center gap-2 text-base font-bold text-emerald-800 hover:text-emerald-950 hover:underline">
              <PlayCircle className="h-5 w-5" /> Watch how it works (no login)
            </Link>
          </div>

          {/* Quick Metrics Banner */}
          <div className="mt-16 grid grid-cols-2 md:grid-cols-4 gap-4 max-w-4xl mx-auto">
            <div className="p-4 rounded-2xl bg-white border border-gray-100 shadow-sm">
              <p className="text-2xl sm:text-3xl font-black text-emerald-600">6,200+</p>
              <p className="text-xs font-semibold text-gray-500 mt-1">Simulated Records Analyzed</p>
            </div>
            <div className="p-4 rounded-2xl bg-white border border-gray-100 shadow-sm">
              <p className="text-2xl sm:text-3xl font-black text-emerald-600">70%+</p>
              <p className="text-xs font-semibold text-gray-500 mt-1">Improvement Needed to Pass</p>
            </div>
            <div className="p-4 rounded-2xl bg-white border border-gray-100 shadow-sm">
              <p className="text-2xl sm:text-3xl font-black text-emerald-600">100%</p>
              <p className="text-xs font-semibold text-gray-500 mt-1">Software-Based Architecture</p>
            </div>
            <div className="p-4 rounded-2xl bg-white border border-gray-100 shadow-sm">
              <p className="text-2xl sm:text-3xl font-black text-emerald-600">8</p>
              <p className="text-xs font-semibold text-gray-500 mt-1">City Wards Modeled</p>
            </div>
          </div>
        </div>
      </section>

      {/* How it Works Workflow */}
      <section className="py-20 bg-slate-50 border-y border-gray-200/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <h2 className="text-xs font-bold text-emerald-600 uppercase tracking-widest mb-2">Closed-Loop Resolution</h2>
            <h3 className="text-3xl sm:text-4xl font-black text-slate-950 tracking-tight">How CIVIX AI Resolves Urban Waste</h3>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {steps.map((st) => {
              const Icon = st.icon;
              return (
                <div key={st.step} className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm flex flex-col justify-between">
                  <div>
                    <div className="flex items-center justify-between mb-4">
                      <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-slate-100 text-slate-700">
                        {st.badge}
                      </span>
                      <span className="text-2xl font-black text-emerald-600/40">{st.step}</span>
                    </div>
                    <div className="p-3 bg-emerald-50 text-emerald-700 rounded-2xl inline-block mb-3">
                      <Icon className="h-6 w-6" />
                    </div>
                    <h4 className="font-bold text-gray-900 text-base mb-2">{st.title}</h4>
                    <p className="text-sm text-gray-600 leading-relaxed">{st.desc}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Core Intelligence Modules Grid */}
      <section className="py-20 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <h2 className="text-xs font-bold text-emerald-600 uppercase tracking-widest mb-2">Technical Modules</h2>
            <h3 className="text-3xl sm:text-4xl font-black text-slate-950 tracking-tight">Advanced AI & Geospatial Capabilities</h3>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {features.map((feat, i) => {
              const Icon = feat.icon;
              return (
                <div key={i} className="p-7 rounded-3xl bg-slate-50 border border-slate-200/70 hover:border-emerald-300 transition-all">
                  <div className="p-3 bg-white text-emerald-700 rounded-2xl inline-block mb-4 shadow-sm border border-slate-100">
                    <Icon className="h-6 w-6" />
                  </div>
                  <h4 className="font-bold text-gray-900 text-lg mb-2">{feat.title}</h4>
                  <p className="text-sm text-gray-600 leading-relaxed">{feat.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-slate-950 text-slate-400 py-12 border-t border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <div className="bg-emerald-600 text-white p-2 rounded-xl">
              <Recycle className="h-5 w-5" />
            </div>
            <span className="font-black text-xl text-white">CIVIX AI</span>
          </div>

          <p className="text-xs text-slate-400 text-center md:text-left">
            7th Semester B.Tech Internet of Things (IoT) Skill-Based Mini Project (SBMP).<br />
            Simulated demonstration platform for intelligent municipal resolution.
          </p>

          <div className="flex gap-4 text-xs font-semibold">
            <Link to="/demo" className="hover:text-emerald-400 transition-colors">Live Demo</Link>
            <Link to="/login" className="hover:text-emerald-400 transition-colors">Portal Login</Link>
            <Link to="/register" className="hover:text-emerald-400 transition-colors">Register</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
