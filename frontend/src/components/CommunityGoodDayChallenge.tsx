import React, { useEffect, useState } from 'react';
import { getTodayDate } from '../utils/dailyReset';
import { Button, Card } from './ui';

interface DayFeeling {
  date: string;
  emoji: string;
  label: string;
}

const STORAGE_KEY = 'dailyFeelings';

const FEELINGS = [
  { emoji: '😃', label: 'Great!', name: 'Great days', color: '#5E9E6B' },
  { emoji: '😊', label: 'Good', name: 'Good days', color: '#7FA7C9' },
  { emoji: '😐', label: 'Okay', name: 'Okay days', color: '#C9A43A' },
];

const readFeelings = (): DayFeeling[] => {
  try {
    const parsed = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
};

// The answers from the last 7 calendar days, today included.
const lastSevenDays = (all: DayFeeling[]) => {
  const cutoff = new Date();
  cutoff.setUTCDate(cutoff.getUTCDate() - 6);
  const from = cutoff.toISOString().split('T')[0];
  return all.filter(f => f.date >= from);
};

/**
 * Good Day Challenge. The counts are this person's own answers, saved in this
 * browser. Nothing here is shared or compared with other people.
 */
const CommunityGoodDayChallenge: React.FC = () => {
  const [feelings, setFeelings] = useState<DayFeeling[]>([]);

  useEffect(() => {
    setFeelings(readFeelings());
  }, []);

  const today = getTodayDate();
  const todays = feelings.find(f => f.date === today);
  const week = lastSevenDays(feelings);
  const counts = FEELINGS.map(f => week.filter(w => w.label === f.label).length);

  const choose = (emoji: string, label: string) => {
    const next = readFeelings().filter(f => f.date !== today);
    next.push({ date: today, emoji, label });
    next.sort((a, b) => (a.date < b.date ? -1 : 1));
    const kept = next.slice(-30);
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(kept)); } catch { /* storage blocked */ }
    setFeelings(kept);
  };

  return (
    <Card className="flex h-full flex-col p-6">
      <h3 className="m-0 text-lg font-semibold tracking-tight text-foreground">Good Day Challenge</h3>
      <p className="m-0 mt-0.5 text-sm text-muted-foreground">
        {todays ? 'You can change today\'s answer any time.' : 'How do you feel today?'}
      </p>

      <div className="mt-4 grid grid-cols-3 gap-3">
        {FEELINGS.map(f => (
          <Button
            key={f.label}
            variant="tile"
            aria-pressed={todays?.label === f.label}
            className="flex-col gap-1 px-2 py-4 text-center"
            onClick={() => choose(f.emoji, f.label)}
          >
            <span className="text-3xl leading-none" aria-hidden>{f.emoji}</span>
            <span className="text-xs font-semibold">{f.label}</span>
          </Button>
        ))}
      </div>

      {week.length > 0 && (
        <div className="mt-5 border-t border-border pt-4">
          <p className="m-0 mb-3 text-xs text-muted-foreground">
            Your answers, last 7 days ({week.length} of 7 answered). Saved only in this browser.
          </p>
          <ul className="m-0 list-none space-y-2 p-0">
            {FEELINGS.map((f, i) => (
              <li key={f.label} className="grid grid-cols-[1.5rem_6rem_minmax(0,1fr)_1.5rem] items-center gap-2 text-sm">
                <span aria-hidden>{f.emoji}</span>
                <span className="text-muted-foreground">{f.name}</span>
                <span className="h-1.5 overflow-hidden rounded-full bg-muted">
                  <span className="block h-full rounded-full" style={{ width: `${(counts[i] / 7) * 100}%`, background: f.color }} />
                </span>
                <span className="text-right tabular-nums text-foreground">{counts[i]}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  );
};

export default CommunityGoodDayChallenge;
