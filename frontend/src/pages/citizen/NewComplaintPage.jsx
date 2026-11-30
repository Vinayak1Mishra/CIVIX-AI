import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../../services/api';
import LocationPicker from '../../components/LocationPicker';
import {
  UploadCloud,
  CheckCircle,
  AlertCircle,
  Cpu,
  Sparkles,
  ArrowRight,
  Camera,
  Trash2,
  Info
} from 'lucide-react';

const CATEGORIES = [
  { id: 'plastic', label: 'Plastic (Bags, bottles, packaging)' },
  { id: 'organic', label: 'Organic / Food Waste' },
  { id: 'paper', label: 'Paper & Cardboard' },
  { id: 'metal', label: 'Metal & Cans' },
  { id: 'construction', label: 'Construction Debris & Rubble' },
  { id: 'mixed', label: 'Mixed / Unsegregated Garbage' },
];

export default function NewComplaintPage() {
  const navigate = useNavigate();

  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [wasteCategory, setWasteCategory] = useState('plastic');
  const [latitude, setLatitude] = useState(12.9352);
  const [longitude, setLongitude] = useState(77.6245);
  const [address, setAddress] = useState('Koramangala, Bengaluru');

  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);

  // Pre-submission AI check state
  const [prechecking, setPrechecking] = useState(false);
  const [aiPreviewResult, setAiPreviewResult] = useState(null);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [submittedComplaint, setSubmittedComplaint] = useState(null);

  const handleImageChange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    if (!file.type.startsWith('image/')) {
      setError('Please upload an image file (JPEG, PNG, WebP).');
      return;
    }

    setImageFile(file);
    setImagePreview(URL.createObjectURL(file));
    setError('');
    setAiPreviewResult(null);

    // Run real-time AI pre-validation check
    setPrechecking(true);
    try {
      const formData = new FormData();
      formData.append('image', file);
      const res = await api.post('/api/ai/analyze-image', formData);
      setAiPreviewResult(res.data);
    } catch (err) {
      console.warn('AI pre-check error:', err);
    } finally {
      setPrechecking(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!imageFile) {
      setError('Please photograph or upload an image of the garbage.');
      return;
    }

    setError('');
    setSubmitting(true);

    try {
      const formData = new FormData();
      formData.append('title', title);
      formData.append('description', description);
      formData.append('waste_category', wasteCategory);
      formData.append('latitude', latitude);
      formData.append('longitude', longitude);
      formData.append('address', address);
      formData.append('image', imageFile);

      const res = await api.post('/api/complaints/', formData);
      setSubmittedComplaint(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to submit complaint. Please check your connection.');
    } finally {
      setSubmitting(false);
    }
  };

  if (submittedComplaint) {
    return (
      <div className="bg-white p-8 rounded-3xl border border-gray-200/80 shadow-md max-w-xl mx-auto text-center space-y-6">
        <div className="h-16 w-16 bg-emerald-100 text-emerald-600 rounded-full flex items-center justify-center mx-auto shadow-inner">
          <CheckCircle className="h-10 w-10" />
        </div>

        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-emerald-700 bg-emerald-50 px-3 py-1 rounded-full border border-emerald-200">
            Complaint Registered
          </span>
          <h2 className="text-3xl font-black text-gray-900 mt-2 font-mono">
            {submittedComplaint.complaint_id}
          </h2>
          <p className="text-sm text-gray-500 mt-1">
            Assigned to municipal queue. Status: <strong className="text-emerald-700">{submittedComplaint.status}</strong>
          </p>
        </div>

        <div className="bg-slate-50 p-4 rounded-2xl border border-slate-100 text-left text-xs space-y-2">
          <p className="font-bold text-gray-700 uppercase tracking-wider text-[11px]">AI Validation Diagnostics</p>
          <div className="flex justify-between text-gray-600">
            <span>Severity Estimate:</span>
            <strong className="uppercase text-amber-600">{submittedComplaint.severity}</strong>
          </div>
          <div className="flex justify-between text-gray-600">
            <span>Coordinates:</span>
            <span>{submittedComplaint.latitude}, {submittedComplaint.longitude}</span>
          </div>
          <div className="flex justify-between text-gray-600">
            <span>Location:</span>
            <span>{submittedComplaint.address}</span>
          </div>
        </div>

        <div className="flex gap-3 justify-center">
          <button
            onClick={() => navigate('/citizen/complaints')}
            className="px-5 py-2.5 bg-emerald-600 text-white rounded-xl font-bold text-sm hover:bg-emerald-700 transition-colors"
          >
            Track in My Complaints
          </button>
          <button
            onClick={() => {
              setSubmittedComplaint(null);
              setTitle('');
              setDescription('');
              setImageFile(null);
              setImagePreview(null);
              setAiPreviewResult(null);
            }}
            className="px-5 py-2.5 bg-gray-100 text-gray-700 rounded-xl font-bold text-sm hover:bg-gray-200 transition-colors"
          >
            Submit Another Report
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white p-6 sm:p-8 rounded-3xl border border-gray-200/80 shadow-sm max-w-3xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-black text-gray-900 tracking-tight">Report Garbage Dumping</h2>
        <p className="text-sm text-gray-500 mt-1">
          Upload on-site photographic evidence. Our AI vision pipeline validates debris presence and alerts municipal squads.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-2xl bg-red-50 border border-red-200 flex items-center gap-3 text-red-700 text-xs font-semibold">
          <AlertCircle className="h-5 w-5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Photographic Evidence Upload Box */}
        <div>
          <label className="block text-xs font-bold text-gray-700 uppercase tracking-wider mb-2">
            Garbage Photograph (Required)
          </label>

          {!imagePreview ? (
            <label className="border-2 border-dashed border-gray-300 hover:border-emerald-500 rounded-2xl p-8 flex flex-col items-center justify-center cursor-pointer bg-slate-50/50 hover:bg-emerald-50/30 transition-all text-center">
              <div className="h-12 w-12 bg-white rounded-full shadow-sm border border-gray-200 flex items-center justify-center text-gray-400 mb-3">
                <Camera className="h-6 w-6" />
              </div>
              <p className="text-sm font-bold text-gray-700">Click to upload or capture garbage photo</p>
              <p className="text-xs text-gray-400 mt-1">JPEG, PNG, or WebP up to 10MB</p>
              <input type="file" accept="image/*" onChange={handleImageChange} className="hidden" />
            </label>
          ) : (
            <div className="relative rounded-2xl overflow-hidden border border-gray-200 bg-black/5">
              <img src={imagePreview} alt="Preview" className="w-full max-h-72 object-cover" />
              <button
                type="button"
                onClick={() => {
                  setImageFile(null);
                  setImagePreview(null);
                  setAiPreviewResult(null);
                }}
                className="absolute top-3 right-3 p-2 bg-red-600 text-white rounded-xl shadow-md hover:bg-red-700 transition-colors"
                title="Remove photo"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          )}

          {/* AI Pre-Validation Status Feedback */}
          {prechecking && (
            <div className="mt-3 p-3 rounded-xl bg-blue-50 border border-blue-100 flex items-center gap-2 text-blue-700 text-xs">
              <Cpu className="h-4 w-4 animate-spin shrink-0" />
              <span>Running instant AI computer vision pre-scan on uploaded image...</span>
            </div>
          )}

          {aiPreviewResult && (
            <div className={`mt-3 p-3.5 rounded-xl border text-xs ${
              aiPreviewResult.validation_status === 'valid'
                ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                : aiPreviewResult.validation_status === 'manual_review'
                  ? 'bg-amber-50 border-amber-300 text-amber-900 shadow-sm'
                  : 'bg-slate-100 border-slate-300 text-slate-700'
            }`}>
              <div className="flex items-center gap-2 font-bold mb-1">
                <Sparkles className={`h-4 w-4 ${
                  aiPreviewResult.validation_status === 'valid'
                    ? 'text-emerald-600'
                    : aiPreviewResult.validation_status === 'manual_review'
                      ? 'text-amber-600'
                      : 'text-slate-500'
                }`} />
                <span>
                  {aiPreviewResult.validation_status === 'valid' && 'AI Pre-Scan: Verified Municipal Waste'}
                  {aiPreviewResult.validation_status === 'manual_review' && 'AI Pre-Scan: Manual Review Assigned (Complaint Accepted)'}
                  {aiPreviewResult.validation_status === 'invalid' && 'AI Pre-Scan: Scene Unverified'}
                </span>
                {aiPreviewResult.confidence_score > 0 ? (
                  <span className="text-[10px] ml-auto font-mono bg-white px-2 py-0.5 rounded border border-gray-200">
                    {(aiPreviewResult.confidence_score * 100).toFixed(0)}% Confidence
                  </span>
                ) : (
                  <span className="text-[10px] ml-auto font-mono bg-white px-2 py-0.5 rounded border border-gray-200 text-amber-700">
                    Officer Inspection
                  </span>
                )}
              </div>
              <p className="text-[11px] leading-relaxed">{aiPreviewResult.ai_message}</p>
            </div>
          )}
        </div>

        {/* Title */}
        <div>
          <label className="block text-xs font-bold text-gray-700 uppercase tracking-wider mb-1.5">
            Complaint Summary
          </label>
          <input
            type="text"
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full px-4 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-emerald-500 text-sm font-medium"
            placeholder="e.g., Heavy plastic bottle dumping on roadside sidewalk"
          />
        </div>

        {/* Category */}
        <div>
          <label className="block text-xs font-bold text-gray-700 uppercase tracking-wider mb-1.5">
            Primary Waste Category
          </label>
          <select
            value={wasteCategory}
            onChange={(e) => setWasteCategory(e.target.value)}
            className="w-full px-4 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-emerald-500 text-sm bg-white font-medium"
          >
            {CATEGORIES.map((cat) => (
              <option key={cat.id} value={cat.id}>{cat.label}</option>
            ))}
          </select>
        </div>

        {/* Description */}
        <div>
          <label className="block text-xs font-bold text-gray-700 uppercase tracking-wider mb-1.5">
            Detailed Description
          </label>
          <textarea
            required
            rows={3}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full px-4 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-emerald-500 text-sm font-medium"
            placeholder="Provide context (e.g. Near milestone 4, ongoing dumping for 3 days, foul odor, obstructing storm drain)..."
          />
        </div>

        {/* Location Picker */}
        <div>
          <LocationPicker
            latitude={latitude}
            longitude={longitude}
            onLocationChange={(lat, lon) => {
              setLatitude(lat);
              setLongitude(lon);
            }}
          />
        </div>

        {/* Address / Landmark */}
        <div>
          <label className="block text-xs font-bold text-gray-700 uppercase tracking-wider mb-1.5">
            Area / Street / Landmark Address
          </label>
          <input
            type="text"
            required
            value={address}
            onChange={(e) => setAddress(e.target.value)}
            className="w-full px-4 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-emerald-500 text-sm font-medium"
            placeholder="e.g., 5th Cross, Near Water Tank, Koramangala 4th Block"
          />
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="w-full py-3.5 px-6 bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold rounded-xl shadow-lg transition-all flex items-center justify-center gap-2 text-base disabled:opacity-50"
        >
          {submitting ? 'Registering with AI Verification...' : (
            <>
              <span>Submit Official Complaint</span>
              <ArrowRight className="h-4 w-4" />
            </>
          )}
        </button>
      </form>
    </div>
  );
}
