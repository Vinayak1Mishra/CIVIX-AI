import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import LoadingSpinner from '../../components/LoadingSpinner';
import EmptyState from '../../components/EmptyState';
import {
  ClipboardList,
  Search,
  Filter,
  UserCheck,
  CheckCircle,
  XCircle,
  Clock,
  Sparkles,
  MapPin,
  Calendar,
  Eye,
  Check,
  Truck
} from 'lucide-react';

export default function AdminComplaintsPage() {
  const [complaints, setComplaints] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [search, setSearch] = useState('');

  // Assign Worker Modal State
  const [assignModalOpen, setAssignModalOpen] = useState(false);
  const [selectedComplaint, setSelectedComplaint] = useState(null);
  const [recommendedWorkers, setRecommendedWorkers] = useState([]);
  const [assigningWorkerId, setAssigningWorkerId] = useState('');
  const [assignNotes, setAssignNotes] = useState('');
  const [loadingRecommendations, setLoadingRecommendations] = useState(false);

  // Inspection Modal State
  const [inspectModalOpen, setInspectModalOpen] = useState(false);
  const [inspectedComplaint, setInspectedComplaint] = useState(null);

  const fetchComplaints = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      params.append('limit', '50');
      if (statusFilter) params.append('status', statusFilter);
      if (categoryFilter) params.append('category', categoryFilter);

      const res = await api.get(`/api/admin/complaints?${params.toString()}`);
      setComplaints(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchComplaints();
  }, [statusFilter, categoryFilter]);

  const openAssignModal = async (complaint) => {
    setSelectedComplaint(complaint);
    setAssignModalOpen(true);
    setLoadingRecommendations(true);
    try {
      const res = await api.get(`/api/admin/recommend-workers?complaint_id=${complaint.id}`);
      setRecommendedWorkers(res.data || []);
      if (res.data && res.data.length > 0) {
        setAssigningWorkerId(res.data[0].id || res.data[0].worker_id);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingRecommendations(false);
    }
  };

  const handleAssignSubmit = async (e) => {
    e.preventDefault();
    if (!selectedComplaint || !assigningWorkerId) return;

    try {
      await api.post('/api/admin/assign', {
        complaint_id: selectedComplaint.id,
        worker_id: assigningWorkerId,
        notes: assignNotes
      });
      setAssignModalOpen(false);
      setSelectedComplaint(null);
      setAssignNotes('');
      fetchComplaints();
    } catch (err) {
      alert('Assignment failed: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleApproveResolution = async (complaintId) => {
    if (!window.confirm('Approve cleanup verification? This will resolve the complaint and turn the map marker GREEN.')) return;
    try {
      await api.post('/api/admin/approve-resolution', {
        complaint_id: complaintId,
        notes: 'Administrative approval after verification check'
      });
      fetchComplaints();
    } catch (err) {
      alert('Approval failed: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleReviewAction = async (complaintId, action) => {
    const notes = prompt(`Enter notes for ${action}:`, action === 'approve' ? 'Valid garbage' : 'Invalid report');
    if (notes === null) return;

    try {
      await api.post(`/api/admin/complaints/${complaintId}/review`, { action, notes });
      fetchComplaints();
    } catch (err) {
      alert('Review failed: ' + (err.response?.data?.detail || err.message));
    }
  };

  const filtered = complaints.filter(c => {
    return c.complaint_id.toLowerCase().includes(search.toLowerCase()) ||
      c.title.toLowerCase().includes(search.toLowerCase()) ||
      (c.address && c.address.toLowerCase().includes(search.toLowerCase()));
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-gray-900 tracking-tight">Municipal Complaint Queue</h2>
          <p className="text-sm text-gray-500 mt-0.5">
            Manage triage, worker dispatch with AI recommendations, and final cleanup approval.
          </p>
        </div>
        <span className="text-xs font-mono font-bold bg-slate-900 text-white px-3 py-1.5 rounded-xl self-start sm:self-auto">
          {total} Total Complaints In System
        </span>
      </div>

      {/* Filter Toolbar */}
      <div className="bg-white p-4 rounded-2xl border border-gray-200 shadow-sm flex flex-col md:flex-row gap-4 items-stretch md:items-center justify-between">
        <div className="flex flex-wrap gap-3 items-center">
          <div className="relative w-full sm:w-60">
            <Search className="h-4 w-4 absolute left-3 top-2.5 text-gray-400" />
            <input
              type="text"
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Search complaint ID or street..."
              className="w-full pl-9 pr-3 py-1.5 rounded-xl border border-gray-300 text-xs focus:outline-none focus:ring-2 focus:ring-slate-900"
            />
          </div>

          <select
            value={statusFilter}
            onChange={e => setStatusFilter(e.target.value)}
            className="px-3 py-1.5 rounded-xl border border-gray-300 text-xs bg-white focus:outline-none font-medium"
          >
            <option value="">All Statuses</option>
            <option value="registered">Registered (Awaiting Review)</option>
            <option value="assigned">Assigned</option>
            <option value="in_progress">Cleaning In Progress</option>
            <option value="verification_pending">Verification Pending</option>
            <option value="resolved">Resolved (Approved)</option>
            <option value="rejected">Rejected</option>
          </select>

          <select
            value={categoryFilter}
            onChange={e => setCategoryFilter(e.target.value)}
            className="px-3 py-1.5 rounded-xl border border-gray-300 text-xs bg-white focus:outline-none font-medium"
          >
            <option value="">All Waste Categories</option>
            <option value="plastic">Plastic</option>
            <option value="organic">Organic</option>
            <option value="paper">Paper</option>
            <option value="metal">Metal</option>
            <option value="construction">Construction</option>
            <option value="mixed">Mixed</option>
          </select>
        </div>
      </div>

      {/* Complaints Table */}
      {loading ? (
        <LoadingSpinner size="lg" className="py-24" />
      ) : filtered.length === 0 ? (
        <EmptyState title="No complaints found matching filters" />
      ) : (
        <div className="bg-white rounded-3xl border border-gray-200/80 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs divide-y divide-gray-100">
              <thead className="bg-slate-50 text-gray-500 uppercase tracking-wider font-bold text-[10px]">
                <tr>
                  <th className="px-4 py-3">ID / Date</th>
                  <th className="px-4 py-3">Details & Category</th>
                  <th className="px-4 py-3">Severity & AI Confidence</th>
                  <th className="px-4 py-3">Current Status</th>
                  <th className="px-4 py-3">Assigned Squad</th>
                  <th className="px-4 py-3 text-right">Administrative Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 font-medium">
                {filtered.map(comp => (
                  <tr key={comp.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="px-4 py-3.5 whitespace-nowrap">
                      <p className="font-mono font-bold text-slate-900">{comp.complaint_id}</p>
                      <p className="text-[10px] text-gray-400 mt-0.5">
                        {comp.created_at ? new Date(comp.created_at).toLocaleDateString() : ''}
                      </p>
                    </td>

                    <td className="px-4 py-3.5 max-w-[220px]">
                      <p className="font-bold text-gray-900 truncate">{comp.title}</p>
                      <p className="text-[11px] text-gray-400 truncate flex items-center gap-1 mt-0.5">
                        <MapPin className="h-3 w-3 shrink-0" />
                        <span>{comp.address || 'Address provided'}</span>
                      </p>
                      <span className="inline-block mt-1 text-[10px] uppercase font-bold text-slate-500 bg-slate-100 px-2 py-0.5 rounded">
                        {comp.waste_category}
                      </span>
                    </td>

                    <td className="px-4 py-3.5 whitespace-nowrap">
                      <SeverityBadge severity={comp.severity} />
                      {comp.ai_confidence && (
                        <p className="text-[10px] text-emerald-700 mt-1 font-mono font-semibold">
                          YOLO: {(comp.ai_confidence * 100).toFixed(0)}% conf
                        </p>
                      )}
                    </td>

                    <td className="px-4 py-3.5 whitespace-nowrap">
                      <StatusBadge status={comp.status} />
                    </td>

                    <td className="px-4 py-3.5 whitespace-nowrap text-gray-600">
                      {comp.assigned_worker ? (
                        <span className="flex items-center gap-1 font-semibold text-gray-800">
                          <Truck className="h-3.5 w-3.5 text-emerald-600" />
                          {comp.assigned_worker}
                        </span>
                      ) : (
                        <span className="text-gray-400 italic">Unassigned</span>
                      )}
                    </td>

                    <td className="px-4 py-3.5 whitespace-nowrap text-right space-x-1.5">
                      {/* Inspect Evidence & Vision Metrics */}
                      <button
                        onClick={() => {
                          setInspectedComplaint(comp);
                          setInspectModalOpen(true);
                        }}
                        className="px-2.5 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-bold transition-colors inline-flex items-center gap-1"
                        title="Inspect Evidence & AI Metrics"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        <span>Inspect</span>
                      </button>

                      {/* Assign worker button */}
                      {['registered', 'pending_review', 'assigned'].includes(comp.status) && (
                        <button
                          onClick={() => openAssignModal(comp)}
                          className="px-2.5 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-lg text-xs font-bold transition-colors inline-flex items-center gap-1"
                          title="Assign Worker"
                        >
                          <UserCheck className="h-3.5 w-3.5" />
                          <span>Assign</span>
                        </button>
                      )}

                      {/* Approve Resolution button (Turns marker green) */}
                      {comp.status === 'verification_pending' && (
                        <button
                          onClick={() => handleApproveResolution(comp.id)}
                          className="px-2.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold transition-colors inline-flex items-center gap-1 shadow-sm"
                          title="Approve Cleanup Resolution"
                        >
                          <Check className="h-3.5 w-3.5" />
                          <span>Approve Clean</span>
                        </button>
                      )}

                      {/* Approve/Reject review for fresh registered complaints */}
                      {comp.status === 'registered' && (
                        <>
                          <button
                            onClick={() => handleReviewAction(comp.id, 'approve')}
                            className="p-1.5 bg-emerald-50 text-emerald-700 hover:bg-emerald-100 rounded-lg"
                            title="Approve Complaint"
                          >
                            <CheckCircle className="h-3.5 w-3.5" />
                          </button>
                          <button
                            onClick={() => handleReviewAction(comp.id, 'reject')}
                            className="p-1.5 bg-red-50 text-red-700 hover:bg-red-100 rounded-lg"
                            title="Reject Complaint"
                          >
                            <XCircle className="h-3.5 w-3.5" />
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Intelligent Worker Assignment Modal (Module 05) */}
      {assignModalOpen && selectedComplaint && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl max-w-lg w-full p-6 shadow-2xl space-y-4 animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between border-b border-gray-100 pb-3">
              <div>
                <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full">
                  Intelligent Worker Scoring
                </span>
                <h3 className="text-lg font-black text-gray-900 mt-1">
                  Assign Worker to {selectedComplaint.complaint_id}
                </h3>
              </div>
              <button
                onClick={() => setAssignModalOpen(false)}
                className="p-2 text-gray-400 hover:text-gray-600 rounded-full"
              >
                ✕
              </button>
            </div>

            <p className="text-xs text-gray-600">
              Scored via distance, active workload capacity, and historical cleanup verification success rate.
            </p>

            {loadingRecommendations ? (
              <LoadingSpinner size="md" className="py-8" />
            ) : (
              <form onSubmit={handleAssignSubmit} className="space-y-4">
                <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                  {recommendedWorkers.map((w, idx) => {
                    const isSelected = assigningWorkerId === (w.id || w.worker_id);
                    return (
                      <div
                        key={w.id || w.worker_id || idx}
                        onClick={() => setAssigningWorkerId(w.id || w.worker_id)}
                        className={`p-3 rounded-2xl border cursor-pointer transition-all flex items-center justify-between ${
                          isSelected
                            ? 'border-emerald-600 bg-emerald-50/50 shadow-sm'
                            : 'border-gray-200 hover:border-gray-300'
                        }`}
                      >
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="font-bold text-gray-900 text-xs">{w.full_name || w.worker_name}</span>
                            {idx === 0 && (
                              <span className="text-[9px] bg-emerald-600 text-white font-bold px-2 py-0.2 rounded-full uppercase">
                                Top Recommended
                              </span>
                            )}
                          </div>
                          <p className="text-[11px] text-gray-500 mt-0.5">
                            Active Tasks: <strong>{w.active_tasks || 0}</strong> | Distance: <strong>{w.distance_km || '1.2'} km</strong>
                          </p>
                        </div>

                        <div className="text-right">
                          <span className="text-xs font-mono font-black text-emerald-700">
                            {w.score ? `${w.score} pts` : `${(w.success_rate * 100).toFixed(0)}% fit`}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>

                <div>
                  <label className="block text-xs font-bold text-gray-700 uppercase tracking-wider mb-1">
                    Assignment Instructions / Notes
                  </label>
                  <input
                    type="text"
                    value={assignNotes}
                    onChange={e => setAssignNotes(e.target.value)}
                    placeholder="e.g. Bring debris removal bags and broom; urgent priority"
                    className="w-full px-3.5 py-2 rounded-xl border border-gray-300 text-xs focus:outline-none focus:ring-2 focus:ring-slate-900"
                  />
                </div>

                <div className="flex justify-end gap-2 pt-2 border-t border-gray-100">
                  <button
                    type="button"
                    onClick={() => setAssignModalOpen(false)}
                    className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs font-bold rounded-xl transition-colors"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold rounded-xl shadow-md transition-colors"
                  >
                    Confirm Worker Assignment
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      {/* Evidence & AI Verification Inspection Modal */}
      {inspectModalOpen && inspectedComplaint && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl max-w-2xl w-full p-6 sm:p-8 shadow-2xl space-y-5 animate-in fade-in zoom-in-95 duration-150 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-gray-100 pb-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-sm font-black text-slate-900 bg-slate-100 px-2.5 py-0.5 rounded-lg">
                    {inspectedComplaint.complaint_id}
                  </span>
                  <StatusBadge status={inspectedComplaint.status} />
                  <SeverityBadge severity={inspectedComplaint.severity} />
                </div>
                <h3 className="text-base font-black text-gray-900 mt-1">{inspectedComplaint.title}</h3>
              </div>
              <button
                onClick={() => setInspectModalOpen(false)}
                className="p-2 text-gray-400 hover:text-gray-600 rounded-full"
              >
                ✕
              </button>
            </div>

            {/* Before vs After Photographs */}
            <div>
              <h4 className="text-xs font-bold text-gray-700 uppercase tracking-wider mb-2">Photographic Evidence Comparison</h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1">
                  <span className="text-[10px] font-bold uppercase text-red-700 bg-red-50 px-2 py-0.5 rounded">
                    Citizen Initial Photo
                  </span>
                  <div className="h-44 rounded-xl overflow-hidden bg-slate-100 border border-slate-200 flex items-center justify-center text-slate-400 text-xs">
                    {inspectedComplaint.original_image ? (
                      <img src={inspectedComplaint.original_image} alt="Initial Evidence" className="w-full h-full object-cover" />
                    ) : (
                      <span>No photo uploaded</span>
                    )}
                  </div>
                </div>

                <div className="space-y-1">
                  <span className="text-[10px] font-bold uppercase text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded">
                    Worker Cleanup Evidence
                  </span>
                  <div className="h-44 rounded-xl overflow-hidden bg-slate-100 border border-slate-200 flex items-center justify-center text-slate-400 text-xs">
                    {inspectedComplaint.after_image ? (
                      <img src={inspectedComplaint.after_image} alt="After-Cleaning Proof" className="w-full h-full object-cover" />
                    ) : (
                      <span>Awaiting worker cleanup upload</span>
                    )}
                  </div>
                </div>
              </div>
            </div>

            {/* Computer Vision & Verification Metrics */}
            <div className="bg-slate-50 p-4 rounded-2xl border border-slate-200/80 space-y-3">
              <div className="flex items-center justify-between border-b border-slate-200 pb-2">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-800 flex items-center gap-1.5">
                  <Sparkles className="h-4 w-4 text-emerald-600" />
                  YOLOv8 Detection & Cleanup Verification Metrics
                </h4>
                <span className="text-[10px] font-mono font-bold bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full uppercase">
                  {inspectedComplaint.ai_model_mode === 'real' ? 'Genuine Pixel Inference' : 'Pretrained Inference'}
                </span>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-[11px]">
                <div className="bg-white p-2.5 rounded-xl border border-slate-200">
                  <span className="text-gray-500">Model Engine:</span>
                  <p className="font-bold text-slate-900 font-mono">{inspectedComplaint.ai_model_name || 'YOLOv8n (COCO)'}</p>
                </div>
                <div className="bg-white p-2.5 rounded-xl border border-slate-200">
                  <span className="text-gray-500">Detection Confidence:</span>
                  <p className="font-bold text-emerald-700 font-mono">
                    {inspectedComplaint.ai_confidence ? `${(inspectedComplaint.ai_confidence * 100).toFixed(0)}%` : 'N/A'}
                  </p>
                </div>
                <div className="bg-white p-2.5 rounded-xl border border-slate-200">
                  <span className="text-gray-500">Objects Detected:</span>
                  <p className="font-bold text-slate-900 font-mono">
                    {inspectedComplaint.ai_detection_count !== undefined ? `${inspectedComplaint.ai_detection_count} detected` : 'N/A'}
                  </p>
                </div>
                <div className="bg-white p-2.5 rounded-xl border border-slate-200">
                  <span className="text-gray-500">Initial Waste Coverage:</span>
                  <p className="font-bold text-slate-900 font-mono">
                    {inspectedComplaint.before_coverage !== null && inspectedComplaint.before_coverage !== undefined
                      ? `${inspectedComplaint.before_coverage.toFixed(1)}%`
                      : (inspectedComplaint.ai_coverage ? `${inspectedComplaint.ai_coverage.toFixed(1)}%` : '0.0%')}
                  </p>
                </div>
                <div className="bg-white p-2.5 rounded-xl border border-slate-200">
                  <span className="text-gray-500">Post-Clean Coverage:</span>
                  <p className="font-bold text-slate-900 font-mono">
                    {inspectedComplaint.after_coverage !== null && inspectedComplaint.after_coverage !== undefined
                      ? `${inspectedComplaint.after_coverage.toFixed(1)}%`
                      : 'Pending'}
                  </p>
                </div>
                <div className="bg-white p-2.5 rounded-xl border border-slate-200">
                  <span className="text-gray-500">Estimated Improvement:</span>
                  <p className="font-bold text-emerald-700 font-mono">
                    {inspectedComplaint.improvement_score !== null && inspectedComplaint.improvement_score !== undefined
                      ? `${inspectedComplaint.improvement_score.toFixed(1)}%`
                      : 'Pending'}
                  </p>
                </div>
              </div>

              {inspectedComplaint.ai_classes && inspectedComplaint.ai_classes.length > 0 && (
                <div className="text-[11px] bg-white p-2.5 rounded-xl border border-slate-200">
                  <span className="text-gray-500">Detected COCO Waste Classes: </span>
                  <strong className="text-slate-800 capitalize">
                    {Array.isArray(inspectedComplaint.ai_classes) ? inspectedComplaint.ai_classes.join(', ') : inspectedComplaint.ai_classes}
                  </strong>
                </div>
              )}

              {inspectedComplaint.ai_recommendation && (
                <div className="text-[11px] bg-emerald-50/70 p-2.5 rounded-xl border border-emerald-200 text-emerald-900">
                  <span className="font-bold">AI Recommendation: </span>
                  <span>{inspectedComplaint.ai_recommendation}</span>
                </div>
              )}

              <p className="text-[10px] text-gray-400 italic">
                * Note: Metric represents estimated 2D bounding-box coverage reduction on image pixels, not certified physical waste mass. Administrative review is required for resolution.
              </p>
            </div>

            {/* Modal Actions */}
            <div className="flex items-center justify-between pt-3 border-t border-gray-100">
              <button
                type="button"
                onClick={() => setInspectModalOpen(false)}
                className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs font-bold rounded-xl transition-colors"
              >
                Close
              </button>

              {inspectedComplaint.status === 'verification_pending' && (
                <button
                  type="button"
                  onClick={() => {
                    setInspectModalOpen(false);
                    handleApproveResolution(inspectedComplaint.id);
                  }}
                  className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold rounded-xl shadow-md transition-colors flex items-center gap-1.5"
                >
                  <Check className="h-4 w-4" />
                  <span>Approve Resolution & Mark Clean</span>
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
