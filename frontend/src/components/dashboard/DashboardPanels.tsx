import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowDownRight, ArrowUpRight, Minus, Lightbulb, HeartHandshake } from 'lucide-react';
import { Card, Button } from '../ui';
import { cn } from '../../lib/utils';
import { indoorWellnessTips } from '../IndoorWellnessTip';
import DonationCTA from '../DonationCTA';

/* Shared building blocks for the user dashboard. Every number shown here comes
 * from the readings the page loaded; anything missing is shown as missing. */

// US EPA AQI categories. Colours are muted so they read on both night and day.
export const AQI_BANDS = [
  { max: 50, label: 'Good', color: '#5E9E6B' },
  { max: 100, label: 'Moderate', color: '#C9A43A' },
  { max: 150, label: 'Unhealthy for sensitive groups', color: '#D98636' },
  { max: 200, label: 'Unhealthy', color: '#C9503F' },
  { max: 300, label: 'Very unhealthy', color: '#91569C' },
  { max: 500, label: 'Hazardous', color: '#7E3040' },
];
export const aqiBand = (aqi: number) => AQI_BANDS.find(b => aqi <= b.max) || AQI_BANDS[AQI_BANDS.length - 1];

// Breathing risk bands, the same as backend/services/breathing_risk.py.
export const RISK_BANDS = [
  { max: 24, label: 'Low', color: '#5E9E6B' },
  { max: 49, label: 'Moderate', color: '#C9A43A' },
  { max: 74, label: 'High', color: '#D98636' },
  { max: 100, label: 'Very high', color: '#C9503F' },
];
export const riskBand = (score: number) => RISK_BANDS.find(b => score <= b.max) || RISK_BANDS[RISK_BANDS.length - 1];

export const SectionTitle: React.FC<{ title: string; note?: React.ReactNode; action?: React.ReactNode }> = ({ title, note, action }) => (
  <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
    <div>
      <h2 className="m-0 text-lg font-semibold tracking-tight text-foreground">{title}</h2>
      {note && <p className="m-0 mt-0.5 text-sm text-muted-foreground">{note}</p>}
    </div>
    {action}
  </div>
);

/** A headline figure with a label, a status line and an optional scale bar. */
export const MetricTile: React.FC<{
  label: string;
  value: string | number | null;
  unit?: string;
  status?: string | null;
  color?: string;
  scale?: { value: number; max: number } | null;
  footnote?: string;
}> = ({ label, value, unit, status, color, scale, footnote }) => (
  <Card className="flex h-full flex-col p-5">
    <p className="m-0 text-xs font-medium uppercase tracking-wide text-muted-foreground">{label}</p>
    <p className="m-0 mt-3 flex items-baseline gap-1.5 tabular-nums">
      <span className={cn('font-display text-5xl leading-none', value == null ? 'text-muted-foreground' : 'text-foreground')}>
        {value ?? '—'}
      </span>
      {value != null && unit && <span className="text-sm text-muted-foreground">{unit}</span>}
    </p>
    <p className="m-0 mt-2 flex items-center gap-2 text-sm text-foreground">
      {color && value != null && <span aria-hidden className="inline-block h-2.5 w-2.5 rounded-full" style={{ background: color }} />}
      <span className={value == null ? 'text-muted-foreground' : ''}>{value == null ? 'Not available' : status}</span>
    </p>
    {scale && (
      <div className="mt-auto pt-4">
        <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
          <div className="h-full rounded-full" style={{ width: `${Math.min(100, (scale.value / scale.max) * 100)}%`, background: color }} />
        </div>
      </div>
    )}
    {footnote && <p className="m-0 mt-3 text-xs text-muted-foreground">{footnote}</p>}
  </Card>
);

export interface PollutantRow {
  name: string;
  unit: string;
  now: number | null | undefined;
  tomorrow?: number | null;
  digits?: number;
}

const fmt = (v: number | null | undefined, d = 0) => (v == null || Number.isNaN(v) ? '—' : v.toFixed(d));

/** Pollutant readings now, with tomorrow's forecast where the forecast has it. */
export const PollutantTable: React.FC<{ rows: PollutantRow[]; hasForecast: boolean }> = ({ rows, hasForecast }) => (
  <div className="overflow-x-auto">
    <table className="w-full border-collapse text-sm tabular-nums">
      <thead>
        <tr className="border-b border-border text-left text-xs uppercase tracking-wide text-muted-foreground">
          <th className="py-2 pr-3 font-medium">Pollutant</th>
          <th className="py-2 px-3 text-right font-medium">Now</th>
          {hasForecast && <th className="py-2 px-3 text-right font-medium">Tomorrow</th>}
          {hasForecast && <th className="py-2 pl-3 text-right font-medium">Change</th>}
        </tr>
      </thead>
      <tbody>
        {rows.map(r => {
          const diff = r.now != null && r.tomorrow != null ? r.tomorrow - r.now : null;
          // A change under 5% of today's value counts as steady.
          const steady = diff != null && Math.abs(diff) <= Math.max(0.05 * Math.abs(r.now as number), 0.1);
          const Icon = diff == null || steady ? Minus : diff > 0 ? ArrowUpRight : ArrowDownRight;
          const tone = diff == null || steady ? 'text-muted-foreground' : diff > 0 ? 'text-[#D98636]' : 'text-[#5E9E6B]';
          return (
            <tr key={r.name} className="border-b border-border last:border-0">
              <td className="py-3 pr-3">
                <span className="font-medium text-foreground">{r.name}</span>
                <span className="ml-1.5 text-xs text-muted-foreground">{r.unit}</span>
              </td>
              <td className="py-3 px-3 text-right text-foreground">{fmt(r.now, r.digits)}</td>
              {hasForecast && <td className="py-3 px-3 text-right text-foreground">{fmt(r.tomorrow, r.digits)}</td>}
              {hasForecast && (
                <td className={cn('py-3 pl-3 text-right', tone)}>
                  <span className="inline-flex items-center gap-1">
                    <Icon className="h-4 w-4" aria-hidden />
                    {diff == null ? '—' : steady ? 'Steady' : `${diff > 0 ? '+' : ''}${diff.toFixed(r.digits ?? 0)}`}
                  </span>
                </td>
              )}
            </tr>
          );
        })}
      </tbody>
    </table>
  </div>
);

export interface RiskFactorView { factor: string; impact: number }

/** What adds up to today's breathing risk score, as the backend reported it. */
export const RiskDrivers: React.FC<{ factors: RiskFactorView[]; missing: string[]; score: number | null }> = ({ factors, missing, score }) => {
  if (score == null) {
    return <p className="m-0 text-sm text-muted-foreground">No risk score yet. It needs an air quality reading for this location.</p>;
  }
  const total = factors.reduce((a, f) => a + (f.impact || 0), 0) || 1;
  return (
    <div className="space-y-4">
      <ul className="m-0 list-none space-y-3 p-0">
        {factors.map(f => (
          <li key={f.factor}>
            <div className="mb-1 flex justify-between gap-3 text-sm">
              <span className="text-foreground">{f.factor}</span>
              <span className="tabular-nums text-muted-foreground">+{Math.round(f.impact)}</span>
            </div>
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
              <div className="h-full rounded-full bg-gold" style={{ width: `${(f.impact / total) * 100}%` }} />
            </div>
          </li>
        ))}
      </ul>
      <div className="flex flex-wrap gap-x-4 gap-y-1 border-t border-border pt-3 text-xs text-muted-foreground">
        {RISK_BANDS.map((b, i) => (
          <span key={b.label} className="inline-flex items-center gap-1.5">
            <span aria-hidden className="inline-block h-2 w-2 rounded-full" style={{ background: b.color }} />
            {b.label} {i === 0 ? 0 : RISK_BANDS[i - 1].max + 1}{i === RISK_BANDS.length - 1 ? '+' : `-${b.max}`}
          </span>
        ))}
      </div>
      {missing.length > 0 && (
        <p className="m-0 text-xs text-muted-foreground">Not available here, so not counted: {missing.join(', ')}.</p>
      )}
    </div>
  );
};

interface TrendPoint { date: string; score: number }
const TREND_KEY = 'breathingRiskTrendV2'; // shared with SmartScoreTrend
const localDate = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

/** The last seven days of scores this browser saw. Days without a visit stay empty. */
export const RiskHistory: React.FC<{ currentScore: number | null }> = ({ currentScore }) => {
  const [points, setPoints] = useState<TrendPoint[]>([]);
  useEffect(() => {
    let stored: TrendPoint[] = [];
    try { stored = JSON.parse(localStorage.getItem(TREND_KEY) || '[]'); } catch { stored = []; }
    if (currentScore != null) {
      const today = localDate(new Date());
      stored = stored.filter(p => p.date !== today).concat({ date: today, score: Math.round(currentScore) } as TrendPoint);
      stored.sort((a, b) => (a.date < b.date ? -1 : 1));
      stored = stored.slice(-30);
      try { localStorage.setItem(TREND_KEY, JSON.stringify(stored.map(p => ({ ...p, level: riskBand(p.score).label.toLowerCase() })))); } catch { /* storage full or blocked */ }
    }
    setPoints(stored);
  }, [currentScore]);

  const days = Array.from({ length: 7 }, (_, i) => {
    const d = new Date();
    d.setDate(d.getDate() - (6 - i));
    const key = localDate(d);
    return { key, label: i === 6 ? 'Today' : d.toLocaleDateString(undefined, { weekday: 'short' }), point: points.find(p => p.date === key) };
  });
  const seen = days.filter(d => d.point).length;

  return (
    <div>
      <div className="flex h-32 items-end gap-2" role="img" aria-label={`Breathing risk on the ${seen} of the last 7 days you opened the app`}>
        {days.map(d => (
          <div key={d.key} className="flex h-full flex-1 flex-col items-center justify-end gap-1">
            {d.point ? (
              <>
                <span className="text-xs tabular-nums text-foreground">{d.point.score}</span>
                <div className="w-full rounded-t-md" style={{ height: `${Math.max(4, d.point.score)}%`, background: riskBand(d.point.score).color }} />
              </>
            ) : (
              <div className="h-1 w-full rounded-full bg-muted" title="No visit that day" />
            )}
          </div>
        ))}
      </div>
      <div className="mt-2 flex gap-2">
        {days.map(d => (
          <span key={d.key} className="flex-1 text-center text-[11px] text-muted-foreground">{d.label}</span>
        ))}
      </div>
      <p className="m-0 mt-3 text-xs text-muted-foreground">
        Saved in this browser on the days you open the app. Days without a visit stay empty.
      </p>
    </div>
  );
};

/** One indoor tip a day, the same all day. */
export const TipOfTheDay: React.FC = () => {
  const now = new Date();
  const dayOfYear = Math.floor((now.getTime() - new Date(now.getFullYear(), 0, 0).getTime()) / 864e5);
  const tip = indoorWellnessTips[dayOfYear % indoorWellnessTips.length];
  return (
    <Card className="flex h-full items-start gap-4 p-5">
      <span className="flex h-10 w-10 flex-none items-center justify-center rounded-full bg-muted text-gold">
        <Lightbulb className="h-5 w-5" aria-hidden />
      </span>
      <div>
        <p className="m-0 text-xs font-medium uppercase tracking-wide text-muted-foreground">Indoor tip of the day</p>
        <p className="m-0 mt-1 text-sm leading-relaxed text-foreground">{tip.tip}</p>
      </div>
    </Card>
  );
};

/** A quiet support line; the full donation options open on request. */
export const SupportStrip: React.FC = () => {
  const [open, setOpen] = useState(false);
  return (
    <div className="space-y-4">
      <Card className="flex flex-wrap items-center justify-between gap-4 p-5">
        <div className="flex items-start gap-4">
          <span className="flex h-10 w-10 flex-none items-center justify-center rounded-full bg-muted text-gold">
            <HeartHandshake className="h-5 w-5" aria-hidden />
          </span>
          <div>
            <p className="m-0 text-sm font-medium text-foreground">AuthentiCare is free and has no ads</p>
            <p className="m-0 mt-0.5 text-sm text-muted-foreground">Donations pay for the data sources and servers.</p>
          </div>
        </div>
        <div className="flex gap-2">
          <Link to="/manage-donation" className="self-center text-sm text-muted-foreground underline-offset-4 hover:underline">Manage donation</Link>
          <Button variant="outline" size="sm" onClick={() => setOpen(o => !o)} aria-expanded={open}>
            {open ? 'Hide options' : 'Support the app'}
          </Button>
        </div>
      </Card>
      {open && <DonationCTA />}
    </div>
  );
};
