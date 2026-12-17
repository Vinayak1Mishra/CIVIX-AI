import React from 'react';
import api from '../../services/api';
import StatsCard from '../../components/StatsCard';
import LoadingSpinner from '../../components/LoadingSpinner';
import LoadError from '../../components/LoadError';
import { useLoad } from '../../lib/useLoad';
import { hours, percent } from '../../lib/format';
import {
  BarChart2,
  CheckCircle,
  Clock,
  ShieldCheck,
  Award
} from 'lucide-react';

export default function WorkerPerformancePage() {
  const { data: perf, loading, error, reload } = useLoad(async () => (await api.get('/api/worker/performance')).data);

  if (loading && !perf) return <LoadingSpinner size="lg" className="py-24" />;
  if (error) return <LoadError message={error} onRetry={reload} />;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-black text-gray-900 tracking-tight">Worker Performance Analytics</h2>
        <p className="text-sm text-gray-500 mt-0.5">
          Your personal cleanup resolution track record, AI verification compliance, and response times.
        </p>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatsCard
          title="Total Completed"
          value={perf.total_completed}
          icon={CheckCircle}
          color="emerald"
        />
        <StatsCard
          title="Active Cleaning"
          value={perf.in_progress}
          icon={Clock}
          color="amber"
        />
        <StatsCard
          title="Avg Resolution Time"
          value={hours(perf.avg_resolution_hours)}
          description="From assignment to cleaning photo"
          icon={BarChart2}
        />
        <StatsCard
          title="Approved First Time"
          value={percent(perf.verification_success_rate)}
          description={perf.reviewed ? `${perf.reviewed} cleanings reviewed` : 'No cleanings reviewed yet'}
          icon={ShieldCheck}
          color="emerald"
        />
      </div>

      {/* Guidelines Card */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <h3 className="font-bold text-gray-900 text-base flex items-center gap-2">
          <Award className="h-5 w-5 text-emerald-600" />
          Field Operative Guidelines & AI Quality Standards
        </h3>

        <div className="space-y-3 text-sm text-gray-700 leading-relaxed">
          <div className="p-3.5 rounded-2xl bg-slate-50 border border-slate-200">
            <p className="font-bold text-gray-900 mb-1">1. Photo Angle Consistency</p>
            <p>Always capture your after-cleaning photograph from the same perspective and distance as the citizen's original report so the AI can compare the two photos fairly.</p>
          </div>

          <div className="p-3.5 rounded-2xl bg-slate-50 border border-slate-200">
            <p className="font-bold text-gray-900 mb-1">2. Complete Debris Clearance</p>
            <p>Ensure no loose plastic bags, beverage containers, or paper scraps are left in the immediate vicinity. The AI marks a cleaning as passed when at least 70% of the garbage is gone; an administrator then approves it.</p>
          </div>

          <div className="p-3.5 rounded-2xl bg-slate-50 border border-slate-200">
            <p className="font-bold text-gray-900 mb-1">3. SLA Target Adherence</p>
            <p>Critical complaints must be cleared within 6 hours. High priority complaints have a 12-hour resolution SLA to avoid escalation alerts in the administrative console.</p>
          </div>
        </div>
      </div>
    </div>
  );
}
