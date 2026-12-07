import React, { useEffect, useState } from 'react';
import { ChartBarIcon } from '@heroicons/react/24/outline';
import { Card } from './ui';

interface TrendData {
  date: string;
  score: number;
  level: 'low' | 'moderate' | 'high';
}

type Level = TrendData['level'];

// Same bands as the backend (services/breathing_risk.py).
const levelFor = (score: number): Level =>
  score < 25 ? 'low' : score < 50 ? 'moderate' : 'high';

const STORAGE_KEY = 'breathingRiskTrendV2'; // V1 held scores from the old formula

/**
 * Today's score is the one the dashboard shows (built on the AQI). Earlier
 * days are the scores this browser saw on those days; a day with no visit
 * stays empty. Nothing is estimated.
 */
const SmartScoreTrend: React.FC<{ currentScore: number | null; currentLevel?: string }> = ({ currentScore }) => {
  const [trendData, setTrendData] = useState<TrendData[]>([]);

  useEffect(() => {
    const stored = localStorage.getItem(STORAGE_KEY);
    let trend: TrendData[] = stored ? JSON.parse(stored) : [];

    if (currentScore != null) {
      const today = new Date().toISOString().split('T')[0];
      const score = Math.round(currentScore);
      const entry: TrendData = { date: today, score, level: levelFor(score) };
      const existingIndex = trend.findIndex(t => t.date === today);
      if (existingIndex >= 0) {
        trend[existingIndex] = entry;
      } else {
        trend.push(entry);
      }
      trend = trend.slice(-7);
      localStorage.setItem(STORAGE_KEY, JSON.stringify(trend));
    }
    setTrendData(trend);
  }, [currentScore]);

  const getColorClass = (level: string) => {
    switch (level) {
      case 'low':
        return 'bg-green-500';
      case 'moderate':
        return 'bg-yellow-500';
      case 'high':
        return 'bg-red-500';
      default:
        return 'bg-gray-300';
    }
  };

  // Generate last 3 days with proper dates
  const generateLast3Days = (): (TrendData | null)[] => {
    const today = new Date();
    const dates = [];
    
    // Generate dates for last 3 days
    for (let i = 2; i >= 0; i--) {
      const date = new Date(today);
      date.setDate(date.getDate() - i);
      dates.push(date.toISOString().split('T')[0]);
    }
    
    // Map dates to trend data, using existing data or current score
    return dates.map((date, index) => {
      const existingData = trendData.find(t => t.date === date);
      if (existingData) {
        return existingData;
      }
      
      // For today, use the dashboard's score when it has loaded
      if (index === 2 && currentScore != null) {
        const score = Math.round(currentScore);
        return { date, score, level: levelFor(score) };
      }
      
      // For past days without data, return null to show placeholder
      return null;
    });
  };

  const last3Days = generateLast3Days();

  return (
    <Card className="p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900 flex items-center">
          <ChartBarIcon className="w-5 h-5 mr-2 text-blue-600" />
          3-Day Breathing Risk Trend
        </h3>
      </div>

      {/* Visual Trend Dots */}
      <div className="flex items-center justify-center space-x-4 mb-4">
        {[0, 1, 2].map((dayIndex) => {
          const day = last3Days[dayIndex];
          const label = dayIndex === 0 ? '2 days ago' : dayIndex === 1 ? 'Yesterday' : 'Today';
          
          return (
            <div key={dayIndex} className="flex flex-col items-center">
              {day ? (
                <div className={`w-12 h-12 rounded-full ${getColorClass(day.level)} flex items-center justify-center text-white font-bold shadow-lg`}>
                  {day.score}
                </div>
              ) : (
                <div className="w-12 h-12 rounded-full bg-gray-200 flex items-center justify-center text-gray-400 font-bold border-2 border-dashed border-gray-300">
                  ?
                </div>
              )}
              <p className="text-xs text-gray-500 mt-2">
                {label}
              </p>
            </div>
          );
        })}
      </div>

      {/* Trend Line */}
      <div className="relative h-2 bg-gray-200 rounded-full overflow-hidden mb-4">
        <div 
          className={`absolute top-0 left-0 h-full transition-all duration-500 ${
            last3Days[last3Days.length - 1]?.level === 'low' ? 'bg-green-500' :
            last3Days[last3Days.length - 1]?.level === 'moderate' ? 'bg-yellow-500' : 'bg-red-500'
          }`}
          style={{ width: `${((last3Days[last3Days.length - 1]?.score || 0) / 100) * 100}%` }}
        />
      </div>

      {/* Interpretation */}
      <div className="p-3 bg-gray-50 rounded-lg">
        <p className="text-sm text-gray-700">
          {(() => {
            const validDays = last3Days.filter(d => d !== null);
            const hasYesterday = last3Days[1] !== null;
            const hasToday = last3Days[2] !== null;
            
            // If we have at least 2 consecutive days with data
            if (validDays.length >= 2 && hasYesterday && hasToday) {
              const yesterday = last3Days[1]!;
              const today = last3Days[2]!;
              
              if (today.score < yesterday.score) {
                return '📉 Your breathing risk is improving! Keep up the good habits.';
              } else if (today.score > yesterday.score) {
                return '📈 Risk is increasing. Consider indoor activities and check your triggers.';
              } else {
                return '➡️ Risk levels are stable. Continue monitoring your environment.';
              }
            }
            
            // Only today's data
            if (hasToday && !hasYesterday) {
              const today = last3Days[2]!;
              if (today.score < 25) {
                return '✅ Today\'s breathing risk is low. Great conditions for outdoor activities!';
              } else if (today.score < 50) {
                return '⚠️ Today\'s breathing risk is moderate. Be mindful of triggers and symptoms.';
              } else {
                return '🚨 Today\'s breathing risk is high. Consider staying indoors and using air purification.';
              }
            }
            
            return '📊 Scores from the days you open the app show up here.';
          })()}
        </p>
      </div>

      {/* 7-Day History */}
      {trendData.length > 3 && (
        <div className="mt-4">
          <p className="text-xs text-gray-500 mb-2">7-Day History</p>
          <div className="flex items-end justify-between h-16 space-x-1">
            {trendData.map((day) => (
              <div key={day.date} className="flex-1 flex flex-col items-center">
                <div 
                  className={`w-full ${getColorClass(day.level)} rounded-t transition-all`}
                  style={{ height: `${(day.score / 100) * 100}%` }}
                />
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  );
};

export default SmartScoreTrend;
