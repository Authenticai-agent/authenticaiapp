import React, { useEffect, useState } from 'react';
import clsx from 'clsx';
import { airQualityAPI } from '../services/api';
import { Card } from './ui';

// Shape of GET /air-quality/window-advice.
type Rating = 'good' | 'fair' | 'closed';

export interface WindowHour {
  time: string; // local time at the location, "2026-12-06T19:00"
  rating: Rating;
  reason: string | null;
  us_aqi: number | null;
  pm25: number | null;
  pollen_level: string | null;
  temperature_c: number | null;
  precipitation_mm: number | null;
}

export interface WindowAdvice {
  available: boolean;
  note?: string;
  verdict?: 'open_now' | 'air_briefly' | 'keep_closed';
  message?: string;
  best_window?: { start: string; end: string | null; hours: number; rating: Rating } | null;
  pollen_considered?: boolean;
  pollen_note?: string | null;
  hours?: WindowHour[];
  rules?: string;
  source?: string;
}

const HEADLINE: Record<string, string> = {
  open_now: 'Open the windows',
  air_briefly: 'Air out briefly',
  keep_closed: 'Keep windows closed',
};

const VERDICT_STYLE: Record<string, string> = {
  open_now: 'bg-green-50 border-green-200 text-green-800',
  air_briefly: 'bg-yellow-50 border-yellow-200 text-yellow-800',
  keep_closed: 'bg-red-50 border-red-200 text-red-800',
};

const BAR: Record<Rating, string> = {
  good: 'bg-green-400',
  fair: 'bg-yellow-300',
  closed: 'bg-red-300',
};

export const hourLabel = (time: string) => {
  const h = Number(time.slice(11, 13));
  return `${h % 12 || 12}${h < 12 ? 'am' : 'pm'}`;
};

export const WindowAdviceView: React.FC<{ advice: WindowAdvice | null; loading?: boolean }> = ({ advice, loading }) => {
  if (loading && !advice) {
    return <Card className="p-6 mb-8"><p className="text-sm text-gray-500">Checking when to open the windows&hellip;</p></Card>;
  }
  if (!advice || !advice.available || !advice.verdict) {
    return (
      <Card className="p-6 mb-8">
        <h3 className="text-lg font-semibold text-gray-900 mb-1">Open the windows?</h3>
        <p className="text-sm text-gray-500">{advice?.note || 'Window advice is unavailable right now.'}</p>
      </Card>
    );
  }
  const hours = advice.hours || [];
  return (
    <div className={clsx('rounded-lg border p-5 mb-8', VERDICT_STYLE[advice.verdict])}>
      <h3 className="text-lg font-semibold">{HEADLINE[advice.verdict]}</h3>
      <p className="text-sm mt-1">{advice.message}</p>

      {hours.length > 0 && (
        <div className="mt-4" aria-label="Next 24 hours">
          <div className="flex gap-0.5">
            {hours.map((h) => (
              <div
                key={h.time}
                className={clsx('flex-1 h-6 rounded-sm', BAR[h.rating])}
                title={`${hourLabel(h.time)}: ${h.rating}${h.reason ? `, ${h.reason}` : ''}`}
              />
            ))}
          </div>
          <div className="flex mt-1 text-[10px] text-gray-600">
            {hours.map((h, i) => (
              <div key={h.time} className="flex-1 text-left">{i % 3 === 0 ? hourLabel(h.time) : ''}</div>
            ))}
          </div>
          <div className="flex gap-4 mt-2 text-xs text-gray-600">
            <span className="flex items-center"><span className="w-3 h-3 rounded-sm bg-green-400 mr-1" />Open</span>
            <span className="flex items-center"><span className="w-3 h-3 rounded-sm bg-yellow-300 mr-1" />Air out briefly</span>
            <span className="flex items-center"><span className="w-3 h-3 rounded-sm bg-red-300 mr-1" />Keep closed</span>
          </div>
        </div>
      )}

      {advice.pollen_note && <p className="text-xs text-gray-600 mt-3">{advice.pollen_note}</p>}
      {advice.rules && <p className="text-xs text-gray-500 mt-1">{advice.rules}</p>}
      {advice.source && <p className="text-xs text-gray-500">Source: {advice.source}. Times are local to this place.</p>}
    </div>
  );
};

const WindowAdviceCard: React.FC<{ lat?: number; lon?: number }> = ({ lat, lon }) => {
  const [advice, setAdvice] = useState<WindowAdvice | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (lat == null || lon == null) return;
    let cancelled = false;
    setLoading(true);
    airQualityAPI
      .getWindowAdvice(lat, lon)
      .then((res) => { if (!cancelled) setAdvice(res?.data || null); })
      .catch(() => { if (!cancelled) setAdvice(null); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [lat, lon]);

  return <WindowAdviceView advice={advice} loading={loading} />;
};

export default WindowAdviceCard;
