import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import api, { errorText } from '../../services/api';
import { useLoad } from '../../lib/useLoad';
import { percent, points } from '../../lib/format';
import { pinColor } from '../../lib/options';
import ComplaintMap from '../../components/ComplaintMap';
import { SeverityBadge, StatusBadge } from '../../components/ComplaintStatusBadge';
import EvidencePhoto from '../../components/EvidencePhoto';
import LoadError from '../../components/LoadError';
import LoadingSpinner from '../../components/LoadingSpinner';
import Timeline from '../../components/Timeline';
import { ArrowRight, Check, Cpu, Lightbulb, RotateCcw, Shield, Sparkles, Truck, User } from 'lucide-react';

const CODE = 'CVX-DEMO-00001';
const ROLES = {
  citizen: { label: 'Citizen', icon: User, bar: 'bg-emerald-600' },
  admin: { label: 'Administrator', icon: Shield, bar: 'bg-slate-900' },
  worker: { label: 'Cleaning worker', icon: Truck, bar: 'bg-emerald-800' },
};
const STEPS = [
  { role: 'citizen', short: 'Report', title: 'A citizen reports garbage', why: 'Two YOLOv8 models look at the photo. They mark each piece of garbage, and the share of the photo it covers sets the severity.' },
  { role: 'admin', short: 'Assign', title: 'An admin chooses a worker', why: 'Each worker gets a score from four things: distance to the place, open tasks, how often their work was approved before, and how urgent the complaint is.' },
  { role: 'worker', short: 'Clean', title: 'The worker cleans and sends a photo', why: 'The AI compares the photo before and after. A cleaning passes when at least 70% of the garbage is gone. Try both photos to see the difference.' },
  { role: 'admin', short: 'Approve', title: 'The admin makes the final decision', why: 'The AI only advises. An admin approves the cleaning or sends the worker back, so a wrong AI result can never close a complaint.' },
  { role: 'citizen', short: 'Done', title: 'The citizen sees the result', why: 'The map pin turns green, the deadline clock stops, and the citizen can rate the cleaning or reopen the complaint.' },
];
const BTN = 'px-5 py-2.5 rounded-xl text-sm font-bold flex items-center justify-center gap-2 transition-colors disabled:opacity-50';
const PRIMARY = `${BTN} bg-emerald-600 hover:bg-emerald-700 text-white shadow-sm`;
const START = { step: 0, scene: null, ai: null, workers: null, worker: null, choice: null, result: null, status: null, history: [], createdAt: null };

const VERDICT = {
  passed: ['Passed', 'bg-emerald-50 border-emerald-200'],
  failed: ['Garbage is still visible', 'bg-red-50 border-red-200'],
};
const verdict = (s) => VERDICT[s] || ['Not sure, the admin should check', 'bg-amber-50 border-amber-200'];

function Working({ children }) {
  return (
    <p role="status" className="flex items-center gap-2 text-sm text-blue-900 bg-blue-50 border border-blue-200 rounded-xl p-3">
      <Cpu className="h-4 w-4 animate-pulse shrink-0" /> {children}
    </p>
  );
}

export default function GuidedDemo() {
  const { data: scenes, loading, error: loadError, reload } = useLoad(async () => (await api.get('/api/demo/scenes')).data);
  const [d, setD] = useState(START);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const top = useRef(null);
  const run = useRef(0); // answers from before a restart are ignored

  useEffect(() => {
    if (d.step > 0) top.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }, [d.step]);

  if (loading && !scenes) return <LoadingSpinner size="lg" className="py-24" />;
  if (loadError) return <LoadError message={loadError} onRetry={reload} />;

  const patch = (change) => setD((s) => ({ ...s, ...change }));
  const log = (from, to, notes, by) => ({ old_status: from, new_status: to, notes, by, changed_at: new Date().toISOString() });
  const call = async (url, body, done) => {
    const id = run.current;
    setBusy(true);
    setError('');
    try {
      const res = await api.post(url, body);
      if (id === run.current) done(res.data);
    } catch (err) {
      if (id === run.current) setError(errorText(err));
    } finally {
      if (id === run.current) setBusy(false);
    }
  };
  const restart = () => {
    run.current += 1;
    setBusy(false);
    setError('');
    setD(START);
    top.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  const scene = scenes.find((s) => s.id === d.scene);
  const step = STEPS[d.step];
  const role = ROLES[step.role];
  const RoleIcon = role.icon;

  const choosePhoto = (id) => {
    patch({ scene: id, ai: null });
    call('/api/demo/detect', { scene: id }, (ai) => patch({ ai }));
  };
  const submitReport = () => {
    patch({ step: 1, status: 'registered', createdAt: new Date().toISOString() });
    call('/api/demo/workers', { scene: d.scene, severity: d.ai.severity_estimate }, (workers) => patch({ workers, worker: workers[0].worker_id }));
  };
  const loadWorkers = () => call('/api/demo/workers', { scene: d.scene, severity: d.ai.severity_estimate }, (workers) => patch({ workers, worker: workers[0].worker_id }));
  const workerName = d.workers?.find((w) => w.worker_id === d.worker)?.full_name;
  const assign = () => patch({ step: 2, status: 'assigned', history: [log('registered', 'assigned', `Assigned to ${workerName}`, 'Administrator')] });
  const sendPhoto = (cleaned) => {
    patch({ choice: cleaned, result: null });
    call('/api/demo/verify', { scene: d.scene, cleaned }, (result) => patch({ result }));
  };
  const toAdmin = () => setD((s) => ({
    ...s, step: 3, status: 'verification_pending',
    history: [...s.history, ...(s.status === 'assigned' ? [log('assigned', 'in_progress', 'Cleaning started', workerName)] : []),
      log('in_progress', 'verification_pending', `Photo submitted. AI check: ${verdict(s.result.verification_status)[0].toLowerCase()}`, workerName)],
  }));
  const sendBack = () => setD((s) => ({ ...s, step: 2, status: 'in_progress', choice: null, result: null, history: [...s.history, log('verification_pending', 'in_progress', 'Please clean again', 'Administrator')] }));
  const approve = () => setD((s) => ({ ...s, step: 4, status: 'resolved', history: [...s.history, log('verification_pending', 'resolved', 'Cleaning approved', 'Administrator')] }));

  const [verdictText, verdictStyle] = verdict(d.result?.verification_status);
  const afterPhoto = d.choice === null ? null : d.choice ? scene?.after : scene?.before;

  return (
    <div ref={top} className="scroll-mt-24 space-y-5">
      {/* Progress */}
      <ol className="grid grid-cols-5 gap-1.5 sm:gap-3">
        {STEPS.map((s, i) => (
          <li key={s.short} aria-current={i === d.step ? 'step' : undefined}>
            <span className={`block h-1.5 rounded-full ${i <= d.step ? 'bg-emerald-600' : 'bg-slate-300'}`} />
            <span className={`mt-1.5 flex items-center gap-1 text-xs sm:text-sm font-semibold ${i === d.step ? 'text-slate-950' : i < d.step ? 'text-emerald-800' : 'text-slate-600'}`}>
              {i < d.step && <Check className="h-3.5 w-3.5 shrink-0" />}{s.short}
            </span>
          </li>
        ))}
      </ol>

      <div className="grid lg:grid-cols-[minmax(0,1fr)_340px] gap-5 items-start">
        <section className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
          <div className={`${role.bar} text-white px-5 sm:px-7 py-4 flex items-center gap-3`}>
            <RoleIcon className="h-5 w-5 shrink-0" />
            <div>
              <p className="text-xs text-white/85">You are now the {role.label.toLowerCase()}</p>
              <h2 className="text-lg sm:text-xl font-black">{step.title}</h2>
            </div>
          </div>

          <div className="p-5 sm:p-7 space-y-5">
            {error && (
              <div role="alert" className="text-sm text-red-800 bg-red-50 border border-red-200 rounded-xl p-3 flex flex-wrap items-center justify-between gap-2">
                {error}
                <button
                  onClick={() => (d.step === 0 ? choosePhoto(d.scene) : d.step === 1 ? loadWorkers() : sendPhoto(d.choice))}
                  className="font-bold underline"
                >
                  Try again
                </button>
              </div>
            )}

            {d.step === 0 && (
              <>
                <p className="text-sm text-gray-700">Choose a photo to report. The AI checks it on the server right now.</p>
                <div className="grid sm:grid-cols-2 gap-4">
                  {scenes.map((s) => (
                    <div key={s.id} className={`rounded-2xl border-2 p-2 ${d.scene === s.id ? 'border-emerald-600' : 'border-transparent'}`}>
                      <EvidencePhoto src={s.before} alt={s.title} className="h-60" boxes={d.scene === s.id ? d.ai?.bounding_boxes : []} />
                      <button onClick={() => choosePhoto(s.id)} disabled={busy} aria-pressed={d.scene === s.id}
                        className={`mt-2 w-full ${BTN} ${d.scene === s.id ? 'bg-emerald-50 text-emerald-900' : 'bg-slate-100 hover:bg-slate-200 text-slate-900'}`}>
                        {d.scene === s.id ? 'Chosen' : 'Report this'}
                      </button>
                    </div>
                  ))}
                </div>
                {busy && <Working>The AI is checking the photo. This can take up to a minute on a free server.</Working>}
                {d.ai && (
                  <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 space-y-3">
                    <p className="font-bold text-gray-900 flex items-center gap-2"><Sparkles className="h-4 w-4 text-emerald-600" /> Garbage found</p>
                    <dl className="grid grid-cols-3 gap-2 text-sm">
                      <div><dt className="text-xs text-gray-600">Type</dt><dd className="font-bold capitalize">{d.ai.waste_classes.join(', ')}</dd></div>
                      <div><dt className="text-xs text-gray-600">Confidence</dt><dd className="font-bold">{percent(d.ai.confidence_score)}</dd></div>
                      <div><dt className="text-xs text-gray-600">Covers</dt><dd className="font-bold">{points(d.ai.coverage_percentage)} of the photo</dd></div>
                    </dl>
                    <button onClick={submitReport} className={PRIMARY}>Submit the report <ArrowRight className="h-4 w-4" /></button>
                  </div>
                )}
              </>
            )}

            {d.step === 1 && (
              <>
                {busy && <Working>Scoring the workers…</Working>}
                {d.workers && (
                  <>
                    <div className="space-y-2" role="radiogroup" aria-label="Worker">
                      {d.workers.map((w, i) => (
                        <label key={w.worker_id} className={`p-4 rounded-2xl border cursor-pointer flex items-center justify-between gap-3 focus-within:ring-2 focus-within:ring-emerald-500 ${d.worker === w.worker_id ? 'border-emerald-600 bg-emerald-50/60' : 'border-gray-200 hover:border-gray-400'}`}>
                          <input type="radio" name="demo-worker" className="sr-only" checked={d.worker === w.worker_id} onChange={() => patch({ worker: w.worker_id })} />
                          <span>
                            <span className="flex flex-wrap items-center gap-2 font-bold text-gray-900 text-sm">
                              {w.full_name}{i === 0 && <span className="text-[11px] bg-emerald-700 text-white px-2 py-0.5 rounded-full">Best match</span>}
                            </span>
                            <span className="block text-xs text-gray-600 mt-0.5">{w.distance_km} km away · {w.active_tasks} open tasks · {percent(w.success_rate)} approved first time</span>
                          </span>
                          <span className="font-bold text-emerald-800 text-sm shrink-0">{Math.round(w.score)} pts</span>
                        </label>
                      ))}
                    </div>
                    <button onClick={assign} className={PRIMARY}>Assign {workerName} <ArrowRight className="h-4 w-4" /></button>
                  </>
                )}
              </>
            )}

            {d.step === 2 && (
              <>
                <p className="text-sm text-gray-700">Which photo does the worker send? Try the dirty one to see if the AI notices.</p>
                <div className="grid sm:grid-cols-2 gap-4">
                  {[[false, scene.before, 'Not cleaned'], [true, scene.after, 'Cleaned']].map(([cleaned, src, text]) => (
                    <div key={text} className={`rounded-2xl border-2 p-2 ${d.choice === cleaned ? 'border-emerald-600' : 'border-transparent'}`}>
                      <EvidencePhoto src={src} alt={text} className="h-60" />
                      <button onClick={() => sendPhoto(cleaned)} disabled={busy} aria-pressed={d.choice === cleaned}
                        className={`mt-2 w-full ${BTN} ${d.choice === cleaned ? 'bg-emerald-50 text-emerald-900' : 'bg-slate-100 hover:bg-slate-200 text-slate-900'}`}>
                        Send: {text.toLowerCase()}
                      </button>
                    </div>
                  ))}
                </div>
                {busy && <Working>The AI is comparing both photos. This can take up to a minute on a free server.</Working>}
                {d.result && (
                  <div className={`border rounded-2xl p-4 space-y-3 ${verdictStyle}`}>
                    <p className="font-bold text-gray-900 flex items-center gap-2"><Sparkles className="h-4 w-4" /> AI check: {verdictText}</p>
                    <p className="text-sm text-gray-800">
                      Garbage in the photo: <strong>{points(d.result.before_coverage)}</strong> before, <strong>{points(d.result.after_coverage)}</strong> after.
                    </p>
                    <button onClick={toAdmin} className={PRIMARY}>Send to the admin <ArrowRight className="h-4 w-4" /></button>
                  </div>
                )}
              </>
            )}

            {d.step === 3 && (
              <>
                <div className="grid sm:grid-cols-2 gap-4">
                  <div><p className="text-xs font-bold text-red-800 mb-1.5">Before</p><EvidencePhoto src={scene.before} alt="Before cleaning" boxes={d.ai.bounding_boxes} className="h-60" /></div>
                  <div><p className="text-xs font-bold text-emerald-800 mb-1.5">After</p><EvidencePhoto src={afterPhoto} alt="After cleaning" className="h-60" /></div>
                </div>
                <p className={`text-sm text-gray-800 border rounded-xl p-3 ${verdictStyle}`}><strong>AI check: {verdictText}.</strong> {points(d.result.improvement_score, 0)} less garbage.</p>
                <div className="flex flex-wrap gap-3">
                  <button onClick={approve} disabled={!d.choice} className={PRIMARY}><Check className="h-4 w-4" /> Approve cleaning</button>
                  <button onClick={sendBack} className={`${BTN} bg-amber-100 hover:bg-amber-200 text-amber-950`}><RotateCcw className="h-4 w-4" /> Send back</button>
                </div>
                {!d.choice && <p className="text-sm text-gray-700">The garbage is still there, so send the worker back to clean it.</p>}
              </>
            )}

            {d.step === 4 && (
              <>
                <div className="grid sm:grid-cols-2 gap-4">
                  <div><p className="text-xs font-bold text-red-800 mb-1.5">Before</p><EvidencePhoto src={scene.before} alt="Before cleaning" boxes={d.ai.bounding_boxes} className="h-60" /></div>
                  <div><p className="text-xs font-bold text-emerald-800 mb-1.5">After</p><EvidencePhoto src={scene.after} alt="After cleaning" className="h-60" /></div>
                </div>
                <p className="text-sm text-gray-800 bg-emerald-50 border border-emerald-200 rounded-xl p-3">
                  <strong>The complaint is resolved.</strong> You have seen the full journey. The real portals do the same with live data.
                </p>
                <div className="flex flex-wrap gap-3">
                  <Link to="/login" className={PRIMARY}>Open the real portals <ArrowRight className="h-4 w-4" /></Link>
                  <Link to="/demo?tab=test" className={`${BTN} bg-slate-900 hover:bg-slate-700 text-white`}>Run the mock test</Link>
                  <button onClick={restart} className={`${BTN} bg-slate-100 hover:bg-slate-200 text-slate-900`}><RotateCcw className="h-4 w-4" /> Start again</button>
                </div>
              </>
            )}
          </div>
        </section>

        <aside className="space-y-5">
          <div className="bg-slate-900 text-slate-200 rounded-3xl p-5">
            <h3 className="font-bold text-white flex items-center gap-2"><Lightbulb className="h-4 w-4 text-emerald-400" /> How it works</h3>
            <p className="text-sm leading-relaxed mt-2">{step.why}</p>
          </div>

          {d.status && (
            <div className="bg-white rounded-3xl border border-slate-200 shadow-sm p-5 space-y-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-sm font-bold">{CODE}</span>
                  <StatusBadge status={d.status} /><SeverityBadge severity={d.ai.severity_estimate} />
                </div>
                <p className="font-bold text-gray-900 text-sm mt-2">{scene.title}</p>
                <p className="text-xs text-gray-600">{scene.address}</p>
              </div>
              <ComplaintMap legend={false} height="170px" complaints={[{ id: CODE, complaint_id: CODE, title: scene.title, address: scene.address, status: d.status, severity: d.ai.severity_estimate, lat: scene.latitude, lon: scene.longitude, color: pinColor(d.status) }]} />
              <Timeline createdAt={d.createdAt} history={d.history} />
            </div>
          )}
          {d.step > 0 && d.step < 4 && (
            <button onClick={restart} className="text-sm font-bold text-slate-700 hover:text-slate-950 flex items-center gap-1.5"><RotateCcw className="h-4 w-4" /> Start again</button>
          )}
        </aside>
      </div>
    </div>
  );
}
