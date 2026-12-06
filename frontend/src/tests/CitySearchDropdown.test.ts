import { searchCities } from '../components/CitySearchDropdown';

// Shaped like real Nominatim replies (accept-language=en).
const reply = (rows: object[]) =>
  Promise.resolve({ ok: true, json: () => Promise.resolve(rows) } as Response);

afterEach(() => jest.restoreAllMocks());

test('finds Tokyo, which OpenStreetMap maps as a province, not a city', async () => {
  jest.spyOn(global, 'fetch').mockImplementation(() =>
    reply([{ place_id: 1, lat: '35.68', lon: '139.76', display_name: 'Tokyo, Japan', name: 'Tokyo',
             class: 'boundary', address: { province: 'Tokyo', country: 'Japan' } }]),
  );
  const cities = await searchCities('Tokyo');
  expect(cities).toHaveLength(1);
  expect(cities[0].displayName).toBe('Tokyo, Japan');
  expect(cities[0].lat).toBeCloseTo(35.68);
});

test('asks for English names and keeps ordinary cities', async () => {
  const spy = jest.spyOn(global, 'fetch').mockImplementation(() =>
    reply([{ place_id: 2, lat: '19.07', lon: '72.87', display_name: 'Mumbai', name: 'Mumbai',
             class: 'boundary', address: { city: 'Mumbai', state: 'Maharashtra', country: 'India' } }]),
  );
  const cities = await searchCities('Mumbai');
  expect(String(spy.mock.calls[0][0])).toContain('accept-language=en');
  expect(cities[0].displayName).toBe('Mumbai, Maharashtra, India');
});
