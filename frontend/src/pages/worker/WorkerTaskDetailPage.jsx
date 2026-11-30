import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import api from '../../services/api';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import LoadingSpinner from '../../components/LoadingSpinner';
import {
  ArrowLeft,
  Play,
  UploadCloud,
  CheckCircle,
  AlertCircle,
  MapPin,
  ExternalLink,
  Camera,
  Sparkles,
  Calendar,
  Check
} from 'lucide-react';

export default function WorkerTaskDetailPage() {
  const { id } = useParams();
  const [task, setTask] = useState(null);
  const [loading, setLoading] = useState(true);

  // Evidence upload state
  const [proofFile, setProofFile] = useState(null);
  const [proofPreview, setProofPreview] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [starting, setStarting] = useState(false);
  const [verificationResult, setVerificationResult] = useState(null);
  const [error, setError] = useState('');

  const fetchTaskDetails = async () => {
    try {
      const res = await api.get(`/api/complaints/${id}`);
      setTask(res.data);
    } catch (err) {
      setError('Failed to fetch complaint task details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTaskDetails();
  }, [id]);

  const handleStartTask = async () => {
    setStarting(true);
    try {
      await api.post(`/api/worker/tasks/${id}/start`);
      fetchTaskDetails();
    } catch (err) {
      alert('Could not start task: ' + (err.response?.data?.detail || err.message));
    } finally {
      setStarting(false);
    }
  };

  const handleProofChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      setProofFile(file);
      setProofPreview(URL.createObjectURL(file));
      setError('');
    }
  };

  const handleSubmitProof = async (e) => {
    e.preventDefault();
    if (!proofFile) {
      setError('Please select an after-cleaning photo.');
      return;
    }

    setUploading(true);
    setError('');

    try {
      const formData = new FormData();
      formData.append('image', proofFile);
      formData.append('notes', 'Field squad cleaning executed');

      const res = await api.post(`/api/worker/tasks/${id}/upload-proof`, formData);
      setVerificationResult(res.data);
      fetchTaskDetails();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to submit evidence.');
    } finally {
      setUploading(false);
    }
  };

  if (loading) return <LoadingSpinner size="lg" className="py-24" />;
  if (!task) return <div className="p-8 text-center text-gray-500">Task record not found.</div>;

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      <Link
        to="/worker/tasks"
        className="inline-flex items-center gap-1.5 text-xs font-bold text-gray-500 hover:text-emerald-700 transition-colors"
      >
        <ArrowLeft className="h-4 w-4" />
        <span>Back to Assigned Tasks</span>
      </Link>

      {/* Header Card */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="font-mono text-base font-black text-slate-900 bg-slate-100 px-3 py-0.5 rounded-lg">
                {task.complaint_id}
              </span>
              <StatusBadge status={task.status} />
              <SeverityBadge severity={task.severity} />
            </div>
            <h1 className="text-xl sm:text-2xl font-black text-gray-900 tracking-tight mt-1">
              {task.title}
            </h1>
          </div>

          <a
            href={`https://www.google.com/maps/search/?api=1&query=${task.latitude},${task.longitude}`}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 px-3 py-2 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 text-xs font-bold rounded-xl transition-colors shrink-0 self-start sm:self-auto"
          >
            <MapPin className="h-3.5 w-3.5 text-emerald-600" />
            <span>Open in GPS Navigation</span>
            <ExternalLink className="h-3 w-3" />
          </a>
        </div>

        <p className="text-xs text-gray-600 leading-relaxed">{task.description}</p>

        <div className="flex flex-wrap gap-4 text-xs font-mono text-gray-400 pt-2 border-t border-gray-100">
          <span>Category: <strong className="text-gray-800 capitalize">{task.waste_category}</strong></span>
          <span>Coordinates: <strong className="text-gray-800">{task.latitude}, {task.longitude}</strong></span>
          <span>Address: <strong className="text-gray-800">{task.address}</strong></span>
        </div>

        {/* Start Task Button if status is 'assigned' */}
        {task.status === 'assigned' && (
          <div className="pt-2">
            <button
              onClick={handleStartTask}
              disabled={starting}
              className="w-full py-3 bg-amber-500 hover:bg-amber-600 text-white font-extrabold rounded-xl shadow-md transition-all flex items-center justify-center gap-2 text-sm disabled:opacity-50"
            >
              <Play className="h-4 w-4" />
              <span>{starting ? 'Starting Task...' : 'Mark as Started (Begin Cleaning)'}</span>
            </button>
          </div>
        )}
      </div>

      {/* Original Complaint Photo Display */}
      <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-3">
        <h3 className="font-bold text-gray-900 text-sm">Original Citizen Garbage Photograph</h3>
        {task.images && task.images.find(img => img.image_type === 'original') ? (
          <img
            src={task.images.find(img => img.image_type === 'original').file_path}
            alt="Original Garbage Evidence"
            className="w-full max-h-80 object-cover rounded-2xl border border-slate-200 shadow-inner"
          />
        ) : (
          <div className="h-48 rounded-2xl bg-slate-100 border border-slate-200 flex items-center justify-center text-slate-400 text-xs">
            <span>Original Waste Evidence Stored in System</span>
          </div>
        )}
      </div>

      {/* Upload After-Cleaning Proof Form */}
      {['assigned', 'in_progress', 'verification_pending'].includes(task.status) && (
        <div className="bg-white p-6 sm:p-8 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
          <div className="border-b border-gray-100 pb-3">
            <h3 className="font-black text-gray-900 text-lg">Upload After-Cleaning Photographic Evidence</h3>
            <p className="text-xs text-gray-500 mt-0.5">
              Photograph the cleaned site from the same perspective. AI will compare before and after coverage.
            </p>
          </div>

          {error && (
            <div className="p-3 bg-red-50 text-red-700 text-xs font-semibold rounded-xl flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmitProof} className="space-y-4">
            {!proofPreview ? (
              <label className="border-2 border-dashed border-gray-300 hover:border-emerald-500 rounded-2xl p-8 flex flex-col items-center justify-center cursor-pointer bg-slate-50 hover:bg-emerald-50/30 transition-all text-center">
                <Camera className="h-8 w-8 text-gray-400 mb-2" />
                <span className="text-xs font-bold text-gray-700">Click to capture / upload after-cleaning photo</span>
                <span className="text-[10px] text-gray-400 mt-1">JPEG, PNG up to 10MB</span>
                <input type="file" accept="image/*" onChange={handleProofChange} className="hidden" />
              </label>
            ) : (
              <div className="relative rounded-2xl overflow-hidden border border-gray-200">
                <img src={proofPreview} alt="Proof preview" className="w-full max-h-64 object-cover" />
                <button
                  type="button"
                  onClick={() => {
                    setProofFile(null);
                    setProofPreview(null);
                  }}
                  className="absolute top-2 right-2 px-3 py-1 bg-red-600 text-white rounded-lg text-xs font-bold shadow"
                >
                  Change Photo
                </button>
              </div>
            )}

            <button
              type="submit"
              disabled={uploading || !proofFile}
              className="w-full py-3.5 bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold rounded-xl shadow-lg transition-all flex items-center justify-center gap-2 text-sm disabled:opacity-50"
            >
              <UploadCloud className="h-4 w-4" />
              <span>{uploading ? 'Analyzing with AI Verification...' : 'Submit Cleanup Proof for AI Verification'}</span>
            </button>
          </form>
        </div>
      )}

      {/* AI Verification Results Card */}
      {verificationResult && (
        <div className={`p-6 rounded-3xl border space-y-3 ${
          verificationResult.verification_status === 'passed'
            ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
            : 'bg-amber-50 border-amber-200 text-amber-900'
        }`}>
          <div className="flex items-center justify-between">
            <h4 className="font-black text-sm uppercase tracking-wider flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-emerald-600" />
              AI Cleanup Verification: {verificationResult.verification_status.toUpperCase()}
            </h4>
            <span className="font-mono font-black text-base">
              {typeof verificationResult.improvement_score === 'number' ? `${verificationResult.improvement_score.toFixed(1)}%` : verificationResult.improvement_score} Improvement
            </span>
          </div>

          <p className="text-xs leading-relaxed">{verificationResult.ai_recommendation}</p>

          <div className="bg-white/80 p-3 rounded-2xl border border-emerald-200/50 text-[11px] grid grid-cols-2 gap-2 text-slate-800">
            <div>
              <span className="text-gray-500">Model Engine:</span>
              <p className="font-bold font-mono text-emerald-800">{verificationResult.model_name || 'YOLOv8n (COCO Pretrained)'}</p>
            </div>
            <div>
              <span className="text-gray-500">Bounding-Box Coverage:</span>
              <p className="font-bold font-mono">
                {verificationResult.before_coverage !== undefined ? `${verificationResult.before_coverage?.toFixed(1)}% → ${verificationResult.after_coverage?.toFixed(1)}%` : 'Analyzed'}
              </p>
            </div>
            {verificationResult.before_count !== undefined && (
              <div>
                <span className="text-gray-500">Detected Object Count:</span>
                <p className="font-bold font-mono">
                  {verificationResult.before_count} before → {verificationResult.after_count} after
                </p>
              </div>
            )}
            <div>
              <span className="text-gray-500">Verification Gate:</span>
              <p className="font-bold text-emerald-700">Admin Approval Mandatory</p>
            </div>
          </div>

          <p className="text-[11px] text-gray-500 font-medium">
            Evidence successfully submitted. Municipal administrator review is now pending.
          </p>
        </div>
      )}
    </div>
  );
}
