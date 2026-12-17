import React, { useState } from 'react';
import api from '../../services/api';
import { useLoad } from '../../lib/useLoad';
import { formatDay, hours, percent } from '../../lib/format';
import { CategoryDonut, ForecastChart, TrendChart, WardChart } from '../../components/Charts';
import LoadError from '../../components/LoadError';
import LoadingSpinner from '../../components/LoadingSpinner';
import StatsCard from '../../components/StatsCard';
import { CheckCircle2, Clock, Cpu, Info, MapPin, Star, Timer, TrendingUp } from 'lucide-react';

const CARD = 'bg-white p-5 sm:p-6 rounded-3xl border border-gray-200/80 shadow-sm space-y-4';

/** City total per day. Ranges of separate wards are combined as independent errors, not simply added up. */
function cityForecast(rows) {
  const days = {};
  rows.forEach((f) => {
    const d = (days[f.forecast_date] ??= { date: f.forecast_date, predicted: 0, low: 0, high: 0 });
    d.predicted += f.predicted_complaints;
    d.low += (f.predicted_complaints - f.confidence_interval_low) ** 2;
    d.high += (f.confidence_interval_high - f.predicted_complaints) ** 2;
  });
  return Object.values(days).sort((a, b) => a.date.localeCompare(b.date)).map((d) => ({
    ...d, range: [Math.max(0, d.predicted - Math.sqrt(d.low)), d.predicted + Math.sqrt(d.high)],
  }));
}

export default function AdminAnalyticsPage() {
  const [days, setDays] = useState(30);
  const past = useLoad(async () => (await api.get(`/api/analytics/overview?days=${days}`)).data, [days]);
  const future = useLoad(async () => {
    const [f, m] = await Promise.all([api.get('/api/analytics/forecast?days_ahead=7'), api.get('/api/analytics/forecast/model')]);
    return { rows: f.data, model: m.data };
  });

  if ((past.loading && !past.data)) return <LoadingSpinner size="lg" className="py-24" />;
  if (past.error) return <LoadError message={past.error} onRetry={past.reload} />;

  const o = past.data;
  const model = future.data?.model;
  const wards = future.data ? [...new Set(future.data.rows.map((f) => f.area_name))].map((area) => {
    const list = future.data.rows.filter((f) => f.area_name === area);
    return { area, total: list.reduce((s, f) => s + f.predicted_complaints, 0), peak: list.reduce((m, f) => (f.predicted_complaints > m.predicted_complaints ? f : m)) };
  }).sort((a, b) => b.total - a.total) : [];
  const average = wards.reduce((s, w) => s + w.total, 0) / (wards.length || 1);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-gray-900 tracking-tight">Predictive Analytics & Forecasting</h2>
          <p className="text-sm text-gray-600 mt-0.5">How the city is doing now, and what to expect next week.</p>
        </div>
        <div className="flex gap-1 p-1 bg-gray-200/80 rounded-xl w-fit text-xs font-bold shrink-0" role="group" aria-label="Period">
          {[7, 30, 90].map((d) => (
            <button key={d} onClick={() => setDays(d)} aria-pressed={days === d} className={`px-3 py-1.5 rounded-lg transition-colors ${days === d ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-600 hover:text-gray-900'}`}>
              {d} days
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <StatsCard title="Resolved" value={percent(o.resolution_rate)} icon={CheckCircle2} description={`Of ${o.total} complaints received`} />
        <StatsCard title="Cleaned on Time" value={percent(o.sla_compliance)} icon={Timer} color="blue" description="Resolved before the deadline" />
        <StatsCard title="Average Time" value={hours(o.avg_resolution_hours)} icon={Clock} color="amber" description="From report to resolved" />
        <StatsCard title="Citizen Rating" value={o.avg_rating ? `${o.avg_rating} / 5` : '—'} icon={Star} color="purple" description={`${o.rating_count} rating${o.rating_count === 1 ? '' : 's'}`} />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className={CARD}>
          <h3 className="font-bold text-gray-900 text-base flex items-center gap-2"><TrendingUp className="h-4 w-4 text-emerald-600" /> Complaints per Day</h3>
          <TrendChart data={o.daily_trend} />
        </div>
        <div className={CARD}>
          <h3 className="font-bold text-gray-900 text-base">Waste Categories</h3>
          <CategoryDonut counts={o.by_category} />
        </div>
      </div>

      <div className={CARD}>
        <h3 className="font-bold text-gray-900 text-base flex items-center gap-2"><MapPin className="h-4 w-4 text-emerald-600" /> Complaints by Ward</h3>
        {o.by_area.length ? <WardChart data={o.by_area} /> : <p className="text-sm text-gray-600">No complaints in this period.</p>}
      </div>

      {/* Forecast */}
      <div className={CARD}>
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
          <div>
            <h3 className="font-bold text-gray-900 text-base flex items-center gap-2"><TrendingUp className="h-5 w-5 text-emerald-600" /> 7-Day City Demand Forecast</h3>
            <p className="text-sm text-gray-600">Expected complaints across all 8 wards.</p>
          </div>
          {model && (
            <div className="px-3 py-2 bg-emerald-50 text-emerald-900 rounded-2xl border border-emerald-200 text-xs font-semibold flex items-center gap-2">
              <Cpu className="h-4 w-4 text-emerald-600 shrink-0" />
              <span>XGBoost, off by {model.mae} complaints per ward per day on average</span>
            </div>
          )}
        </div>

        {future.error ? <LoadError message={future.error} onRetry={future.reload} /> : !future.data ? <LoadingSpinner className="py-24" /> : (
          <>
            <ForecastChart data={cityForecast(future.data.rows)} />
            <p className="p-3 bg-slate-50 rounded-2xl border border-slate-200 text-xs text-gray-700 flex items-start gap-2">
              <Info className="h-4 w-4 text-emerald-600 shrink-0" />
              <span>
                The model learned from {model.history_records.toLocaleString('en-IN')} simulated records ({formatDay(model.history_start)} to {formatDay(model.history_end, { day: 'numeric', month: 'short', year: 'numeric' })}), so these numbers
                show how the forecast works and are not a prediction for the real city. Simply repeating last week would be off by {model.baseline_mae}.
              </span>
            </p>
          </>
        )}
      </div>

      {wards.length > 0 && (
        <div className={CARD}>
          <h3 className="font-bold text-gray-900 text-base">Forecast by Ward, Next 7 Days</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3">
            {wards.map((w) => (
              <div key={w.area} className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80">
                <div className="flex items-start justify-between gap-2">
                  <h4 className="font-bold text-gray-900 text-sm">{w.area}</h4>
                  <span className={`text-[11px] font-bold px-2 py-0.5 rounded-full whitespace-nowrap ${w.total > average * 1.15 ? 'bg-amber-100 text-amber-950' : 'bg-emerald-100 text-emerald-900'}`}>
                    {w.total > average * 1.15 ? 'Add a squad' : 'Routine'}
                  </span>
                </div>
                <p className="text-2xl font-bold text-gray-900 mt-2">{Math.round(w.total)}</p>
                <p className="text-xs text-gray-600">complaints, busiest on {formatDay(w.peak.forecast_date, { weekday: 'short', day: 'numeric', month: 'short' })}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
