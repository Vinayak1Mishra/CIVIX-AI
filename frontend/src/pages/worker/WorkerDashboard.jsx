import React, { useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
import StatsCard from '../../components/StatsCard';
import { StatusBadge, SeverityBadge } from '../../components/ComplaintStatusBadge';
import LoadingSpinner from '../../components/LoadingSpinner';
import EmptyState from '../../components/EmptyState';
import LoadError from '../../components/LoadError';
import Deadline from '../../components/Deadline';
import { useLoad } from '../../lib/useLoad';
import { percent } from '../../lib/format';
import {
  Truck,
  CheckCircle2,
  Clock,
  ArrowRight,
  MapPin,
  Navigation,
  ShieldCheck
} from 'lucide-react';

export default function WorkerDashboard() {
  const { data, loading, error, reload } = useLoad(async () => {
    const [tasks, performance, route] = await Promise.all([
      api.get('/api/worker/tasks'), api.get('/api/worker/performance'), api.get('/api/worker/route'),
    ]);
    return { tasks: tasks.data, performance: performance.data, route: route.data };
  });

  useEffect(() => {
    window.addEventListener('civix:notification', reload);
    return () => window.removeEventListener('civix:notification', reload);
  }, [reload]);

  if (loading && !data) return <LoadingSpinner size="lg" className="py-24" />;
  if (error && !data) return <LoadError message={error} onRetry={reload} />;

  const { tasks, performance, route } = data;
  const openStops = route?.stops.filter((s) => !s.done) || [];
  // Google Maps opens with every remaining stop in the planned order
  const directions = openStops.length > 0 && `https://www.google.com/maps/dir/?${new URLSearchParams({
    api: '1', travelmode: 'driving',
    destination: `${openStops[openStops.length - 1].lat},${openStops[openStops.length - 1].lon}`,
    waypoints: openStops.slice(0, -1).slice(0, 9).map((s) => `${s.lat},${s.lon}`).join('|'),
  })}`;

  const activeTasks = tasks.filter(t => ['assigned', 'in_progress'].includes(t.status));
  const completedTasks = tasks.filter(t => ['verification_pending', 'resolved'].includes(t.status));

  return (
    <div className="space-y-6">
      {/* Worker Hero Banner */}
      <div className="bg-gradient-to-r from-emerald-800 to-slate-900 rounded-3xl p-6 sm:p-8 text-white shadow-md">
        <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-300 bg-white/10 px-2.5 py-0.5 rounded-full">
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
          title="Approved First Time"
          value={percent(performance.verification_success_rate)}
          icon={ShieldCheck}
          color="emerald"
        />
      </div>

      {/* Route planned by the administrator */}
      {openStops.length > 0 && (
        <div className="bg-white p-5 sm:p-6 rounded-3xl border border-emerald-200 shadow-sm space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h3 className="font-bold text-gray-900 text-base flex items-center gap-2">
                <Navigation className="h-4 w-4 text-emerald-600" /> Today's Planned Route
              </h3>
              <p className="text-sm text-gray-600 mt-0.5">
                {openStops.length} of {route.stops.length} stops left · about {route.total_distance_km} km in total
              </p>
            </div>
            <a href={directions} target="_blank" rel="noopener noreferrer" className="self-start px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white text-sm font-bold rounded-xl flex items-center gap-1.5">
              <MapPin className="h-4 w-4" /> Open in Google Maps
            </a>
          </div>
          <ol className="space-y-2">
            {route.stops.map((s) => (
              <li key={s.stop_order} className="flex items-center gap-3 text-sm">
                <span className={`h-6 w-6 rounded-full flex items-center justify-center text-xs font-bold shrink-0 ${s.done ? 'bg-gray-200 text-gray-600' : 'bg-emerald-600 text-white'}`}>{s.stop_order}</span>
                <span className={`min-w-0 flex-1 truncate ${s.done ? 'text-gray-500 line-through' : 'text-gray-800'}`}>{s.address || s.title}</span>
                {s.mine && !s.done && <Link to={`/worker/tasks/${s.complaint_db_id}`} className="font-bold text-emerald-700 hover:underline">Open</Link>}
              </li>
            ))}
          </ol>
        </div>
      )}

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
                  <div className="flex flex-wrap items-center gap-2 mb-1">
                    <span className="font-mono font-bold text-slate-900 bg-white px-2 py-0.5 rounded border">
                      {task.complaint_id}
                    </span>
                    <StatusBadge status={task.status} />
                    <SeverityBadge severity={task.severity} />
                    <Deadline at={task.deadline_at} status={task.status} />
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
                  <span>{task.status === 'assigned' ? 'Start Task' : 'Add Cleaning Photo'}</span>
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
