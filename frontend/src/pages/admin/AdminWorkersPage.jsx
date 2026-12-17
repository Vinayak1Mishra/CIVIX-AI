import React, { useState } from 'react';
import api, { errorText } from '../../services/api';
import { useUI } from '../../context/UIContext';
import { useLoad } from '../../lib/useLoad';
import { hours, percent } from '../../lib/format';
import LoadError from '../../components/LoadError';
import LoadingSpinner from '../../components/LoadingSpinner';
import Modal from '../../components/Modal';
import StatsCard from '../../components/StatsCard';
import { Users, Truck, CheckCircle2, Clock, UserPlus } from 'lucide-react';

const INPUT = 'mt-1 w-full px-3.5 py-2 rounded-xl border border-gray-300 text-sm font-normal';

function AddStaff({ onClose, onDone }) {
  const [form, setForm] = useState({ full_name: '', email: '', password: '', role: 'worker' });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      await api.post('/api/admin/staff', form);
      onDone(form.full_name);
    } catch (err) {
      setError(errorText(err));
      setSaving(false);
    }
  };

  return (
    <Modal title="Add a staff member" onClose={onClose} size="max-w-md">
      <form onSubmit={submit} className="space-y-4 text-xs font-semibold text-gray-700">
        {error && <p role="alert" className="text-sm font-normal text-red-700 bg-red-50 border border-red-200 rounded-xl p-3">{error}</p>}
        <label className="block">Full name<input required minLength={2} autoFocus value={form.full_name} onChange={set('full_name')} className={INPUT} /></label>
        <label className="block">Email<input required type="email" autoComplete="off" value={form.email} onChange={set('email')} className={INPUT} /></label>
        <label className="block">First password (at least 8 characters)<input required type="password" minLength={8} autoComplete="new-password" value={form.password} onChange={set('password')} className={INPUT} /></label>
        <label className="block">
          Role
          <select value={form.role} onChange={set('role')} className={`${INPUT} bg-white`}>
            <option value="worker">Cleaning worker</option>
            <option value="admin">Administrator</option>
          </select>
        </label>
        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-bold rounded-xl">Cancel</button>
          <button type="submit" disabled={saving} className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-bold rounded-xl disabled:opacity-50">{saving ? 'Adding…' : 'Add account'}</button>
        </div>
      </form>
    </Modal>
  );
}

export default function AdminWorkersPage() {
  const { ask, toast } = useUI();
  const [adding, setAdding] = useState(false);
  const { data: workers, loading, error, reload } = useLoad(async () => (await api.get('/api/admin/workers?include_inactive=true')).data);

  if (loading && !workers) return <LoadingSpinner size="lg" className="py-24" />;
  if (error) return <LoadError message={error} onRetry={reload} />;

  const sum = (key) => workers.reduce((n, w) => n + w[key], 0);
  const active = workers.filter((w) => w.is_active).length;

  const toggle = async (w) => {
    if (w.is_active && (await ask({ title: `Deactivate ${w.full_name}?`, message: 'They will not be able to sign in or receive tasks. You can activate them again at any time.', confirm: 'Deactivate', danger: true })) === null) return;
    try {
      const res = await api.patch(`/api/admin/workers/${w.id}/active`, { is_active: !w.is_active });
      toast(res.data.message);
      reload();
    } catch (err) {
      toast(errorText(err), 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-black text-gray-900 tracking-tight">Sanitation Field Workers</h2>
          <p className="text-sm text-gray-600 mt-0.5">Workload, cleaning times, and how often work is approved first time.</p>
        </div>
        <button onClick={() => setAdding(true)} className="self-start sm:self-auto shrink-0 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-sm font-bold flex items-center gap-2">
          <UserPlus className="h-4 w-4" /> Add staff
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 sm:gap-4">
        <StatsCard title="Active Workers" value={active} icon={Users} description={workers.length > active ? `${workers.length - active} deactivated` : 'Can receive tasks'} />
        <StatsCard title="Open Tasks" value={sum('active_tasks')} icon={Clock} color="amber" description="Assigned or being cleaned" />
        <StatsCard title="Tasks Completed" value={sum('total_completed')} icon={CheckCircle2} color="emerald" description="Cleaning photo submitted" />
      </div>

      <div className="bg-white rounded-3xl border border-gray-200/80 shadow-sm overflow-hidden">
        <h3 className="p-5 border-b border-gray-100 font-bold text-gray-900 text-base flex items-center gap-2">
          <Truck className="h-4 w-4 text-emerald-600" /> Worker Performance
        </h3>
        {workers.length === 0 && <p className="p-8 text-sm text-gray-600 text-center">No workers yet. Add the first one to start assigning tasks.</p>}
        <ul className="divide-y divide-gray-100">
          {workers.map((w) => (
            <li key={w.id} className={`p-5 grid gap-4 md:grid-cols-[minmax(0,1.6fr)_repeat(4,minmax(0,1fr))_auto] md:items-center ${w.is_active ? '' : 'bg-gray-50 text-gray-600'}`}>
              <div className="min-w-0">
                <p className="font-bold text-gray-900 text-sm truncate">{w.full_name}{!w.is_active && <span className="ml-2 text-xs font-semibold text-gray-600">(deactivated)</span>}</p>
                <p className="text-gray-600 text-xs truncate">{w.email}</p>
              </div>
              <dl className="contents max-md:grid max-md:grid-cols-2 max-md:gap-3">
                <div>
                  <dt className="text-xs text-gray-600">Open tasks</dt>
                  <dd className={`text-sm font-bold ${w.active_tasks >= 4 ? 'text-amber-800' : 'text-gray-900'}`}>{w.active_tasks}</dd>
                </div>
                <div>
                  <dt className="text-xs text-gray-600">Completed</dt>
                  <dd className="text-sm font-bold text-gray-900">{w.total_completed}</dd>
                </div>
                <div>
                  <dt className="text-xs text-gray-600">Average time</dt>
                  <dd className="text-sm font-bold text-gray-900">{hours(w.avg_resolution_hours)}</dd>
                </div>
                <div>
                  <dt className="text-xs text-gray-600">Approved first time</dt>
                  <dd className="text-sm font-bold text-gray-900 flex items-center gap-2">
                    {percent(w.verification_success_rate)}
                    {w.verification_success_rate !== null && (
                      <span className="hidden lg:block w-12 bg-gray-200 h-1.5 rounded-full overflow-hidden" aria-hidden="true">
                        <span className="block bg-emerald-600 h-full" style={{ width: percent(w.verification_success_rate) }} />
                      </span>
                    )}
                  </dd>
                </div>
              </dl>
              <button onClick={() => toggle(w)} className="justify-self-start text-xs font-bold px-3 py-1.5 rounded-lg border border-gray-300 hover:bg-gray-100 text-gray-800">
                {w.is_active ? 'Deactivate' : 'Activate'}
              </button>
            </li>
          ))}
        </ul>
      </div>

      {adding && <AddStaff onClose={() => setAdding(false)} onDone={(name) => { setAdding(false); toast(`${name} can now sign in.`); reload(); }} />}
    </div>
  );
}
