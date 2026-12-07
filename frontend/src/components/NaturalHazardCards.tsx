import React from 'react';
import {
  GlobeAmericasIcon,
  CloudArrowDownIcon,
  CloudIcon,
  ExclamationTriangleIcon,
  SunIcon,
  MegaphoneIcon,
  ArrowUpIcon,
  ArrowPathIcon,
  BoltIcon,
  LifebuoyIcon,
  FireIcon,
  ArrowsUpDownIcon,
  HomeModernIcon,
} from '@heroicons/react/24/outline';
import clsx from 'clsx';
import { Card, Badge as UiBadge } from './ui';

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
  lat?: number;
  lon?: number;
}

interface NearbyEvent {
  name: string | null;
  lat?: number;
  lon?: number;
  distance_km: number;
  alert_level?: string | null;
  level?: Level;
  summary?: string | null;
  severity?: string | null;
  report_url?: string | null;
}

interface TsunamiBulletin {
  region: string | null;
  updated: string | null;
  category: string | null;
  magnitude: number | null;
  level: Level;
  distance_km: number;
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
    recent?: Quake[];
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
  // Newer sections: optional so an older server reply still renders.
  tropical_cyclones?: Section & {
    radius_km?: number;
    nearest?: NearbyEvent | null;
    active_worldwide?: number | null;
    alerts?: HazardAlert[];
  };
  tornado?: Section & {
    probability_pct?: number | null;
    severe_storm_outlook?: { code: string | null; label: string | null } | null;
    alerts?: HazardAlert[];
  };
  tsunami?: Section & {
    radius_km?: number;
    latest?: TsunamiBulletin | null;
    alerts?: HazardAlert[];
    coverage_note?: string;
  };
  volcano?: Section & {
    radius_km?: number;
    nearest?: NearbyEvent | null;
    alerts?: HazardAlert[];
    partial?: boolean;
  };
  temperature?: Section & {
    feels_like_max_today_c?: number | null;
    feels_like_min_today_c?: number | null;
    heat_level?: Level;
    cold_level?: Level;
    heat_alerts?: HazardAlert[];
    cold_alerts?: HazardAlert[];
  };
  smoke?: Section & {
    overhead?: 'Light' | 'Medium' | 'Heavy' | null;
    nearby_km?: number | null;
    nearby_density?: string | null;
    map_date?: string | null;
  };
  radon?: Section & {
    zone?: 1 | 2 | 3;
    meaning?: string;
    county?: string | null;
    advice?: string;
    test_kit_url?: string;
    zone_map_url?: string;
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

export const Badge: React.FC<{ level?: string | null; text?: string }> = ({ level, text }) => (
  <UiBadge variant="outline" className={levelColor(level)}>
    {text || (level ? LEVEL_TEXT[level] || level : 'Unknown')}
  </UiBadge>
);

export const Row: React.FC<{ label: string; children: React.ReactNode }> = ({ label, children }) => (
  <div className="flex justify-between items-center">
    <span className="text-sm text-gray-600">{label}</span>
    <span className="font-medium text-right">{children}</span>
  </div>
);

export const Unavailable: React.FC<{ note?: string | null }> = ({ note }) => (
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

export const Source: React.FC<{ text?: string }> = ({ text }) =>
  text ? <p className="text-xs text-gray-500">Source: {text}</p> : null;

export const CardHeader: React.FC<{ icon: React.ElementType; color: string; title: string }> = ({ icon: Icon, color, title }) => (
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
// One number in °F, with °C underneath in small grey text.
export const Temp: React.FC<{ c: number }> = ({ c }) => (
  <span className="inline-flex flex-col items-end leading-tight">
    <span>{Math.round(c * 1.8 + 32)}°F</span>
    <span className="text-xs font-normal text-gray-500">{Math.round(c)}°C</span>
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
  <Card className="p-6">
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
  </Card>
);

const FloodCard: React.FC<{ data: NaturalHazards['flood'] }> = ({ data }) => (
  <Card className="p-6">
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
  </Card>
);

const SnowWindCard: React.FC<{ data: NaturalHazards['snow_wind'] }> = ({ data }) => (
  <Card className="p-6">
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
        {/* The gust figure itself is shown once, on the Weather card. */}
        <Row label="Wind risk"><Badge level={data.wind_level} /></Row>
        <AlertList alerts={[...(data.winter_alerts || []), ...(data.wind_alerts || [])]} />
        <Source text={data.source} />
      </div>
    )}
  </Card>
);

const AvalancheCard: React.FC<{ data: NaturalHazards['avalanche'] }> = ({ data }) => (
  <Card className="p-6">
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
  </Card>
);

const DroughtCard: React.FC<{ data: NaturalHazards['drought'] }> = ({ data }) => (
  <Card className="p-6">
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
  </Card>
);

const TropicalCard: React.FC<{ data: NaturalHazards['tropical_cyclones'] }> = ({ data }) => (
  <Card className="p-6">
    <CardHeader icon={ArrowPathIcon} color="text-cyan-600" title="Hurricanes & Tropical Storms" />
    {!data?.available ? <Unavailable note={data?.note} /> : (
      <div className="space-y-3">
        <Row label="Risk here"><Badge level={data.level} /></Row>
        {data.nearest ? (
          <>
            <Row label="Nearest storm">{data.nearest.distance_km} km away</Row>
            <p className="text-xs text-gray-600">
              {data.nearest.name}{data.nearest.severity ? ` · ${data.nearest.severity}` : ''}
            </p>
          </>
        ) : data.radius_km ? (
          <p className="text-xs text-gray-500">No active storm within {data.radius_km} km.</p>
        ) : null}
        {data.active_worldwide != null && <Row label="Active worldwide">{data.active_worldwide}</Row>}
        <AlertList alerts={data.alerts} />
        <Source text={data.source} />
      </div>
    )}
  </Card>
);

const TornadoCard: React.FC<{ data: NaturalHazards['tornado'] }> = ({ data }) => (
  <Card className="p-6">
    <CardHeader icon={BoltIcon} color="text-purple-600" title="Tornadoes" />
    {!data?.available ? <Unavailable note={data?.note} /> : (
      <div className="space-y-3">
        <Row label="Risk today"><Badge level={data.level} /></Row>
        <Row label="Tornado chance nearby">{data.probability_pct == null ? 'Not available' : data.probability_pct > 0 ? `${data.probability_pct}%` : 'Under 2%'}</Row>
        {data.severe_storm_outlook?.label && (
          <p className="text-xs text-gray-600">Storm outlook: {data.severe_storm_outlook.label}</p>
        )}
        <AlertList alerts={data.alerts} />
        <Source text={data.source} />
      </div>
    )}
  </Card>
);

const TsunamiCard: React.FC<{ data: NaturalHazards['tsunami'] }> = ({ data }) => (
  <Card className="p-6">
    <CardHeader icon={LifebuoyIcon} color="text-blue-700" title="Tsunamis" />
    {!data?.available ? <Unavailable note={data?.note} /> : (
      <div className="space-y-3">
        <Row label="Threat here"><Badge level={data.level} /></Row>
        {data.latest ? (
          <>
            <Row label="Latest bulletin">{data.latest.category}</Row>
            <p className="text-xs text-gray-600">
              {data.latest.magnitude ? `M${data.latest.magnitude.toFixed(1)}, ` : ''}
              {data.latest.region}, {data.latest.distance_km} km away &middot; {ago(data.latest.updated)}
            </p>
          </>
        ) : (
          <p className="text-xs text-gray-500">No tsunami bulletins for this area in the last 48 hours.</p>
        )}
        <AlertList alerts={data.alerts} />
        {data.coverage_note && <p className="text-xs text-gray-500">{data.coverage_note}</p>}
        <Source text={data.source} />
      </div>
    )}
  </Card>
);

const VolcanoCard: React.FC<{ data: NaturalHazards['volcano'] }> = ({ data }) => (
  <Card className="p-6">
    <CardHeader icon={FireIcon} color="text-red-600" title="Volcanoes" />
    {!data?.available ? <Unavailable note={data?.note} /> : (
      <div className="space-y-3">
        <Row label="Risk here"><Badge level={data.level} /></Row>
        {data.nearest ? (
          <>
            <Row label="Nearest active">{data.nearest.name}</Row>
            <Row label="Distance">{data.nearest.distance_km} km</Row>
            {data.nearest.alert_level && <Row label="Alert level">{data.nearest.alert_level}</Row>}
          </>
        ) : data.radius_km ? (
          <p className="text-xs text-gray-500">No restless volcano within {data.radius_km} km.</p>
        ) : null}
        <AlertList alerts={data.alerts} />
        {data.partial && <p className="text-xs text-gray-500">One volcano source did not answer, so this may be incomplete.</p>}
        <Source text={data.source} />
      </div>
    )}
  </Card>
);

const TemperatureCard: React.FC<{ data: NaturalHazards['temperature'] }> = ({ data }) => (
  <Card className="p-6">
    <CardHeader icon={ArrowsUpDownIcon} color="text-rose-500" title="Extreme Heat & Cold" />
    {!data?.available ? <Unavailable note={data?.note} /> : (
      <div className="space-y-3">
        <Row label="Heat risk"><Badge level={data.heat_level} /></Row>
        <Row label="Cold risk"><Badge level={data.cold_level} /></Row>
        {data.feels_like_max_today_c != null && (
          <Row label="Feels like, high today"><Temp c={data.feels_like_max_today_c} /></Row>
        )}
        {data.feels_like_min_today_c != null && (
          <Row label="Feels like, low today"><Temp c={data.feels_like_min_today_c} /></Row>
        )}
        <AlertList alerts={[...(data.heat_alerts || []), ...(data.cold_alerts || [])]} />
        <Source text={data.source} />
      </div>
    )}
  </Card>
);

const SmokeCard: React.FC<{ data: NaturalHazards['smoke'] }> = ({ data }) => (
  <Card className="p-6">
    <CardHeader icon={CloudIcon} color="text-gray-600" title="Wildfire Smoke" />
    {!data?.available ? <Unavailable note={data?.note} /> : (
      <div className="space-y-3">
        <Row label="Smoke overhead"><Badge level={data.level} text={data.overhead || 'None'} /></Row>
        {!data.overhead && data.nearby_km != null && (
          <p className="text-xs text-gray-600">{data.nearby_density} smoke about {data.nearby_km} km away.</p>
        )}
        {data.note && <p className="text-xs text-gray-500">{data.note}</p>}
        {data.map_date && <p className="text-xs text-gray-500">Satellite map of {data.map_date}</p>}
        <Source text={data.source} />
      </div>
    )}
  </Card>
);

const RadonCard: React.FC<{ data: NaturalHazards['radon'] }> = ({ data }) => (
  <Card className="p-6">
    <CardHeader icon={HomeModernIcon} color="text-amber-700" title="Radon" />
    {!data?.available ? (
      <div className="space-y-2">
        <Unavailable note={data?.note} />
        {data?.test_kit_url && (
          <a href={data.test_kit_url} target="_blank" rel="noopener noreferrer" className="block text-center text-xs text-primary-600 underline">
            Find a radon test kit
          </a>
        )}
      </div>
    ) : (
      <div className="space-y-3">
        <Row label={`EPA zone ${data.zone}`}><Badge level={data.level} /></Row>
        <p className="text-xs text-gray-600">{data.meaning}</p>
        {data.county && <p className="text-xs text-gray-500">{data.county}</p>}
        <p className="text-xs text-gray-600">{data.advice}</p>
        {data.test_kit_url && (
          <a href={data.test_kit_url} target="_blank" rel="noopener noreferrer" className="text-xs text-primary-600 underline">
            Find a radon test kit
          </a>
        )}
        <Source text={data.source} />
      </div>
    )}
  </Card>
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
        {hazards.tropical_cyclones && <TropicalCard data={hazards.tropical_cyclones} />}
        {hazards.tornado && <TornadoCard data={hazards.tornado} />}
        {hazards.tsunami && <TsunamiCard data={hazards.tsunami} />}
        {hazards.volcano && <VolcanoCard data={hazards.volcano} />}
        {hazards.temperature && <TemperatureCard data={hazards.temperature} />}
        {hazards.smoke && <SmokeCard data={hazards.smoke} />}
        {hazards.radon && <RadonCard data={hazards.radon} />}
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
