import React from 'react';
import {
  GlobeAmericasIcon,
  CloudArrowDownIcon,
  CloudIcon,
  ExclamationTriangleIcon,
  SunIcon,
  MegaphoneIcon,
  ArrowUpIcon,
} from '@heroicons/react/24/outline';
import clsx from 'clsx';

// Shape of GET /air-quality/hazards. Every section has `available`; when it is
// false, `note` says why (for example: only published for the United States).
type Level = 'none' | 'low' | 'moderate' | 'high' | 'severe' | null;

export interface HazardAlert {
  event: string;
  category: string;
  level: Level;
  headline?: string | null;
  expires?: string | null;
}

interface Section {
  available: boolean;
  level?: Level;
  note?: string | null;
  source?: string;
}

interface Quake {
  magnitude: number;
  place: string | null;
  time: string | null;
  distance_km: number;
  url?: string | null;
}

export interface NaturalHazards {
  in_us: boolean | null;
  alerts: HazardAlert[];
  alerts_available: boolean;
  alerts_note: string | null;
  earthquakes: Section & {
    count?: number;
    radius_km?: number;
    days?: number;
    min_magnitude?: number;
    largest?: Quake | null;
    nearest?: Quake | null;
  };
  flood: Section & { flood_alerts?: HazardAlert[]; flash_flood_alerts?: HazardAlert[] };
  avalanche: Section & {
    in_forecast_zone?: boolean;
    zone?: string | null;
    center?: string | null;
    danger?: string | null;
    travel_advice?: string | null;
    link?: string | null;
    alerts?: HazardAlert[];
  };
  drought: Section & {
    category?: string | null;
    label?: string;
    percent_area_in_drought?: number;
    county?: string | null;
    map_date?: string | null;
  };
  snow_wind: Section & {
    snow_depth_cm?: number | null;
    snowfall_next_48h_cm?: number | null;
    wind_gust_ms?: number | null;
    wind_gust_max_today_ms?: number | null;
    snow_level?: Level;
    wind_level?: Level;
    wind_direction_deg?: number | null;
    winter_alerts?: HazardAlert[];
    wind_alerts?: HazardAlert[];
  };
  space_weather: Section & {
    radio_blackout?: { scale: string | null; text: string | null };
    solar_radiation_storm?: { scale: string | null; text: string | null };
    geomagnetic_storm?: { scale: string | null; text: string | null };
    kp_index?: number | null;
    storm_level?: string | null;
    strongest_flare_24h?: { class: string; time: string } | null;
    latest_flare?: { class: string; time: string } | null;
    flares_24h?: number;
    solar_wind_speed_kms?: number | null;
    magnetic_field_bt_nt?: number | null;
    magnetic_field_bz_nt?: number | null;
  };
}

export const levelColor = (level?: string | null) => {
  switch ((level || '').toLowerCase()) {
    case 'none': case 'minimal': case 'low': case 'quiet': return 'text-green-600 bg-green-50';
    case 'moderate': case 'minor': case 'unsettled': return 'text-yellow-600 bg-yellow-50';
    case 'high': return 'text-orange-600 bg-orange-50';
    case 'severe': case 'strong': case 'very_high': return 'text-red-600 bg-red-50';
    default: return 'text-gray-600 bg-gray-50';
  }
};

const LEVEL_TEXT: Record<string, string> = {
  none: 'None', low: 'Low', moderate: 'Moderate', high: 'High', severe: 'Severe',
};

const Badge: React.FC<{ level?: string | null; text?: string }> = ({ level, text }) => (
  <span className={clsx('px-2 py-1 text-xs font-medium rounded-full capitalize', levelColor(level))}>
    {text || (level ? LEVEL_TEXT[level] || level : 'Unknown')}
  </span>
);

const Row: React.FC<{ label: string; children: React.ReactNode }> = ({ label, children }) => (
  <div className="flex justify-between items-center">
    <span className="text-sm text-gray-600">{label}</span>
    <span className="font-medium text-right">{children}</span>
  </div>
);

const Unavailable: React.FC<{ note?: string | null }> = ({ note }) => (
  <div className="text-center">
    <div className="text-2xl font-bold text-gray-400">&ndash;</div>
    <div className="text-xs text-gray-500 mt-1">{note || 'Data not available for this location.'}</div>
  </div>
);

const alertKind = (level: Level) =>
  level === 'high' || level === 'severe' ? 'Warning' : level === 'moderate' ? 'Watch' : 'Advisory';

const AlertList: React.FC<{ alerts?: HazardAlert[] }> = ({ alerts }) =>
  alerts && alerts.length > 0 ? (
    <div className="pt-2 border-t space-y-1">
      {alerts.map((a, i) => (
        <div key={i} className="flex justify-between items-center">
          <span className="text-xs text-gray-700">{a.event}</span>
          <Badge level={a.level} text={alertKind(a.level)} />
        </div>
      ))}
    </div>
  ) : null;

const Source: React.FC<{ text?: string }> = ({ text }) =>
  text ? <p className="text-xs text-gray-500">Source: {text}</p> : null;

const CardHeader: React.FC<{ icon: React.ElementType; color: string; title: string }> = ({ icon: Icon, color, title }) => (
  <div className="flex items-center mb-4">
    <Icon className={clsx('h-6 w-6 mr-2', color)} />
    <h3 className="text-lg font-semibold text-gray-900">{title}</h3>
  </div>
);

const mph = (ms: number) => Math.round(ms * 2.237);
const inches = (cm: number) => (cm / 2.54).toFixed(1);

const COMPASS = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE', 'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW'];
// Meteorological convention: degrees say where the wind comes FROM (0 = from the north).
export const compassPoint = (deg: number) => COMPASS[Math.round((((deg % 360) + 360) % 360) / 22.5) % 16];

// One number in mph, with metric underneath in small grey text.
export const Speed: React.FC<{ ms: number }> = ({ ms }) => (
  <span className="inline-flex flex-col items-end leading-tight">
    <span>{mph(ms)} mph</span>
    <span className="text-xs font-normal text-gray-500">{ms.toFixed(1)} m/s</span>
  </span>
);

// Arrow points the way the wind is blowing; the label names where it comes from.
export const WindDirection: React.FC<{ deg?: number | null }> = ({ deg }) =>
  deg == null ? null : (
    <span className="inline-flex items-center" title={`Wind from ${compassPoint(deg)} (${Math.round(deg)}°)`}>
      <ArrowUpIcon className="h-4 w-4 mr-1 text-gray-500" style={{ transform: `rotate(${(deg + 180) % 360}deg)` }} />
      from {compassPoint(deg)}
    </span>
  );

const Length: React.FC<{ cm: number }> = ({ cm }) => (
  <span className="inline-flex flex-col items-end leading-tight">
    <span>{inches(cm)} in</span>
    <span className="text-xs font-normal text-gray-500">{cm} cm</span>
  </span>
);
const ago = (iso?: string | null) => {
  if (!iso) return '';
  const hours = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 3_600_000));
  return hours < 1 ? 'under 1h ago' : hours < 48 ? `${hours}h ago` : `${Math.round(hours / 24)}d ago`;
};

// --- Alerts banner ----------------------------------------------------------

export const HazardAlertsBanner: React.FC<{ hazards: NaturalHazards | null }> = ({ hazards }) => {
  if (!hazards || !hazards.alerts || hazards.alerts.length === 0) return null;
  const urgent = hazards.alerts.some((a) => a.level === 'high' || a.level === 'severe');
  return (
    <div className={clsx('mb-6 p-4 rounded-lg border', urgent ? 'bg-red-50 border-red-200' : 'bg-amber-50 border-amber-200')}>
      <div className="flex items-center mb-2">
        <MegaphoneIcon className={clsx('h-5 w-5 mr-2', urgent ? 'text-red-600' : 'text-amber-600')} />
        <h3 className={clsx('text-base font-semibold', urgent ? 'text-red-800' : 'text-amber-800')}>
          Active weather alerts ({hazards.alerts.length})
        </h3>
      </div>
      <ul className="space-y-1">
        {hazards.alerts.map((a, i) => (
          <li key={i} className="text-sm text-gray-800">
            <span className="font-medium">{a.event}</span>
            {a.headline ? <span className="text-gray-600"> &middot; {a.headline}</span> : null}
          </li>
        ))}
      </ul>
      <p className="text-xs text-gray-500 mt-2">Source: National Weather Service</p>
    </div>
  );
};

// --- Cards --------------------------------------------------------------------

const EarthquakeCard: React.FC<{ data: NaturalHazards['earthquakes'] }> = ({ data }) => (
  <div className="card">
    <CardHeader icon={GlobeAmericasIcon} color="text-amber-600" title="Earthquakes" />
    {!data?.available ? <Unavailable note={data?.note} /> : (
      <div className="space-y-3">
        <div className="text-center">
          <div className="text-2xl font-bold text-gray-900">{data.count ?? 0}</div>
          <div className="text-xs text-gray-500">
            M{data.min_magnitude}+ within {data.radius_km} km, last {data.days} days
          </div>
        </div>
        <Row label="Activity"><Badge level={data.level} /></Row>
        {data.largest && (
          <Row label="Largest">M{data.largest.magnitude.toFixed(1)}, {data.largest.distance_km} km away</Row>
        )}
        {data.largest?.place && (
          <p className="text-xs text-gray-500">{data.largest.place} &middot; {ago(data.largest.time)}</p>
        )}
        <Source text={data.source} />
      </div>
    )}
  </div>
);

const FloodCard: React.FC<{ data: NaturalHazards['flood'] }> = ({ data }) => (
  <div className="card">
    <CardHeader icon={CloudArrowDownIcon} color="text-blue-600" title="Floods" />
    {!data?.available ? <Unavailable note={data?.note} /> : (
      <div className="space-y-3">
        <Row label="Flood risk"><Badge level={data.level} /></Row>
        <Row label="Flash flood alerts">{data.flash_flood_alerts?.length ?? 0}</Row>
        <Row label="Flood alerts">{data.flood_alerts?.length ?? 0}</Row>
        <AlertList alerts={[...(data.flash_flood_alerts || []), ...(data.flood_alerts || [])]} />
        {data.level === 'none' && <p className="text-xs text-gray-500">No flood watches or warnings in effect.</p>}
        <Source text={data.source} />
      </div>
    )}
  </div>
);

const SnowWindCard: React.FC<{ data: NaturalHazards['snow_wind'] }> = ({ data }) => (
  <div className="card">
    <CardHeader icon={CloudIcon} color="text-sky-500" title="Snow & Wind" />
    {!data?.available ? <Unavailable note={data?.note} /> : (
      <div className="space-y-3">
        <Row label="Snow"><Badge level={data.snow_level} /></Row>
        {data.snow_depth_cm != null && (
          <Row label="Snow on ground"><Length cm={data.snow_depth_cm} /></Row>
        )}
        {data.snowfall_next_48h_cm != null && (
          <Row label="Snowfall, next 48h"><Length cm={data.snowfall_next_48h_cm} /></Row>
        )}
        <Row label="Wind risk"><Badge level={data.wind_level} /></Row>
        {data.wind_gust_max_today_ms != null && (
          <Row label="Strongest gust today"><Speed ms={data.wind_gust_max_today_ms} /></Row>
        )}
        <AlertList alerts={[...(data.winter_alerts || []), ...(data.wind_alerts || [])]} />
        <Source text={data.source} />
      </div>
    )}
  </div>
);

const AvalancheCard: React.FC<{ data: NaturalHazards['avalanche'] }> = ({ data }) => (
  <div className="card">
    <CardHeader icon={ExclamationTriangleIcon} color="text-slate-600" title="Avalanche" />
    {!data?.available ? <Unavailable note={data?.note} /> : !data.in_forecast_zone ? (
      <div className="space-y-3">
        <Row label="Danger"><Badge level={data.level} text={data.level === 'none' ? 'Not rated' : undefined} /></Row>
        <p className="text-xs text-gray-500">{data.note}</p>
        <AlertList alerts={data.alerts} />
      </div>
    ) : (
      <div className="space-y-3">
        <Row label="Danger"><Badge level={data.level} text={data.danger || (data.level ? undefined : 'No rating')} /></Row>
        <Row label="Zone">{data.zone}</Row>
        {data.travel_advice && <p className="text-xs text-gray-600">{data.travel_advice}</p>}
        {data.note && <p className="text-xs text-gray-500">{data.note}</p>}
        <AlertList alerts={data.alerts} />
        {data.link ? (
          <a href={data.link} target="_blank" rel="noopener noreferrer" className="text-xs text-blue-600 hover:underline">
            Full forecast from {data.center || 'avalanche center'}
          </a>
        ) : <Source text={data.source} />}
      </div>
    )}
  </div>
);

const DroughtCard: React.FC<{ data: NaturalHazards['drought'] }> = ({ data }) => (
  <div className="card">
    <CardHeader icon={SunIcon} color="text-orange-500" title="Drought" />
    {!data?.available ? <Unavailable note={data?.note} /> : (
      <div className="space-y-3">
        <div className="text-center">
          <div className="text-2xl font-bold text-gray-900">{data.category || 'None'}</div>
          <div className="text-xs text-gray-500">{data.label}</div>
        </div>
        <Row label="Level"><Badge level={data.level} /></Row>
        <Row label="County in drought">{data.percent_area_in_drought ?? 0}%</Row>
        <p className="text-xs text-gray-500">
          {data.county}{data.map_date ? ` · map of ${data.map_date}` : ''}
        </p>
        <Source text={data.source} />
      </div>
    )}
  </div>
);

export const NaturalHazardCards: React.FC<{ hazards: NaturalHazards | null; loading: boolean }> = ({ hazards, loading }) => {
  if (loading && !hazards) {
    return <p className="text-sm text-gray-500 mb-8">Loading natural hazards&hellip;</p>;
  }
  if (!hazards) {
    return <p className="text-sm text-gray-500 mb-8">Natural hazard data is unavailable right now.</p>;
  }
  return (
    <div className="mb-8">
      <h2 className="text-xl font-semibold text-gray-900 mb-4">Natural Hazards</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6">
        <EarthquakeCard data={hazards.earthquakes} />
        <FloodCard data={hazards.flood} />
        <SnowWindCard data={hazards.snow_wind} />
        <AvalancheCard data={hazards.avalanche} />
        <DroughtCard data={hazards.drought} />
      </div>
    </div>
  );
};

// Extra rows for the existing Solar Activity card.
export const SpaceWeatherRows: React.FC<{ data?: NaturalHazards['space_weather'] | null }> = ({ data }) => {
  if (!data?.available) return null;
  const flare = data.strongest_flare_24h;
  const scales = [data.radio_blackout?.scale, data.solar_radiation_storm?.scale, data.geomagnetic_storm?.scale]
    .filter(Boolean)
    .join(' ');
  return (
    <>
      <Row label="Strongest flare, 24h">{flare ? flare.class : 'None'}</Row>
      {scales && <Row label="NOAA scales">{scales}</Row>}
      {data.magnetic_field_bt_nt != null && (
        <Row label="Magnetic field">
          {data.magnetic_field_bt_nt} nT{data.magnetic_field_bz_nt != null ? ` (Bz ${data.magnetic_field_bz_nt})` : ''}
        </Row>
      )}
    </>
  );
};

export default NaturalHazardCards;
