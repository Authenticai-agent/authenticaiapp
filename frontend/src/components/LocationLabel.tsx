import React, { useEffect, useState } from 'react';
import { MapPinIcon } from '@heroicons/react/24/outline';
import { getLocationName } from '../utils/geocoding';

// The fallback used by resolveEffectiveLocation when the browser gives no location.
export const DEFAULT_LOCATION = { lat: 40.7128, lon: -74.006 };

export const isDefaultLocation = (lat?: number, lon?: number) =>
  lat != null && lon != null &&
  Math.abs(lat - DEFAULT_LOCATION.lat) < 1e-4 && Math.abs(lon - DEFAULT_LOCATION.lon) < 1e-4;

interface Props {
  // Coordinates the data on screen was actually loaded for.
  lat?: number | null;
  lon?: number | null;
  // A name we already know for these coordinates (from city search or GPS).
  knownName?: string | null;
  className?: string;
}

const formatCoords = (lat: number, lon: number) =>
  `${Math.abs(lat).toFixed(2)}°${lat >= 0 ? 'N' : 'S'}, ${Math.abs(lon).toFixed(2)}°${lon >= 0 ? 'E' : 'W'}`;

/** "Data for Denver, Colorado, United States", named from the coordinates the data came from. */
const LocationLabel: React.FC<Props> = ({ lat, lon, knownName, className }) => {
  const [name, setName] = useState<string | null>(knownName || null);

  useEffect(() => {
    if (knownName) {
      setName(knownName);
      return;
    }
    if (lat == null || lon == null) {
      setName(null);
      return;
    }
    let cancelled = false;
    setName(null);
    getLocationName(lat, lon)
      .then((n) => { if (!cancelled) setName(n); })
      .catch(() => { if (!cancelled) setName(null); });
    return () => { cancelled = true; };
  }, [lat, lon, knownName]);

  if (lat == null || lon == null) return null;
  const fallback = isDefaultLocation(lat, lon);

  return (
    <div className={className || 'flex items-start text-sm text-gray-700'} data-testid="location-label">
      <MapPinIcon className="h-5 w-5 mr-1.5 text-primary-600 flex-shrink-0" />
      <div>
        <span>Data for </span>
        <span className="font-semibold text-gray-900">{name || formatCoords(lat, lon)}</span>
        {name && <span className="text-xs text-gray-500"> &middot; {formatCoords(lat, lon)}</span>}
        {fallback && (
          <span className="block text-xs text-amber-700">
            Default location: we couldn't get yours. Search for your city to change it.
          </span>
        )}
      </div>
    </div>
  );
};

export default LocationLabel;
