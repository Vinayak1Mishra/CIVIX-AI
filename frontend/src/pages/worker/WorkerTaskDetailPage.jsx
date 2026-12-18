import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import api, { errorText } from '../../services/api';
import { shrinkPhoto } from '../../lib/shrinkPhoto';
import { useUI } from '../../context/UIContext';
import { useLoad } from '../../lib/useLoad';
import { points } from '../../lib/format';
import { latestPhoto } from '../../lib/photos';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import Deadline from '../../components/Deadline';
import EvidencePhoto from '../../components/EvidencePhoto';
import LoadError from '../../components/LoadError';
import LoadingSpinner from '../../components/LoadingSpinner';
import Timeline from '../../components/Timeline';
import {
  ArrowLeft,
  Play,
  UploadCloud,
  AlertCircle,
  MapPin,
  ExternalLink,
  Camera,
  MessageSquare,
  Sparkles
} from 'lucide-react';

const VERDICTS = {
  passed: ['Passed', 'bg-emerald-50 border-emerald-200'],
  failed: ['Garbage is still visible', 'bg-red-50 border-red-200'],
  manual_review: ['An administrator will check', 'bg-amber-50 border-amber-200'],
  insufficient_evidence: ['An administrator will check', 'bg-amber-50 border-amber-200'],
};

export default function WorkerTaskDetailPage() {
  const { id } = useParams();
  const { toast } = useUI();
  const { data: task, loading, error: loadError, reload } = useLoad(async () => (await api.get(`/api/complaints/${id}`)).data, [id]);
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [notes, setNotes] = useState('');
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  if (loading && !task) return <LoadingSpinner size="lg" className="py-24" />;
  if (loadError && !task) return <LoadError message={loadError} onRetry={reload} />;

  const start = async () => {
    setBusy('start');
    try {
      await api.post(`/api/worker/tasks/${task.id}/start`);
      toast('Task started. Add a photo when the place is clean.');
      reload();
    } catch (err) {
      toast(errorText(err), 'error');
    } finally {
      setBusy('');
    }
  };

  const choose = async (e) => {
    const chosen = e.target.files[0];
    e.target.value = '';
    if (!chosen) return;
    if (chosen.size > 10 * 1024 * 1024) {
      setError('This photo is larger than 10 MB. Please choose a smaller one.');
      return;
    }
    const photo = await shrinkPhoto(chosen);
    setFile(photo);
    setPreview(URL.createObjectURL(photo));
    setError('');
  };

  const submit = async (e) => {
    e.preventDefault();
    setBusy('upload');
    setError('');
    try {
      const form = new FormData();
      form.append('image', file);
      form.append('notes', notes);
      const res = await api.post(`/api/worker/tasks/${task.id}/upload-proof`, form);
      setResult(res.data);
      setFile(null);
      setPreview(null);
      setNotes('');
      reload();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy('');
    }
  };

  const original = latestPhoto(task, 'reopen_evidence') || latestPhoto(task, 'original');
  const after = latestPhoto(task, 'after_cleaning');
  const submitted = task.status === 'verification_pending';
  const verdict = result || (submitted && task.verification ? {
    verification_status: task.verification.verification_status, improvement_score: task.verification.improvement_score,
    before_coverage: task.verification.before_garbage_area, after_coverage: task.verification.after_garbage_area,
    ai_recommendation: task.verification.ai_recommendation,
  } : null);
  const [verdictText, verdictStyle] = VERDICTS[verdict?.verification_status] || VERDICTS.manual_review;

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      <Link to="/worker/tasks" className="inline-flex items-center gap-1.5 text-sm font-bold text-gray-600 hover:text-emerald-700 transition-colors">
        <ArrowLeft className="h-4 w-4" />
        <span>Back to My Tasks</span>
      </Link>

      {/* Header Card */}
      <div className="bg-white p-5 sm:p-8 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-mono text-base font-bold text-slate-900 bg-slate-100 px-3 py-0.5 rounded-lg">{task.complaint_id}</span>
          <StatusBadge status={task.status} />
          <SeverityBadge severity={task.severity} />
          <Deadline at={task.sla?.deadline_at} status={task.status} />
        </div>
        <h1 className="text-xl sm:text-2xl font-black text-gray-900 tracking-tight">{task.title}</h1>
        <p className="text-sm text-gray-700 leading-relaxed">{task.description}</p>

        {task.assignment_notes && (
          <p className="text-sm text-amber-950 bg-amber-50 border border-amber-200 rounded-xl p-3 flex gap-2">
            <MessageSquare className="h-4 w-4 shrink-0 mt-0.5 text-amber-700" />
            <span><strong>Note from the administrator:</strong> {task.assignment_notes}</span>
          </p>
        )}

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-3 border-t border-gray-100">
          <p className="text-sm text-gray-700">
            {task.address}<br />
            <span className="text-gray-500">Category: <span className="capitalize">{task.waste_category}</span></span>
          </p>
          <a
            href={`https://www.google.com/maps/search/?api=1&query=${task.latitude},${task.longitude}`}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 px-3 py-2 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 text-sm font-bold rounded-xl transition-colors shrink-0 self-start sm:self-auto"
          >
            <MapPin className="h-4 w-4 text-emerald-600" />
            <span>Open in Google Maps</span>
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>

        {task.status === 'assigned' && (
          <button
            onClick={start}
            disabled={!!busy}
            className="w-full py-3 bg-amber-400 hover:bg-amber-500 text-amber-950 font-extrabold rounded-xl shadow-md transition-colors flex items-center justify-center gap-2 text-sm disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            <span>{busy === 'start' ? 'Starting…' : 'Start Cleaning'}</span>
          </button>
        )}
      </div>

      {/* AI result */}
      {verdict && (
        <div className={`p-5 sm:p-6 rounded-3xl border space-y-3 ${verdictStyle}`} role="status">
          <h4 className="font-black text-base flex items-center gap-2 text-gray-900">
            <Sparkles className="h-4 w-4" /> AI check: {verdictText}
          </h4>
          <p className="text-sm text-gray-800">{verdict.ai_recommendation}</p>
          {verdict.improvement_score !== null && verdict.improvement_score !== undefined && (
            <p className="text-sm text-gray-800">
              Garbage in the photo: <strong>{points(verdict.before_coverage)}</strong> before, <strong>{points(verdict.after_coverage)}</strong> after.
            </p>
          )}
          <p className="text-sm text-gray-700">Your photo was sent. The administrator makes the final decision.</p>
        </div>
      )}

      <div className={`grid gap-4 ${after ? 'sm:grid-cols-2' : ''}`}>
        <div className="bg-white p-5 rounded-3xl border border-gray-200/80 shadow-sm space-y-3">
          <h3 className="font-bold text-gray-900 text-sm">Reported Garbage</h3>
          <EvidencePhoto
            src={original?.file_path}
            alt="Garbage reported by the citizen"
            boxes={original?.image_type === 'original' ? task.ai_analysis?.bounding_boxes || [] : []}
            empty="Sample record without a photo"
            className={after ? 'h-56' : 'h-72'}
          />
        </div>
        {after && (
          <div className="bg-white p-5 rounded-3xl border border-gray-200/80 shadow-sm space-y-3">
            <h3 className="font-bold text-gray-900 text-sm">Your Latest Cleaning Photo</h3>
            <EvidencePhoto src={after.file_path} alt="The place after cleaning" />
          </div>
        )}
      </div>

      {/* Upload After-Cleaning Proof Form */}
      {['assigned', 'in_progress', 'verification_pending'].includes(task.status) && (
        <form onSubmit={submit} className="bg-white p-5 sm:p-8 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
          <div className="border-b border-gray-100 pb-3">
            <h3 className="font-black text-gray-900 text-lg">{submitted ? 'Replace the Cleaning Photo' : 'Add the After-Cleaning Photo'}</h3>
            <p className="text-sm text-gray-600 mt-0.5">Stand in the same place as the first photo, so the AI can compare them.</p>
          </div>

          {error && (
            <div role="alert" className="p-3 bg-red-50 text-red-700 text-sm font-semibold rounded-xl flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {!preview ? (
            <label className="relative border-2 border-dashed border-gray-300 hover:border-emerald-500 rounded-2xl p-8 flex flex-col items-center justify-center cursor-pointer bg-slate-50 hover:bg-emerald-50/30 transition-colors text-center focus-within:ring-2 focus-within:ring-emerald-500">
              <Camera className="h-8 w-8 text-gray-500 mb-2" />
              <span className="text-sm font-bold text-gray-800">Take or choose a photo</span>
              <span className="text-xs text-gray-500 mt-1">JPEG, PNG or WebP up to 10 MB</span>
              <input type="file" accept="image/jpeg,image/png,image/webp" onChange={choose} className="sr-only" />
            </label>
          ) : (
            <div className="relative">
              <EvidencePhoto src={preview} alt="Photo to submit" className="h-64" />
              <button type="button" onClick={() => { setFile(null); setPreview(null); }} className="absolute bottom-3 right-3 px-3 py-2 bg-white text-red-700 rounded-xl text-xs font-bold shadow-md">
                Change photo
              </button>
            </div>
          )}

          <input
            type="text"
            value={notes}
            maxLength={500}
            onChange={(e) => setNotes(e.target.value)}
            aria-label="Note for the administrator"
            placeholder="Note for the administrator (optional)"
            className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 text-sm"
          />

          <button
            type="submit"
            disabled={!!busy || !file}
            className="w-full py-3.5 bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold rounded-xl shadow-lg transition-colors flex items-center justify-center gap-2 text-sm disabled:opacity-50"
          >
            <UploadCloud className="h-4 w-4" />
            <span>{busy === 'upload' ? 'Comparing the photos…' : 'Submit for Verification'}</span>
          </button>
        </form>
      )}

      <div className="bg-white p-5 sm:p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <h3 className="font-bold text-gray-900 text-base">Timeline</h3>
        <Timeline createdAt={task.created_at} history={task.history} />
      </div>
    </div>
  );
}
