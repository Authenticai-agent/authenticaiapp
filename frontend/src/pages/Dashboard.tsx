import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useGlobalLocation } from '../contexts/LocationContext';
import { useLocation } from '../hooks/useLocation';
import { airQualityAPI, forecastAPI } from '../services/api';
import { resolveEffectiveLocation } from '../utils/location';
import { getLocationName } from '../utils/geocoding';
import LocationLabel from '../components/LocationLabel';
import ReactMarkdown from 'react-markdown';
import LoadingSpinner from '../components/LoadingSpinner';
import toast from 'react-hot-toast';
import { canGenerateBriefing, incrementBriefingCount, getRemainingBriefings, syncUsageFromBackend } from '../utils/briefingLimit';
import clsx from 'clsx';
import AppointmentReminder from '../components/AppointmentReminder';
import CommunityGoodDayChallenge from '../components/CommunityGoodDayChallenge';
import EducationalMicroTips from '../components/EducationalMicroTips';
import GoogleCalendarConnect from '../components/GoogleCalendarConnect';
import EvergreenHero, { HazardIconRow } from '../components/EvergreenHero';
import { CitySearchDropdown } from '../components/CitySearchDropdown';
import { Button, Card, buttonVariants, Alert, AlertTitle, AlertDescription } from '../components/ui';
import { RefreshCw, Sparkles, TriangleAlert } from 'lucide-react';
import {
  aqiBand, riskBand, SectionTitle, MetricTile, PollutantTable, type PollutantRow,
  RiskDrivers, RiskHistory, TipOfTheDay, SupportStrip,
} from '../components/dashboard/DashboardPanels';

// API Base URL
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

interface RiskFactor {
  factor: string;
  impact: number;
  level: number | string;
}

// Built by the backend from the same readings as the AQI (services/breathing_risk.py).
interface RiskPrediction {
  risk_score: number | null;
  risk_level: string;
  aqi: number | null;
  aqi_category?: string | null;
  top_factors: RiskFactor[];
  missing: string[];
  basis?: string;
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
  // True when neither the profile nor the browser gave us a location.
  const [needsLocation, setNeedsLocation] = useState(false);
  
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
      const cachedRiskPrediction = localStorage.getItem('breathingRisk');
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
        localStorage.setItem('breathingRisk', JSON.stringify({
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
        // No location: ask the user to pick one instead of showing another city's air.
        setNeedsLocation(true);
        setRiskPrediction(null);
        setAirQuality(null);
        setLoading(false);
        return;
      }
      effectiveLocation = resolvedLocation;
    }
    setNeedsLocation(false);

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
         airQualityAPI.getComprehensive(effectiveLocation.lat, effectiveLocation.lon).then(res => {
           console.log('Air quality data received:', res?.data);
           // Transform comprehensive data to match expected format
           // API returns data directly in res.data (not res.data.data)
           const apiData = res?.data;
           if (apiData?.air_quality) {
             return {
               // Today's risk comes from the same response, so it always matches the AQI.
               risk: apiData.breathing_risk || null,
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

      const [airQualityRes, forecastRes] = await Promise.all(promises);

      let newRiskPrediction: RiskPrediction | null = null;
      let newAirQuality = null;

      if (airQualityRes?.risk) {
        newRiskPrediction = airQualityRes.risk as RiskPrediction;
      }
      setRiskPrediction(newRiskPrediction);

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
        risk_score: data.risk_score ?? data.metadata?.risk_score ?? null,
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

  const getAQIDescription = (aqi: number) => {
    if (aqi <= 50) return 'Good';
    if (aqi <= 100) return 'Moderate';
    if (aqi <= 150) return 'Unhealthy for Sensitive Groups';
    if (aqi <= 200) return 'Unhealthy';
    if (aqi <= 300) return 'Very Unhealthy';
    return 'Hazardous';
  };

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
    aqi == null ? (loading ? 'Loading the latest readings.' : 'Air quality readings are not available right now.')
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

  const riskScore = riskPrediction?.risk_score != null ? Math.round(riskPrediction.risk_score) : null;
  const pm25 = airQuality?.pm25 ?? null;
  const ozone = airQuality?.ozone ?? null;
  const hasForecast = tomorrowForecast != null &&
    (tomorrowForecast.aqi != null || tomorrowForecast.pm25 != null || tomorrowForecast.ozone != null);
  const pollutantRows: PollutantRow[] = [
    { name: 'Air quality index', unit: 'US AQI', now: aqi, tomorrow: tomorrowForecast?.aqi ?? null },
    { name: 'PM2.5', unit: 'µg/m³', now: pm25, tomorrow: tomorrowForecast?.pm25 ?? null, digits: 1 },
    { name: 'PM10', unit: 'µg/m³', now: airQuality?.pm10 ?? null, tomorrow: tomorrowForecast?.pm10 ?? null, digits: 1 },
    { name: 'Ozone', unit: 'µg/m³', now: ozone, tomorrow: tomorrowForecast?.ozone ?? null },
    { name: 'Nitrogen dioxide', unit: 'µg/m³', now: airQuality?.no2 ?? null, tomorrow: tomorrowForecast?.no2 ?? null, digits: 1 },
    { name: 'Sulfur dioxide', unit: 'µg/m³', now: airQuality?.so2 ?? null, tomorrow: tomorrowForecast?.so2 ?? null, digits: 1 },
    { name: 'Carbon monoxide', unit: 'µg/m³', now: airQuality?.co ?? null, tomorrow: tomorrowForecast?.co ?? null },
  ].filter(r => r.now != null || r.tomorrow != null);
  const updatedAt = airQuality?.timestamp ? new Date(airQuality.timestamp) : null;
  const tomorrowAqi: number | null = tomorrowForecast?.aqi ?? null;
  const outlook =
    aqi == null || tomorrowAqi == null ? null
      : tomorrowAqi - aqi > 5 ? `Tomorrow's AQI is forecast to rise to ${Math.round(tomorrowAqi)} (${aqiBand(tomorrowAqi).label.toLowerCase()}).`
      : aqi - tomorrowAqi > 5 ? `Tomorrow's AQI is forecast to ease to ${Math.round(tomorrowAqi)} (${aqiBand(tomorrowAqi).label.toLowerCase()}).`
      : `Tomorrow's AQI is forecast to stay near ${Math.round(tomorrowAqi)}.`;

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
            <p className="eg-label m-0 text-[#D9D4C7]">Air quality</p>
            <p className="eg-serif m-0 text-[120px] sm:text-[180px] leading-[0.85] text-bone" style={{ fontWeight: 400 }}>
              {aqi ?? '--'}
            </p>
            <p className="eg-label m-0" style={{ color: aqiTone, fontSize: 12 }}>
              {aqi != null ? getAQIDescription(aqi) : (loading ? 'Loading' : 'Not available')}
            </p>
          </div>
        }
        footer={
          <HazardIconRow
            items={[
              { icon: 'window', label: 'Windows', note: 'Open or keep shut?', to: '/air-quality#windows' },
              { icon: 'smoke', label: 'Wildfire smoke', note: 'Plumes and fires', to: '/map' },
              { icon: 'pollen', label: 'Pollen', note: 'Tree, grass, weed', to: '/air-quality#conditions' },
              { icon: 'radon', label: 'Radon', note: 'Your county zone', to: '/air-quality#hazards' },
              { icon: 'weather', label: 'Weather', note: 'Temperature, wind, UV', to: '/air-quality#weather' },
              { icon: 'vocs', label: 'VOCs', note: 'Nearby sensors', to: '/air-quality#vocs' },
              { icon: 'fire', label: 'Fire risk', note: 'Fires within 100 km', to: '/air-quality#fire-risk' },
              { icon: 'rain', label: 'Precipitation', note: 'Rain and snow, 24h', to: '/air-quality#precipitation' },
              { icon: 'solar', label: 'Solar activity', note: 'Storms, flares, Kp', to: '/air-quality#solar' },
              { icon: 'quake', label: 'Natural hazards', note: 'Quakes, floods, storms', to: '/air-quality#hazards' },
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
            className={buttonVariants({ size: 'lg' })}
          >
            See every pollutant
          </Link>
        </div>
      </EvergreenHero>

      <div className="mx-auto max-w-7xl space-y-10 px-4 py-10 sm:px-6 lg:px-8">
        {/* No location known: ask for one rather than show another city's air */}
        {needsLocation && (
          <Alert>
            <TriangleAlert className="h-4 w-4" />
            <AlertTitle>We don't know your location yet</AlertTitle>
            <AlertDescription>
              Search for your city above, or allow location access in your browser, to see your air.
            </AlertDescription>
          </Alert>
        )}

        {/* Today at a glance */}
        <section aria-labelledby="glance-title">
          <SectionTitle
            title="Today at a glance"
            note={
              <span id="glance-title">
                {locationName || 'Your location'}
                {updatedAt && !Number.isNaN(updatedAt.getTime()) && <> · Updated {updatedAt.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}</>}
              </span>
            }
            action={
              <Button variant="ghost" size="sm" onClick={() => loadDashboardData(dataLocation || undefined)} disabled={loading}>
                <RefreshCw className={clsx('h-4 w-4', loading && 'animate-spin')} aria-hidden />
                Refresh
              </Button>
            }
          />
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {loading && !airQuality ? (
              [0, 1, 2, 3].map(i => (
                <Card key={i} className="h-40 p-5">
                  <div className="h-3 w-1/2 animate-pulse rounded bg-muted" />
                  <div className="mt-4 h-10 w-1/3 animate-pulse rounded bg-muted" />
                  <div className="mt-3 h-3 w-2/3 animate-pulse rounded bg-muted" />
                </Card>
              ))
            ) : (
              <>
                <MetricTile
                  label="Air quality index"
                  value={aqi != null ? Math.round(aqi) : null}
                  status={aqi != null ? aqiBand(aqi).label : null}
                  color={aqi != null ? aqiBand(aqi).color : undefined}
                  scale={aqi != null ? { value: aqi, max: 300 } : null}
                  footnote="US EPA scale, 0 to 500"
                />
                <MetricTile
                  label="Breathing risk"
                  value={riskScore}
                  unit="/ 100"
                  status={riskScore != null ? riskBand(riskScore).label : null}
                  color={riskScore != null ? riskBand(riskScore).color : undefined}
                  scale={riskScore != null ? { value: riskScore, max: 100 } : null}
                  footnote="Built on the AQI, plus pollen, heat and fires"
                />
                <MetricTile
                  label="Fine particles (PM2.5)"
                  value={pm25 != null ? pm25.toFixed(1) : null}
                  unit="µg/m³"
                  status={pm25 != null ? (tomorrowForecast?.pm25 != null ? `Tomorrow ${Number(tomorrowForecast.pm25).toFixed(1)}` : 'Current reading') : null}
                  footnote="Small enough to reach deep into the lungs"
                />
                <MetricTile
                  label="Ozone"
                  value={ozone != null ? Math.round(ozone) : null}
                  unit="µg/m³"
                  status={ozone != null ? (tomorrowForecast?.ozone != null ? `Tomorrow ${Math.round(tomorrowForecast.ozone)}` : 'Current reading') : null}
                  footnote="Usually highest on sunny afternoons"
                />
              </>
            )}
          </div>
        </section>

        {/* Readings and what drives the risk score */}
        <section className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <Card className="p-6 lg:col-span-2">
            <SectionTitle
              title="Pollutants now and tomorrow"
              note={hasForecast ? 'Tomorrow is the OpenWeather air pollution forecast' : 'Tomorrow\'s forecast is not available for this location right now'}
            />
            {pollutantRows.length > 0 ? (
              <PollutantTable rows={pollutantRows} hasForecast={hasForecast} />
            ) : (
              <p className="m-0 text-sm text-muted-foreground">{loading ? 'Loading readings…' : 'No readings for this location right now.'}</p>
            )}
            {outlook && <p className="m-0 mt-4 border-t border-border pt-4 text-sm text-foreground">{outlook}</p>}
          </Card>
          <Card className="p-6">
            <SectionTitle title="What sets today's risk" note={riskScore != null ? `Score ${riskScore}, ${riskBand(riskScore).label.toLowerCase()}` : undefined} />
            <RiskDrivers
              score={riskScore}
              factors={(riskPrediction?.top_factors || []).map(f => ({ factor: f.factor, impact: Number(f.impact) || 0 }))}
              missing={riskPrediction?.missing || []}
            />
          </Card>
        </section>

        {/* Briefing and history */}
        <section className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <Card className="p-6 lg:col-span-2">
            <SectionTitle
              title="Daily briefing"
              note={`${getRemainingBriefings()} of 5 left today`}
              action={
                <Button size="sm" onClick={generateDailyBriefing} disabled={briefingLoading || !canGenerateBriefing()}>
                  {briefingLoading ? <LoadingSpinner size="sm" /> : <><Sparkles className="h-4 w-4" aria-hidden />{dailyBriefing ? 'Refresh' : 'Generate'}</>}
                </Button>
              }
            />
            {dailyBriefing ? (
              <div className="max-w-none">
                <ReactMarkdown
                  components={{
                    h1: ({...props}) => <h3 className="mb-2 mt-4 text-base font-semibold text-foreground" {...props} />,
                    h2: ({...props}) => <h3 className="mb-2 mt-4 text-base font-semibold text-foreground" {...props} />,
                    h3: ({...props}) => <h4 className="mb-1 mt-3 text-sm font-semibold text-foreground" {...props} />,
                    p: ({...props}) => <p className="mb-3 text-sm leading-relaxed text-foreground/90" {...props} />,
                    ul: ({...props}) => <ul className="mb-3 list-disc space-y-1 pl-5 text-sm text-foreground/90" {...props} />,
                    ol: ({...props}) => <ol className="mb-3 list-decimal space-y-1 pl-5 text-sm text-foreground/90" {...props} />,
                    li: ({...props}) => <li className="leading-relaxed" {...props} />,
                    strong: ({...props}) => <strong className="font-semibold text-foreground" {...props} />,
                  }}
                >
                  {dailyBriefing.content}
                </ReactMarkdown>
                <p className="m-0 mt-4 text-xs text-muted-foreground">
                  Generated {new Date(dailyBriefing.created_at).toLocaleString()}
                </p>
              </div>
            ) : (
              <div className="rounded-xl border border-dashed border-border p-6 text-center">
                <p className="m-0 text-sm text-foreground">A short plan for your day, written from today's readings and your profile.</p>
                <p className="m-0 mt-1 text-sm text-muted-foreground">Press Generate to write today's briefing.</p>
              </div>
            )}
          </Card>
          <Card className="p-6">
            <SectionTitle title="Your last 7 days" note="Breathing risk on days you checked" />
            <RiskHistory currentScore={riskScore} />
          </Card>
        </section>

        {/* Your day: check-in, a sourced fact and an indoor tip */}
        <section className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          <CommunityGoodDayChallenge />
          <EducationalMicroTips />
          <div className="md:col-span-2 lg:col-span-1">
            <TipOfTheDay />
          </div>
        </section>

        {user?.id && effectiveLocation && (
          <section className="space-y-4">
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
          </section>
        )}

        <SupportStrip />
      </div>
    </div>
  );
};

export default Dashboard;
