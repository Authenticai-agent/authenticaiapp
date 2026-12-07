import React from 'react';
import { Link } from 'react-router-dom';

/**
 * Full-bleed hero for the Evergreen theme: a drawn forest at dusk behind a
 * serif uppercase headline, letter-spaced labels and outlined fields.
 */

const ForestBackdrop: React.FC<{ height: number }> = ({ height }) => (
  <svg
    aria-hidden="true"
    viewBox={`0 0 1440 ${height}`}
    preserveAspectRatio="xMidYMid slice"
    className="absolute inset-0 h-full w-full"
  >
    <defs>
      <linearGradient id="eg-sky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#1B2622" />
        <stop offset="0.55" stopColor="#2A3A33" />
        <stop offset="1" stopColor="#0B100D" />
      </linearGradient>
      <linearGradient id="eg-fade" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0.45" stopColor="#0B100D" stopOpacity="0" />
        <stop offset="1" stopColor="#0B100D" stopOpacity="1" />
      </linearGradient>
      <linearGradient id="eg-left" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0" stopColor="#0B100D" stopOpacity="0.85" />
        <stop offset="0.6" stopColor="#0B100D" stopOpacity="0" />
      </linearGradient>
    </defs>
    <g transform={`scale(1 ${height / 860})`}>
      <rect width="1440" height="860" fill="url(#eg-sky)" />
      <path d="M0 330 L120 250 L210 290 L330 170 L420 230 L520 150 L600 210 L720 120 L840 200 L930 160 L1040 240 L1160 140 L1260 210 L1440 180 L1440 860 L0 860Z" fill="#3A4741" opacity="0.7" />
      <path d="M0 420 L90 380 L160 400 L260 330 L380 380 L470 340 L600 400 L700 330 L820 380 L940 310 L1060 360 L1180 300 L1300 350 L1440 320 L1440 860 L0 860Z" fill="#22302A" />
      <path d="M0 520 l20 -24 l14 10 l18 -30 l16 20 l22 -34 l18 26 l20 -18 l16 22 l24 -36 l18 28 l22 -20 l18 24 l20 -32 l16 18 l24 -26 l20 30 l18 -22 l22 26 l20 -34 l18 22 l24 -18 l16 28 l22 -30 l20 20 l18 -24 l24 32 l20 -28 l18 18 l22 -26 l16 24 l24 -32 l20 26 l18 -20 l22 22 l20 -30 l18 24 l24 -22 l16 28 l22 -34 l20 26 l18 -18 l24 22 l20 -28 l18 30 l22 -24 l16 20 l24 -30 l20 26 l18 -22 l22 28 l20 -26 l18 20 l24 -32 l16 26 l22 -20 l20 24 l18 -28 l24 22 l20 -18 l18 26 l22 -30 l20 24 l40 -10 L1440 860 L0 860Z" fill="#16211B" />
      <path d="M0 640 l26 -30 l20 14 l24 -38 l22 26 l28 -42 l22 30 l26 -22 l22 28 l30 -40 l22 32 l26 -24 l24 30 l28 -38 l22 22 l30 -30 l24 36 l22 -26 l28 30 l26 -40 l22 26 l30 -22 l22 34 l28 -36 l24 24 l22 -28 l30 38 l26 -32 l22 22 l28 -30 l22 28 l30 -38 l24 30 l22 -24 l28 26 l26 -36 l22 28 l30 -26 l22 32 l28 -40 l24 30 l22 -22 l30 26 l26 -32 l22 36 l28 -28 l22 24 l30 -36 l24 30 l22 -26 l28 32 l26 -30 l22 24 l30 -38 l40 20 L1440 860 L0 860Z" fill="#0F1712" />
      <rect width="1440" height="860" fill="url(#eg-left)" />
      <rect width="1440" height="860" fill="url(#eg-fade)" />
    </g>
  </svg>
);

interface EvergreenHeroProps {
  /** Small sand-colored line above the headline, usually the location label. */
  eyebrow?: React.ReactNode;
  title: React.ReactNode;
  lede?: React.ReactNode;
  /** Right-hand column, such as the big AQI number. */
  aside?: React.ReactNode;
  /** Form fields or buttons under the headline. */
  children?: React.ReactNode;
  /** Full-width strip along the bottom, such as the hazard icon row. */
  footer?: React.ReactNode;
  compact?: boolean;
}

const EvergreenHero: React.FC<EvergreenHeroProps> = ({ eyebrow, title, lede, aside, children, footer, compact }) => {
  const height = compact ? 420 : 860;
  return (
    <section className="eg-night relative overflow-hidden" style={{ minHeight: compact ? 360 : 640 }}>
      <ForestBackdrop height={height} />
      <div className={`relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 ${compact ? 'pt-16 pb-10' : 'pt-20 pb-10'}`}>
        <div className="flex flex-wrap items-end justify-between gap-10">
          <div className="min-w-0 flex-1 basis-[520px] max-w-2xl">
            {eyebrow && <div className="eg-label mb-5 text-sand">{eyebrow}</div>}
            <h1
              className={`eg-serif m-0 uppercase leading-[0.95] text-bone ${compact ? 'text-5xl sm:text-6xl' : 'text-6xl sm:text-7xl lg:text-[84px]'}`}
              style={{ fontWeight: 500 }}
            >
              {title}
            </h1>
            {lede && (
              <p className="eg-serif mt-6 mb-0 max-w-xl text-xl sm:text-2xl italic leading-snug text-[#D9D4C7]">{lede}</p>
            )}
            {children && <div className="mt-10">{children}</div>}
          </div>
          {aside && <div className="flex-none text-right">{aside}</div>}
        </div>
      </div>
      {footer && (
        <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="relative h-px bg-bone/30">
            <div className="absolute left-0 -top-px h-[3px] w-1/5 bg-bone" />
          </div>
          {footer}
        </div>
      )}
    </section>
  );
};

/* Line icons for the hazard row, drawn at 34px with a thin stroke. */
const ICONS: Record<string, React.ReactNode> = {
  smoke: <><path d="M6 22c0-4 3-6 6-6 1-4 4-6 7-6 4 0 7 3 7 7 3 0 4 2 4 4s-2 4-4 4H9c-2 0-3-1-3-3z" /><path d="M10 30h16" /></>,
  pollen: <><circle cx="17" cy="14" r="3" /><circle cx="17" cy="7" r="4" /><circle cx="24" cy="14" r="4" /><circle cx="10" cy="14" r="4" /><circle cx="17" cy="21" r="4" /><path d="M17 25v7" /></>,
  radon: <><path d="M5 16L17 6l12 10v14H5z" /><path d="M13 30v-8h8v8" /></>,
  quake: <path d="M2 18h7l3-8 4 16 4-12 3 4h9" />,
  window: <><rect x="6" y="5" width="22" height="24" /><path d="M17 5v24M6 17h11" /><path d="M22 12c2 0 3-1 3-3M22 19c3 0 5-2 5-5" /></>,
  map: <><path d="M3 8l9-4 10 4 9-4v22l-9 4-10-4-9 4z" /><path d="M12 4v22M22 8v22" /></>,
  weather: <><circle cx="12" cy="12" r="4" /><path d="M12 3v2M3 12h2M5.6 5.6l1.4 1.4M18.4 5.6L17 7" /><path d="M14 27h13a4 4 0 0 0 0-8 6 6 0 0 0-11.6-1.5A4.8 4.8 0 0 0 14 27z" /></>,
  vocs: <><path d="M13 4h8M14 4v9l-7 13a2 2 0 0 0 1.8 3h16.4a2 2 0 0 0 1.8-3L20 13V4" /><path d="M10 22h14" /></>,
  fire: <><path d="M17 3c1 5 7 8 7 15a7 7 0 0 1-14 0c0-4 2-6 3-8 1 3 3 4 3 4s-1-6 1-11z" /><path d="M17 31a3 3 0 0 0 3-3c0-2-3-4-3-6-1 2-3 4-3 6a3 3 0 0 0 3 3z" /></>,
  rain: <><path d="M9 19h16a5 5 0 0 0 0-10 7 7 0 0 0-13.4-1.5A5.5 5.5 0 0 0 9 19z" /><path d="M11 23l-2 5M17 23l-2 5M23 23l-2 5" /></>,
  solar: <><circle cx="17" cy="17" r="5" /><ellipse cx="17" cy="17" rx="14" ry="6" transform="rotate(-25 17 17)" /></>,
};

export interface HazardLink {
  icon: keyof typeof ICONS;
  label: string;
  note: string;
  to: string;
}

export const HazardIconRow: React.FC<{ items: HazardLink[] }> = ({ items }) => (
  <ul className="m-0 grid list-none grid-cols-2 gap-x-4 gap-y-8 px-0 pt-9 pb-11 text-center sm:grid-cols-3 lg:grid-cols-5">
    {items.map((item) => (
      <li key={item.label}>
        <Link to={item.to} className="group flex flex-col items-center gap-3 text-bone no-underline">
          <svg aria-hidden="true" width="34" height="34" viewBox="0 0 34 34" fill="none" stroke="currentColor" strokeWidth="1.2" className="transition-colors group-hover:text-sand">
            {ICONS[item.icon]}
          </svg>
          <span className="eg-label">{item.label}</span>
          <span className="text-xs text-[#BDB8AC]">{item.note}</span>
        </Link>
      </li>
    ))}
  </ul>
);

export default EvergreenHero;
