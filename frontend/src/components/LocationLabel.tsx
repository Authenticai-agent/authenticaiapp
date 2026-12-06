import React, { useEffect, useState } from 'react';
import { MapPinIcon } from '@heroicons/react/24/outline';
import { getLocationName } from '../utils/geocoding';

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

  return (
    <div className={className || 'flex items-start text-sm text-gray-700'} data-testid="location-label">
      <MapPinIcon className="h-5 w-5 mr-1.5 text-primary-600 flex-shrink-0" />
      <div>
        <span>Data for </span>
        <span className="font-semibold text-gray-900">{name || formatCoords(lat, lon)}</span>
        {name && <span className="text-xs text-gray-500"> &middot; {formatCoords(lat, lon)}</span>}
      </div>
    </div>
  );
};

export default LocationLabel;
