import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
import StatsCard from '../../components/StatsCard';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import LoadingSpinner from '../../components/LoadingSpinner';
import EmptyState from '../../components/EmptyState';
import {
  Truck,
  CheckCircle2,
  Clock,
  ArrowRight,
  MapPin,
  Play,
  UploadCloud,
  ShieldCheck
} from 'lucide-react';

export default function WorkerDashboard() {
  const [tasks, setTasks] = useState([]);
  const [performance, setPerformance] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadWorkerData() {
      try {
        const [tasksRes, perfRes] = await Promise.all([
          api.get('/api/worker/tasks'),
          api.get('/api/worker/performance')
        ]);
        setTasks(tasksRes.data || []);
        setPerformance(perfRes.data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadWorkerData();
  }, []);

  if (loading) return <LoadingSpinner size="lg" className="py-24" />;

  const activeTasks = tasks.filter(t => ['assigned', 'in_progress'].includes(t.status));
  const completedTasks = tasks.filter(t => ['verification_pending', 'resolved'].includes(t.status));

  return (
    <div className="space-y-6">
      {/* Worker Hero Banner */}
      <div className="bg-gradient-to-r from-emerald-800 to-slate-900 rounded-3xl p-6 sm:p-8 text-white shadow-md">
        <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-300 bg-white/10 px-2.5 py-0.5 rounded-full">
          Sanitation Operative
        </span>
        <h2 className="text-2xl sm:text-3xl font-black tracking-tight mt-1">
          Field Task Dispatch
        </h2>
        <p className="text-xs text-emerald-100 mt-1 max-w-lg">
          Visit assigned GPS locations, execute waste removal, and upload photographic evidence for automated AI verification.
        </p>
      </div>

      {/* Quick Metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatsCard
          title="Assigned Tasks"
          value={tasks.length}
          icon={Truck}
        />
        <StatsCard
          title="Active in Field"
          value={activeTasks.length}
          icon={Clock}
          color="amber"
        />
        <StatsCard
          title="Submitted Proofs"
          value={completedTasks.length}
          icon={CheckCircle2}
          color="emerald"
        />
        <StatsCard
          title="AI Success Rate"
          value={performance ? `${((performance.verification_success_rate || 0.85) * 100).toFixed(0)}%` : '85%'}
          icon={ShieldCheck}
          color="emerald"
        />
      </div>

      {/* Active Tasks Queue */}
      <div className="bg-white p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-gray-900 text-base flex items-center gap-2">
            <Clock className="h-4 w-4 text-emerald-600" />
            Active Tasks Requiring Action ({activeTasks.length})
          </h3>
          <Link to="/worker/tasks" className="text-xs font-bold text-emerald-600 hover:underline">
            View All Tasks
          </Link>
        </div>

        {activeTasks.length === 0 ? (
          <EmptyState
            title="No active tasks in your queue"
            description="You are currently up to date! New assignments from municipal admin will appear here."
          />
        ) : (
          <div className="space-y-3">
            {activeTasks.map(task => (
              <div
                key={task.assignment_id || task.complaint_id}
                className="p-4 rounded-2xl bg-slate-50 border border-slate-200 hover:border-emerald-300 transition-colors flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs"
              >
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-mono font-bold text-slate-900 bg-white px-2 py-0.5 rounded border">
                      {task.complaint_id}
                    </span>
                    <StatusBadge status={task.status} />
                    <SeverityBadge severity={task.severity} />
                  </div>
                  <h4 className="font-bold text-gray-800 text-sm">{task.title}</h4>
                  <p className="text-gray-500 mt-0.5 flex items-center gap-1 text-[11px]">
                    <MapPin className="h-3 w-3 text-emerald-600 shrink-0" />
                    <span>{task.address || `${task.latitude}, ${task.longitude}`}</span>
                  </p>
                </div>

                <Link
                  to={`/worker/tasks/${task.complaint_db_id || task.complaint_id}`}
                  className="shrink-0 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded-xl text-xs transition-colors flex items-center gap-1.5 self-start sm:self-auto"
                >
                  <span>Open Task & Upload Proof</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
