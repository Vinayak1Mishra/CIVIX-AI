import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api, { errorText } from '../../services/api';
import { CATEGORIES } from '../../lib/options';
import { prepareUpload } from '../../lib/photos';
import EvidencePhoto from '../../components/EvidencePhoto';
import LocationPicker from '../../components/LocationPicker';
import {
  CheckCircle,
  AlertCircle,
  Cpu,
  Sparkles,
  ArrowRight,
  Camera,
  Trash2
} from 'lucide-react';

const MAX_MB = 10;

export default function NewComplaintPage() {
  const navigate = useNavigate();

  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [wasteCategory, setWasteCategory] = useState('plastic');
  const [latitude, setLatitude] = useState(12.9352);
  const [longitude, setLongitude] = useState(77.6245);
  const [address, setAddress] = useState('');

  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);

  // Pre-submission AI check state
  const [prechecking, setPrechecking] = useState(false);
  const [aiPreviewResult, setAiPreviewResult] = useState(null);

  const [placed, setPlaced] = useState(false);
  const scanId = useRef(0);

  // Frees the preview's memory when the photo changes or the page closes
  useEffect(() => () => { if (imagePreview) URL.revokeObjectURL(imagePreview); }, [imagePreview]);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [submittedComplaint, setSubmittedComplaint] = useState(null);

  const clearPhoto = () => {
    scanId.current += 1;
    setImageFile(null);
    setImagePreview(null);
    setAiPreviewResult(null);
    setPrechecking(false);
  };

  const handleImageChange = async (e) => {
    const file = e.target.files[0];
    e.target.value = ''; // lets the same photo be chosen again
    if (!file) return;
    clearPhoto();
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setError('Please choose a JPEG, PNG or WebP photo.');
      return;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      setError(`This photo is larger than ${MAX_MB} MB. Please choose a smaller one.`);
      return;
    }

    setImagePreview(URL.createObjectURL(file));
    setError('');

    const id = scanId.current;
    setPrechecking(true);
    // A very large photo is shrunk first so it fits the hosting size limit for one upload
    const upload = await prepareUpload(file);
    if (id !== scanId.current) return;
    setImageFile(upload);
    try {
      const formData = new FormData();
      formData.append('image', upload);
      const res = await api.post('/api/ai/analyze-image', formData);
      if (id === scanId.current) setAiPreviewResult(res.data);
    } catch (err) {
      if (id !== scanId.current) return;
      // A photo the server cannot read must be replaced; any other problem only skips the preview
      if (err.response?.status === 400 || err.response?.status === 413) {
        clearPhoto();
        setError(errorText(err));
      }
    } finally {
      if (id === scanId.current) setPrechecking(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const problem = !imageFile ? 'Please add a photo of the garbage.'
      : !placed ? 'Please mark the place on the map, or use your location.' : '';
    setError(problem);
    if (problem) {
      window.scrollTo({ top: 0, behavior: 'smooth' });
      return;
    }
    setSubmitting(true);
    try {
      const formData = new FormData();
      Object.entries({ title, description, waste_category: wasteCategory, latitude, longitude, address, image: imageFile })
        .forEach(([key, value]) => formData.append(key, value));
      const res = await api.post('/api/complaints/', formData);
      setSubmittedComplaint(res.data);
      window.scrollTo({ top: 0 });
    } catch (err) {
      setError(errorText(err));
      window.scrollTo({ top: 0, behavior: 'smooth' });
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
            Your report is in the municipal review queue. You will be notified at every step.
          </p>
        </div>

        <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200 text-left text-sm space-y-2">
          <p className="font-bold text-gray-700 uppercase tracking-wider text-xs">Summary</p>
          <div className="flex justify-between gap-4 text-gray-600">
            <span>Severity</span>
            <strong className="capitalize text-gray-900">{submittedComplaint.severity}</strong>
          </div>
          <div className="flex justify-between gap-4 text-gray-600">
            <span>AI check</span>
            <strong className="text-right text-gray-900">
              {{ valid: 'Garbage found', manual_review: 'An officer will check the photo', invalid: 'No garbage found, an officer will check' }[submittedComplaint.ai_analysis?.validation_status] || 'An officer will check the photo'}
            </strong>
          </div>
          <div className="flex justify-between gap-4 text-gray-600">
            <span>Location</span>
            <span className="text-right text-gray-900">{submittedComplaint.address}</span>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <button
            onClick={() => navigate(`/citizen/complaints/${submittedComplaint.id}`)}
            className="px-5 py-2.5 bg-emerald-600 text-white rounded-xl font-bold text-sm hover:bg-emerald-700 transition-colors"
          >
            Track this complaint
          </button>
          <button
            onClick={() => {
              setSubmittedComplaint(null);
              setTitle('');
              setDescription('');
              setAddress('');
              setPlaced(false);
              clearPhoto();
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
          Upload on-site photographic evidence. The AI checks it and the municipal team is alerted.
        </p>
      </div>

      {error && (
        <div role="alert" className="p-4 rounded-2xl bg-red-50 border border-red-200 flex items-center gap-3 text-red-700 text-sm font-semibold">
          <AlertCircle className="h-5 w-5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Photographic Evidence Upload Box */}
        <div>
          <p className="block text-xs font-bold text-gray-700 uppercase tracking-wider mb-2">
            Garbage Photograph (Required)
          </p>

          {!imagePreview ? (
            <label className="border-2 border-dashed border-gray-300 hover:border-emerald-500 rounded-2xl p-8 relative flex flex-col items-center justify-center cursor-pointer focus-within:ring-2 focus-within:ring-emerald-500 bg-slate-50/50 hover:bg-emerald-50/30 transition-all text-center">
              <div className="h-12 w-12 bg-white rounded-full shadow-sm border border-gray-200 flex items-center justify-center text-gray-500 mb-3">
                <Camera className="h-6 w-6" />
              </div>
              <p className="text-sm font-bold text-gray-700">Click to upload or capture garbage photo</p>
              <p className="text-xs text-gray-500 mt-1">JPEG, PNG, or WebP up to 10MB</p>
              <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleImageChange} className="sr-only" />
            </label>
          ) : (
            <div className="relative">
              <EvidencePhoto src={imagePreview} alt="Your photo" boxes={aiPreviewResult?.bounding_boxes} className="h-72" />
              <button
                type="button"
                onClick={clearPhoto}
                className="absolute bottom-3 right-3 px-3 py-2 bg-white text-red-700 rounded-xl shadow-md hover:bg-red-50 transition-colors text-xs font-bold flex items-center gap-1.5"
              >
                <Trash2 className="h-4 w-4" /> Remove
              </button>
            </div>
          )}

          {/* AI Pre-Validation Status Feedback */}
          {prechecking && (
            <div className="mt-3 p-3 rounded-xl bg-blue-50 border border-blue-100 flex items-center gap-2 text-blue-800 text-sm">
              <Cpu className="h-4 w-4 animate-pulse shrink-0" />
              <span>The AI is checking your photo…</span>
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
                  {aiPreviewResult.validation_status === 'valid' && 'AI check: garbage found'}
                  {aiPreviewResult.validation_status === 'manual_review' && 'AI check: not sure, an officer will look (you can still submit)'}
                  {aiPreviewResult.validation_status === 'invalid' && 'AI check: no garbage found. A clearer photo will help, but you can still submit.'}
                </span>
                {aiPreviewResult.confidence_score > 0 ? (
                  <span className="text-xs ml-auto shrink-0 font-mono bg-white px-2 py-0.5 rounded border border-gray-200">
                    {(aiPreviewResult.confidence_score * 100).toFixed(0)}% sure
                  </span>
                ) : (
                  <span className="text-xs ml-auto shrink-0 font-mono bg-white px-2 py-0.5 rounded border border-gray-200 text-amber-700">
                    Officer check
                  </span>
                )}
              </div>
              {aiPreviewResult.validation_status !== 'invalid' && <p className="text-xs leading-relaxed">{aiPreviewResult.ai_message}</p>}
            </div>
          )}
        </div>

        {/* Title */}
        <div>
          <label htmlFor="title" className="block text-xs font-bold text-gray-700 uppercase tracking-wider mb-1.5">
            Complaint Summary
          </label>
          <input
            id="title"
            type="text"
            required
            minLength={5}
            maxLength={200}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full px-4 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-2 focus:ring-emerald-500 text-sm font-medium"
            placeholder="e.g., Heavy plastic bottle dumping on roadside sidewalk"
          />
        </div>

        {/* Category */}
        <div>
          <p className="block text-xs font-bold text-gray-700 uppercase tracking-wider mb-1.5">
            Primary Waste Category
          </p>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2" role="radiogroup" aria-label="Primary waste category">
            {CATEGORIES.map((cat) => (
              <label
                key={cat.id}
                className={`cursor-pointer p-3 rounded-xl border transition-colors focus-within:ring-2 focus-within:ring-emerald-500 ${wasteCategory === cat.id ? 'border-emerald-600 bg-emerald-50 shadow-sm' : 'border-gray-300 hover:border-emerald-300'}`}
              >
                <input type="radio" name="category" value={cat.id} checked={wasteCategory === cat.id} onChange={() => setWasteCategory(cat.id)} className="sr-only" />
                <span className="block text-sm font-bold text-gray-900">{cat.label}</span>
                <span className="block text-xs text-gray-600 mt-0.5">{cat.hint}</span>
              </label>
            ))}
          </div>
        </div>

        {/* Description */}
        <div>
          <label htmlFor="description" className="block text-xs font-bold text-gray-700 uppercase tracking-wider mb-1.5">
            Detailed Description
          </label>
          <textarea
            id="description"
            required
            minLength={10}
            maxLength={3000}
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
              setPlaced(true);
            }}
          />
          {!placed && <p className="mt-2 text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">The place is not marked yet. Tap the map where the garbage is.</p>}
        </div>

        {/* Address / Landmark */}
        <div>
          <label htmlFor="address" className="block text-xs font-bold text-gray-700 uppercase tracking-wider mb-1.5">
            Area / Street / Landmark Address
          </label>
          <input
            id="address"
            type="text"
            required
            minLength={5}
            maxLength={500}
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
          {submitting ? 'Sending and checking your photo…' : (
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
