import React, { useEffect, useMemo, useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Polygon, Popup, LayersControl, LayerGroup, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import { MapPinIcon } from '@heroicons/react/24/outline';
import { useAuth } from '../contexts/AuthContext';
import { useGlobalLocation } from '../contexts/LocationContext';
import { airQualityAPI, api } from '../services/api';
import { resolveEffectiveLocation } from '../utils/location';
import { CitySearchDropdown } from '../components/CitySearchDropdown';
import type { NaturalHazards } from '../components/NaturalHazardCards';
import LocationLabel from '../components/LocationLabel';

// One map for fires (NASA FIRMS), smoke plumes (NOAA HMS), earthquakes,
// storms and volcanoes, plus the user's saved places. Tiles are free
// OpenStreetMap tiles; please keep the attribution.

interface FirePoint { lat: number; lon: number; confidence: number; acq_date?: string; acq_time?: string }
interface Plume { density: 'Light' | 'Medium' | 'Heavy'; start: string | null; end: string | null; rings: number[][][] }
interface SmokeMap { available: boolean; note?: string; map_date?: string; plumes: Plume[] }
interface SavedPlace { id: string; name: string; lat: number; lon: number; is_primary?: boolean }

const SMOKE_STYLE: Record<Plume['density'], { color: string; fillOpacity: number }> = {
  Light: { color: '#9ca3af', fillOpacity: 0.2 },
  Medium: { color: '#6b7280', fillOpacity: 0.35 },
  Heavy: { color: '#374151', fillOpacity: 0.5 },
};

// GeoJSON order is [lon, lat]; Leaflet wants [lat, lon].
const toLatLngs = (rings: number[][][]) => rings.map((ring) => ring.map(([lon, lat]) => [lat, lon] as [number, number]));

const Recenter: React.FC<{ center: [number, number] }> = ({ center }) => {
  const map = useMap();
  useEffect(() => {
    map.setView(center, map.getZoom());
  }, [center, map]);
  return null;
};

const Legend: React.FC = () => (
  <div className="flex flex-wrap gap-4 text-xs text-gray-600 mt-3">
    <span className="flex items-center"><span className="w-3 h-3 rounded-full bg-red-500 mr-1" />Fire hotspot (24h)</span>
    <span className="flex items-center"><span className="w-3 h-3 bg-gray-400 opacity-60 mr-1" />Smoke: light, medium, heavy (darker)</span>
    <span className="flex items-center"><span className="w-3 h-3 rounded-full bg-amber-500 mr-1" />Earthquake (size by magnitude)</span>
    <span className="flex items-center"><span className="w-3 h-3 rounded-full bg-cyan-500 mr-1" />Tropical storm</span>
    <span className="flex items-center"><span className="w-3 h-3 rounded-full bg-purple-600 mr-1" />Volcano</span>
    <span className="flex items-center"><span className="w-3 h-3 rounded-full bg-blue-600 mr-1" />Your places</span>
  </div>
);

const HazardMap: React.FC = () => {
  const { user } = useAuth();
  const { currentLocation, setCurrentLocation } = useGlobalLocation();
  const [center, setCenter] = useState<[number, number] | null>(null);
  const [fires, setFires] = useState<FirePoint[]>([]);
  const [firesNote, setFiresNote] = useState<string | null>(null);
  const [smoke, setSmoke] = useState<SmokeMap | null>(null);
  const [hazards, setHazards] = useState<NaturalHazards | null>(null);
  const [places, setPlaces] = useState<SavedPlace[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    (async () => {
      if (currentLocation) {
        setCenter([currentLocation.lat, currentLocation.lon]);
        return;
      }
      const resolved = await resolveEffectiveLocation(user?.location);
      if (resolved) setCenter([resolved.lat, resolved.lon]);
    })();
  }, [currentLocation, user?.location]);

  useEffect(() => {
    api.get('/locations')
      .then((res) => setPlaces(Array.isArray(res?.data) ? res.data : []))
      .catch(() => setPlaces([]));
  }, []);

  useEffect(() => {
    if (!center) return;
    const [lat, lon] = center;
    let cancelled = false;
    setLoading(true);
    Promise.allSettled([
      airQualityAPI.getComprehensive(lat, lon),
      airQualityAPI.getSmokeMap(lat, lon),
      airQualityAPI.getHazards(lat, lon),
    ]).then(([env, smokeRes, hazardRes]) => {
      if (cancelled) return;
      if (env.status === 'fulfilled') {
        const payload = Array.isArray(env.value?.data) ? env.value.data[0] : env.value?.data;
        const fireData = payload?.forest_fires || {};
        setFires(Array.isArray(fireData.map_fires) ? fireData.map_fires : []);
        setFiresNote(fireData.data_source === 'nasa_firms' ? null : 'Satellite fire data is not available right now.');
      }
      setSmoke(smokeRes.status === 'fulfilled' ? smokeRes.value?.data || null : null);
      setHazards(hazardRes.status === 'fulfilled' ? hazardRes.value?.data || null : null);
      setLoading(false);
    });
    return () => { cancelled = true; };
  }, [center]);

  const quakes = useMemo(
    () => (hazards?.earthquakes?.recent || []).filter((q) => q.lat != null && q.lon != null),
    [hazards],
  );
  const storm = hazards?.tropical_cyclones?.nearest;
  const volcano = hazards?.volcano?.nearest;

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-900">Map</h1>
          <p className="mt-1 text-sm text-gray-600">
            Fires, wildfire smoke, earthquakes, storms, volcanoes and your saved places.
          </p>
          <LocationLabel
            className="mt-2 flex items-start text-base text-gray-700"
            lat={center?.[0]}
            lon={center?.[1]}
            knownName={
              currentLocation?.displayName && center &&
              Math.abs(currentLocation.lat - center[0]) < 1e-4 && Math.abs(currentLocation.lon - center[1]) < 1e-4
                ? currentLocation.displayName
                : null
            }
          />
        </div>

        <div className="mb-4 max-w-md">
          <label className="block text-sm font-medium text-gray-700 mb-2 flex items-center">
            <MapPinIcon className="w-4 h-4 mr-1" />
            Move the map to a city
          </label>
          <CitySearchDropdown
            currentCity={currentLocation?.displayName || ''}
            onCitySelect={(city) => {
              setCurrentLocation({
                lat: city.lat,
                lon: city.lon,
                city: city.name,
                state: city.state,
                country: city.country,
                displayName: city.displayName,
              });
            }}
            className="w-full"
          />
        </div>

        {!center ? (
          <p className="text-sm text-gray-500">Search for a city to show the map.</p>
        ) : (
          <div className="card p-2">
            <div style={{ height: '65vh' }} className="rounded overflow-hidden">
              <MapContainer center={center} zoom={7} style={{ height: '100%', width: '100%' }} scrollWheelZoom>
                <Recenter center={center} />
                <TileLayer
                  attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                  url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
                />
                <LayersControl position="topright">
                  <LayersControl.Overlay checked name="Wildfire smoke">
                    <LayerGroup>
                      {(smoke?.plumes || []).map((p, i) => (
                        <Polygon
                          key={`smoke-${i}`}
                          positions={toLatLngs(p.rings)}
                          pathOptions={{ ...SMOKE_STYLE[p.density], weight: 1 }}
                        >
                          <Popup>{p.density} smoke{smoke?.map_date ? `, mapped ${smoke.map_date}` : ''}</Popup>
                        </Polygon>
                      ))}
                    </LayerGroup>
                  </LayersControl.Overlay>
                  <LayersControl.Overlay checked name="Fires">
                    <LayerGroup>
                      {fires.map((f, i) => (
                        <CircleMarker
                          key={`fire-${i}`}
                          center={[f.lat, f.lon]}
                          radius={4}
                          pathOptions={{ color: '#dc2626', fillColor: '#ef4444', fillOpacity: 0.8, weight: 1 }}
                        >
                          <Popup>
                            Fire hotspot{f.acq_date ? `, seen ${f.acq_date} ${f.acq_time?.slice(0, 2)}:${f.acq_time?.slice(2)} UTC` : ''}
                            <br />Confidence {Math.round(f.confidence)}%
                          </Popup>
                        </CircleMarker>
                      ))}
                    </LayerGroup>
                  </LayersControl.Overlay>
                  <LayersControl.Overlay checked name="Earthquakes, storms, volcanoes">
                    <LayerGroup>
                      {quakes.map((q, i) => (
                        <CircleMarker
                          key={`quake-${i}`}
                          center={[q.lat as number, q.lon as number]}
                          radius={Math.max(4, q.magnitude * 3)}
                          pathOptions={{ color: '#d97706', fillColor: '#f59e0b', fillOpacity: 0.6, weight: 1 }}
                        >
                          <Popup>M{q.magnitude.toFixed(1)} earthquake<br />{q.place}</Popup>
                        </CircleMarker>
                      ))}
                      {storm?.lat != null && storm?.lon != null && (
                        <CircleMarker center={[storm.lat, storm.lon]} radius={10}
                          pathOptions={{ color: '#0891b2', fillColor: '#06b6d4', fillOpacity: 0.6 }}>
                          <Popup>{storm.name || 'Tropical storm'}{storm.severity ? `, ${storm.severity}` : ''}</Popup>
                        </CircleMarker>
                      )}
                      {volcano?.lat != null && volcano?.lon != null && (
                        <CircleMarker center={[volcano.lat, volcano.lon]} radius={8}
                          pathOptions={{ color: '#7e22ce', fillColor: '#9333ea', fillOpacity: 0.7 }}>
                          <Popup>{volcano.name || 'Volcano'}{volcano.alert_level ? `, alert level ${volcano.alert_level}` : ''}</Popup>
                        </CircleMarker>
                      )}
                    </LayerGroup>
                  </LayersControl.Overlay>
                  <LayersControl.Overlay checked name="Your places">
                    <LayerGroup>
                      {places.map((p) => (
                        <CircleMarker key={p.id} center={[p.lat, p.lon]} radius={7}
                          pathOptions={{ color: '#1d4ed8', fillColor: '#2563eb', fillOpacity: 0.9 }}>
                          <Popup>{p.name}{p.is_primary ? ' (primary)' : ''}</Popup>
                        </CircleMarker>
                      ))}
                      <CircleMarker center={center} radius={6}
                        pathOptions={{ color: '#111827', fillColor: '#ffffff', fillOpacity: 1, weight: 2 }}>
                        <Popup>Map center</Popup>
                      </CircleMarker>
                    </LayerGroup>
                  </LayersControl.Overlay>
                </LayersControl>
              </MapContainer>
            </div>
            <Legend />
            <div className="mt-2 space-y-1 text-xs text-gray-500">
              {loading && <p>Loading map layers&hellip;</p>}
              {smoke && !smoke.available && smoke.note && <p>{smoke.note}</p>}
              {smoke?.available && <p>Smoke from NOAA Hazard Mapping System, {smoke.map_date}. {smoke.note}</p>}
              {firesNote && <p>{firesNote}</p>}
              <p>Fires from NASA FIRMS (about 110 km around the center). Earthquakes from USGS, storms and volcanoes from GDACS and USGS.</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default HazardMap;
