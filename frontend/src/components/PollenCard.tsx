import React from 'react';
import clsx from 'clsx';
import { BeakerIcon } from '@heroicons/react/24/outline';
import { Card, Badge } from './ui';

// Pollen section of the comprehensive environmental data. Levels are
// 0 none, 1 low, 2 moderate, 3 high, 4 very high. Outside Europe there is no
// free pollen forecast, so `available` is false and `note` says so.
export interface PollenSpecies {
  name: string;
  group: 'tree' | 'grass' | 'weed';
  grains_per_m3: number | null;
  level: 'none' | 'low' | 'moderate' | 'high' | 'very_high';
}

export interface PollenData {
  available?: boolean;
  note?: string | null;
  source?: string | null;
  tree?: number | null;
  grass?: number | null;
  weed?: number | null;
  mold?: number | null;
  overall_risk?: string | null;
  forecast_date?: string | null;
  species?: PollenSpecies[];
}

const LEVEL_TEXT = ['None', 'Low', 'Moderate', 'High', 'Very high'];
const LEVEL_STYLE = [
  'text-green-600 bg-green-50',
  'text-green-600 bg-green-50',
  'text-yellow-600 bg-yellow-50',
  'text-orange-600 bg-orange-50',
  'text-red-600 bg-red-50',
];
const RISK_INDEX: Record<string, number> = { none: 0, low: 1, moderate: 2, high: 3, very_high: 4 };

const Pill: React.FC<{ level: number }> = ({ level }) => (
  <Badge variant="outline" className={clsx( LEVEL_STYLE[level] || LEVEL_STYLE[0])}>
    {LEVEL_TEXT[level] || 'None'}
  </Badge>
);

const PollenCard: React.FC<{ pollen?: PollenData | null }> = ({ pollen }) => {
  const available = !!pollen?.available;
  const species = (pollen?.species || []).filter((s) => s.grains_per_m3 != null && s.grains_per_m3 > 0);
  return (
    <Card className="p-6">
      <div className="flex items-center mb-4">
        <BeakerIcon className="h-6 w-6 text-green-500 mr-2" />
        <h3 className="text-lg font-semibold text-gray-900">Pollen</h3>
      </div>
      {!available ? (
        <div className="text-center">
          <div className="text-2xl font-bold text-gray-400">&ndash;</div>
          <div className="text-xs text-gray-500 mt-1">{pollen?.note || 'Pollen data is not available for this location.'}</div>
        </div>
      ) : (
        <div className="space-y-3">
          {(['tree', 'grass', 'weed'] as const).map((group) => (
            <div key={group} className="flex justify-between items-center">
              <span className="text-sm text-gray-600 capitalize">{group}</span>
              <Pill level={pollen?.[group] ?? 0} />
            </div>
          ))}
          {species.length > 0 && (
            <div className="text-xs text-gray-600">
              {species.map((s) => `${s.name} ${Math.round(s.grains_per_m3 as number)}`).join(', ')} grains/m³ at today's peak
            </div>
          )}
          <div className="pt-2 border-t">
            <div className="flex justify-between items-center">
              <span className="text-sm font-medium text-gray-700">Overall</span>
              <Pill level={RISK_INDEX[pollen?.overall_risk || 'none'] ?? 0} />
            </div>
            {pollen?.note && <p className="text-xs text-gray-500 mt-1">{pollen.note}</p>}
            {pollen?.source && <p className="text-xs text-gray-500 mt-1">Source: {pollen.source}</p>}
          </div>
        </div>
      )}
    </Card>
  );
};

export default PollenCard;
