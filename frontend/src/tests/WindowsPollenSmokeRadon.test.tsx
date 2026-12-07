import React from 'react';
import { render, screen } from '@testing-library/react';
import { WindowAdviceView, WindowAdvice, hourLabel } from '../components/WindowAdviceCard';
import PollenCard from '../components/PollenCard';
import NaturalHazardCards, { NaturalHazards } from '../components/NaturalHazardCards';

const hours = Array.from({ length: 24 }, (_, i) => ({
  time: `2026-12-06T${String((15 + i) % 24).padStart(2, '0')}:00`,
  rating: (i < 4 ? 'closed' : 'good') as 'closed' | 'good',
  reason: i < 4 ? 'outdoor air is unhealthy' : null,
  us_aqi: i < 4 ? 160 : 30,
  pm25: 10,
  pollen_level: null,
  temperature_c: 15,
  precipitation_mm: 0,
}));

test('hour labels read as a clock', () => {
  expect(hourLabel('2026-12-06T00:00')).toBe('12am');
  expect(hourLabel('2026-12-06T12:00')).toBe('12pm');
  expect(hourLabel('2026-12-06T19:00')).toBe('7pm');
});

test('window advice shows the verdict, message and 24 hour bar', () => {
  const advice: WindowAdvice = {
    available: true,
    verdict: 'keep_closed',
    message: 'Keep the windows closed for now: outdoor air is unhealthy. Open them from 7pm.',
    hours,
    pollen_considered: false,
    pollen_note: 'Free pollen forecasts are only published for Europe, so pollen is not available for this location.',
    rules: 'Good: US AQI up to 50',
    source: 'Open-Meteo',
  };
  render(<WindowAdviceView advice={advice} />);
  expect(screen.getByText('Keep windows closed')).toBeInTheDocument();
  expect(screen.getByText(/Open them from 7pm/)).toBeInTheDocument();
  expect(screen.getByLabelText('Next 24 hours')).toBeInTheDocument();
  expect(screen.getByText(/only published for Europe/)).toBeInTheDocument();
});

test('window advice explains when it is unavailable', () => {
  render(<WindowAdviceView advice={{ available: false, note: 'The weather forecast did not respond.' }} />);
  expect(screen.getByText('The weather forecast did not respond.')).toBeInTheDocument();
});

test('pollen outside Europe says so instead of showing Low', () => {
  render(<PollenCard pollen={{ available: false, note: 'Free pollen forecasts are only published for Europe.', tree: null }} />);
  expect(screen.getByText('Free pollen forecasts are only published for Europe.')).toBeInTheDocument();
  expect(screen.queryByText('Low')).not.toBeInTheDocument();
});

test('pollen in Europe shows groups and species counts', () => {
  render(
    <PollenCard
      pollen={{
        available: true,
        tree: 3,
        grass: 2,
        weed: 0,
        overall_risk: 'high',
        source: 'Open-Meteo (CAMS European pollen forecast)',
        species: [
          { name: 'Birch', group: 'tree', grains_per_m3: 120, level: 'high' },
          { name: 'Grass', group: 'grass', grains_per_m3: 6, level: 'moderate' },
          { name: 'Ragweed', group: 'weed', grains_per_m3: 0, level: 'none' },
        ],
      }}
    />,
  );
  expect(screen.getAllByText('High')).toHaveLength(2); // tree and overall
  expect(screen.getByText('Moderate')).toBeInTheDocument();
  expect(screen.getByText(/Birch 120, Grass 6 grains/)).toBeInTheDocument();
});

const minimal: NaturalHazards = {
  in_us: true,
  alerts: [],
  alerts_available: true,
  alerts_note: null,
  earthquakes: { available: true, level: 'none', count: 0 },
  flood: { available: true, level: 'none' },
  avalanche: { available: true, level: 'none' },
  drought: { available: true, level: 'none' },
  snow_wind: { available: true, level: 'none' },
  space_weather: { available: true },
};

test('smoke and radon cards', () => {
  const hazards: NaturalHazards = {
    ...minimal,
    smoke: {
      available: true, level: 'high', overhead: 'Heavy', map_date: '2026-12-06',
      note: 'Satellites see smoke at any height.', source: 'NOAA Hazard Mapping System',
    },
    radon: {
      available: true, level: 'high', zone: 1, county: 'Denver County',
      meaning: 'Highest potential: predicted average indoor radon above 4 pCi/L.',
      advice: 'A test kit is the only way to know.',
      test_kit_url: 'https://www.epa.gov/radon/find-radon-test-kit-or-measurement-and-mitigation-professional',
      source: 'EPA Map of Radon Zones',
    },
  };
  render(<NaturalHazardCards hazards={hazards} loading={false} />);
  expect(screen.getByText('Wildfire Smoke')).toBeInTheDocument();
  expect(screen.getByText('Heavy')).toBeInTheDocument();
  expect(screen.getByText('EPA zone 1')).toBeInTheDocument();
  expect(screen.getByText(/above 4 pCi\/L/)).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Find a radon test kit' })).toHaveAttribute(
    'href', 'https://www.epa.gov/radon/find-radon-test-kit-or-measurement-and-mitigation-professional',
  );
});

test('smoke and radon outside their coverage explain why', () => {
  const hazards: NaturalHazards = {
    ...minimal,
    smoke: { available: false, level: null, note: 'NOAA smoke maps only cover North America.' },
    radon: { available: false, level: null, note: 'EPA radon zones only cover the United States.' },
  };
  render(<NaturalHazardCards hazards={hazards} loading={false} />);
  expect(screen.getByText('NOAA smoke maps only cover North America.')).toBeInTheDocument();
  expect(screen.getByText('EPA radon zones only cover the United States.')).toBeInTheDocument();
});

// --- location label ---------------------------------------------------------

jest.mock('../utils/geocoding', () => ({
  // A plain function: CRA resets jest.fn mocks before each test.
  getLocationName: () => Promise.resolve('Denver, Colorado, United States'),
}));

// eslint-disable-next-line import/first
import { waitFor } from '@testing-library/react';
// eslint-disable-next-line import/first
import LocationLabel from '../components/LocationLabel';

test('location label names city, state and country from the coordinates', async () => {
  render(<LocationLabel lat={39.74} lon={-104.99} />);
  await waitFor(() => expect(screen.getByText('Denver, Colorado, United States')).toBeInTheDocument());
  expect(screen.getByText(/39.74°N, 104.99°W/)).toBeInTheDocument();
});

test('location label uses a known name and never claims a default location', () => {
  render(<LocationLabel lat={40.7128} lon={-74.006} knownName="New York, New York, United States" />);
  expect(screen.getByText('New York, New York, United States')).toBeInTheDocument();
  expect(screen.queryByText(/Default location/)).not.toBeInTheDocument();
});

// --- US pollen lookup ---------------------------------------------------------

jest.mock('../services/api', () => ({
  airQualityAPI: {
    // Plain functions: CRA resets jest.fn mocks before each test.
    getPollen: () => Promise.resolve({
      data: {
        available: true, tree: 3, grass: 1, weed: 0, overall_risk: 'high',
        source: 'Includes pollen data from Google',
        species: [{ name: 'Oak', group: 'tree', grains_per_m3: null, level: 'high', category: 'High' }],
        advice: ['Keep windows closed.'],
      },
    }),
  },
}));

test('outside Europe the pollen card looks up Google pollen and credits Google', async () => {
  render(<PollenCard pollen={{ available: false, note: 'Only Europe.' }} lat={39.74} lon={-104.99} />);
  await waitFor(() => expect(screen.getByText('Source: Includes pollen data from Google')).toBeInTheDocument());
  expect(screen.getByText('Oak high')).toBeInTheDocument();
  expect(screen.getByText('Keep windows closed.')).toBeInTheDocument();
});
