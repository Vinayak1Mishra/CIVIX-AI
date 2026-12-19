import React, { useEffect, useRef, useState } from 'react';
import api, { errorText } from '../../services/api';
import { useLoad } from '../../lib/useLoad';
import LoadError from '../../components/LoadError';
import LoadingSpinner from '../../components/LoadingSpinner';
import { CheckCircle, Circle, Loader2, Play, RotateCcw, Shield, Square, Truck, User, XCircle } from 'lucide-react';

const GROUPS = { Citizen: User, Admin: Shield, Worker: Truck };
const time = (ms) => (ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`);

export default function MockTest() {
  const { data: tests, loading, error, reload } = useLoad(async () => (await api.get('/api/demo/tests')).data);
  const [results, setResults] = useState({});
  const [current, setCurrent] = useState(null);
  const run = useRef(0);

  // Leaving the page stops the test
  useEffect(() => () => { run.current += 1; }, []);

  if (loading && !tests) return <LoadingSpinner size="lg" className="py-24" />;
  if (error) return <LoadError message={error} onRetry={reload} />;

  const one = async (id) => {
    try {
      return (await api.post(`/api/demo/tests/${id}`)).data;
    } catch (err) {
      return { id, passed: false, detail: errorText(err) };
    }
  };
  const start = async () => {
    const id = ++run.current;
    setResults({});
    for (const t of tests) {
      setCurrent(t.id);
      const result = await one(t.id);
      if (id !== run.current) return;
      setResults((r) => ({ ...r, [t.id]: result }));
    }
    setCurrent(null);
  };
  const stop = () => {
    run.current += 1;
    setCurrent(null);
  };

  const done = Object.values(results);
  const passed = done.filter((r) => r.passed).length;
  const finished = done.length === tests.length;

  return (
    <div className="space-y-5">
      <section className="bg-slate-900 text-white rounded-3xl p-5 sm:p-7">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-5">
          <div>
            <h2 className="text-xl sm:text-2xl font-black">
              {finished ? (passed === tests.length ? `All ${tests.length} checks passed` : `${passed} of ${tests.length} checks passed`)
                : done.length || current ? `${done.length} of ${tests.length} checked` : 'Test every feature live'}
            </h2>
            <p className="text-sm text-slate-300 mt-1 max-w-xl">
              Each check runs the project's real code on the server with mock data, in a temporary database. Nothing is saved.
            </p>
          </div>
          {current ? (
            <button onClick={stop} className="shrink-0 self-start px-5 py-3 bg-slate-700 hover:bg-slate-600 rounded-xl text-sm font-bold flex items-center gap-2"><Square className="h-4 w-4" /> Stop</button>
          ) : (
            <button onClick={start} className="shrink-0 self-start px-5 py-3 bg-emerald-600 hover:bg-emerald-700 rounded-xl text-sm font-bold flex items-center gap-2">
              {done.length ? <RotateCcw className="h-4 w-4" /> : <Play className="h-4 w-4" />} {done.length ? 'Run again' : 'Start mock test'}
            </button>
          )}
        </div>
        <div className="mt-5 h-2 bg-slate-700 rounded-full overflow-hidden" role="progressbar" aria-label="Mock test progress" aria-valuemin={0} aria-valuemax={tests.length} aria-valuenow={done.length}>
          <div className="h-full bg-emerald-500 transition-all duration-300" style={{ width: `${(done.length / tests.length) * 100}%` }} />
        </div>
      </section>

      {Object.entries(GROUPS).map(([group, Icon]) => (
        <section key={group} className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
          <h3 className="px-5 sm:px-6 py-4 border-b border-slate-100 font-bold text-gray-900 flex items-center gap-2"><Icon className="h-4 w-4 text-emerald-600" /> {group} features</h3>
          <ul className="divide-y divide-slate-100">
            {tests.filter((t) => t.group === group).map((t) => {
              const r = results[t.id];
              const running = current === t.id;
              return (
                <li key={t.id} className="px-5 sm:px-6 py-3.5 flex items-start gap-3">
                  {running ? <Loader2 className="h-5 w-5 text-blue-600 animate-spin shrink-0" aria-label="Running" />
                    : !r ? <Circle className="h-5 w-5 text-slate-400 shrink-0" aria-label="Not run yet" />
                      : r.passed ? <CheckCircle className="h-5 w-5 text-emerald-600 shrink-0" aria-label="Passed" />
                        : <XCircle className="h-5 w-5 text-red-600 shrink-0" aria-label="Failed" />}
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-semibold text-gray-900">{t.title}</p>
                    {r && <p className={`text-sm ${r.passed ? 'text-gray-600' : 'text-red-700'}`}>{r.detail}</p>}
                  </div>
                  {r?.milliseconds !== undefined && <span className="text-xs text-gray-600 tabular-nums shrink-0 pt-0.5">{time(r.milliseconds)}</span>}
                </li>
              );
            })}
          </ul>
        </section>
      ))}
    </div>
  );
}
