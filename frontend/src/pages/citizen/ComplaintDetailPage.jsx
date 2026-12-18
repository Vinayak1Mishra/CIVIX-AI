import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import api, { errorText } from '../../services/api';
import { shrinkPhoto } from '../../lib/shrinkPhoto';
import { useUI } from '../../context/UIContext';
import { useLoad } from '../../lib/useLoad';
import { formatDateTime, points } from '../../lib/format';
import { pinColor } from '../../lib/options';
import { latestPhoto } from '../../lib/photos';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import ComplaintMap from '../../components/ComplaintMap';
import Deadline from '../../components/Deadline';
import EvidencePhoto from '../../components/EvidencePhoto';
import LoadError from '../../components/LoadError';
import LoadingSpinner from '../../components/LoadingSpinner';
import Modal from '../../components/Modal';
import Timeline from '../../components/Timeline';
import {
  ArrowLeft,
  CheckCircle,
  History,
  Sparkles,
  MapPin,
  Calendar,
  Star,
  RefreshCcw,
  Truck,
  XCircle,
  Image as ImageIcon
} from 'lucide-react';

const STEPS = [
  { key: 'registered', label: 'Reported' },
  { key: 'assigned', label: 'Assigned' },
  { key: 'in_progress', label: 'Cleaning' },
  { key: 'verification_pending', label: 'Verifying' },
  { key: 'resolved', label: 'Resolved' },
];
const STEP_OF = { registered: 0, pending_review: 0, reopened: 0, assigned: 1, in_progress: 2, verification_pending: 3, resolved: 4 };

function ReopenDialog({ id, onClose, onDone }) {
  const [reason, setReason] = useState('');
  const [photo, setPhoto] = useState(null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');

  const submit = async (e) => {
    e.preventDefault();
    setSending(true);
    setError('');
    try {
      const form = new FormData();
      form.append('reason', reason);
      if (photo) form.append('image', await shrinkPhoto(photo));
      await api.post(`/api/complaints/${id}/reopen`, form);
      onDone();
    } catch (err) {
      setError(errorText(err));
      setSending(false);
    }
  };

  return (
    <Modal title="Request reopen" onClose={onClose} size="max-w-md">
      <form onSubmit={submit} className="space-y-4">
        {error && <p role="alert" className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-xl p-3">{error}</p>}
        <label className="block text-xs font-semibold text-gray-700">
          What is still wrong?
          <textarea required minLength={5} maxLength={1000} rows={3} autoFocus value={reason} onChange={(e) => setReason(e.target.value)}
            placeholder="For example: half of the garbage is still behind the wall"
            className="mt-1 w-full px-3.5 py-2 rounded-xl border border-gray-300 text-sm font-normal" />
        </label>
        <label className="block text-xs font-semibold text-gray-700">
          New photo (optional, helps the team)
          <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setPhoto(e.target.files[0] || null)}
            className="mt-1 block w-full text-sm font-normal text-gray-700 file:mr-3 file:px-3 file:py-2 file:rounded-lg file:border-0 file:bg-emerald-50 file:text-emerald-800 file:font-bold" />
        </label>
        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-bold rounded-xl">Cancel</button>
          <button type="submit" disabled={sending} className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white text-sm font-bold rounded-xl disabled:opacity-50">
            {sending ? 'Sending…' : 'Reopen complaint'}
          </button>
        </div>
      </form>
    </Modal>
  );
}

function FeedbackForm({ id, existing, onSaved }) {
  const { toast } = useUI();
  const [rating, setRating] = useState(existing?.rating || 0);
  const [message, setMessage] = useState(existing?.message || '');
  const [clean, setClean] = useState(existing?.cleanliness_confirmed ?? true);
  const [saving, setSaving] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.post(`/api/complaints/${id}/feedback`, { rating, message, cleanliness_confirmed: clean, reopen_requested: false });
      toast('Thank you, your rating was saved.');
      onSaved();
    } catch (err) {
      toast(errorText(err), 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-3">
      <div className="flex items-center gap-2">
        <span className="text-sm text-gray-700">Your rating</span>
        <div className="flex" role="radiogroup" aria-label="Rating">
          {[1, 2, 3, 4, 5].map((star) => (
            <button type="button" key={star} role="radio" aria-checked={star === rating} aria-label={`${star} star${star > 1 ? 's' : ''}`}
              onClick={() => setRating(star)} className="p-1 text-amber-500 hover:scale-110 transition-transform rounded">
              <Star className={`h-6 w-6 ${star <= rating ? 'fill-amber-400' : ''}`} />
            </button>
          ))}
        </div>
      </div>
      <textarea rows={2} maxLength={1000} value={message} onChange={(e) => setMessage(e.target.value)} aria-label="Comment"
        placeholder="How does the place look now?" className="w-full px-3.5 py-2 rounded-xl border border-gray-300 text-sm" />
      <div className="flex flex-wrap items-center justify-between gap-3">
        <label className="flex items-center gap-2 text-sm text-gray-700 cursor-pointer">
          <input type="checkbox" checked={clean} onChange={(e) => setClean(e.target.checked)} className="h-4 w-4 accent-emerald-600" />
          The area is clean now
        </label>
        <button type="submit" disabled={saving || !rating} className="px-5 py-2 bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded-xl text-sm disabled:opacity-50">
          {existing ? 'Update rating' : 'Submit rating'}
        </button>
      </div>
    </form>
  );
}

export default function ComplaintDetailPage() {
  const { id } = useParams();
  const { toast } = useUI();
  const [reopening, setReopening] = useState(false);
  const { data: complaint, loading, error, reload } = useLoad(async () => (await api.get(`/api/complaints/${id}`)).data, [id]);

  // Refresh by itself when a live notification about this complaint arrives
  useEffect(() => {
    const onNote = (e) => e.detail.complaint_id === complaint?.id && reload();
    window.addEventListener('civix:notification', onNote);
    return () => window.removeEventListener('civix:notification', onNote);
  }, [complaint?.id, reload]);

  if (loading && !complaint) return <LoadingSpinner size="lg" className="py-24" />;
  if (error && !complaint) return <LoadError message={error} onRetry={reload} />;

  const ai = complaint.ai_analysis;
  const review = ai && ai.validation_status !== 'valid';
  const v = complaint.verification;
  const stepIdx = STEP_OF[complaint.status] ?? -1;
  const before = latestPhoto(complaint, 'original');
  const after = latestPhoto(complaint, 'after_cleaning');
  const reopened = latestPhoto(complaint, 'reopen_evidence');
  const rejection = complaint.status === 'rejected' && complaint.history.filter((h) => h.new_status === 'rejected').pop();

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <Link to="/citizen/complaints" className="inline-flex items-center gap-1.5 text-sm font-bold text-gray-600 hover:text-emerald-700 transition-colors">
        <ArrowLeft className="h-4 w-4" />
        <span>Back to My Complaints</span>
      </Link>

      {/* Header Info Banner */}
      <div className="bg-white p-5 sm:p-8 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-base font-bold text-slate-900 bg-slate-100 px-3 py-1 rounded-lg">{complaint.complaint_id}</span>
              <StatusBadge status={complaint.status} />
              <SeverityBadge severity={complaint.severity} />
            </div>
            <h1 className="text-xl sm:text-2xl font-black text-gray-900 tracking-tight mt-3">{complaint.title}</h1>
          </div>
          <div className="text-xs text-gray-600 space-y-1.5 sm:text-right shrink-0 sm:max-w-[220px]">
            <p className="flex items-center gap-1 sm:justify-end"><Calendar className="h-3.5 w-3.5 shrink-0" /> {formatDateTime(complaint.created_at)}</p>
            <p className="flex items-center gap-1 sm:justify-end"><MapPin className="h-3.5 w-3.5 shrink-0" /> {complaint.address || 'Marked on the map'}</p>
            {complaint.assigned_worker && stepIdx >= 1 && (
              <p className="flex items-center gap-1 sm:justify-end"><Truck className="h-3.5 w-3.5 shrink-0" /> {complaint.assigned_worker}</p>
            )}
            <p className="sm:flex sm:justify-end"><Deadline at={complaint.sla?.deadline_at} status={complaint.status} /></p>
          </div>
        </div>

        {/* Progress Stepper */}
        <div className="pt-4 border-t border-gray-100">
          {stepIdx < 0 ? (
            <div className="flex items-start gap-3 bg-gray-50 border border-gray-200 rounded-2xl p-4">
              <XCircle className="h-5 w-5 text-gray-600 shrink-0 mt-0.5" />
              <div className="text-sm">
                <p className="font-bold text-gray-900">This complaint was rejected</p>
                <p className="text-gray-600">{rejection?.notes || 'The administrator did not leave a reason.'}</p>
              </div>
            </div>
          ) : (
            <>
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4">Resolution Lifecycle</p>
              <ol className="grid grid-cols-5 relative">
                <div className="absolute top-4 left-[10%] right-[10%] h-0.5 bg-gray-200" aria-hidden="true">
                  <div className="h-full bg-emerald-600 transition-all duration-500" style={{ width: `${(stepIdx / (STEPS.length - 1)) * 100}%` }} />
                </div>
                {STEPS.map((st, i) => (
                  <li key={st.key} aria-current={i === stepIdx ? 'step' : undefined} className="flex flex-col items-center relative">
                    <span className={`h-8 w-8 rounded-full flex items-center justify-center font-bold text-xs ${i <= stepIdx ? 'bg-emerald-600 text-white shadow-md' : 'bg-white border-2 border-gray-300 text-gray-500'}`}>
                      {i < stepIdx || complaint.status === 'resolved' ? <CheckCircle className="h-4 w-4" /> : i + 1}
                    </span>
                    <span className={`text-xs mt-1.5 font-semibold text-center ${i <= stepIdx ? 'text-emerald-900' : 'text-gray-500'}`}>{st.label}</span>
                  </li>
                ))}
              </ol>
            </>
          )}
        </div>
      </div>

      {/* Photos */}
      <div className="bg-white p-5 sm:p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <h3 className="font-bold text-gray-900 text-base flex items-center gap-2">
          <ImageIcon className="h-4 w-4 text-emerald-600" />
          Before and After
        </h3>
        <div className={`grid grid-cols-1 gap-4 ${reopened ? 'sm:grid-cols-3' : 'sm:grid-cols-2'}`}>
          <div className="space-y-1.5">
            <p className="text-xs font-bold text-red-800">Your photo</p>
            <EvidencePhoto src={before?.file_path} alt="Garbage you reported" boxes={ai?.bounding_boxes || []} empty="Sample record without a photo" />
          </div>
          <div className="space-y-1.5">
            <p className="text-xs font-bold text-emerald-800">After cleaning</p>
            <EvidencePhoto src={after?.file_path} alt="The place after cleaning" empty={stepIdx >= 3 ? 'Sample record without a photo' : 'The worker adds this photo after cleaning'} />
          </div>
          {reopened && (
            <div className="space-y-1.5">
              <p className="text-xs font-bold text-purple-800">When you reopened it</p>
              <EvidencePhoto src={reopened.file_path} alt="Garbage seen again" />
            </div>
          )}
        </div>
        {v && v.improvement_score !== null && (
          <p className="text-sm text-gray-700 bg-slate-50 border border-slate-200 rounded-xl p-3">
            The AI measured <strong>{points(v.improvement_score, 0)}</strong> less garbage in the new photo
            ({points(v.before_garbage_area)} of the picture before, {points(v.after_garbage_area)} after).
            {complaint.status === 'resolved' ? ' An administrator approved the cleaning.' : ' An administrator makes the final decision.'}
          </p>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-start">
        <div className="space-y-6">
          <div className="bg-white p-5 sm:p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-3">
            <h3 className="font-bold text-gray-900 text-base">Report Details</h3>
            <p className="text-sm text-gray-700 leading-relaxed whitespace-pre-wrap break-words">{complaint.description}</p>
            <p className="text-sm text-gray-600">Waste category: <strong className="capitalize text-gray-900">{complaint.waste_category}</strong></p>
            <ComplaintMap legend={false} height="200px" complaints={[{ ...complaint, lat: complaint.latitude, lon: complaint.longitude, color: pinColor(complaint.status) }]} />
          </div>

          <div className={`p-5 sm:p-6 rounded-3xl border shadow-sm space-y-3 ${!ai ? 'bg-slate-50 border-slate-200' : review ? 'bg-amber-50/70 border-amber-200' : 'bg-emerald-50/60 border-emerald-200'}`}>
            <h3 className="font-bold text-base flex items-center gap-2 text-gray-900">
              <Sparkles className={`h-4 w-4 ${review ? 'text-amber-600' : 'text-emerald-600'}`} />
              AI Photo Check
            </h3>
            {!ai ? (
              <p className="text-sm text-gray-700">This sample record has no photo, so there is no AI result.</p>
            ) : (
              <>
                <p className="text-sm leading-relaxed text-gray-800">{ai.ai_message}</p>
                <dl className="bg-white/90 p-3 rounded-xl border border-gray-200 text-sm space-y-1.5">
                  {[
                    ['Confidence', ai.confidence_score ? `${Math.round(ai.confidence_score * 100)}%` : '—'],
                    ['Objects found', ai.bounding_boxes?.length ?? 0],
                    ['Photo covered by garbage', points(ai.coverage_percentage)],
                    ['Recognised as', ai.waste_classes?.length ? ai.waste_classes.join(', ') : '—'],
                  ].map(([k, val]) => (
                    <div key={k} className="flex justify-between gap-3">
                      <dt className="text-gray-600">{k}</dt>
                      <dd className="font-semibold text-gray-900 capitalize text-right">{val}</dd>
                    </div>
                  ))}
                </dl>
              </>
            )}
          </div>
        </div>

        <div className="bg-white p-5 sm:p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
          <h3 className="font-bold text-gray-900 text-base flex items-center gap-2">
            <History className="h-4 w-4 text-emerald-600" />
            Timeline
          </h3>
          <Timeline createdAt={complaint.created_at} history={complaint.history} />
        </div>
      </div>

      {/* Feedback & Reopening (for resolved complaints) */}
      {complaint.status === 'resolved' && (
        <div className="bg-white p-5 sm:p-8 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <h3 className="font-bold text-gray-900 text-base">Rate the Cleaning</h3>
            <button onClick={() => setReopening(true)} className="self-start text-sm font-bold text-red-700 hover:text-red-800 bg-red-50 px-3 py-2 rounded-xl border border-red-200 flex items-center gap-1.5 transition-colors">
              <RefreshCcw className="h-4 w-4" />
              <span>Still dirty? Request reopen</span>
            </button>
          </div>
          <FeedbackForm key={complaint.feedback?.created_at || 'new'} id={complaint.id} existing={complaint.feedback} onSaved={reload} />
        </div>
      )}

      {reopening && (
        <ReopenDialog id={complaint.id} onClose={() => setReopening(false)} onDone={() => {
          setReopening(false);
          toast('Your complaint was reopened. The administrator has been notified.');
          reload();
        }} />
      )}
    </div>
  );
}
