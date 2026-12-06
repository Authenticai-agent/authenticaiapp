"""
Air Quality Forecast API
Provides 24-hour predictions for AQI, PM2.5, and Ozone
"""
from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Dict, Any
import httpx
import os
from datetime import datetime, timedelta
import logging
from utils.auth_utils import get_current_user
from models.schemas import User
from utils.http_retry import retrying_client
from utils.us_aqi import us_aqi


def _r(value, digits=1):
    return round(value, digits) if isinstance(value, (int, float)) else None

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/forecast/tomorrow")
async def get_tomorrow_forecast(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get tomorrow's air quality forecast
    
    Returns predictions for:
    - AQI (Air Quality Index)
    - PM2.5 (Fine Particulate Matter)
    - Ozone (O3)
    
    Uses OpenWeather Air Pollution API forecast endpoint
    """
    try:
        openweather_key = os.getenv("OPENWEATHER_API_KEY")
        
        if not openweather_key:
            logger.warning("OpenWeather API key not configured")
            return _generate_forecast_fallback(lat, lon)
        
        # Fetch forecast from OpenWeather
        url = "http://api.openweathermap.org/data/2.5/air_pollution/forecast"
        params = {
            "lat": lat,
            "lon": lon,
            "appid": openweather_key
        }
        
        async with retrying_client() as client:
            response = await client.get(url, params=params, timeout=10.0)
            response.raise_for_status()
            data = response.json()
            
            if not data.get('list') or len(data['list']) == 0:
                return _generate_forecast_fallback(lat, lon)
            
            # Get tomorrow's forecast (24 hours from now)
            # API returns hourly forecasts, we want ~24 hours ahead
            tomorrow_index = min(24, len(data['list']) - 1)
            tomorrow_data = data['list'][tomorrow_index]
            
            components = tomorrow_data['components']
            aqi_index = tomorrow_data['main']['aqi']
            
            # US EPA AQI from all four pollutants, same function as the dashboard
            pm25 = components.get('pm2_5')
            us_aqi_value = us_aqi(components)
            
            forecast = {
                'aqi': us_aqi_value,
                'pm25': _r(pm25),
                'pm10': _r(components.get('pm10')),
                'ozone': _r(components.get('o3')),
                'no2': _r(components.get('no2')),
                'so2': _r(components.get('so2')),
                'co': _r(components.get('co')),
                'timestamp': tomorrow_data['dt'],
                'forecast_time': datetime.fromtimestamp(tomorrow_data['dt']).isoformat(),
                'source': 'openweather_forecast',
                'openweather_aqi_index': aqi_index  # Keep original for debugging
            }
            
            logger.info(f"✅ REAL FORECAST for ({lat}, {lon}): AQI={forecast['aqi']}, PM2.5={forecast['pm25']}, Source=OpenWeather API")
            return forecast
            
    except httpx.HTTPError as e:
        logger.error(f"HTTP error fetching forecast: {e}")
        return _generate_forecast_fallback(lat, lon)
    except Exception as e:
        logger.error(f"Error fetching forecast: {e}")
        return _generate_forecast_fallback(lat, lon)


def _generate_forecast_fallback(lat: float, lon: float) -> Dict[str, Any]:
    """
    FALLBACK ONLY - Returns null to indicate no forecast available
    
    We should NOT generate fake forecasts - better to show no data
    """
    logger.warning(f"⚠️ NO REAL FORECAST DATA AVAILABLE for ({lat}, {lon}) - API key missing or API failed")
    
    # Return null/empty to indicate no forecast available
    # Frontend should handle this gracefully
    return {
        'aqi': None,
        'pm25': None,
        'pm10': None,
        'ozone': None,
        'no2': None,
        'so2': None,
        'co': None,
        'timestamp': None,
        'forecast_time': None,
        'source': 'no_data_available',
        'error': 'Forecast data unavailable - API key not configured or API request failed'
    }
    


@router.get("/forecast/weather")
async def get_weather_forecast(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude")
) -> Dict[str, Any]:
    """
    Get current weather forecast for appointment recommendations
    Returns temperature, conditions, precipitation chance
    """
    try:
        openweather_key = os.getenv("OPENWEATHER_API_KEY")
        
        if not openweather_key:
            logger.warning("OpenWeather API key not configured for weather")
            return _generate_weather_fallback()
        
        # Fetch current weather from OpenWeather
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {
            "lat": lat,
            "lon": lon,
            "appid": openweather_key,
            "units": "imperial"  # Use Fahrenheit for US users
        }
        
        async with retrying_client() as client:
            response = await client.get(url, params=params, timeout=10.0)
            response.raise_for_status()
            data = response.json()
            
            weather = {
                'temperature': round(data['main']['temp'], 1),
                'condition': data['weather'][0]['description'].title(),
                'humidity': data['main']['humidity'],
                'wind_speed': round(data.get('wind', {}).get('speed', 0) * 1.60934, 1), # Convert mph to km/h
                'pressure': data['main']['pressure'],
                'visibility': data.get('visibility', 0) / 1000, # Convert meters to km
                'precipitation_chance': None, # Current weather doesn't provide a probability
                'icon': data['weather'][0]['icon'],
                'timestamp': data['dt'],
                'source': 'openweather_current'
            }
            
            logger.info(f"✅ Weather data for ({lat}, {lon}): {weather['temperature']}°F, {weather['condition']}")
            return weather
            
    except httpx.HTTPError as e:
        logger.error(f"HTTP error fetching weather: {e}")
        return _generate_weather_fallback()
    except Exception as e:
        logger.error(f"Error fetching weather: {e}")
        return _generate_weather_fallback()


def _generate_weather_fallback() -> Dict[str, Any]:
    """
    Fallback weather data when API is unavailable
    """
    return {
        'temperature': None,
        'condition': None,
        'humidity': None,
        'wind_speed': None,
        'pressure': None,
        'visibility': None,
        'precipitation_chance': None,
        'icon': None,
        'timestamp': None,
        'source': 'fallback_data',
        'error': 'Weather data unavailable - API key not configured or API request failed'
    }


@router.get("/forecast/hourly")
async def get_hourly_forecast(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    hours: int = Query(24, description="Number of hours to forecast (max 96)"),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get hourly air quality forecast for next 24-96 hours
    
    Returns hour-by-hour predictions with best/worst times highlighted
    Uses OpenWeather Air Pollution API forecast endpoint
    """
    try:
        openweather_key = os.getenv("OPENWEATHER_API_KEY")
        
        if not openweather_key:
            logger.warning("OpenWeather API key not configured")
            return {
                "error": "Forecast unavailable",
                "hourly_forecast": [],
                "best_time": None,
                "worst_time": None
            }
        
        # Limit hours to reasonable range
        hours = min(hours, 96)
        
        # Fetch forecast from OpenWeather
        url = "http://api.openweathermap.org/data/2.5/air_pollution/forecast"
        params = {
            "lat": lat,
            "lon": lon,
            "appid": openweather_key
        }
        
        async with retrying_client() as client:
            response = await client.get(url, params=params, timeout=10.0)
            response.raise_for_status()
            data = response.json()
            
            if not data.get('list') or len(data['list']) == 0:
                return {
                    "error": "No forecast data available",
                    "hourly_forecast": [],
                    "best_time": None,
                    "worst_time": None
                }
            
            # Process hourly forecasts
            hourly_forecast = []
            best_aqi = float('inf')
            worst_aqi = 0
            best_time = None
            worst_time = None
            
            for i, hour_data in enumerate(data['list'][:hours]):
                components = hour_data['components']
                pm25 = components.get('pm2_5')
                hour_aqi = us_aqi(components)
                if hour_aqi is None:
                    continue
                timestamp = datetime.fromtimestamp(hour_data['dt'])
                
                hour_forecast = {
                    'timestamp': timestamp.isoformat(),
                    'hour': timestamp.hour,
                    'aqi': hour_aqi,
                    'pm25': _r(pm25),
                    'pm10': _r(components.get('pm10')),
                    'ozone': _r(components.get('o3')),
                    'no2': _r(components.get('no2')),
                    'so2': _r(components.get('so2')),
                    'co': _r(components.get('co'))
                }
                
                hourly_forecast.append(hour_forecast)
                
                # Track best and worst times
                if hour_aqi < best_aqi:
                    best_aqi = hour_aqi
                    best_time = {
                        'hour': timestamp.hour,
                        'time': timestamp.strftime('%I:%M %p'),
                        'aqi': hour_aqi,
                        'timestamp': timestamp.isoformat()
                    }
                
                if hour_aqi > worst_aqi:
                    worst_aqi = hour_aqi
                    worst_time = {
                        'hour': timestamp.hour,
                        'time': timestamp.strftime('%I:%M %p'),
                        'aqi': hour_aqi,
                        'timestamp': timestamp.isoformat()
                    }
            
            logger.info(f"Generated {len(hourly_forecast)}-hour forecast for ({lat}, {lon})")
            
            return {
                'location': {'lat': lat, 'lon': lon},
                'forecast_date': datetime.now().strftime('%Y-%m-%d'),
                'hourly_forecast': hourly_forecast,
                'best_time': best_time,
                'worst_time': worst_time,
                'source': 'openweather_forecast',
                'total_hours': len(hourly_forecast)
            }
            
    except httpx.HTTPError as e:
        logger.error(f"HTTP error fetching hourly forecast: {e}")
        return {
            "error": "Failed to fetch forecast",
            "hourly_forecast": [],
            "best_time": None,
            "worst_time": None
        }
    except Exception as e:
        logger.error(f"Error fetching hourly forecast: {e}")
        return {
            "error": str(e),
            "hourly_forecast": [],
            "best_time": None,
            "worst_time": None
        }


@router.get("/forecast/week")
async def get_week_forecast(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get 7-day air quality forecast
    
    Premium feature - requires subscription
    Returns daily predictions for the next 7 days
    """
    # This would be a premium feature
    # For now, return a simple response
    return {
        "message": "7-day forecast is a premium feature",
        "upgrade_url": "/pricing",
        "preview": {
            "tomorrow": await get_tomorrow_forecast(lat, lon, current_user)
        }
    }
