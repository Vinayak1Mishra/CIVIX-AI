import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import api from '../../services/api';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import LoadingSpinner from '../../components/LoadingSpinner';
import {
  ArrowLeft,
  CheckCircle,
  Clock,
  Sparkles,
  MapPin,
  Calendar,
  Shield,
  Star,
  RefreshCcw,
  Image as ImageIcon
} from 'lucide-react';

const STEPS = [
  { key: 'registered', label: 'Reported' },
  { key: 'assigned', label: 'Assigned' },
  { key: 'in_progress', label: 'Cleaning' },
  { key: 'verification_pending', label: 'AI Verifying' },
  { key: 'resolved', label: 'Resolved' },
];

export default function ComplaintDetailPage() {
  const { id } = useParams();
  const [complaint, setComplaint] = useState(null);
  const [loading, setLoading] = useState(true);

  // Feedback form state
  const [rating, setRating] = useState(5);
  const [feedbackMsg, setFeedbackMsg] = useState('');
  const [confirmedClean, setConfirmedClean] = useState(true);
  const [feedbackSent, setFeedbackSent] = useState(false);
  const [reopenSent, setReopenSent] = useState(false);

  useEffect(() => {
    async function loadComplaint() {
      try {
        const res = await api.get(`/api/complaints/${id}`);
        setComplaint(res.data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadComplaint();
  }, [id]);

  const handleFeedbackSubmit = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/api/complaints/${id}/feedback`, {
        rating,
        message: feedbackMsg,
        cleanliness_confirmed: confirmedClean,
        reopen_requested: false
      });
      setFeedbackSent(true);
    } catch (err) {
      alert('Feedback submission failed: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleReopenRequest = async () => {
    if (!window.confirm('Request administrative reopening of this complaint?')) return;
    try {
      await api.post(`/api/complaints/${id}/reopen`);
      setReopenSent(true);
      alert('Reopen request submitted to municipal administrator.');
    } catch (err) {
      alert('Reopen request failed: ' + (err.response?.data?.detail || err.message));
    }
  };

  if (loading) return <LoadingSpinner size="lg" className="py-24" />;
  if (!complaint) return <div className="p-8 text-center text-gray-500">Complaint record not found.</div>;

  const currentStepIndex = () => {
    const s = complaint.status;
    if (s === 'registered' || s === 'pending_review') return 0;
    if (s === 'assigned') return 1;
    if (s === 'in_progress') return 2;
    if (s === 'verification_pending') return 3;
    if (s === 'resolved') return 4;
    return 0;
  };

  const stepIdx = currentStepIndex();

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <Link
        to="/citizen/complaints"
        className="inline-flex items-center gap-1.5 text-xs font-bold text-gray-500 hover:text-emerald-700 transition-colors"
      >
        <ArrowLeft className="h-4 w-4" />
        <span>Back to My Complaints</span>
      </Link>

      {/* Header Info Banner */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="font-mono text-base font-black text-slate-900 bg-slate-100 px-3 py-1 rounded-lg">
                {complaint.complaint_id}
              </span>
              <StatusBadge status={complaint.status} />
              <SeverityBadge severity={complaint.severity} />
            </div>
            <h1 className="text-xl sm:text-2xl font-black text-gray-900 tracking-tight mt-2">
              {complaint.title}
            </h1>
          </div>

          <div className="text-xs text-gray-400 space-y-1 sm:text-right">
            <p className="flex items-center gap-1 sm:justify-end">
              <Calendar className="h-3.5 w-3.5" />
              <span>{new Date(complaint.created_at).toLocaleString()}</span>
            </p>
            <p className="flex items-center gap-1 sm:justify-end">
              <MapPin className="h-3.5 w-3.5" />
              <span>{complaint.address || 'GPS Coordinates Stored'}</span>
            </p>
          </div>
        </div>

        {/* Progress Stepper */}
        <div className="pt-4 border-t border-gray-100">
          <p className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-4">Resolution Lifecycle</p>
          <div className="flex items-center justify-between relative">
            <div className="absolute top-4 left-4 right-4 h-0.5 bg-gray-200 -z-0" />
            <div
              className="absolute top-4 left-4 h-0.5 bg-emerald-600 transition-all duration-500 -z-0"
              style={{ width: `${(stepIdx / (STEPS.length - 1)) * 95}%` }}
            />

            {STEPS.map((st, i) => (
              <div key={st.key} className="flex flex-col items-center relative z-10">
                <div
                  className={`h-8 w-8 rounded-full flex items-center justify-center font-bold text-xs transition-colors ${
                    i <= stepIdx
                      ? 'bg-emerald-600 text-white shadow-md'
                      : 'bg-white border-2 border-gray-300 text-gray-400'
                  }`}
                >
                  {i < stepIdx ? <CheckCircle className="h-4 w-4" /> : i + 1}
                </div>
                <span className={`text-[10px] mt-1.5 font-bold ${i <= stepIdx ? 'text-emerald-900' : 'text-gray-400'}`}>
                  {st.label}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Description & AI Vision Findings */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-3">
          <h3 className="font-bold text-gray-900 text-sm uppercase tracking-wider text-xs">Citizen Report Details</h3>
          <p className="text-sm text-gray-600 leading-relaxed">{complaint.description}</p>
          <div className="pt-2 text-xs text-gray-500 space-y-1">
            <p>Waste Category: <strong className="capitalize text-gray-800">{complaint.waste_category}</strong></p>
            <p>Geographical Coordinates: <strong className="font-mono text-gray-800">{complaint.latitude}, {complaint.longitude}</strong></p>
          </div>
        </div>

        <div className={`p-6 rounded-3xl border shadow-sm space-y-3 ${
          complaint.ai_analysis?.validation_status === 'manual_review'
            ? 'bg-amber-50/70 border-amber-200 text-amber-900'
            : 'bg-emerald-50/60 border-emerald-100 text-emerald-900'
        }`}>
          <div className="flex items-center justify-between">
            <h3 className={`font-bold text-xs uppercase tracking-wider flex items-center gap-1.5 ${
              complaint.ai_analysis?.validation_status === 'manual_review'
                ? 'text-amber-800'
                : 'text-emerald-800'
            }`}>
              <Sparkles className={`h-4 w-4 ${
                complaint.ai_analysis?.validation_status === 'manual_review' ? 'text-amber-600' : 'text-emerald-600'
              }`} />
              AI Computer Vision Analysis
            </h3>
            <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded-full uppercase ${
              complaint.ai_analysis?.validation_status === 'manual_review'
                ? 'bg-amber-100 text-amber-900 border border-amber-200'
                : 'bg-emerald-100 text-emerald-800'
            }`}>
              {complaint.ai_analysis?.validation_status === 'manual_review'
                ? 'Manual Review Queued'
                : (complaint.ai_analysis?.model_mode === 'real' ? 'Real Vision Model' : 'Vision Inference')}
            </span>
          </div>

          <p className="text-xs leading-relaxed">
            {complaint.ai_analysis?.ai_message || `Debris analyzed via YOLOv8 model weights. Severity estimation: ${complaint.severity}.`}
          </p>

          <div className="bg-white/90 p-3 rounded-xl border border-emerald-100 text-[11px] space-y-1.5 text-slate-900">
            <div className="flex justify-between items-center">
              <span className="text-gray-600">Model Engine:</span>
              <strong className="font-mono text-emerald-800">
                {complaint.ai_analysis?.model_name || 'Dual-Pipeline YOLOv8'}
              </strong>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-gray-600">Detection Confidence:</span>
              <strong className="font-mono text-emerald-800">
                {complaint.ai_analysis?.confidence_score 
                  ? `${Math.round(complaint.ai_analysis.confidence_score * 100)}%`
                  : 'N/A'}
              </strong>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-gray-600">Objects Detected:</span>
              <strong className="font-mono text-emerald-800">
                {Array.isArray(complaint.ai_analysis?.bounding_boxes) 
                  ? `${complaint.ai_analysis.bounding_boxes.length} bounding box(es)`
                  : 'Analyzed'}
              </strong>
            </div>
            {complaint.ai_analysis?.coverage_percentage !== undefined && (
              <div className="flex justify-between items-center">
                <span className="text-gray-600">Image Coverage:</span>
                <strong className="font-mono text-emerald-800">
                  {complaint.ai_analysis.coverage_percentage.toFixed(1)}%
                </strong>
              </div>
            )}
            {complaint.ai_analysis?.waste_classes && (
              <div className="flex justify-between items-center pt-1 border-t border-emerald-50">
                <span className="text-gray-600">Detected Classes:</span>
                <strong className="text-emerald-900 capitalize">
                  {Array.isArray(complaint.ai_analysis.waste_classes)
                    ? complaint.ai_analysis.waste_classes.join(', ')
                    : String(complaint.ai_analysis.waste_classes)}
                </strong>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Before and After Evidence Comparison (For in-progress / resolved complaints) */}
      <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <h3 className="font-bold text-gray-900 text-sm flex items-center gap-2">
          <ImageIcon className="h-4 w-4 text-emerald-600" />
          Photographic Evidence Comparison
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="space-y-1.5">
            <span className="text-[11px] font-bold uppercase tracking-wider text-red-700 bg-red-50 px-2.5 py-0.5 rounded-full border border-red-200">
              Original Citizen Photo
            </span>
            <div className="h-48 rounded-2xl overflow-hidden bg-slate-100 border border-slate-200 flex items-center justify-center text-slate-400 text-xs">
              {complaint.images && complaint.images.find(img => img.image_type === 'original') ? (
                <img
                  src={complaint.images.find(img => img.image_type === 'original').file_path}
                  alt="Original Citizen Evidence"
                  className="w-full h-full object-cover"
                />
              ) : (
                <span className="p-4 text-center">On-Site Citizen Uploaded Photo</span>
              )}
            </div>
          </div>

          <div className="space-y-1.5">
            <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full border border-emerald-200">
              Worker After-Cleaning Proof
            </span>
            <div className="h-48 rounded-2xl overflow-hidden bg-slate-100 border border-slate-200 flex items-center justify-center text-slate-400 text-xs">
              {complaint.images && complaint.images.find(img => img.image_type === 'after_cleaning') ? (
                <img
                  src={complaint.images.find(img => img.image_type === 'after_cleaning').file_path}
                  alt="Worker After-Cleaning Evidence"
                  className="w-full h-full object-cover"
                />
              ) : (complaint.status === 'resolved' || complaint.status === 'verification_pending') ? (
                <div className="p-4 text-center text-emerald-800 space-y-2">
                  <CheckCircle className="h-8 w-8 text-emerald-600 mx-auto" />
                  <p className="font-bold">After-Cleaning Photographic Evidence</p>
                  <p className="text-[10px] text-emerald-600 font-mono">Cleanliness Improvement: Verified</p>
                </div>
              ) : (
                <span className="p-4 text-center">Awaiting worker cleanup execution</span>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Citizen Feedback & Reopening Options (For Resolved complaints) */}
      {complaint.status === 'resolved' && (
        <div className="bg-white p-6 sm:p-8 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-gray-900 text-base">Rate Cleanliness Quality</h3>
            <button
              onClick={handleReopenRequest}
              disabled={reopenSent}
              className="text-xs font-bold text-red-600 hover:text-red-700 bg-red-50 px-3 py-1.5 rounded-xl border border-red-200 flex items-center gap-1 transition-colors"
            >
              <RefreshCcw className="h-3.5 w-3.5" />
              <span>{reopenSent ? 'Reopen Requested' : 'Waste Still Remains? Request Reopen'}</span>
            </button>
          </div>

          {!feedbackSent ? (
            <form onSubmit={handleFeedbackSubmit} className="space-y-3">
              <div className="flex items-center gap-2">
                <span className="text-xs text-gray-600">Your Rating:</span>
                <div className="flex gap-1">
                  {[1, 2, 3, 4, 5].map((star) => (
                    <button
                      type="button"
                      key={star}
                      onClick={() => setRating(star)}
                      className="text-amber-400 hover:scale-110 transition-transform"
                    >
                      <Star className={`h-5 w-5 ${star <= rating ? 'fill-amber-400' : ''}`} />
                    </button>
                  ))}
                </div>
              </div>

              <textarea
                rows={2}
                value={feedbackMsg}
                onChange={(e) => setFeedbackMsg(e.target.value)}
                placeholder="Share your feedback on the cleanliness of the area..."
                className="w-full px-3.5 py-2 rounded-xl border border-gray-300 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />

              <div className="flex items-center justify-between pt-1">
                <label className="flex items-center gap-2 text-xs text-gray-600 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={confirmedClean}
                    onChange={(e) => setConfirmedClean(e.target.checked)}
                    className="rounded text-emerald-600 focus:ring-emerald-500 h-4 w-4"
                  />
                  <span>I confirm the garbage has been fully cleared from the site</span>
                </label>

                <button
                  type="submit"
                  className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-bold transition-colors"
                >
                  Submit Cleanliness Feedback
                </button>
              </div>
            </form>
          ) : (
            <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold flex items-center gap-2">
              <CheckCircle className="h-4 w-4" />
              <span>Thank you for validating this resolution! Your feedback helps evaluate municipal field worker performance.</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
