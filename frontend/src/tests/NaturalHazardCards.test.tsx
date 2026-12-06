import React from 'react';
import { render, screen } from '@testing-library/react';
import NaturalHazardCards, { HazardAlertsBanner, NaturalHazards, WindDirection, compassPoint } from '../components/NaturalHazardCards';

const US_ONLY = (what: string) =>
  `Official ${what} data is only published for the United States, so it is not available for this location.`;

const base: NaturalHazards = {
  in_us: true,
  alerts: [],
  alerts_available: true,
  alerts_note: null,
  earthquakes: {
    available: true, level: 'moderate', count: 3, radius_km: 300, days: 7, min_magnitude: 2.5,
    largest: { magnitude: 4.4, place: '75 km SE of Iwaki, Japan', time: new Date().toISOString(), distance_km: 120 },
    source: 'USGS',
  },
  flood: { available: true, level: 'none', flood_alerts: [], flash_flood_alerts: [], source: 'National Weather Service' },
  avalanche: {
    available: true, in_forecast_zone: true, level: 'high', zone: 'Salt Lake', danger: 'Considerable',
    center: 'Utah Avalanche Center', link: 'https://utahavalanchecenter.org/', alerts: [], source: 'avalanche.org',
  },
  drought: {
    available: true, level: 'high', category: 'D2', label: 'Severe drought', percent_area_in_drought: 100,
    county: 'Denver County', map_date: '2026-12-01', source: 'US Drought Monitor',
  },
  snow_wind: {
    available: true, level: 'moderate', snow_level: 'moderate', wind_level: 'low', snow_depth_cm: 67,
    snowfall_next_48h_cm: 7.3, wind_gust_max_today_ms: 11.2, winter_alerts: [], wind_alerts: [], source: 'Open-Meteo',
  },
  space_weather: { available: true },
};

test('shows US hazard values', () => {
  render(<NaturalHazardCards hazards={base} loading={false} />);
  expect(screen.getByText('Considerable')).toBeInTheDocument();
  expect(screen.getByText('D2')).toBeInTheDocument();
  expect(screen.getByText('26.4 in')).toBeInTheDocument();
  expect(screen.getByText('67 cm')).toBeInTheDocument();
  // Gust is shown once, on the Weather card, not repeated here.
  expect(screen.queryByText('Strongest gust today')).not.toBeInTheDocument();
  expect(screen.getByText(/M4.4, 120 km away/)).toBeInTheDocument();
});

test('outside the US the cards explain instead of showing zero', () => {
  const abroad: NaturalHazards = {
    ...base,
    in_us: false,
    alerts_available: false,
    flood: { available: false, level: null, note: US_ONLY('flood warning') },
    drought: { available: false, level: null, note: US_ONLY('drought') },
    avalanche: { available: false, level: null, note: US_ONLY('avalanche forecast') },
  };
  render(<NaturalHazardCards hazards={abroad} loading={false} />);
  expect(screen.getByText(US_ONLY('flood warning'))).toBeInTheDocument();
  expect(screen.getByText(US_ONLY('drought'))).toBeInTheDocument();
  expect(screen.getByText(US_ONLY('avalanche forecast'))).toBeInTheDocument();
  expect(screen.queryByText('Flash flood alerts')).not.toBeInTheDocument();
  expect(screen.queryByText('County in drought')).not.toBeInTheDocument();
});

test('alert banner lists active warnings and hides when there are none', () => {
  const { rerender } = render(<HazardAlertsBanner hazards={base} />);
  expect(screen.queryByText(/Active weather alerts/)).not.toBeInTheDocument();
  rerender(
    <HazardAlertsBanner
      hazards={{ ...base, alerts: [{ event: 'Flash Flood Warning', category: 'flash_flood', level: 'high', headline: 'Until 2 AM' }] }}
    />,
  );
  expect(screen.getByText('Active weather alerts (1)')).toBeInTheDocument();
  expect(screen.getByText('Flash Flood Warning')).toBeInTheDocument();
});

test('wind direction names where the wind comes from', () => {
  expect(compassPoint(0)).toBe('N');
  expect(compassPoint(45)).toBe('NE');
  expect(compassPoint(200)).toBe('SSW');
  expect(compassPoint(359)).toBe('N');
  expect(compassPoint(-90)).toBe('W');
  render(<WindDirection deg={270} />);
  expect(screen.getByText('from W')).toBeInTheDocument();
});

test('shows hurricanes, tornadoes, tsunamis, volcanoes and heat', () => {
  const extra: NaturalHazards = {
    ...base,
    tropical_cyclones: {
      available: true, level: 'high', radius_km: 1500, active_worldwide: 2, alerts: [], source: 'GDACS',
      nearest: { name: 'Hurricane Example', distance_km: 420, severity: 'Category 3' },
    },
    tornado: {
      available: true, level: 'severe', probability_pct: 10,
      severe_storm_outlook: { code: 'ENH', label: 'Enhanced Risk' },
      alerts: [{ event: 'Tornado Warning', category: 'tornado', level: 'severe' }],
    },
    tsunami: {
      available: true, level: 'none', radius_km: 3000, alerts: [], coverage_note: 'Pacific and US coasts.',
      latest: { region: 'Haines, Alaska', updated: new Date().toISOString(), category: 'Information', magnitude: 5.2, level: 'none', distance_km: 797 },
    },
    volcano: {
      available: true, level: 'moderate', radius_km: 300, alerts: [],
      nearest: { name: 'Kilauea', distance_km: 40, alert_level: 'Advisory' },
    },
    temperature: {
      available: true, level: 'high', heat_level: 'high', cold_level: 'none',
      feels_like_max_today_c: 41, feels_like_min_today_c: 27,
    },
  };
  render(<NaturalHazardCards hazards={extra} loading={false} />);
  expect(screen.getByText('420 km away')).toBeInTheDocument();
  expect(screen.getByText('10%')).toBeInTheDocument();
  expect(screen.getByText('Tornado Warning')).toBeInTheDocument();
  expect(screen.getByText('Information')).toBeInTheDocument();
  expect(screen.getByText('Kilauea')).toBeInTheDocument();
  expect(screen.getByText('106°F')).toBeInTheDocument();
});

test('outside the US the tornado card explains instead of showing zero', () => {
  render(
    <NaturalHazardCards
      hazards={{ ...base, in_us: false, tornado: { available: false, level: null, note: US_ONLY('tornado outlook') } }}
      loading={false}
    />,
  );
  expect(screen.getByText(US_ONLY('tornado outlook'))).toBeInTheDocument();
  expect(screen.queryByText('Tornado chance nearby')).not.toBeInTheDocument();
});
