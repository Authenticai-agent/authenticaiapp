import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useGlobalLocation } from '../contexts/LocationContext';
import { useLocation } from '../hooks/useLocation';
import { predictionsAPI, airQualityAPI, forecastAPI } from '../services/api';
import { resolveEffectiveLocation } from '../utils/location';
import { getLocationName } from '../utils/geocoding';
import LocationLabel from '../components/LocationLabel';
import ReactMarkdown from 'react-markdown';
import LoadingSpinner from '../components/LoadingSpinner';
import toast from 'react-hot-toast';
import { canGenerateBriefing, incrementBriefingCount, getRemainingBriefings, syncUsageFromBackend } from '../utils/briefingLimit';
import { 
  ExclamationTriangleIcon, 
  SparklesIcon
} from '@heroicons/react/24/outline';
import clsx from 'clsx';
import TomorrowOutlook from '../components/TomorrowOutlook';
import SmartScoreTrend from '../components/SmartScoreTrend';
import CommunityGoodDayChallenge from '../components/CommunityGoodDayChallenge';
import EducationalMicroTips from '../components/EducationalMicroTips';
import IndoorWellnessTip from '../components/IndoorWellnessTip';
import DonationCTA from '../components/DonationCTA';
import AppointmentReminder from '../components/AppointmentReminder';
import GoogleCalendarConnect from '../components/GoogleCalendarConnect';
import EvergreenHero, { HazardIconRow } from '../components/EvergreenHero';
import { CitySearchDropdown } from '../components/CitySearchDropdown';

// API Base URL
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

interface RiskPrediction {
  id: string;
  risk_score: number;
  risk_level: string;
  factors: any;
  recommendations: any[];
  prediction_date: string;
}

interface AirQualityData {
  id: string;
  aqi: number;
  pm25: number;
  pm10?: number;
  ozone?: number;
  no2?: number;
  so2?: number;
  co?: number;
  source: string;
  timestamp: string;
}

interface DailyBriefing {
  id: string;
  content: string;
  session_type: string;
  created_at: string;
}

const Dashboard: React.FC = () => {
  const { user } = useAuth();
  const { currentLocation, setCurrentLocation } = useGlobalLocation();
  const { currentLocation: hookLocation } = useLocation(); // Also get from useLocation hook
  const [loading, setLoading] = useState(true);
  const [usingDefaultLocation, setUsingDefaultLocation] = useState(false);
  
  // Use hookLocation if available, fallback to currentLocation
  const effectiveLocation = hookLocation || currentLocation;
  const [riskPrediction, setRiskPrediction] = useState<RiskPrediction | null>(null);
  const [airQuality, setAirQuality] = useState<AirQualityData | null>(null);
  const [dailyBriefing, setDailyBriefing] = useState<DailyBriefing | null>(null);
  const [briefingLoading, setBriefingLoading] = useState(false);
  const [tomorrowForecast, setTomorrowForecast] = useState<any>(null);
  const [locationName, setLocationName] = useState<string>('');
  // The coordinates the cards were actually loaded for, so the label can never disagree with the data.
  const [dataLocation, setDataLocation] = useState<{ lat: number; lon: number } | null>(null);

  useEffect(() => {
    if (user?.id) {
      const lastUserId = localStorage.getItem('lastUserId');
      
      // If user ID changed, clear all cached data
      if (lastUserId && user?.id && lastUserId !== user.id) {
        // Clear all state
        setRiskPrediction(null);
        setAirQuality(null);
        setDailyBriefing(null);
        setTomorrowForecast(null);
        setLocationName('');
      }
      
      // Store current user ID to detect user changes
      localStorage.setItem('lastUserId', user.id);
    }
  }, [user?.id]); // Only trigger when user ID changes

  useEffect(() => {
    // Clear briefing when location changes to prevent showing stale data
    setDailyBriefing(null);
    
    // The location name is set in loadDashboardData, from the coordinates it actually uses.

    // Load data from localStorage first, then fetch fresh data
    loadCachedData();
    
    // Always try to load data - loadDashboardData will resolve location if needed
    loadDashboardData();
  }, [effectiveLocation]); // eslint-disable-line react-hooks/exhaustive-deps

  // Debug air quality state changes
  useEffect(() => {
    console.log('Air quality state changed:', airQuality);
  }, [airQuality]);

  // Clear daily briefing when location changes
  useEffect(() => {
    if (currentLocation) {
      setDailyBriefing(null);
      localStorage.removeItem('dailyBriefing');
    }
  }, [currentLocation?.lat, currentLocation?.lon]);

  // Handle donation success/cancel from URL params
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const donationStatus = params.get('donation');
    
    if (donationStatus === 'success') {
      toast.success('Thank you for your donation! 💚 Your support helps keep AuthentiCare free for everyone.', {
        duration: 6000,
        icon: '🎉',
      });
      // Remove query param
      window.history.replaceState({}, '', '/dashboard');
    } else if (donationStatus === 'cancelled') {
      toast('Donation cancelled. You can try again anytime!', {
        duration: 4000,
        icon: 'ℹ️',
      });
      window.history.replaceState({}, '', '/dashboard');
    }
  }, []);

  const loadCachedData = () => {
    try {
      // Load cached data from localStorage with timestamp validation
      const cachedRiskPrediction = localStorage.getItem('riskPrediction');
      const cachedAirQuality = localStorage.getItem('airQuality');
      const cachedDailyBriefing = localStorage.getItem('dailyBriefing');
      
      // Check if cached data is still fresh (less than 5 minutes old)
      const isDataFresh = (timestamp: string) => {
        const cacheTime = new Date(timestamp).getTime();
        const now = new Date().getTime();
        return (now - cacheTime) < 5 * 60 * 1000; // 5 minutes
      };
      
      if (cachedRiskPrediction) {
        const parsed = JSON.parse(cachedRiskPrediction);
        if (parsed.timestamp && isDataFresh(parsed.timestamp)) {
          setRiskPrediction(parsed);
        }
      }
      if (cachedAirQuality) {
        const parsed = JSON.parse(cachedAirQuality);
        if (parsed.timestamp && isDataFresh(parsed.timestamp)) {
          setAirQuality(parsed);
        }
      }
      if (cachedDailyBriefing) {
        const parsed = JSON.parse(cachedDailyBriefing);
        if (parsed.timestamp && isDataFresh(parsed.timestamp)) {
          setDailyBriefing(parsed);
        }
      }
    } catch (error) {
      console.warn('Failed to load cached data:', error);
    }
  };

  const saveCachedData = (riskPrediction: RiskPrediction | null, airQuality: AirQualityData | null, dailyBriefing: DailyBriefing | null) => {
    try {
      const timestamp = new Date().toISOString();
      
      if (riskPrediction) {
        localStorage.setItem('riskPrediction', JSON.stringify({
          ...riskPrediction,
          timestamp
        }));
      }
      if (airQuality) {
        localStorage.setItem('airQuality', JSON.stringify({
          ...airQuality,
          timestamp
        }));
      }
      if (dailyBriefing) {
        localStorage.setItem('dailyBriefing', JSON.stringify({
          ...dailyBriefing,
          timestamp
        }));
      }
    } catch (error) {
      console.warn('Failed to save cached data:', error);
    }
  };

  const loadDashboardData = async (overrideLocation?: { lat: number; lon: number }) => {
    console.log('loadDashboardData called with override:', overrideLocation);
    console.log('Current location:', currentLocation);
    
    // Use override location if provided, otherwise use global location, otherwise resolve effective location
    let effectiveLocation = overrideLocation || (currentLocation ? { lat: currentLocation.lat, lon: currentLocation.lon } : null);
    
    if (!effectiveLocation) {
      console.log('No effective location, trying to resolve...');
      const resolvedLocation = await resolveEffectiveLocation(user?.location);
      if (!resolvedLocation) {
        console.error('Failed to resolve location');
        toast.error('Unable to determine your location. Please try again.');
        setLoading(false);
        return;
      }
      effectiveLocation = resolvedLocation;
      
      // Store if using default location for persistent banner
      if (effectiveLocation.lat === 40.7128 && effectiveLocation.lon === -74.0060) {
        setUsingDefaultLocation(true);
      } else {
        setUsingDefaultLocation(false);
      }
    }

    setDataLocation(effectiveLocation);
    const loadedFor = effectiveLocation;
    getLocationName(loadedFor.lat, loadedFor.lon)
      .then(name => setLocationName(name))
      .catch(() => setLocationName(`${loadedFor.lat.toFixed(4)}, ${loadedFor.lon.toFixed(4)}`));

    try {
      setLoading(true);
      // Load data with individual error handling to prevent one failure from breaking everything
      console.log('Loading dashboard data with location:', effectiveLocation);
      const promises = [
        predictionsAPI.getFlareupRisk(effectiveLocation.lat, effectiveLocation.lon).then(res => {
          console.log('Risk prediction response:', res);
          return res;
        }).catch(err => {
          console.error('Risk prediction failed:', err);
          toast.error('Failed to load risk predictions');
          return null;
        }),
         airQualityAPI.getComprehensive(effectiveLocation.lat, effectiveLocation.lon).then(res => {
           console.log('Air quality data received:', res?.data);
           // Transform comprehensive data to match expected format
           // API returns data directly in res.data (not res.data.data)
           const apiData = res?.data;
           if (apiData?.air_quality) {
             return {
               data: [{
                 id: `comprehensive_${Date.now()}`,
                 location: apiData.location,
                 timestamp: apiData.timestamp,
                 source: 'comprehensive',
                 aqi: apiData.air_quality.aqi,
                 pm25: apiData.air_quality.pm25,
                 pm10: apiData.air_quality.pm10,
                 ozone: apiData.air_quality.ozone,
                 no2: apiData.air_quality.no2,
                 so2: apiData.air_quality.so2,
                 co: apiData.air_quality.co,
                 nh3: apiData.air_quality.nh3,
                 created_at: apiData.timestamp
               }]
             };
           }
           console.warn('Air quality data structure unexpected:', apiData);
           return null;
         }).catch(err => {
          console.warn('Air quality data failed:', err);
          return null;
        }),
        forecastAPI.getTomorrowForecast(effectiveLocation.lat, effectiveLocation.lon).then(res => {
          console.log('Tomorrow forecast received:', res?.data);
          return res;
        }).catch(err => {
          console.warn('Forecast data failed:', err);
          return null;
        })
      ];

      const [predictionRes, airQualityRes, forecastRes] = await Promise.all(promises);

      let newRiskPrediction = null;
      let newAirQuality = null;

      if (predictionRes?.data) {
        newRiskPrediction = predictionRes.data;
        setRiskPrediction(newRiskPrediction);
      }

      if (airQualityRes?.data && airQualityRes.data.length > 0) {
        newAirQuality = airQualityRes.data[0];
        console.log('Setting air quality data:', newAirQuality);
        console.log('AQI value:', newAirQuality.aqi);
        setAirQuality(newAirQuality);
        console.log('Air quality state set');
      } else {
        console.log('No air quality data received:', airQualityRes);
      }

      if (forecastRes?.data) {
        console.log('Setting forecast data:', forecastRes.data);
        setTomorrowForecast(forecastRes.data);
      }

      // Save to localStorage for persistence across tabs
      saveCachedData(newRiskPrediction, newAirQuality, dailyBriefing);

      // Show a more informative message if some services are unavailable
      const failedServices = [];
      if (!predictionRes) failedServices.push('risk predictions');
      if (!airQualityRes) failedServices.push('air quality data');
      
      if (failedServices.length > 0) {
        toast.error(`Some services are temporarily unavailable: ${failedServices.join(', ')}`, {
          duration: 4000,
        });
      }
    } catch (error) {
      console.error('Error loading dashboard data:', error);
      toast.error('Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  const generateDailyBriefing = async () => {
    // Resolve location - use currentLocation or fallback
    let effectiveLocation = currentLocation ? { lat: currentLocation.lat, lon: currentLocation.lon } : null;
    
    if (!effectiveLocation) {
      console.log('No current location, resolving effective location...');
      const resolvedLocation = await resolveEffectiveLocation(user?.location);
      if (!resolvedLocation) {
        toast.error('Unable to determine your location. Please enable location permissions.');
        return;
      }
      effectiveLocation = resolvedLocation;
      
      // Notify user if using default location
      if (effectiveLocation.lat === 40.7128 && effectiveLocation.lon === -74.0060) {
        toast((t) => (
          <div>
            <div className="font-medium">📍 Using default location (NYC)</div>
            <div className="text-sm mt-1">
              <a 
                href="/air-quality" 
                className="text-blue-600 hover:text-blue-800 underline"
                onClick={() => toast.dismiss(t.id)}
              >
                Click here to set your location →
              </a>
            </div>
          </div>
        ), {
          duration: 8000,
          icon: '⚠️'
        });
      }
    }
    
    // Check briefing limit (5 per day for free tier)
    if (!canGenerateBriefing()) {
      const remaining = getRemainingBriefings();
      toast.error(`Daily briefing limit reached (5/day). Resets at midnight.`, {
        duration: 4000,
        icon: '⏰'
      });
      return;
    }
    
    setBriefingLoading(true);
    try {
      console.log('🔵 Generating daily briefing for location:', effectiveLocation);
      console.log('🔵 Using coordinates:', effectiveLocation.lat, effectiveLocation.lon);
      console.log('🔵 Current risk score:', riskPrediction?.risk_score);
      console.log('🔵 Current PM2.5:', airQuality?.pm25);
      
      let data;
      const token = localStorage.getItem('token');
      
      // Try authenticated endpoint first if user has a token
      if (token && user) {
        try {
          const authResponse = await fetch(
            `${API_BASE_URL}/daily-briefing/dynamic-briefing-authenticated?lat=${effectiveLocation.lat}&lon=${effectiveLocation.lon}`,
            {
              headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
              }
            }
          );
          
          if (authResponse.ok) {
            data = await authResponse.json();
            console.log('✅ Used authenticated endpoint');
          } else if (authResponse.status === 429) {
            // Rate limit exceeded
            const errorData = await authResponse.json();
            console.log('🚫 Rate limit exceeded:', errorData);
            const error: any = new Error('Rate limit exceeded');
            error.response = { status: 429, data: errorData.detail || errorData };
            throw error;
          } else if (authResponse.status === 401) {
            console.log('⚠️ Authentication failed, falling back to public endpoint');
            // Fall through to public endpoint
          } else {
            throw new Error(`Authenticated endpoint failed: ${authResponse.status}`);
          }
        } catch (authError: any) {
          // Don't fall through if it's a rate limit error
          if (authError.response?.status === 429 || authError.message?.includes('Rate limit')) {
            throw authError;
          }
          console.log('⚠️ Authenticated endpoint error, falling back to public endpoint:', authError);
          // Fall through to public endpoint
        }
      }
      
      // Use public endpoint if authenticated failed or no token
      if (!data) {
        const publicResponse = await fetch(
          `${API_BASE_URL}/daily-briefing/dynamic-briefing?lat=${effectiveLocation.lat}&lon=${effectiveLocation.lon}`
        );
        
        if (!publicResponse.ok) {
          throw new Error(`Public endpoint failed: ${publicResponse.status}`);
        }
        
        data = await publicResponse.json();
        console.log('✅ Used public endpoint');
      }
      
      console.log('Daily briefing response:', data);
      
      const newDailyBriefing = {
        id: `briefing_${Date.now()}`,
        content: data.briefing || 'No briefing available',
        session_type: 'daily_briefing',
        created_at: data.generated_at || new Date().toISOString(),
        risk_score: data.risk_score || data.metadata?.risk_score || 0,
        risk_level: data.risk_level || data.metadata?.risk_level || 'unknown'
      };
      console.log('Formatted daily briefing:', newDailyBriefing);
      setDailyBriefing(newDailyBriefing);
      
      // SYNC USAGE FROM BACKEND (source of truth)
      // The backend tracks usage in database, so we sync localStorage with it
      if (data.usage) {
        syncUsageFromBackend(data.usage);
        const remaining = data.usage.remaining || 0;
        toast.success(`Briefing generated! ${remaining}/${data.usage.limit} remaining today`, {
          duration: 3000,
          icon: '✅'
        });
      } else {
        // Fallback to local increment if backend doesn't return usage
        incrementBriefingCount();
        const remaining = getRemainingBriefings();
        toast.success(`Briefing generated! ${remaining}/5 remaining today`, {
          duration: 3000,
          icon: '✅'
        });
      }
      
      // Update the dashboard risk score to match the briefing (ensures consistency)
      if (data.risk_score) {
        const updatedRiskPrediction = {
          id: `risk_${Date.now()}`,
          risk_score: data.risk_score,
          risk_level: data.risk_level || 'unknown',
          factors: riskPrediction?.factors || {},
          recommendations: riskPrediction?.recommendations || [],
          prediction_date: new Date().toISOString()
        };
        setRiskPrediction(updatedRiskPrediction);
        console.log('✅ Updated dashboard risk score to match briefing:', data.risk_score);
      }
      
      // Save to localStorage for persistence
      saveCachedData(riskPrediction, airQuality, newDailyBriefing);
    } catch (error: any) {
      console.error('Error generating briefing:', error);
      
      // Handle rate limit error (429)
      if (error.response?.status === 429 || error.message?.includes('limit')) {
        const errorData = error.response?.data || {};
        const remaining = errorData.remaining || 0;
        const limit = errorData.limit || 5;
        
        toast.error(
          `Daily limit reached! You've used all ${limit} briefings today. Try again tomorrow! 🌅`,
          {
            duration: 5000,
            icon: '🚫'
          }
        );
        
        // Sync usage from error response
        if (errorData.count !== undefined && errorData.limit !== undefined) {
          syncUsageFromBackend({
            count: errorData.count,
            limit: errorData.limit
          });
        }
      } else {
        toast.error('Failed to generate daily briefing. Please try again.');
      }
    } finally {
      setBriefingLoading(false);
    }
  };

  const getRiskColor = (riskLevel: string) => {
    switch (riskLevel) {
      case 'low':
        return 'text-success-600 bg-success-50';
      case 'moderate':
        return 'text-warning-600 bg-warning-50';
      case 'high':
        return 'text-danger-600 bg-danger-50';
      case 'very_high':
        return 'text-red-600 bg-red-50';
      default:
        return 'text-gray-600 bg-gray-50';
    }
  };

  const getAQIDescription = (aqi: number) => {
    if (aqi <= 50) return 'Good';
    if (aqi <= 100) return 'Moderate';
    if (aqi <= 150) return 'Unhealthy for Sensitive Groups';
    if (aqi <= 200) return 'Unhealthy';
    if (aqi <= 300) return 'Very Unhealthy';
    return 'Hazardous';
  };

  if (loading) {
    return (
      <div className="theme-evergreen min-h-screen py-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          {/* Show skeleton UI while loading */}
          <div className="mb-8">
            <div className="h-8 bg-gray-200 rounded w-1/3 mb-2 animate-pulse"></div>
            <div className="h-4 bg-gray-200 rounded w-1/2 animate-pulse"></div>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="card">
                <div className="flex items-center">
                  <div className="w-8 h-8 bg-gray-200 rounded animate-pulse"></div>
                  <div className="ml-4 flex-1">
                    <div className="h-4 bg-gray-200 rounded w-1/2 mb-2 animate-pulse"></div>
                    <div className="h-6 bg-gray-200 rounded w-1/3 animate-pulse"></div>
                  </div>
                </div>
              </div>
            ))}
          </div>
          
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {[1, 2].map((i) => (
              <div key={i} className="card">
                <div className="h-6 bg-gray-200 rounded w-1/3 mb-4 animate-pulse"></div>
                <div className="space-y-3">
                  <div className="h-4 bg-gray-200 rounded animate-pulse"></div>
                  <div className="h-4 bg-gray-200 rounded w-3/4 animate-pulse"></div>
                  <div className="h-4 bg-gray-200 rounded w-1/2 animate-pulse"></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  // Allow dashboard access even without saved location - use browser location or default
  // This ensures new users can sign up and use the app immediately

  const hour = new Date().getHours();
  const partOfDay = hour < 12 ? 'morning' : hour < 18 ? 'afternoon' : 'evening';
  const aqi = airQuality?.aqi ?? null;
  const headline =
    aqi == null ? 'Your air today'
      : aqi <= 50 ? `Clear air this ${partOfDay}`
      : aqi <= 100 ? `Fair air this ${partOfDay}`
      : aqi <= 150 ? 'Go easy outside today'
      : 'Stay inside today';
  const advice =
    aqi == null ? 'Loading the latest readings.'
      : aqi <= 50 ? 'Particles are low. A good time for a walk or to air out your home.'
      : aqi <= 100 ? 'Most people are fine outside. Sensitive groups should keep an eye on it.'
      : aqi <= 150 ? 'Sensitive groups should cut back on long or hard exercise outdoors.'
      : 'Keep windows shut and limit time outdoors.';
  const aqiTone =
    aqi == null ? '#BDB8AC' : aqi <= 50 ? '#9FCB98' : aqi <= 100 ? '#E3CF7E' : aqi <= 150 ? '#E3B98A' : '#E8907E';
  const sameAsSearched =
    currentLocation?.displayName && dataLocation &&
    Math.abs(currentLocation.lat - dataLocation.lat) < 1e-4 &&
    Math.abs(currentLocation.lon - dataLocation.lon) < 1e-4
      ? currentLocation.displayName
      : null;

  return (
    <div className="theme-evergreen min-h-screen">
      <EvergreenHero
        eyebrow={
          <LocationLabel
            className="flex items-start text-sand"
            lat={dataLocation?.lat}
            lon={dataLocation?.lon}
            knownName={sameAsSearched}
          />
        }
        title={headline}
        lede={`Good ${partOfDay}, ${user?.first_name || 'there'}. ${advice}`}
        aside={
          <div className="flex flex-col items-end gap-2">
            <p className="eg-label m-0 text-[#D9D4C7]">US AQI</p>
            <p className="eg-serif m-0 text-[120px] sm:text-[180px] leading-[0.85] text-bone" style={{ fontWeight: 400 }}>
              {aqi ?? '--'}
            </p>
            <p className="eg-label m-0" style={{ color: aqiTone, fontSize: 12 }}>
              {aqi != null ? getAQIDescription(aqi) : 'Loading'}
            </p>
            {airQuality && (
              <div className="mt-5 flex flex-wrap justify-end gap-x-7 gap-y-1 text-xs text-[#D9D4C7]">
                <span>PM2.5 <b className="font-semibold text-bone">{airQuality.pm25?.toFixed(1)}</b> µg/m³</span>
                {airQuality.ozone != null && (
                  <span>Ozone <b className="font-semibold text-bone">{airQuality.ozone.toFixed(1)}</b> µg/m³</span>
                )}
              </div>
            )}
          </div>
        }
        footer={
          <HazardIconRow
            items={[
              { icon: 'window', label: 'Windows', note: 'Open or keep shut?', to: '/air-quality#windows' },
              { icon: 'smoke', label: 'Wildfire smoke', note: 'Plumes and fires', to: '/map' },
              { icon: 'pollen', label: 'Pollen', note: 'Tree, grass, weed', to: '/air-quality#conditions' },
              { icon: 'radon', label: 'Radon', note: 'Your county zone', to: '/air-quality#hazards' },
              { icon: 'quake', label: 'Natural hazards', note: 'Quakes, floods, storms', to: '/air-quality#hazards' },
              { icon: 'map', label: 'Map', note: 'Everything nearby', to: '/map' },
            ]}
          />
        }
      >
        <div className="grid max-w-xl grid-cols-1 gap-5 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-end">
          <div>
            <label htmlFor="dashboard-city-search" className="eg-label mb-2.5 block text-bone">Location</label>
            <CitySearchDropdown
              inputId="dashboard-city-search"
              currentCity={currentLocation?.displayName || ''}
              onCitySelect={(city) => {
                setCurrentLocation({
                  lat: city.lat,
                  lon: city.lon,
                  city: city.name,
                  displayName: city.displayName,
                });
              }}
            />
          </div>
          <Link
            to="/air-quality"
            className="eg-label flex h-12 items-center justify-center bg-[#E9E4D8] px-8 text-evergreen-950 transition-colors hover:bg-sand"
          >
            See every pollutant
          </Link>
        </div>
      </EvergreenHero>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        {/* Location Banner - Persistent */}
        {usingDefaultLocation && (
          <div className="mb-6 bg-amber-50 border-l-4 border-amber-400 p-4 rounded-r-lg">
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <ExclamationTriangleIcon className="h-5 w-5 text-amber-400" />
              </div>
              <div className="ml-3 flex-1">
                <h3 className="text-sm font-medium text-amber-800">
                  Using Default Location (New York City)
                </h3>
                <div className="mt-2 text-sm text-amber-700">
                  <p>
                    For accurate air quality data, please set your location.{' '}
                    <Link 
                      to="/air-quality" 
                      className="font-medium underline text-amber-800 hover:text-amber-900"
                    >
                      Go to Air Quality page to set your location →
                    </Link>
                  </p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Quick Stats */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
          {/* Today's Risk */}
          <div className="card bg-gradient-to-br from-blue-50 to-white">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600 mb-1">Today's Risk</p>
                {riskPrediction ? (
                  <>
                    <p className="text-4xl font-bold text-gray-900 mb-2">
                      {Math.round(riskPrediction.risk_score)}
                    </p>
                    <span className={clsx(
                      'px-3 py-1 text-sm font-medium rounded-full capitalize',
                      getRiskColor(riskPrediction.risk_level)
                    )}>
                      {riskPrediction.risk_level.replace('_', ' ').toLowerCase()}
                    </span>
                  </>
                ) : (
                  <>
                    <p className="text-4xl font-bold text-gray-400 mb-2">--</p>
                    <span className="px-3 py-1 text-sm font-medium rounded-full bg-gray-100 text-gray-500">
                      Loading...
                    </span>
                  </>
                )}
              </div>
              <ExclamationTriangleIcon className="h-16 w-16 text-blue-200" />
            </div>
            <p className="text-xs text-gray-500 mt-3">
              {locationName}
            </p>
          </div>

          {/* Good Day Challenge - moved next to Air Quality */}
          <CommunityGoodDayChallenge />

        </div>


        {/* Free Tier Engagement Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
          <TomorrowOutlook 
            currentAQI={airQuality?.aqi || 0}
            tomorrowAQI={tomorrowForecast?.aqi}
            currentPM25={airQuality?.pm25 || 0}
            tomorrowPM25={tomorrowForecast?.pm25}
            currentOzone={airQuality?.ozone || 0}
            tomorrowOzone={tomorrowForecast?.ozone}
          />
          <SmartScoreTrend 
            currentScore={riskPrediction?.risk_score || 0} 
            airQuality={airQuality}
          />
          <EducationalMicroTips />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
          <IndoorWellnessTip />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          {/* Daily Briefing - Main Summary */}
          <div className="card">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-lg font-medium text-gray-900">Daily Briefing</h3>
                <p className="text-xs text-gray-500 mt-1">
                  {getRemainingBriefings()}/5 remaining today
                </p>
              </div>
              <button
                onClick={generateDailyBriefing}
                disabled={briefingLoading || !canGenerateBriefing()}
                className="btn-primary text-sm"
              >
                {briefingLoading ? <LoadingSpinner size="sm" /> : 'Generate'}
              </button>
            </div>
            {dailyBriefing ? (
              <div className="prose prose-sm max-w-none">
                <ReactMarkdown
                  className="text-gray-700 leading-relaxed"
                  components={{
                    h1: ({...props}) => <h1 className="text-xl font-bold text-gray-900 mt-4 mb-2" {...props} />,
                    h2: ({...props}) => <h2 className="text-lg font-semibold text-gray-800 mt-3 mb-2" {...props} />,
                    h3: ({...props}) => <h3 className="text-base font-semibold text-gray-800 mt-2 mb-1" {...props} />,
                    p: ({...props}) => <p className="text-gray-700 mb-3 leading-relaxed" {...props} />,
                    ul: ({...props}) => <ul className="list-disc list-inside space-y-1 mb-3" {...props} />,
                    ol: ({...props}) => <ol className="list-decimal list-inside space-y-1 mb-3" {...props} />,
                    li: ({...props}) => <li className="text-gray-700" {...props} />,
                    strong: ({...props}) => <strong className="font-semibold text-gray-900" {...props} />,
                  }}
                >
                  {dailyBriefing.content}
                </ReactMarkdown>
                <p className="text-xs text-gray-500 mt-4">
                  Generated {new Date(dailyBriefing.created_at).toLocaleString()}
                </p>
              </div>
            ) : (
              <p className="text-gray-500 text-sm">Click "Generate" to get your personalized daily briefing</p>
            )}
          </div>

          {/* Action Plan and Wellness Boost are now included in the main briefing above */}
          {/* No need for separate sections - everything renders with markdown */}
        </div>

        {/* Google Calendar Integration */}
        {user?.id && effectiveLocation && (
          <>
            <GoogleCalendarConnect 
              onConnect={() => {
                // Refresh the component to check connection status
                window.location.reload();
              }}
            />
            <AppointmentReminder 
              userId={user.id} 
              location={{ lat: effectiveLocation.lat, lon: effectiveLocation.lon }}
            />
          </>
        )}

        <DonationCTA />
      </div>
    </div>
  );
};

export default Dashboard;
