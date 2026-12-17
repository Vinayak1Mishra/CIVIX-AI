import React from 'react';
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, ComposedChart, LabelList, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis
} from 'recharts';
import { formatDay } from '../lib/format';
import { categoryColor } from '../lib/options';

const TICK = { fontSize: 12, fill: '#4b5563' };
const GRID = <CartesianGrid vertical={false} stroke="#e5e7eb" />;
const long = { weekday: 'short', day: 'numeric', month: 'short' };
const plural = (n) => `${n} complaint${n === 1 ? '' : 's'}`;

function TipBox({ title, children }) {
  return (
    <div className="bg-white border border-gray-200 shadow-lg rounded-xl px-3 py-2 text-xs text-gray-700">
      <p className="font-bold text-gray-900 capitalize">{title}</p>
      {children}
    </div>
  );
}
const tip = (render) => ({ active, payload, label }) => (active && payload?.length ? render(payload[0].payload, label) : null);

export function TrendChart({ data, height = 260 }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 10, right: 8, left: -24, bottom: 0 }}>
        <defs>
          <linearGradient id="trendFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#10b981" stopOpacity={0.35} />
            <stop offset="100%" stopColor="#10b981" stopOpacity={0.03} />
          </linearGradient>
        </defs>
        {GRID}
        <XAxis dataKey="date" tick={TICK} tickLine={false} axisLine={false} minTickGap={36} tickFormatter={(d) => formatDay(d)} />
        <YAxis tick={TICK} tickLine={false} axisLine={false} allowDecimals={false} />
        <Tooltip content={tip((p) => <TipBox title={formatDay(p.date, long)}><p>{plural(p.count)}</p></TipBox>)} />
        <Area type="linear" dataKey="count" stroke="#059669" strokeWidth={2} fill="url(#trendFill)" activeDot={{ r: 5, stroke: '#fff', strokeWidth: 2 }} isAnimationActive={false} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function CategoryDonut({ counts }) {
  const data = Object.entries(counts).map(([name, value]) => ({ name, value })).sort((a, b) => b.value - a.value);
  const total = data.reduce((sum, d) => sum + d.value, 0);
  if (!total) return <p className="text-sm text-gray-600 py-16 text-center">No complaints in this period.</p>;
  return (
    <div className="flex flex-col sm:flex-row items-center gap-6 min-h-[260px]">
      <div className="relative h-52 w-52 shrink-0">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie data={data} dataKey="value" innerRadius={64} outerRadius={96} paddingAngle={1.5} stroke="#fff" strokeWidth={2} startAngle={90} endAngle={-270} isAnimationActive={false}>
              {data.map((d) => <Cell key={d.name} fill={categoryColor(d.name)} />)}
            </Pie>
            <Tooltip wrapperStyle={{ zIndex: 5 }} content={tip((p) => <TipBox title={p.name}><p>{plural(p.value)}, {Math.round((p.value / total) * 100)}%</p></TipBox>)} />
          </PieChart>
        </ResponsiveContainer>
        <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
          <span className="text-3xl font-bold text-gray-900">{total}</span>
          <span className="text-xs text-gray-600">complaints</span>
        </div>
      </div>
      <ul className="w-full text-sm divide-y divide-gray-100">
        {data.map((d) => (
          <li key={d.name} className="flex items-center gap-2.5 py-1.5">
            <span className="h-3 w-3 rounded-sm shrink-0" style={{ background: categoryColor(d.name) }} />
            <span className="capitalize text-gray-800 flex-1">{d.name}</span>
            <span className="text-gray-600 tabular-nums">{d.value}</span>
            <span className="font-semibold text-gray-900 tabular-nums w-11 text-right">{Math.round((d.value / total) * 100)}%</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Bars for the expected number, with the likely range behind them. */
export function ForecastChart({ data }) {
  return (
    <>
      <div className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-gray-700">
        <span className="flex items-center gap-2"><span className="h-3 w-3 rounded-sm bg-emerald-600" /> Expected complaints</span>
        <span className="flex items-center gap-2"><span className="h-3 w-5 rounded-sm bg-emerald-200" /> Likely range (8 days out of 10)</span>
      </div>
      <ResponsiveContainer width="100%" height={310}>
        <ComposedChart data={data} margin={{ top: 24, right: 8, left: -24, bottom: 0 }}>
          {GRID}
          <XAxis dataKey="date" tick={TICK} tickLine={false} axisLine={false} tickFormatter={(d) => formatDay(d, { weekday: 'short', day: 'numeric' })} />
          <YAxis tick={TICK} tickLine={false} axisLine={false} allowDecimals={false} domain={[0, 'auto']} />
          <Tooltip cursor={{ fill: '#f1f5f9' }} content={tip((p) => (
            <TipBox title={formatDay(p.date, long)}>
              <p>About {Math.round(p.predicted)} complaints</p>
              <p>Likely {Math.round(p.range[0])} to {Math.round(p.range[1])}</p>
            </TipBox>
          ))} />
          <Area type="linear" dataKey="range" fill="#a7f3d0" fillOpacity={0.7} stroke="none" activeDot={false} isAnimationActive={false} />
          <Bar dataKey="predicted" fill="#059669" radius={[4, 4, 0, 0]} maxBarSize={44} isAnimationActive={false}>
            <LabelList dataKey="predicted" position="top" formatter={(v) => Math.round(v)} style={{ fontSize: 12, fontWeight: 700, fill: '#111827' }} />
          </Bar>
        </ComposedChart>
      </ResponsiveContainer>
    </>
  );
}

/** Complaints per ward: how many are cleaned, how many are not. */
export function WardChart({ data }) {
  const rows = data.map((d) => ({ ...d, open: d.total - d.resolved }));
  return (
    <>
      <div className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-gray-700">
        <span className="flex items-center gap-2"><span className="h-3 w-3 rounded-sm bg-emerald-600" /> Resolved</span>
        <span className="flex items-center gap-2"><span className="h-3 w-3 rounded-sm bg-slate-300" /> Not resolved</span>
      </div>
      <ResponsiveContainer width="100%" height={Math.max(160, rows.length * 38 + 30)}>
        <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 32, left: 0, bottom: 0 }} barSize={18}>
          <CartesianGrid horizontal={false} stroke="#e5e7eb" />
          <XAxis type="number" tick={TICK} tickLine={false} axisLine={false} allowDecimals={false} />
          <YAxis type="category" dataKey="area" tick={TICK} tickLine={false} axisLine={false} width={124} interval={0} />
          <Tooltip cursor={{ fill: '#f1f5f9' }} content={tip((p) => <TipBox title={p.area}><p>{p.resolved} of {p.total} resolved</p></TipBox>)} />
          <Bar dataKey="resolved" stackId="a" fill="#059669" stroke="#fff" isAnimationActive={false} />
          <Bar dataKey="open" stackId="a" fill="#cbd5e1" stroke="#fff" radius={[0, 4, 4, 0]} isAnimationActive={false}>
            <LabelList dataKey="total" position="right" style={{ fontSize: 12, fontWeight: 700, fill: '#111827' }} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </>
  );
}
