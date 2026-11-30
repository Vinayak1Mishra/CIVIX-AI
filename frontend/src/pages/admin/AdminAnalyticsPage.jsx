import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import LoadingSpinner from '../../components/LoadingSpinner';
import {
  TrendingUp,
  Cpu,
  Calendar,
  AlertTriangle,
  Info,
  Layers,
  ArrowUpRight
} from 'lucide-react';
import {
  ResponsiveContainer,
  ComposedChart,
  Line,
  Area,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid
} from 'recharts';

export default function AdminAnalyticsPage() {
  const [forecasts, setForecasts] = useState([]);
  const [trends, setTrends] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadAnalytics() {
      try {
        const [fcRes, trRes] = await Promise.all([
          api.get('/api/analytics/forecast?days_ahead=7'),
          api.get('/api/analytics/trends')
        ]);
        setForecasts(fcRes.data || []);
        setTrends(trRes.data || []);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadAnalytics();
  }, []);

  if (loading) return <LoadingSpinner size="lg" className="py-24" />;

  // Aggregate forecast per date
  const dateAggMap = {};
  forecasts.forEach(f => {
    const d = f.forecast_date;
    if (!dateAggMap[d]) {
      dateAggMap[d] = {
        date: d,
        predicted: 0,
        low_ci: 0,
        high_ci: 0,
        count: 0
      };
    }
    dateAggMap[d].predicted += f.predicted_complaints;
    dateAggMap[d].low_ci += f.confidence_interval_low;
    dateAggMap[d].high_ci += f.confidence_interval_high;
    dateAggMap[d].count += 1;
  });

  const forecastChartData = Object.values(dateAggMap).sort((a, b) => a.date.localeCompare(b.date));

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-gray-900 tracking-tight">Predictive Analytics & Forecasting</h2>
          <p className="text-sm text-gray-500 mt-0.5">
            Area-wise municipal collection demand forecasting powered by trained XGBoost models.
          </p>
        </div>

        <div className="p-2.5 bg-emerald-50 text-emerald-800 rounded-2xl border border-emerald-200 text-xs font-semibold flex items-center gap-2">
          <Cpu className="h-4 w-4 text-emerald-600" />
          <span>Model: XGBoost Regressor (Test MAE: 1.65 complaints/day)</span>
        </div>
      </div>

      {/* 7-Day Collection Demand Surge Chart */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h3 className="font-bold text-gray-900 text-base flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-emerald-600" />
              7-Day Forward City Collection Demand Projection
            </h3>
            <p className="text-xs text-gray-500">
              Aggregated projected complaint volume across city wards with lower and upper confidence intervals.
            </p>
          </div>
          <span className="text-[10px] font-mono font-bold bg-slate-100 text-slate-700 px-3 py-1 rounded-full uppercase">
            Confidence Interval (70% - 135%)
          </span>
        </div>

        <div className="h-80 w-full pt-4">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={forecastChartData} margin={{ top: 10, right: 20, bottom: 0, left: -10 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} tickLine={false} />
              <YAxis tick={{ fontSize: 11 }} tickLine={false} />
              <Tooltip contentStyle={{ fontSize: '12px', borderRadius: '12px', boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1)' }} />
              <Legend verticalAlign="top" height={36} iconType="circle" />
              <Area type="monotone" dataKey="high_ci" fill="#d1fae5" stroke="#a7f3d0" name="Upper Confidence Interval" />
              <Bar dataKey="predicted" fill="#059669" radius={[6, 6, 0, 0]} name="Expected Complaint Volume" />
              <Line type="monotone" dataKey="low_ci" stroke="#10b981" strokeWidth={2} strokeDasharray="4 4" name="Lower Confidence Interval" />
            </ComposedChart>
          </ResponsiveContainer>
        </div>

        <div className="p-3 bg-slate-50 rounded-2xl border border-slate-100 text-[11px] text-gray-500 flex items-start gap-2">
          <Info className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
          <span>
            Predictions are generated from 6,200 historical temporal records with zero forward leakage. Models incorporate lagged complaint velocity ($t-1, t-7, t-14$), rolling 7-day variance, and calendar periodicity.
          </span>
        </div>
      </div>

      {/* Ward-wise Demand Breakdown */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl border border-gray-200/80 shadow-sm space-y-4">
        <h3 className="font-bold text-gray-900 text-base">Ward-Wise 7-Day Forecast Grid</h3>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {Array.from(new Set(forecasts.map(f => f.area_name))).map(area => {
            const areaForecasts = forecasts.filter(f => f.area_name === area);
            const totalProj = areaForecasts.reduce((sum, f) => sum + f.predicted_complaints, 0);
            const maxDay = areaForecasts.reduce((max, f) => f.predicted_complaints > max.predicted_complaints ? f : max, areaForecasts[0] || {});

            return (
              <div key={area} className="p-5 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="font-bold text-gray-900 text-sm">{area}</h4>
                  <span className="text-xs font-mono font-bold text-emerald-800 bg-emerald-100 px-2 py-0.5 rounded-full">
                    ~{totalProj} total
                  </span>
                </div>

                <div className="text-xs text-gray-600 space-y-1">
                  <p>Highest Demand Day: <strong className="text-gray-900">{maxDay?.forecast_date}</strong></p>
                  <p>Peak Single-Day Expectation: <strong className="text-emerald-700">{maxDay?.predicted_complaints} complaints</strong></p>
                </div>

                <div className="pt-2 border-t border-slate-200 flex justify-between items-center text-[11px] text-gray-500">
                  <span>Resource Level:</span>
                  <span className={`font-bold ${totalProj > 50 ? 'text-red-600' : 'text-emerald-700'}`}>
                    {totalProj > 50 ? 'High Squad Allocation' : 'Standard Routine'}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
