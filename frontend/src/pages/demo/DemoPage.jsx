import React from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import GuidedDemo from './GuidedDemo';
import MockTest from './MockTest';
import { ClipboardCheck, PlayCircle, Recycle } from 'lucide-react';

const TABS = [
  { id: 'guide', label: 'Guided demo', icon: PlayCircle },
  { id: 'test', label: 'Mock test', icon: ClipboardCheck },
];

export default function DemoPage() {
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const tab = params.get('tab') === 'test' ? 'test' : 'guide';

  return (
    <div className="min-h-screen bg-slate-100">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
          <Link to="/" className="flex items-center gap-2">
            <span className="bg-emerald-600 text-white p-2 rounded-xl"><Recycle className="h-5 w-5" /></span>
            <span className="font-extrabold text-lg text-emerald-900 tracking-tight">CIVIX AI</span>
            <span className="hidden sm:inline text-[11px] font-bold bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full">Live demo</span>
          </Link>
          <Link to={user ? `/${user.role}/dashboard` : '/login'} className="px-4 py-2 text-sm font-bold bg-slate-900 hover:bg-slate-700 text-white rounded-xl whitespace-nowrap">
            {user ? 'My portal' : 'Open real app'}
          </Link>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-6 sm:py-8 space-y-6">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl sm:text-3xl font-black text-slate-950 tracking-tight">See how CIVIX AI works</h1>
            <p className="text-sm sm:text-base text-slate-700 mt-1">No account needed. This uses sample photos and real AI, and nothing is saved.</p>
          </div>
          <div className="flex gap-1 p-1 bg-slate-200 rounded-xl w-full md:w-auto" role="tablist" aria-label="Demo type">
            {TABS.map(({ id, label, icon: Icon }) => (
              <button key={id} role="tab" aria-selected={tab === id} onClick={() => setParams(id === 'test' ? { tab: 'test' } : {}, { replace: true })}
                className={`flex-1 md:flex-none px-4 py-2 rounded-lg text-sm font-bold flex items-center justify-center gap-2 whitespace-nowrap transition-colors ${tab === id ? 'bg-white text-slate-950 shadow-sm' : 'text-slate-700 hover:text-slate-950'}`}>
                <Icon className="h-4 w-4" /> {label}
              </button>
            ))}
          </div>
        </div>
        {tab === 'test' ? <MockTest /> : <GuidedDemo />}
      </main>
    </div>
  );
}
