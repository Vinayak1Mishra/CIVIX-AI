import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import api, { errorText } from '../../services/api';
import { useUI } from '../../context/UIContext';
import { useLoad } from '../../lib/useLoad';
import { formatDate, percent, points } from '../../lib/format';
import { CATEGORIES, SEVERITIES, STATUSES } from '../../lib/options';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import Deadline from '../../components/Deadline';
import EmptyState from '../../components/EmptyState';
import EvidencePhoto from '../../components/EvidencePhoto';
import LoadError from '../../components/LoadError';
import LoadingSpinner from '../../components/LoadingSpinner';
import Modal from '../../components/Modal';
import Timeline from '../../components/Timeline';
import {
  Search,
  UserCheck,
  CheckCircle,
  XCircle,
  Copy,
  Download,
  Sparkles,
  MapPin,
  Eye,
  Check,
  ChevronLeft,
  ChevronRight,
  RefreshCcw,
  RotateCcw,
  Star,
  Truck
} from 'lucide-react';

const PAGE = 20;
const SELECT = 'px-3 py-2 rounded-xl border border-gray-300 text-xs bg-white font-medium text-gray-800';
const BTN = 'px-2.5 py-1.5 rounded-lg text-xs font-bold transition-colors inline-flex items-center gap-1 whitespace-nowrap';

/** The buttons that make sense for a complaint's current status. */
function Actions({ c, on, full = false }) {
  const can = (...list) => list.includes(c.status);
  return (
    <>
      {!full && (
        <button onClick={() => on('inspect', c)} className={`${BTN} bg-slate-100 hover:bg-slate-200 text-slate-800`}>
          <Eye className="h-3.5 w-3.5" /> Inspect
        </button>
      )}
      {can('verification_pending') && (
        <>
          <button onClick={() => on('approveClean', c)} className={`${BTN} bg-emerald-600 hover:bg-emerald-700 text-white shadow-sm`}>
            <Check className="h-3.5 w-3.5" /> Approve
          </button>
          <button onClick={() => on('sendBack', c)} className={`${BTN} bg-amber-100 hover:bg-amber-200 text-amber-950`}>
            <RotateCcw className="h-3.5 w-3.5" /> Re-clean
          </button>
        </>
      )}
      {can('registered') && (
        <button onClick={() => on('approve', c)} aria-label="Approve complaint" title="Approve complaint" className={`${BTN} bg-emerald-50 hover:bg-emerald-100 text-emerald-800`}>
          <CheckCircle className="h-3.5 w-3.5" /> {full && 'Approve'}
        </button>
      )}
      {can('registered', 'pending_review', 'assigned', 'reopened') && (
        <button onClick={() => on('assign', c)} className={`${BTN} bg-slate-900 hover:bg-slate-700 text-white`}>
          <UserCheck className="h-3.5 w-3.5" /> {can('assigned') ? 'Reassign' : 'Assign'}
        </button>
      )}
      {can('registered', 'pending_review', 'reopened') && (
        <button onClick={() => on('reject', c)} aria-label="Reject complaint" title="Reject complaint" className={`${BTN} bg-red-50 hover:bg-red-100 text-red-800`}>
          <XCircle className="h-3.5 w-3.5" /> {full && 'Reject'}
        </button>
      )}
      {can('resolved', 'rejected') && full && (
        <button onClick={() => on('reopen', c)} className={`${BTN} bg-slate-100 hover:bg-slate-200 text-slate-800`}>
          <RefreshCcw className="h-3.5 w-3.5" /> Reopen
        </button>
      )}
    </>
  );
}

function AssignDialog({ complaint, onClose, onDone }) {
  const [workers, setWorkers] = useState(null);
  const [chosen, setChosen] = useState('');
  const [notes, setNotes] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api.get(`/api/admin/recommend-workers?complaint_id=${complaint.id}`)
      .then(({ data }) => {
        setWorkers(data);
        setChosen((data.find((w) => !w.is_current) || data[0])?.worker_id || '');
      })
      .catch((err) => { setWorkers([]); setError(errorText(err)); });
  }, [complaint.id]);

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      await api.post('/api/admin/assign', { complaint_id: complaint.id, worker_id: chosen, notes });
      onDone(workers.find((w) => w.worker_id === chosen)?.full_name);
    } catch (err) {
      setError(errorText(err));
      setSaving(false);
    }
  };

  return (
    <Modal title={`Assign a worker to ${complaint.complaint_id}`} onClose={onClose}>
      <p className="text-sm text-gray-600">Ranked by distance from their last site, open tasks, and how often their cleaning was approved first time.</p>
      {error && <p role="alert" className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-xl p-3">{error}</p>}
      {!workers ? <LoadingSpinner className="py-8" /> : workers.length === 0 ? (
        <EmptyState title="No active workers" description="Add a worker on the Workers page first." />
      ) : (
        <form onSubmit={submit} className="space-y-4">
          <div className="space-y-2 max-h-72 overflow-y-auto p-0.5" role="radiogroup" aria-label="Worker">
            {workers.map((w, i) => (
              <label
                key={w.worker_id}
                className={`p-3 rounded-2xl border cursor-pointer transition-colors flex items-center justify-between gap-3 focus-within:ring-2 focus-within:ring-emerald-500 ${chosen === w.worker_id ? 'border-emerald-600 bg-emerald-50/60' : 'border-gray-200 hover:border-gray-400'}`}
              >
                <input type="radio" name="worker" className="sr-only" checked={chosen === w.worker_id} onChange={() => setChosen(w.worker_id)} />
                <span className="min-w-0">
                  <span className="flex flex-wrap items-center gap-2">
                    <span className="font-bold text-gray-900 text-sm">{w.full_name}</span>
                    {i === 0 && <span className="text-[11px] bg-emerald-700 text-white font-bold px-2 py-0.5 rounded-full">Best match</span>}
                    {w.is_current && <span className="text-[11px] bg-slate-200 text-slate-800 font-bold px-2 py-0.5 rounded-full">Current</span>}
                    {!w.is_available && <span className="text-[11px] bg-amber-100 text-amber-950 font-bold px-2 py-0.5 rounded-full">Full workload</span>}
                  </span>
                  <span className="block text-xs text-gray-600 mt-0.5">
                    {w.active_tasks} open tasks · {w.distance_km === null ? 'location not known yet' : `${w.distance_km} km away`} · {w.success_rate === null ? 'no history yet' : `${percent(w.success_rate)} approved first time`}
                  </span>
                </span>
                <span className="text-sm font-bold text-emerald-800 tabular-nums shrink-0">{Math.round(w.score)} pts</span>
              </label>
            ))}
          </div>
          <label className="block text-xs font-semibold text-gray-700">
            Instructions for the worker (optional)
            <input type="text" maxLength={1000} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="For example: bring debris bags and a broom"
              className="mt-1 w-full px-3.5 py-2 rounded-xl border border-gray-300 text-sm font-normal" />
          </label>
          <div className="flex justify-end gap-2 pt-2 border-t border-gray-100">
            <button type="button" onClick={onClose} className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-bold rounded-xl">Cancel</button>
            <button type="submit" disabled={saving || !chosen} className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-bold rounded-xl shadow-sm disabled:opacity-50">
              {saving ? 'Assigning…' : 'Assign worker'}
            </button>
          </div>
        </form>
      )}
    </Modal>
  );
}

function InspectDialog({ c, onClose, on }) {
  const extra = useLoad(async () => {
    const [detail, duplicates] = await Promise.all([api.get(`/api/complaints/${c.id}`), api.get(`/api/ai/duplicates/${c.id}`)]);
    return { history: detail.data.history, by: detail.data.citizen?.full_name, duplicates: duplicates.data };
  }, [c.id, c.status]);

  const facts = [
    ['AI confidence', c.ai_confidence ? percent(c.ai_confidence) : '—'],
    ['Objects found', c.ai_detection_count ?? '—'],
    ['Recognised as', c.ai_classes?.length ? c.ai_classes.join(', ') : '—'],
    ['Garbage before', points(c.before_coverage ?? c.ai_coverage)],
    ['Garbage after', points(c.after_coverage)],
    ['Improvement', points(c.improvement_score, 0)],
  ];

  return (
    <Modal
      title={c.title}
      onClose={onClose}
      size="max-w-3xl"
      header={
        <div className="flex flex-wrap items-center gap-2 mb-2">
          <span className="font-mono text-sm font-bold text-slate-900 bg-slate-100 px-2.5 py-0.5 rounded-lg">{c.complaint_id}</span>
          <StatusBadge status={c.status} />
          <SeverityBadge severity={c.severity} />
          <Deadline at={c.deadline_at} status={c.status} />
        </div>
      }
    >
      <div className="text-sm text-gray-700 space-y-1">
        <p className="whitespace-pre-wrap break-words">{c.description}</p>
        <p className="flex items-start gap-1 text-gray-600"><MapPin className="h-4 w-4 shrink-0 mt-0.5" /> {c.address || `${c.latitude}, ${c.longitude}`}</p>
        <p className="text-gray-600">
          {extra.data?.by && <>Reported by {extra.data.by} · </>}<span className="capitalize">{c.waste_category}</span> · {formatDate(c.created_at)}
          {c.assigned_worker && <> · Worker: {c.assigned_worker}</>}
        </p>
      </div>

      <div className={`grid gap-3 ${c.reopen_image ? 'sm:grid-cols-3' : 'sm:grid-cols-2'}`}>
        <div className="space-y-1.5">
          <p className="text-xs font-bold text-red-800">Citizen's photo</p>
          <EvidencePhoto src={c.original_image} alt="Reported garbage" boxes={c.ai_boxes} empty="Sample record without a photo" />
        </div>
        <div className="space-y-1.5">
          <p className="text-xs font-bold text-emerald-800">After cleaning</p>
          <EvidencePhoto src={c.after_image} alt="After cleaning" empty={['resolved', 'verification_pending'].includes(c.status) ? 'Sample record without a photo' : 'Not cleaned yet'} />
        </div>
        {c.reopen_image && (
          <div className="space-y-1.5">
            <p className="text-xs font-bold text-purple-800">Reopened with</p>
            <EvidencePhoto src={c.reopen_image} alt="Garbage seen again" />
          </div>
        )}
      </div>

      <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200 space-y-3">
        <h4 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
          <Sparkles className="h-4 w-4 text-emerald-600" /> AI Analysis
        </h4>
        {c.ai_model_mode !== 'real' ? (
          <p className="text-sm text-gray-700">This sample record has no photo, so there is no AI result.</p>
        ) : (
          <>
            <dl className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-sm">
              {facts.map(([k, v]) => (
                <div key={k} className="bg-white p-2.5 rounded-xl border border-slate-200">
                  <dt className="text-xs text-gray-600">{k}</dt>
                  <dd className="font-bold text-slate-900 capitalize">{v}</dd>
                </div>
              ))}
            </dl>
            <p className="text-sm text-gray-700">{c.ai_recommendation || c.ai_message}</p>
            <p className="text-xs text-gray-600">Percentages are the share of the photo covered by detected garbage, not its weight or volume. The final decision is yours.</p>
          </>
        )}
      </div>

      {extra.data?.duplicates.length > 0 && (
        <div className="bg-amber-50 p-4 rounded-2xl border border-amber-200 space-y-2">
          <h4 className="text-sm font-bold text-amber-950 flex items-center gap-1.5"><Copy className="h-4 w-4" /> Possible Duplicates Nearby</h4>
          <ul className="space-y-1.5">
            {extra.data.duplicates.slice(0, 4).map((d) => (
              <li key={d.matched_complaint_id} className="text-sm text-amber-950 flex flex-wrap items-center gap-x-2">
                <button onClick={() => on('focus', { id: d.matched_complaint_id })} className="font-mono font-bold underline">{d.matched_code}</button>
                <span>{Math.round(d.distance_meters)} m away{d.similarity_score !== null && `, photo ${percent(d.similarity_score)} alike`}</span>
                <span className="font-semibold">{percent(d.duplicate_probability)} likely the same</span>
              </li>
            ))}
          </ul>
          {['registered', 'pending_review'].includes(c.status) && (
            <button onClick={() => on('reject', c, `Already reported as ${extra.data.duplicates[0].matched_code}`)} className="text-sm font-bold text-red-800 underline">
              Reject this one as a duplicate
            </button>
          )}
        </div>
      )}

      {c.rating && (
        <p className="text-sm text-gray-700 flex items-center gap-1.5">
          <Star className="h-4 w-4 text-amber-500 fill-amber-400" /> Citizen's rating: <strong>{c.rating}/5</strong>{c.feedback && <> · “{c.feedback}”</>}
        </p>
      )}

      <details className="group">
        <summary className="cursor-pointer text-sm font-bold text-gray-900">Timeline</summary>
        <div className="pt-4">{extra.data ? <Timeline createdAt={c.created_at} history={extra.data.history} /> : <LoadingSpinner />}</div>
      </details>

      <div className="flex flex-wrap items-center justify-end gap-2 pt-3 border-t border-gray-100">
        <Actions c={c} on={on} full />
      </div>
    </Modal>
  );
}

export default function AdminComplaintsPage() {
  const { ask, toast } = useUI();
  const [params, setParams] = useSearchParams();
  const get = (k) => params.get(k) || '';
  const [status, category, severity, search, sort, overdue, focus] = ['status', 'category', 'severity', 'search', 'sort', 'overdue', 'focus'].map(get);
  const page = Math.max(1, Number(get('page')) || 1);
  const [typed, setTyped] = useState(search);
  const [inspected, setInspected] = useState(null);
  const [assigning, setAssigning] = useState(null);
  const [exporting, setExporting] = useState(false);

  const change = (updates) => setParams((prev) => {
    const next = new URLSearchParams(prev);
    if (!('page' in updates) && !('focus' in updates)) next.delete('page');
    Object.entries(updates).forEach(([k, v]) => (v ? next.set(k, v) : next.delete(k)));
    return next;
  }, { replace: true });

  useEffect(() => {
    if (typed === search) return undefined;
    const timer = setTimeout(() => change({ search: typed }), 350);
    return () => clearTimeout(timer);
  }, [typed]);

  const filters = { status, category, severity, search, overdue };
  const query = new URLSearchParams(Object.entries({ ...filters, sort }).filter(([, v]) => v)).toString();
  const { data, loading, error, reload } = useLoad(
    async () => (await api.get(`/api/admin/complaints?limit=${PAGE}&skip=${(page - 1) * PAGE}&${query}`)).data,
    [query, page]
  );
  const items = data?.items || [];
  const total = data?.total || 0;
  const pages = Math.max(1, Math.ceil(total / PAGE));

  const openById = async (id) => {
    try {
      const { data: found } = await api.get(`/api/admin/complaints?limit=1&id=${id}`);
      setInspected(found.items[0] || null);
      if (!found.items[0]) toast('That complaint no longer exists.', 'error');
    } catch (err) {
      toast(errorText(err), 'error');
    }
  };

  // Opened from a notification or from the map
  useEffect(() => {
    if (!focus) return;
    openById(focus);
    change({ focus: '' });
  }, [focus]);

  useEffect(() => {
    window.addEventListener('civix:notification', reload);
    return () => window.removeEventListener('civix:notification', reload);
  }, [reload]);

  const finish = (message, id) => {
    toast(message);
    reload();
    if (inspected?.id === id) openById(id);
  };

  const run = async (c, question, url, body) => {
    const notes = await ask(question);
    if (notes === null) return;
    try {
      const res = await api.post(url, { ...body, notes });
      finish(`${c.complaint_id}: ${res.data.message}`, c.id);
    } catch (err) {
      toast(errorText(err), 'error');
      reload();
    }
  };

  const on = (action, c, preset) => {
    const id = { complaint_id: c.id };
    const review = `/api/admin/complaints/${c.id}/review`;
    switch (action) {
      case 'inspect': return setInspected(c);
      case 'focus': return openById(c.id);
      case 'assign': return setAssigning(c);
      case 'approve': return run(c, { title: `Approve ${c.complaint_id}?`, message: 'It will be ready for a worker. The citizen is notified.', confirm: 'Approve', input: { label: 'Note (optional)' } }, review, { action: 'approve' });
      case 'reject': return run(c, { title: `Reject ${c.complaint_id}?`, message: 'The citizen will see the reason you write.', confirm: 'Reject complaint', danger: true, input: { label: 'Reason', required: true, value: preset, placeholder: 'For example: the photo does not show garbage' } }, review, { action: 'reject' });
      case 'approveClean': return run(c, { title: 'Approve this cleaning?', message: `${c.complaint_id} will be marked as resolved and its map pin turns green.`, confirm: 'Approve cleaning', input: { label: 'Note (optional)' } }, '/api/admin/approve-resolution', id);
      case 'sendBack': return run(c, { title: 'Send back for re-cleaning?', message: `${c.assigned_worker || 'The worker'} will be asked to clean the place again.`, confirm: 'Send back', input: { label: 'What is still missing?', required: true, placeholder: 'For example: bags behind the wall are still there' } }, '/api/admin/send-back', id);
      case 'reopen': return run(c, { title: `Reopen ${c.complaint_id}?`, confirm: 'Reopen', input: { label: 'Reason (optional)' } }, '/api/admin/reopen', id);
      default: return undefined;
    }
  };

  const exportCsv = async () => {
    setExporting(true);
    try {
      const res = await api.get(`/api/admin/complaints/export?${query}`, { responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      const a = Object.assign(document.createElement('a'), { href: url, download: `civix-complaints-${new Date().toISOString().slice(0, 10)}.csv` });
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch {
      toast('The file could not be created.', 'error');
    } finally {
      setExporting(false);
    }
  };

  const filtered = Object.values(filters).some(Boolean);

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-black text-gray-900 tracking-tight">Municipal Complaint Queue</h2>
          <p className="text-sm text-gray-600 mt-0.5">Review reports, send workers, and approve finished cleanups.</p>
        </div>
        <button onClick={exportCsv} disabled={exporting || !total} className="self-start sm:self-auto shrink-0 px-4 py-2 bg-slate-900 hover:bg-slate-700 text-white rounded-xl text-sm font-bold flex items-center gap-2 transition-colors disabled:opacity-50">
          <Download className="h-4 w-4" /> {exporting ? 'Preparing…' : 'Export CSV'}
        </button>
      </div>

      {/* Filter Toolbar */}
      <div className="bg-white p-4 rounded-2xl border border-gray-200 shadow-sm flex flex-wrap gap-2.5 items-center">
        <div className="relative w-full lg:w-64">
          <Search className="h-4 w-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
          <input type="search" value={typed} onChange={(e) => setTyped(e.target.value)} aria-label="Search complaints" placeholder="Search ID, title or address"
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-gray-300 text-xs" />
        </div>
        <select aria-label="Status" value={status} onChange={(e) => change({ status: e.target.value })} className={SELECT}>
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)}
        </select>
        <select aria-label="Category" value={category} onChange={(e) => change({ category: e.target.value })} className={SELECT}>
          <option value="">All categories</option>
          {CATEGORIES.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
        </select>
        <select aria-label="Severity" value={severity} onChange={(e) => change({ severity: e.target.value })} className={SELECT}>
          <option value="">All severities</option>
          {SEVERITIES.map((s) => <option key={s} value={s}>{s[0].toUpperCase() + s.slice(1)}</option>)}
        </select>
        <select aria-label="Order" value={sort} onChange={(e) => change({ sort: e.target.value })} className={SELECT}>
          <option value="">Newest first</option>
          <option value="oldest">Oldest first</option>
          <option value="severity">Most severe first</option>
        </select>
        <label className={`${SELECT} flex items-center gap-2 cursor-pointer`}>
          <input type="checkbox" checked={!!overdue} onChange={(e) => change({ overdue: e.target.checked ? 'true' : '' })} className="accent-red-600" />
          Overdue only
        </label>
        {filtered && (
          <button onClick={() => { setTyped(''); setParams({}, { replace: true }); }} className="text-xs font-bold text-emerald-800 hover:underline px-1">Clear filters</button>
        )}
        <span className="text-xs font-semibold text-gray-600 lg:ml-auto tabular-nums">{total} {filtered ? 'found' : 'in total'}</span>
      </div>

      {error ? <LoadError message={error} onRetry={reload} /> : loading && !data ? (
        <LoadingSpinner size="lg" className="py-24" />
      ) : items.length === 0 ? (
        <EmptyState title={filtered ? 'No complaints match these filters' : 'No complaints yet'} />
      ) : (
        <div className={loading ? 'opacity-60 transition-opacity' : 'transition-opacity'}>
          {/* Cards on phones */}
          <div className="lg:hidden space-y-3">
            {items.map((c) => (
              <div key={c.id} className="bg-white p-4 rounded-2xl border border-gray-200 shadow-sm space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-bold text-slate-900">{c.complaint_id}</span>
                  <StatusBadge status={c.status} />
                  <SeverityBadge severity={c.severity} />
                  <Deadline at={c.deadline_at} status={c.status} />
                </div>
                <div>
                  <p className="font-bold text-gray-900 text-sm">{c.title}</p>
                  <p className="text-xs text-gray-600 mt-0.5">{c.address} · {formatDate(c.created_at)}</p>
                  {c.assigned_worker && <p className="text-xs text-gray-700 mt-1 flex items-center gap-1"><Truck className="h-3.5 w-3.5 text-emerald-600" /> {c.assigned_worker}</p>}
                </div>
                <div className="flex flex-wrap gap-2"><Actions c={c} on={on} /></div>
              </div>
            ))}
          </div>

          {/* Table on computers */}
          <div className="hidden lg:block bg-white rounded-3xl border border-gray-200/80 shadow-sm overflow-x-auto">
            <table className="w-full text-left text-xs divide-y divide-gray-100">
              <thead className="bg-slate-50 text-gray-600 font-semibold">
                <tr>
                  <th className="px-4 py-3">Complaint</th>
                  <th className="px-3 py-3">Details</th>
                  <th className="px-3 py-3">Severity</th>
                  <th className="px-3 py-3">Status</th>
                  <th className="px-3 py-3">Worker</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {items.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 whitespace-nowrap">
                      <p className="font-mono font-bold text-slate-900">{c.complaint_id}</p>
                      <p className="text-gray-500 mt-0.5">{formatDate(c.created_at)}</p>
                    </td>
                    <td className="px-3 py-3 w-full max-w-0">
                      <p className="font-bold text-gray-900 line-clamp-2">{c.title}</p>
                      <p className="text-gray-600 truncate flex items-center gap-1 mt-0.5">
                        <MapPin className="h-3 w-3 shrink-0" /><span className="truncate">{c.address || 'On the map'}</span>
                      </p>
                      <p className="text-gray-600 capitalize mt-0.5">{c.waste_category}</p>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      <SeverityBadge severity={c.severity} />
                      {c.ai_confidence > 0 && <p className="text-gray-600 mt-1">AI {percent(c.ai_confidence)} sure</p>}
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      <StatusBadge status={c.status} />
                      <p className="mt-1"><Deadline at={c.deadline_at} status={c.status} /></p>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap text-gray-800">
                      {c.assigned_worker || <span className="text-gray-500">Unassigned</span>}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex justify-end gap-1.5"><Actions c={c} on={on} /></div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {pages > 1 && (
            <nav aria-label="Pages" className="flex items-center justify-center gap-3 pt-4 text-sm">
              <button disabled={page <= 1} onClick={() => change({ page: String(page - 1) })} aria-label="Previous page" className="p-2 rounded-xl border border-gray-300 bg-white disabled:opacity-40">
                <ChevronLeft className="h-4 w-4" />
              </button>
              <span className="text-gray-700 tabular-nums">Page {page} of {pages}</span>
              <button disabled={page >= pages} onClick={() => change({ page: String(page + 1) })} aria-label="Next page" className="p-2 rounded-xl border border-gray-300 bg-white disabled:opacity-40">
                <ChevronRight className="h-4 w-4" />
              </button>
            </nav>
          )}
        </div>
      )}

      {inspected && <InspectDialog key={inspected.id} c={inspected} on={on} onClose={() => setInspected(null)} />}
      {assigning && (
        <AssignDialog complaint={assigning} onClose={() => setAssigning(null)} onDone={(name) => {
          const c = assigning;
          setAssigning(null);
          finish(`${c.complaint_id} was assigned to ${name}.`, c.id);
        }} />
      )}
    </div>
  );
}
