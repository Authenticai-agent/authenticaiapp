from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import httpx
import os
import uuid

import logging
from utils.http_retry import retrying_client
from utils.errors import public_error, redact
from utils.us_aqi import us_aqi
logger = logging.getLogger(__name__)

# Define schemas inline since models/schemas.py is not accessible
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

class User(BaseModel):
    id: str
    email: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    location: Optional[Dict[str, Any]] = None
    allergies: Optional[List[str]] = None
    asthma_severity: Optional[str] = None
    age: Optional[int] = None
    household_info: Optional[Dict[str, Any]] = None
    subscription_tier: str
    triggers: Optional[List[str]] = None

    class Config:
        from_attributes = True

class AirQualityData(BaseModel):
    location: Dict[str, Any]
    timestamp: datetime
    source: str
    aqi: Optional[int] = None
    pm25: Optional[float] = None
    pm10: Optional[float] = None
    ozone: Optional[float] = None
    no2: Optional[float] = None
    so2: Optional[float] = None
    co: Optional[float] = None
    nh3: Optional[float] = None
    pm1: Optional[float] = None
    voc: Optional[float] = None
    tree_pollen: Optional[float] = None
    grass_pollen: Optional[float] = None
    weed_pollen: Optional[float] = None
    mold_spores: Optional[float] = None
    uv_index: Optional[float] = None
    visibility: Optional[float] = None
    pressure: Optional[float] = None
    humidity: Optional[float] = None
    temperature: Optional[float] = None

    class Config:
        from_attributes = True

class AirQualityResponse(BaseModel):
    id: str
    location: Dict[str, Any]
    timestamp: datetime
    source: str
    aqi: Optional[int] = None
    pm25: Optional[float] = None
    pm10: Optional[float] = None
    ozone: Optional[float] = None
    no2: Optional[float] = None
    so2: Optional[float] = None
    co: Optional[float] = None
    nh3: Optional[float] = None
    pm1: Optional[float] = None
    voc: Optional[float] = None
    tree_pollen: Optional[float] = None
    grass_pollen: Optional[float] = None
    weed_pollen: Optional[float] = None
    mold_spores: Optional[float] = None
    uv_index: Optional[float] = None
    visibility: Optional[float] = None
    pressure: Optional[float] = None
    humidity: Optional[float] = None
    temperature: Optional[float] = None
    created_at: datetime

    class Config:
        from_attributes = True

from utils.auth_utils import get_current_user
from database import get_db
from utils.logger import setup_logger
from services.cache_service import cached, cache_service

router = APIRouter()
logger = setup_logger()


def _within_last_24h(acq_date, acq_time, now=None) -> bool:
    """FIRMS gives acq_date (YYYY-MM-DD) and acq_time (HHMM, UTC)."""
    from datetime import datetime, timedelta, timezone
    try:
        t = str(acq_time or "0").zfill(4)
        seen = datetime.strptime(f"{acq_date} {t}", "%Y-%m-%d %H%M").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return True  # keep rows we can't date rather than drop real fires
    now = now or datetime.now(timezone.utc)
    return now - seen <= timedelta(hours=24)

class AirQualityService:
    def __init__(self):
        self.airnow_api_key = os.getenv("AIRNOW_API_KEY")
        self.breezometer_api_key = os.getenv("BREEZOMETER_API_KEY")
        self.openweather_api_key = os.getenv("OPENWEATHER_API_KEY")
        # Add support for additional environmental data
        self.pollen_api_key = os.getenv("POLLEN_API_KEY")  # For future pollen API
        self.purpleair_api_key = os.getenv("PURPLEAIR_API_KEY")  # For VOCs and hyperlocal data
    
    @cached(category='air_quality', ttl=3600)  # Cache for 1 hour
    async def get_airnow_data(self, lat: float, lon: float) -> dict:
        """Fetch air quality data from AirNow API (cached for 1 hour)"""
        if not self.airnow_api_key:
            raise HTTPException(status_code=500, detail="AirNow API key not configured")
        
        logger.info(f"Fetching fresh AirNow data for {lat}, {lon}")
        url = "https://www.airnowapi.org/aq/observation/latLong/current/"
        params = {
            "format": "application/json",
            "latitude": lat,
            "longitude": lon,
            "distance": 25,
            "API_KEY": self.airnow_api_key
        }
        
        async with retrying_client() as client:
            try:
                response = await client.get(url, params=params)
                response.raise_for_status()
                return response.json()
            except httpx.RequestError as e:
                logger.error(f"AirNow API request failed: {e}")
                raise HTTPException(status_code=503, detail="AirNow service unavailable")
    
    async def get_breezometer_data(self, lat: float, lon: float) -> dict:
        """Fetch air quality data from Breezometer API"""
        if not self.breezometer_api_key:
            raise HTTPException(status_code=500, detail="Breezometer API key not configured")
        
        url = "https://api.breezometer.com/air-quality/v2/current-conditions"
        params = {
            "lat": lat,
            "lon": lon,
            "key": self.breezometer_api_key,
            "features": "breezometer_aqi,local_aqi,health_recommendations,sources_and_effects,dominant_pollutant_concentrations,pollutants_concentrations,pollutants_aqi_information"
        }
        
        async with retrying_client() as client:
            try:
                response = await client.get(url, params=params)
                response.raise_for_status()
                return response.json()
            except httpx.RequestError as e:
                logger.error(f"Breezometer API request failed: {e}")
                raise HTTPException(status_code=503, detail="Breezometer service unavailable")
    
    @cached(category='air_quality', ttl=3600)  # Cache for 1 hour
    async def get_openweather_data(self, lat: float, lon: float) -> dict:
        """Fetch air quality data from OpenWeather API (cached for 1 hour)"""
        if not self.openweather_api_key:
            logger.error("OpenWeather API key not configured")
            raise HTTPException(status_code=500, detail="OpenWeather API key not configured")

        logger.info(f"Fetching fresh OpenWeather data for {lat}, {lon}")

        url = "http://api.openweathermap.org/data/2.5/air_pollution"
        params = {
            "lat": lat,
            "lon": lon,
            "appid": self.openweather_api_key
        }

        async with retrying_client() as client:
            try:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

                logger.info(f"OpenWeather API response received, type: {type(data)}, keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")

                if isinstance(data, dict) and 'list' in data:
                    logger.info(f"OpenWeather API returned {len(data['list'])} data points")
                else:
                    logger.warning(f"OpenWeather API returned unexpected data structure: {data}")

                return data
            except httpx.RequestError as e:
                logger.error(f"OpenWeather API request failed: {e}")
                raise HTTPException(status_code=503, detail="OpenWeather service unavailable")
            except Exception as e:
                logger.error(f"OpenWeather API error: {e}")
                raise HTTPException(status_code=503, detail=f"OpenWeather service error: {public_error(e)}")
    
    @cached(category='air_quality', ttl=3600)  # Cache for 1 hour
    async def get_purpleair_data(self, lat: float, lon: float) -> dict:
        """Get hyperlocal air quality and VOC data from PurpleAir community sensors (cached for 1 hour)"""
        if not self.purpleair_api_key:
            logger.warning("PurpleAir API key not configured")
            return {}
        
        logger.info(f"Fetching fresh PurpleAir data for {lat}, {lon}")
        
        try:
            async with retrying_client() as client:
                # PurpleAir API v1 - Get sensors near location
                sensors_url = "https://api.purpleair.com/v1/sensors"
                
                # Search for sensors within 10km radius - simplified fields for better compatibility
                params = {
                    "fields": "sensor_index,name,latitude,longitude,pm2.5_10minute,pm2.5_60minute,temperature,humidity,voc",
                    "location_type": "0",  # Outside sensors only
                    "max_age": "3600",  # Data within last hour
                    "nwlng": lon - 0.05,  # Smaller radius for better results
                    "nwlat": lat + 0.05,
                    "selng": lon + 0.05,
                    "selat": lat - 0.05
                }
                
                headers = {
                    "X-API-Key": self.purpleair_api_key,
                    "Content-Type": "application/json"
                }
                
                response = await client.get(sensors_url, params=params, headers=headers, timeout=10.0)
                response.raise_for_status()
                sensors_data = response.json()
                
                # Process sensor data
                sensors = sensors_data.get("data", [])
                fields = sensors_data.get("fields", [])
                
                if not sensors or not fields:
                    return {"sensors_found": 0, "message": "No PurpleAir sensors found nearby"}
                
                # Create field mapping
                field_map = {field: idx for idx, field in enumerate(fields)}
                
                # Find closest sensors and aggregate data
                processed_sensors = []
                total_pm25 = 0
                total_pm10 = 0
                total_voc = 0
                total_temp = 0
                total_humidity = 0
                sensor_count = 0
                voc_count = 0
                
                for sensor in sensors[:10]:  # Process up to 10 closest sensors
                    try:
                        sensor_lat = sensor[field_map.get("latitude", 0)]
                        sensor_lon = sensor[field_map.get("longitude", 0)]
                        
                        if sensor_lat is None or sensor_lon is None:
                            continue  # Skip sensors with missing coordinates
                        
                        # Calculate distance
                        lat_diff = abs(sensor_lat - lat)
                        lon_diff = abs(sensor_lon - lon)
                        distance = ((lat_diff ** 2 + lon_diff ** 2) ** 0.5) * 111  # Rough km conversion
                        
                        if distance <= 5:  # Within 5km (smaller radius)
                            pm25_10min = sensor[field_map.get("pm2.5_10minute", 0)]
                            pm25_60min = sensor[field_map.get("pm2.5_60minute", 0)]
                            voc = sensor[field_map.get("voc", 0)]
                            temp = sensor[field_map.get("temperature", 0)]
                            humidity = sensor[field_map.get("humidity", 0)]
                            
                            # Use 10min data if available, otherwise 60min
                            pm25_value = pm25_10min if pm25_10min is not None else pm25_60min
                            
                            if pm25_value is not None and pm25_value > 0:
                                total_pm25 += pm25_value
                                sensor_count += 1
                            
                            if voc is not None and voc > 0:
                                total_voc += voc
                                voc_count += 1
                            
                            if temp is not None:
                                total_temp += temp
                            
                            if humidity is not None:
                                total_humidity += humidity
                            
                            processed_sensors.append({
                                "name": sensor[field_map.get("name", 0)] or f"Sensor {sensor[field_map.get('sensor_index', 0)]}",
                                "distance_km": round(distance, 1),
                                "pm25": pm25_value,
                                "voc": voc,
                                "temperature": temp,
                                "humidity": humidity
                            })
                    except (IndexError, KeyError, TypeError) as e:
                        # Skip malformed sensor data
                        logger.debug(f"Skipping malformed sensor data: {e}")
                        continue
                
                # Calculate averages
                avg_data = {
                    "sensors_found": len(processed_sensors),
                    "sensors_processed": sensor_count,
                    "avg_pm25": round(total_pm25 / sensor_count, 2) if sensor_count > 0 else None,
                    "avg_voc": round(total_voc / voc_count, 2) if voc_count > 0 else None,
                    "avg_temperature": round(total_temp / sensor_count, 1) if sensor_count > 0 else None,
                    "avg_humidity": round(total_humidity / sensor_count, 1) if sensor_count > 0 else None,
                    "closest_sensors": sorted(processed_sensors, key=lambda x: x["distance_km"])[:3],
                    "data_quality": self._assess_purpleair_quality(sensor_count, voc_count)
                }
                
                return avg_data
                
        except Exception as e:
            logger.warning(f"Error fetching PurpleAir data: {e}")
            return {"error": str(e), "sensors_found": 0}
    
    def _assess_purpleair_quality(self, sensor_count: int, voc_count: int) -> str:
        """Assess the quality of PurpleAir data based on sensor availability"""
        if sensor_count >= 5 and voc_count >= 3:
            return "excellent"
        elif sensor_count >= 3 and voc_count >= 1:
            return "good"
        elif sensor_count >= 1:
            return "limited"
        else:
            return "no_data"
    
    async def get_comprehensive_environmental_data(self, lat: float, lon: float) -> dict:
        """Get comprehensive environmental data including weather, UV, solar, and fire data"""
        if not self.openweather_api_key:
            return {}
        
        try:
            async with retrying_client() as client:
                # Get current weather data for additional environmental factors
                weather_url = "http://api.openweathermap.org/data/2.5/weather"
                weather_params = {
                    "lat": lat,
                    "lon": lon,
                    "appid": self.openweather_api_key,
                    "units": "metric"
                }
                
                weather_response = await client.get(weather_url, params=weather_params)
                weather_response.raise_for_status()
                weather_data = weather_response.json()
                
                # Get air quality data from air pollution API
                air_quality_url = "http://api.openweathermap.org/data/2.5/air_pollution"
                air_quality_params = {
                    "lat": lat,
                    "lon": lon,
                    "appid": self.openweather_api_key
                }
                
                air_quality_response = await client.get(air_quality_url, params=air_quality_params)
                air_quality_response.raise_for_status()
                air_quality_data = air_quality_response.json()
                
                # Get UV Index data
                uv_url = "http://api.openweathermap.org/data/2.5/uvi"
                uv_params = {
                    "lat": lat,
                    "lon": lon,
                    "appid": self.openweather_api_key
                }
                
                # UV is a nice-to-have: never let it take down the whole response.
                try:
                    uv_response = await client.get(uv_url, params=uv_params)
                    uv_response.raise_for_status()
                    uv_data = uv_response.json()
                except Exception as e:
                    logger.warning(f"UV index unavailable: {type(e).__name__}")
                    uv_data = {}
                
                # Get solar magnetic activity (space weather)
                solar_data = await self._get_solar_magnetic_data(client, lat, lon)
                
                # Get fire data (NASA FIRMS)
                fire_data = await self._get_fire_data(client, lat, lon)
                
                # Get precipitation forecast
                forecast_data = await self._get_precipitation_forecast(client, lat, lon)
                
                # Pollen forecast (Open-Meteo / CAMS, Europe only)
                pollen_data = await self._get_pollen_data(client, lat, lon)
                
                # Get PurpleAir hyperlocal sensor data (VOCs and community sensors)
                purpleair_data = await self.get_purpleair_data(lat, lon)
                
                # Validate that we have real data from APIs - but allow partial data
                if not air_quality_data.get("list") or not air_quality_data["list"][0].get("main"):
                    raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Air quality data incomplete")
                
                if not weather_data.get("main"):
                    raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Weather data incomplete")
                
                # Pollen is optional: there is no free source outside Europe.
                pollen_data = pollen_data or {}
                
                return {
                    "air_quality": {
                        # US EPA AQI, same function as the dashboard; not OpenWeather's 1-5 index
                        "aqi": us_aqi(air_quality_data["list"][0]["components"]),
                        "pm25": air_quality_data["list"][0]["components"]["pm2_5"],
                        "pm10": air_quality_data["list"][0]["components"]["pm10"],
                        "ozone": air_quality_data["list"][0]["components"]["o3"],
                        "no2": air_quality_data["list"][0]["components"]["no2"],
                        "so2": air_quality_data["list"][0]["components"]["so2"],
                        "co": air_quality_data["list"][0]["components"]["co"],
                        "nh3": air_quality_data["list"][0]["components"]["nh3"]
                    },
                    "weather": {
                        "temperature": weather_data["main"].get("temp"),
                        "humidity": weather_data["main"].get("humidity"),
                        "pressure": weather_data["main"].get("pressure"),
                        "visibility": weather_data.get("visibility"),
                        "wind_speed": (weather_data.get("wind") or {}).get("speed"),
                        "wind_direction": (weather_data.get("wind") or {}).get("deg"),
                        "description": weather_data["weather"][0]["description"] if weather_data.get("weather") else None
                    },
                    "pollen": {
                        "available": pollen_data.get("available", False),
                        "note": pollen_data.get("note"),
                        "source": pollen_data.get("source"),
                        "tree": pollen_data.get("tree"),
                        "grass": pollen_data.get("grass"),
                        "weed": pollen_data.get("weed"),
                        "mold": pollen_data.get("mold"),
                        "overall_risk": pollen_data.get("overall_risk"),
                        "forecast_date": pollen_data.get("forecast_date"),
                        "species": pollen_data.get("species", []),
                        "scale": pollen_data.get("scale"),
                    },
                    "uv": uv_data,
                    "solar": solar_data,
                    "fires": fire_data,
                    "precipitation": forecast_data,
                    "purpleair": purpleair_data
                }
                
        except Exception as e:
            logger.error(f"Error fetching comprehensive environmental data: {e}")
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f"Environmental data service failed: {public_error(e)}")
    
    async def _get_solar_magnetic_data(self, client: httpx.AsyncClient, lat: float, lon: float) -> dict:
        """Space weather from NOAA SWPC, as published (no location adjustments)."""
        try:
            solar_data = {
                "magnetic_field": None,
                "solar_wind_speed": None,
                "kp_index": None,
                "ap_index": None,
                "storm_level": "unknown",
                "solar_activity": "unknown",
                "xray_flares": [],
                "alerts": [],
                "sunspot_number_predicted": None,
                "radio_flux_predicted": None,
            }
            
            # 1. Get GOES X-ray flares (solar flares)
            try:
                flares_url = "https://services.swpc.noaa.gov/json/goes/primary/xray-flares-7-day.json"
                flares_response = await client.get(flares_url, timeout=10.0)
                flares_response.raise_for_status()
                flares_data = flares_response.json()
                
                if flares_data and isinstance(flares_data, list):
                    # Get recent flares (last 24 hours)
                    from datetime import datetime, timedelta
                    cutoff_time = datetime.utcnow() - timedelta(hours=24)
                    
                    recent_flares = []
                    for flare in flares_data:
                        try:
                            begin_time = datetime.fromisoformat(flare.get("begin_time", "").replace("Z", "+00:00"))
                            if begin_time >= cutoff_time:
                                recent_flares.append({
                                    "begin_time": flare.get("begin_time"),
                                    "max_time": flare.get("max_time"),
                                    "end_time": flare.get("end_time"),
                                    "class_type": flare.get("class_type"),
                                    "integrated_flux": flare.get("integrated_flux"),
                                    "source": flare.get("source")
                                })
                        except (ValueError, TypeError):
                            continue
                    
                    solar_data["xray_flares"] = recent_flares[:5]  # Limit to 5 most recent
                    solar_data["solar_activity"] = "quiet"
                    
                    # Determine solar activity level based on flares
                    if any(flare["class_type"].startswith("X") for flare in recent_flares):
                        solar_data["solar_activity"] = "very_high"
                    elif any(flare["class_type"].startswith("M") for flare in recent_flares):
                        solar_data["solar_activity"] = "high"
                    elif any(flare["class_type"].startswith("C") for flare in recent_flares):
                        solar_data["solar_activity"] = "moderate"
                    
            except Exception as e:
                logger.debug(f"Could not fetch X-ray flares: {e}")
            
            # 2. Measured solar wind magnetic field and speed. SWPC's summary
            # feeds are a few hundred bytes; the old 1-minute RTSW feed was
            # over 1.5 MB per request. The speed used to be estimated from the
            # field strength, which is not physically meaningful.
            try:
                mag_response = await client.get(
                    "https://services.swpc.noaa.gov/products/summary/solar-wind-mag-field.json", timeout=10.0)
                mag_response.raise_for_status()
                mag = mag_response.json() or [{}]
                latest_mag = mag[0] if isinstance(mag, list) and mag else {}
                if latest_mag.get("bt") is not None:
                    solar_data["magnetic_field"] = {
                        "bz_gsm": latest_mag.get("bz_gsm"),
                        "bt": latest_mag.get("bt"),
                        "timestamp": latest_mag.get("time_tag"),
                    }
            except Exception as e:
                logger.debug(f"Could not fetch solar wind magnetic data: {e}")

            try:
                wind_response = await client.get(
                    "https://services.swpc.noaa.gov/products/summary/solar-wind-speed.json", timeout=10.0)
                wind_response.raise_for_status()
                wind = wind_response.json() or [{}]
                latest_wind = wind[0] if isinstance(wind, list) and wind else {}
                if latest_wind.get("proton_speed") is not None:
                    solar_data["solar_wind_speed"] = latest_wind.get("proton_speed")
            except Exception as e:
                logger.debug(f"Could not fetch solar wind speed: {e}")
            
            # 3. Get planetary K-index and A-index
            try:
                kp_url = "https://services.swpc.noaa.gov/json/planetary_k_index_1m.json"
                kp_response = await client.get(kp_url, timeout=10.0)
                kp_response.raise_for_status()
                kp_data = kp_response.json()
                
                if kp_data and isinstance(kp_data, list) and len(kp_data) > 0:
                    # Get latest K-index data
                    latest_kp = kp_data[-1]
                    solar_data["kp_index"] = latest_kp.get("kp_index")
                    solar_data["ap_index"] = latest_kp.get("ap_index")
                    
                    # NOAA G-scale from the planetary Kp index
                    kp_value = solar_data["kp_index"]
                    if kp_value is not None:
                        solar_data["storm_level"] = self._get_geomagnetic_storm_level(kp_value)
                            
            except Exception as e:
                logger.debug(f"Could not fetch K-index data: {e}")
            
            # 4. Get space weather alerts
            try:
                alerts_url = "https://services.swpc.noaa.gov/products/alerts.json"
                alerts_response = await client.get(alerts_url, timeout=10.0)
                alerts_response.raise_for_status()
                alerts_data = alerts_response.json()
                
                if alerts_data and isinstance(alerts_data, list):
                    # products/alerts.json: list of {product_id, issue_datetime, message}
                    recent = sorted(alerts_data, key=lambda a: a.get("issue_datetime", ""), reverse=True)[:3]
                    solar_data["alerts"] = [
                        {
                            "type": alert.get("product_id"),
                            "issue_time": alert.get("issue_datetime"),
                            "description": (alert.get("message") or "")[:500]
                        }
                        for alert in recent
                    ]
                    
            except Exception as e:
                logger.debug(f"Could not fetch space weather alerts: {e}")
            
            # 5. Get solar cycle data (sunspot number, radio flux)
            try:
                cycle_url = "https://services.swpc.noaa.gov/json/solar-cycle/predicted-solar-cycle.json"
                cycle_response = await client.get(cycle_url, timeout=10.0)
                cycle_response.raise_for_status()
                cycle_data = cycle_response.json()
                
                if cycle_data and "data" in cycle_data and cycle_data["data"]:
                    # Get latest solar cycle data
                    latest_cycle = cycle_data["data"][-1]
                    # These are NOAA's predicted values for the solar cycle, not measurements.
                    solar_data["sunspot_number_predicted"] = latest_cycle.get("predicted_ssn")
                    solar_data["radio_flux_predicted"] = latest_cycle.get("predicted_f10.7")
                    
            except Exception as e:
                logger.debug(f"Could not fetch solar cycle data: {e}")
            
            return solar_data
            
        except Exception as e:
            logger.warning(f"Error fetching comprehensive solar data: {e}")
            return {
                "magnetic_field": None,
                "solar_wind_speed": None,
                "kp_index": None,
                "ap_index": None,
                "storm_level": "unknown",
                "solar_activity": "unknown",
                "xray_flares": [],
                "alerts": [],
                "sunspot_number_predicted": None,
                "radio_flux_predicted": None
            }
    
    async def _get_fire_data(self, client: httpx.AsyncClient, lat: float, lon: float) -> dict:
        """Get comprehensive fire activity data from NASA FIRMS"""
        try:
            fire_data = {
                "fires_within_100km": None,
                "max_confidence": None,
                "fire_risk_level": "unknown",
                "data_source": None,
                "nearby_fires": [],
                "total_fires_detected": 0,
                "fire_footprints": [],
                "data_availability": {}
            }
            
            # NASA FIRMS needs a free MAP_KEY (https://firms.modaps.eosdis.nasa.gov/api/map_key/).
            # Without one every FIRMS endpoint answers 400, so say the data is not available.
            map_key = os.getenv("NASA_FIRMS_MAP_KEY")
            if not map_key:
                fire_data["note"] = "Fire detections are not available: NASA FIRMS key is not configured."
                return fire_data

            try:
                import csv
                import io

                # Area endpoint: bounding box of ~1 degree (~110 km) around the point, last 1 day
                west, south = max(-180.0, lon - 1.0), max(-90.0, lat - 1.0)
                east, north = min(180.0, lon + 1.0), min(90.0, lat + 1.0)
                # Suomi NPP (VIIRS_SNPP_NRT) stopped delivering fire data in
                # November 2026, so it returned an empty CSV for every location.
                # NOAA-20 and NOAA-21 carry the same VIIRS sensor.
                bbox = f"{west:.3f},{south:.3f},{east:.3f},{north:.3f}"
                rows = []
                for sensor in ("VIIRS_NOAA20_NRT", "VIIRS_NOAA21_NRT"):
                    # Day range counts whole UTC dates, so "1" is only today and is
                    # empty just after midnight UTC. Ask for 2 days and keep the last 24 h.
                    fire_url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{map_key}/{sensor}/{bbox}/2"
                    fire_response = await client.get(fire_url, timeout=15.0)
                    fire_response.raise_for_status()
                    text = fire_response.text
                    # FIRMS answers some errors (bad key, rate limit) with 200 and plain text.
                    if not text.lstrip().lower().startswith("latitude"):
                        raise ValueError(f"FIRMS {sensor} returned non-CSV response")
                    rows.extend(csv.DictReader(io.StringIO(text)))

                # VIIRS confidence is categorical: l(ow), n(ominal), h(igh)
                confidence_map = {"l": 30.0, "n": 60.0, "h": 90.0}
                fires_nearby = []
                fire_count = 0
                max_confidence = 0.0
                total_fires = 0
                seen_spots = set()
                map_fires = []

                for row in rows:
                    try:
                        fire_lat = float(row["latitude"])
                        fire_lon = float(row["longitude"])
                    except (KeyError, TypeError, ValueError):
                        continue
                    if not _within_last_24h(row.get("acq_date"), row.get("acq_time")):
                        continue
                    # Both satellites often see the same fire; count each ~1 km spot once.
                    spot = (round(fire_lat, 2), round(fire_lon, 2))
                    if spot in seen_spots:
                        continue
                    seen_spots.add(spot)
                    raw_conf = (row.get("confidence") or "").strip().lower()
                    try:
                        # NOAA-20/21 CSVs spell it out ("nominal", "high"); older ones use l/n/h.
                        confidence = confidence_map.get(raw_conf[:1]) or float(raw_conf)
                    except ValueError:
                        confidence = 0.0
                    brightness = row.get("bright_ti4") or row.get("brightness")
                    total_fires += 1
                    if len(map_fires) < 300:
                        map_fires.append({
                            "lat": fire_lat,
                            "lon": fire_lon,
                            "confidence": confidence,
                            "acq_date": row.get("acq_date"),
                            "acq_time": row.get("acq_time"),
                        })

                    distance_approx = (((fire_lat - lat) ** 2 + (fire_lon - lon) ** 2) ** 0.5) * 111  # km
                    if distance_approx <= 100:
                        fire_count += 1
                        max_confidence = max(max_confidence, confidence)
                        fires_nearby.append({
                            "latitude": fire_lat,
                            "longitude": fire_lon,
                            "distance_km": round(distance_approx, 1),
                            "confidence": confidence,
                            "brightness": float(brightness) if brightness else None,
                            "acq_date": row.get("acq_date"),
                            "acq_time": row.get("acq_time"),
                            "satellite": row.get("satellite")
                        })

                fire_data.update({
                    "fires_within_100km": fire_count,
                    "max_confidence": max_confidence,
                    "fire_risk_level": self._get_fire_risk_level(fire_count, max_confidence),
                    "nearby_fires": sorted(fires_nearby, key=lambda x: x["distance_km"])[:5],
                    "total_fires_detected": total_fires,
                    # Every hotspot in the ~220 km box, for the map.
                    "map_fires": map_fires,
                    "data_source": "nasa_firms",
                })

            except Exception as e:
                logger.warning(f"Could not fetch fire hotspots from NASA FIRMS: {type(e).__name__}: {redact(str(e))}")
                fire_data["note"] = "NASA FIRMS did not respond, so fire detections are not available."

            # 3. Try to get fire footprints (KML) if MAP_KEY is available
            # This requires a MAP_KEY, so we'll skip for now
            try:
                # fire_footprints_url = f"https://firms.modaps.eosdis.nasa.gov/api/kml_fire_footprints?map_key={MAP_KEY}"
                # This would return KML data with fire polygon footprints
                pass
            except Exception as e:
                logger.debug(f"Fire footprints not available (requires MAP_KEY): {e}")
            
            return fire_data
            
        except Exception as e:
            logger.warning(f"Error fetching comprehensive fire data: {e}")
            return {
                "fires_within_100km": None,
                "max_confidence": None,
                "fire_risk_level": "unknown",
                "data_source": None,
                "nearby_fires": [],
                "total_fires_detected": 0,
                "fire_footprints": [],
                "data_availability": {}
            }
    
    async def _get_precipitation_forecast(self, client: httpx.AsyncClient, lat: float, lon: float) -> dict:
        """Get precipitation forecast data"""
        try:
            # OpenWeather 5-day forecast (includes precipitation)
            forecast_url = "http://api.openweathermap.org/data/2.5/forecast"
            forecast_params = {
                "lat": lat,
                "lon": lon,
                "appid": self.openweather_api_key,
                "units": "metric"
            }
            
            forecast_response = await client.get(forecast_url, params=forecast_params)
            forecast_response.raise_for_status()
            forecast_data = forecast_response.json()
            
            # Process next 24 hours of precipitation data
            precipitation_24h = []
            total_rain_24h = 0
            total_snow_24h = 0
            
            for item in forecast_data.get("list", [])[:8]:  # Next 24 hours (3-hour intervals)
                rain = item.get("rain", {}).get("3h", 0)
                snow = item.get("snow", {}).get("3h", 0)
                total_rain_24h += rain
                total_snow_24h += snow
                
                precipitation_24h.append({
                    "time": item.get("dt_txt"),
                    "rain_mm": rain,
                    "snow_mm": snow,
                    "humidity": item.get("main", {}).get("humidity"),
                    "description": item.get("weather", [{}])[0].get("description", "")
                })
            
            return {
                "total_rain_24h_mm": round(total_rain_24h, 2),
                "total_snow_24h_mm": round(total_snow_24h, 2),
                "precipitation_intensity": self._get_precipitation_intensity(total_rain_24h),
                "forecast_24h": precipitation_24h[:4]  # Next 12 hours
            }
            
        except Exception as e:
            logger.warning(f"Error fetching precipitation data: {e}")
            return {
                "total_rain_24h_mm": None,
                "total_snow_24h_mm": None,
                "precipitation_intensity": "unknown",
                "forecast_24h": []
            }
    
    def _get_precipitation_intensity(self, total_rain_mm: float) -> str:
        """Convert total rain in mm to intensity level"""
        if total_rain_mm >= 10:
            return "heavy"
        elif total_rain_mm >= 5:
            return "moderate"
        elif total_rain_mm >= 1:
            return "light"
        else:
            return "none"
    
    def _get_geomagnetic_storm_level(self, kp_index: float) -> str:
        """NOAA geomagnetic storm scale: Kp 5 = G1 minor ... Kp 9 = G5 extreme."""
        if kp_index >= 9:
            return "extreme"
        elif kp_index >= 8:
            return "severe"
        elif kp_index >= 7:
            return "strong"
        elif kp_index >= 6:
            return "moderate"
        elif kp_index >= 5:
            return "minor"
        else:
            return "quiet"
    
    def _get_fire_risk_level(self, fire_count: int, max_confidence: float) -> str:
        """Determine fire risk level based on nearby fires"""
        if fire_count >= 5 and max_confidence >= 80:
            return "high"
        elif fire_count >= 2 and max_confidence >= 60:
            return "moderate"
        elif fire_count >= 1:
            return "low"
        else:
            return "minimal"
    
    async def _get_weather_forecast(self, lat: float, lon: float, days: int = 3) -> list:
        """Get weather forecast data from OpenWeather API"""
        if not self.openweather_api_key:
            raise HTTPException(status_code=500, detail="OpenWeather API key not configured")

        try:
            async with retrying_client() as client:
                # Get 5-day weather forecast
                forecast_url = "http://api.openweathermap.org/data/2.5/forecast"
                forecast_params = {
                    "lat": lat,
                    "lon": lon,
                    "appid": self.openweather_api_key,
                    "units": "metric"
                }

                forecast_response = await client.get(forecast_url, params=forecast_params)
                forecast_response.raise_for_status()
                forecast_data = forecast_response.json()

                # Process forecast data for air quality prediction
                processed_forecast = []
                list_data = forecast_data.get("list", [])

                # Take data points for the requested number of days
                for i, item in enumerate(list_data[:days * 8]):  # 8 data points per day (3-hour intervals)
                    processed_forecast.append({
                        "timestamp": item.get("dt"),
                        "temperature": item.get("main", {}).get("temp"),
                        "humidity": item.get("main", {}).get("humidity"),
                        "pressure": item.get("main", {}).get("pressure"),
                        "wind_speed": item.get("wind", {}).get("speed"),
                        "wind_direction": item.get("wind", {}).get("deg"),
                        "weather_description": item.get("weather", [{}])[0].get("description", ""),
                        "precipitation": item.get("rain", {}).get("3h", 0) + item.get("snow", {}).get("3h", 0),
                        "clouds": item.get("clouds", {}).get("all", 0)
                    })

                return processed_forecast

        except Exception as e:
            logger.error(f"Error fetching weather forecast: {e}")
            return []
    
    async def _get_pollen_data(self, client: httpx.AsyncClient, lat: float, lon: float) -> dict:
        """Pollen from Open-Meteo's CAMS forecast (Europe only).

        This used to read pollen.com, which needed a US ZIP code. The ZIP lookup
        only knew about 50 cities and sent every other place, Tokyo included,
        Cincinnati's pollen. Outside Europe there is no free pollen source, so the
        answer now says it is unavailable instead of guessing.
        """
        from services.air_outlook import get_pollen
        try:
            return await get_pollen(client, lat, lon)
        except Exception as e:
            logger.warning(f"Pollen forecast unavailable: {type(e).__name__}")
            return {
                "available": False,
                "note": "The pollen forecast did not respond. Try again in a few minutes.",
                "source": "Open-Meteo (CAMS European pollen forecast)",
            }

    def normalize_air_quality_data(self, raw_data: dict, source: str, lat: float, lon: float) -> AirQualityData:
        """Normalize air quality data from different sources"""
        normalized = {
            "location": {"lat": lat, "lon": lon},
            "timestamp": datetime.utcnow(),
            "source": source,
            "aqi": None,
            "pm25": None,
            "pm10": None,
            "ozone": None,
            "no2": None,
            "so2": None,
            "co": None,
            # Additional measurements
            "nh3": None,  # Ammonia
            "pm1": None,  # PM1.0
            "voc": None,  # Volatile Organic Compounds
            "tree_pollen": None,
            "grass_pollen": None,
            "weed_pollen": None,
            "mold_spores": None,
            "uv_index": None,
            "visibility": None,
            "pressure": None,
            "humidity": None,
            "temperature": None
        }
        
        if source == "airnow":
            # AirNow reports an AQI per pollutant, not concentrations. The overall
            # AQI is the highest of them (EPA definition). Concentrations stay None.
            readings = raw_data if isinstance(raw_data, list) else raw_data.get("data", [])
            aqis = [r.get("AQI") for r in readings if isinstance(r.get("AQI"), (int, float)) and r.get("AQI") >= 0]
            normalized["aqi"] = max(aqis) if aqis else None
        
        elif source == "breezometer":
            data = raw_data.get("data", {})
            indexes = data.get("indexes", {})
            pollutants = data.get("pollutants", {})
            
            # Get AQI
            baqi = indexes.get("baqi", {})
            normalized["aqi"] = baqi.get("aqi")
            
            # Get pollutant concentrations
            if "pm25" in pollutants:
                normalized["pm25"] = pollutants["pm25"].get("concentration", {}).get("value")
            if "pm10" in pollutants:
                normalized["pm10"] = pollutants["pm10"].get("concentration", {}).get("value")
            if "o3" in pollutants:
                normalized["ozone"] = pollutants["o3"].get("concentration", {}).get("value")
            if "no2" in pollutants:
                normalized["no2"] = pollutants["no2"].get("concentration", {}).get("value")
            if "so2" in pollutants:
                normalized["so2"] = pollutants["so2"].get("concentration", {}).get("value")
            if "co" in pollutants:
                normalized["co"] = pollutants["co"].get("concentration", {}).get("value")
        
        elif source == "openaq":
            results = raw_data.get("results", [])
            for measurement in results:
                parameter = measurement.get("parameter", "").lower()
                value = measurement.get("value")
                
                if parameter == "pm25":
                    normalized["pm25"] = value
                elif parameter == "pm10":
                    normalized["pm10"] = value
                elif parameter == "o3":
                    normalized["ozone"] = value
                elif parameter == "no2":
                    normalized["no2"] = value
                elif parameter == "so2":
                    normalized["so2"] = value
                elif parameter == "co":
                    normalized["co"] = value
        
        elif source == "openweather":
            # OpenWeather API response format
            data_list = raw_data.get("list", [])
            if data_list:
                data = data_list[0]  # Get first (current) measurement
                main = data.get("main", {})
                components = data.get("components", {})
                
                # US EPA AQI from the concentrations. OpenWeather's own 1-5 index is a different scale.
                normalized["aqi"] = us_aqi(components)
                
                # All available pollutant concentrations (μg/m³) with validation
                def validate_pollutant(value, name):
                    """Validate pollutant values and return None for invalid data"""
                    if value is None:
                        return None
                    # Check for placeholder/invalid values
                    if isinstance(value, (int, float)):
                        if value < 0 or value > 1000:  # Reasonable upper limit
                            return None
                        if abs(value) > 1e6:  # Check for extremely large numbers
                            return None
                        # Check for specific invalid values
                        if abs(value) > 1e10:  # Check for extremely large numbers like -9998999486464
                            return None
                    return value
                
                normalized["pm25"] = validate_pollutant(components.get("pm2_5"), "pm2_5")
                normalized["pm10"] = validate_pollutant(components.get("pm10"), "pm10")
                normalized["pm1"] = validate_pollutant(components.get("pm1_0"), "pm1_0")
                normalized["ozone"] = validate_pollutant(components.get("o3"), "o3")
                normalized["no2"] = validate_pollutant(components.get("no2"), "no2")
                normalized["so2"] = validate_pollutant(components.get("so2"), "so2")
                normalized["co"] = validate_pollutant(components.get("co"), "co")
                normalized["nh3"] = validate_pollutant(components.get("nh3"), "nh3")
                
                # Note: OpenWeather doesn't provide VOCs or pollen directly
                # We'll need additional API calls for those
        
        return AirQualityData(**normalized)
    
air_quality_service = None

def get_air_quality_service():
    global air_quality_service
    if air_quality_service is None:
        air_quality_service = AirQualityService()
    return air_quality_service

@router.get("/test", response_model=dict)
async def test_air_quality_apis(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    current_user: User = Depends(get_current_user)
):
    """Test endpoint to verify API connectivity without authentication"""
    results = {}
    
    # Debug: Check if environment variables are loaded
    results["env_debug"] = {
        "openweather_key_exists": bool(os.getenv("OPENWEATHER_API_KEY")),
        "airnow_key_exists": bool(os.getenv("AIRNOW_API_KEY")),
        "purpleair_key_exists": bool(os.getenv("PURPLEAIR_API_KEY")),
        "openweather_key_length": len(os.getenv("OPENWEATHER_API_KEY", "")),
        "airnow_key_length": len(os.getenv("AIRNOW_API_KEY", "")),
        "purpleair_key_length": len(os.getenv("PURPLEAIR_API_KEY", ""))
    }
    
    service = get_air_quality_service()
    
    # Test OpenWeather API
    try:
        if service.openweather_api_key:
            openweather_data = await service.get_openweather_data(lat, lon)
            results["openweather"] = {"status": "success", "data": openweather_data}
        else:
            results["openweather"] = {"status": "no_api_key"}
    except Exception as e:
        results["openweather"] = {"status": "error", "message": str(e)}
    
    # Test AirNow API
    try:
        if service.airnow_api_key:
            airnow_data = await service.get_airnow_data(lat, lon)
            results["airnow"] = {"status": "success", "data": airnow_data}
        else:
            results["airnow"] = {"status": "no_api_key"}
    except Exception as e:
        results["airnow"] = {"status": "error", "message": str(e)}
    
    # Test PurpleAir API
    try:
        if service.purpleair_api_key:
            purpleair_data = await service.get_purpleair_data(lat, lon)
            results["purpleair"] = {"status": "success", "data": purpleair_data}
        else:
            results["purpleair"] = {"status": "no_api_key"}
    except Exception as e:
        results["purpleair"] = {"status": "error", "message": str(e)}
    
    return results

@router.get("/current-test", response_model=List[AirQualityResponse])
async def get_current_air_quality_test(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    current_user: User = Depends(get_current_user),
    sources: Optional[str] = Query("all", description="Data sources (internal use only)")
):
    """Test endpoint for current air quality data without authentication"""
    try:
        results = []
        
        # Always try all sources in order of preference, return first successful one
        # Priority: OpenWeather (most reliable) -> AirNow -> Breezometer
        # Note: OpenAQ API v2 deprecated (410 Gone), removed from sources
        preferred_sources = ["openweather", "airnow", "breezometer"]
        source_list = sources.split(",") if sources != "all" else preferred_sources
        
        service = get_air_quality_service()
        
        for source in source_list:
            try:
                if source == "openweather":
                    data = await service.get_openweather_data(lat, lon)
                elif source == "airnow":
                    data = await service.get_airnow_data(lat, lon)
                elif source == "breezometer":
                    data = await service.get_breezometer_data(lat, lon)
                # OpenAQ API v2 deprecated - removed
                else:
                    continue
                    
                if not data:
                    continue
                normalized = service.normalize_air_quality_data(data, source, lat, lon).dict()
                if normalized.get("aqi") is None:
                    continue
                normalized["id"] = str(uuid.uuid4())
                normalized["created_at"] = datetime.utcnow()
                results.append(AirQualityResponse(**normalized))
                break  # Return first successful result
                    
            except Exception as e:
                logger.warning(f"Failed to get data from {source}: {e}")
                continue
        
        if not results:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Air quality data is not available right now"
            )
        
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in air quality test endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Air quality data is not available right now"
        )

@router.get("/current", response_model=List[AirQualityResponse])
async def get_current_air_quality(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    sources: Optional[str] = Query("all", description="Data sources (internal use only)"),
    current_user: User = Depends(get_current_user)
):
    """Get current air quality data from the best available sources"""
    db = get_db()
    results = []
    
    # Always try all sources in order of preference, return first successful one
    # Priority: OpenWeather (most reliable) -> AirNow -> Breezometer
    # Note: OpenAQ API v2 deprecated (410 Gone), removed from sources
    preferred_sources = ["openweather", "airnow", "breezometer"]
    source_list = sources.split(",") if sources != "all" else preferred_sources
    
    service = get_air_quality_service()
    
    for source in source_list:
        try:
            if source == "airnow":
                raw_data = await service.get_airnow_data(lat, lon)
                if raw_data:
                    normalized_data = service.normalize_air_quality_data(raw_data, source, lat, lon)
                    
                    # Return data directly without storing (database schema mismatch)
                    # Convert to response format
                    response_data = normalized_data.dict()
                    response_data["id"] = f"{source}_{lat}_{lon}_{int(datetime.utcnow().timestamp())}"
                    response_data["created_at"] = datetime.utcnow()
                    results.append(AirQualityResponse(**response_data))
            
            elif source == "breezometer":
                raw_data = await service.get_breezometer_data(lat, lon)
                if raw_data:
                    normalized_data = service.normalize_air_quality_data(raw_data, source, lat, lon)
                    
                    # Return data directly without storing (database schema mismatch)
                    # Convert to response format
                    response_data = normalized_data.dict()
                    response_data["id"] = f"{source}_{lat}_{lon}_{int(datetime.utcnow().timestamp())}"
                    response_data["created_at"] = datetime.utcnow()
                    results.append(AirQualityResponse(**response_data))
            
            # OpenAQ API v2 deprecated - removed
                    
                    # Return data directly without storing (database schema mismatch)
                    # Convert to response format
                    response_data = normalized_data.dict()
                    response_data["id"] = f"{source}_{lat}_{lon}_{int(datetime.utcnow().timestamp())}"
                    response_data["created_at"] = datetime.utcnow()
                    results.append(AirQualityResponse(**response_data))
            
            elif source == "openweather":
                # Get both air quality and comprehensive environmental data
                raw_air_data = await service.get_openweather_data(lat, lon)
                environmental_data = await service.get_comprehensive_environmental_data(lat, lon)
                
                if raw_air_data:
                    normalized_data = service.normalize_air_quality_data(raw_air_data, source, lat, lon)
                    
                    # Enhance with additional environmental data
                    if environmental_data:
                        weather = environmental_data.get("weather", {}) or {}
                        uv_data = environmental_data.get("uv", {}) or {}
                        pollen = environmental_data.get("pollen") or {}
                        
                        # Add weather data to normalized response
                        normalized_dict = normalized_data.dict()
                        normalized_dict.update({
                            "temperature": weather.get("temperature"),
                            "humidity": weather.get("humidity"),
                            "pressure": weather.get("pressure"),
                            "visibility": weather.get("visibility") / 1000 if weather.get("visibility") else None,  # Convert to km
                            "uv_index": uv_data.get("value"),
                            # Pollen forecast levels, 0 none to 4 very high (None outside Europe)
                            "tree_pollen": pollen.get("tree"),
                            "grass_pollen": pollen.get("grass"),
                            "weed_pollen": pollen.get("weed")
                        })
                        
                        # Return enhanced data
                        normalized_dict["id"] = f"{source}_{lat}_{lon}_{int(datetime.utcnow().timestamp())}"
                        normalized_dict["created_at"] = datetime.utcnow()
                        results.append(AirQualityResponse(**normalized_dict))
                    else:
                        # Fallback to basic air quality data
                        response_data = normalized_data.dict()
                        response_data["id"] = f"{source}_{lat}_{lon}_{int(datetime.utcnow().timestamp())}"
                        response_data["created_at"] = datetime.utcnow()
                        results.append(AirQualityResponse(**response_data))
        
        except Exception as e:
            # Log as warning instead of error to reduce noise
            logger.warning(f"Source {source} unavailable: {str(e)[:100]}...")
            continue
        
        # If we got data from any source, return it immediately (don't try other sources)
        if results:
            break
    
    if not results:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Air quality data temporarily unavailable. Please try again later."
        )
    
    return results

def _valid_concentration(value):
    """OpenWeather sometimes sends sentinel values such as -9999. Treat them as missing."""
    if value is None or not isinstance(value, (int, float)):
        return None
    if value < 0 or value > 10000:
        return None
    return value


async def _build_comprehensive(lat: float, lon: float) -> Dict[str, Any]:
    """Air quality, weather and hazards for one place, plus the breathing risk
    computed from these same readings, so the AQI and the risk shown next to
    it can never come from different data. Missing readings stay None."""
    from services import breathing_risk

    service = get_air_quality_service()
    air_quality_data = await service.get_openweather_data(lat, lon)
    if not air_quality_data:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Air quality data is not available right now")
    data_list = air_quality_data if isinstance(air_quality_data, list) else air_quality_data.get("list", [])
    if not data_list:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Air quality data is not available right now")

    components = data_list[0].get("components", {}) or {}
    clean = {k: _valid_concentration(components.get(k))
             for k in ("pm2_5", "pm10", "pm1_0", "o3", "no2", "so2", "co", "nh3")}
    aqi = us_aqi(clean)

    comprehensive_data: Dict[str, Any] = {
        "location": {"lat": lat, "lon": lon},
        "timestamp": datetime.utcnow().isoformat(),
        "source": "OpenWeather Air Pollution API",
        "air_quality": {
            "aqi": aqi,
            "aqi_scale": "US EPA",
            "pm25": clean["pm2_5"],
            "pm10": clean["pm10"],
            "pm1": clean["pm1_0"],
            "ozone": clean["o3"],
            "no2": clean["no2"],
            "so2": clean["so2"],
            "co": clean["co"],
            "nh3": clean["nh3"],
            "category": _get_aqi_category(aqi),
        },
    }

    try:
        environmental_data = await service.get_comprehensive_environmental_data(lat, lon)
    except Exception as e:
        logger.warning(f"Extra environmental data unavailable: {type(e).__name__}")
        environmental_data = {}

    if environmental_data:
        weather = environmental_data.get("weather", {}) or {}
        uv_data = environmental_data.get("uv", {}) or {}
        comprehensive_data.update({
            "weather": {
                "temperature": weather.get("temperature"),
                "humidity": weather.get("humidity"),
                "pressure": weather.get("pressure"),
                "visibility": weather.get("visibility"),
                "wind_speed": weather.get("wind_speed"),
                "wind_direction": weather.get("wind_direction"),
                "description": weather.get("description"),
            },
            "uv_index": uv_data.get("value"),
            "pollen": environmental_data.get("pollen", {}),
            "purpleair": environmental_data.get("purpleair", {}),
            "solar_magnetic": environmental_data.get("solar", {}),
            "forest_fires": environmental_data.get("fires", {}),
            "precipitation": environmental_data.get("precipitation", {}),
            "environmental_factors": {
                "season": _get_current_season(lat),
                "air_quality_category": _get_aqi_category(aqi),
                "pollen_available": bool((environmental_data.get("pollen") or {}).get("available")),
                "weather_impact": _assess_weather_impact(weather),
                "fire_impact": _assess_fire_impact(environmental_data.get("fires", {}) or {}),
                "solar_impact": _assess_solar_impact(environmental_data.get("solar", {}) or {}),
            },
        })

    env = breathing_risk.environment_from_comprehensive(comprehensive_data)
    comprehensive_data["breathing_risk"] = breathing_risk.calculate(env)
    return comprehensive_data


@router.get("/comprehensive-test", response_model=Dict[str, Any])
async def get_comprehensive_environmental_data_test_endpoint(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude")
):
    """Comprehensive environmental data (no sign-in needed; used by the dashboard)."""
    try:
        return await _build_comprehensive(lat, lon)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting comprehensive environmental data: {e}")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Environmental data is not available right now")


@router.get("/comprehensive", response_model=Dict[str, Any])
async def get_comprehensive_environmental_data_endpoint(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    current_user: User = Depends(get_current_user)
):
    """Comprehensive environmental data for a signed-in user."""
    try:
        return await _build_comprehensive(lat, lon)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting comprehensive environmental data: {e}")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Environmental data is not available right now")

def _get_current_season(lat: float) -> str:
    """Meteorological season for the hemisphere the location is in."""
    month = datetime.utcnow().month
    north = ["winter", "winter", "spring", "spring", "spring", "summer",
             "summer", "summer", "fall", "fall", "fall", "winter"][month - 1]
    if lat >= 0:
        return north
    return {"winter": "summer", "summer": "winter", "spring": "fall", "fall": "spring"}[north]

def _get_aqi_category(aqi) -> str:
    """Get AQI category description"""
    if aqi is None:
        return "unknown"
    if aqi <= 50:
        return "good"
    elif aqi <= 100:
        return "moderate"
    elif aqi <= 150:
        return "unhealthy_for_sensitive"
    elif aqi <= 200:
        return "unhealthy"
    elif aqi <= 300:
        return "very_unhealthy"
    else:
        return "hazardous"

def _assess_weather_impact(weather_data: dict) -> str:
    """Assess weather impact on air quality and allergies"""
    temp = weather_data.get("temperature")
    humidity = weather_data.get("humidity")
    if temp is None or humidity is None:
        return "unknown"
    
    if temp > 25 and humidity < 50:
        return "high_pollen_risk"
    elif temp < 5 or humidity > 85:
        return "low_pollen_risk"
    elif humidity > 70:
        return "mold_risk"
    else:
        return "moderate_risk"

def _assess_fire_impact(fire_data: dict) -> str:
    """Assess fire impact on air quality"""
    if fire_data.get("data_source") != "nasa_firms":
        return "unknown"
    fire_risk = fire_data.get("fire_risk_level")
    
    if fire_risk == "high":
        return "severe_air_quality_impact"
    elif fire_risk == "moderate":
        return "moderate_air_quality_impact"
    elif fire_risk == "low":
        return "minor_air_quality_impact"
    else:
        return "no_fire_impact"

def _assess_solar_impact(solar_data: dict) -> str:
    """Assess solar magnetic activity impact on sensitive individuals"""
    storm_level = solar_data.get("storm_level")
    
    if storm_level in ("severe", "extreme", "strong"):
        return "high_sensitivity_risk"
    elif storm_level == "moderate":
        return "moderate_sensitivity_risk"
    elif storm_level == "minor":
        return "minor_sensitivity_risk"
    elif storm_level == "quiet":
        return "no_solar_impact"
    return "unknown"


@router.get("/hazards", response_model=Dict[str, Any])
async def get_natural_hazards_endpoint(
    lat: float = Query(..., ge=-90, le=90, description="Latitude"),
    lon: float = Query(..., ge=-180, le=180, description="Longitude"),
    current_user: User = Depends(get_current_user),
):
    """Earthquakes, floods, avalanche, drought, snow, wind and space weather
    near a location. Each section says whether data exists for this place."""
    from services.natural_hazards import get_natural_hazards
    try:
        return await get_natural_hazards(lat, lon)
    except Exception as e:
        logger.error(f"Natural hazards lookup failed: {type(e).__name__}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Hazard data temporarily unavailable",
        )


@router.get("/window-advice", response_model=Dict[str, Any])
async def get_window_advice_endpoint(
    lat: float = Query(..., ge=-90, le=90, description="Latitude"),
    lon: float = Query(..., ge=-180, le=180, description="Longitude"),
    current_user: User = Depends(get_current_user),
):
    """Whether to open the windows now, and the next good hours, from the
    hourly outdoor air, pollen, temperature and rain forecast."""
    from services.air_outlook import get_window_advice
    from services.natural_hazards import USER_AGENT
    async with retrying_client(headers={"User-Agent": USER_AGENT}) as client:
        return await get_window_advice(client, lat, lon)


@router.get("/pollen", response_model=Dict[str, Any])
async def get_pollen_endpoint(
    lat: float = Query(..., ge=-90, le=90, description="Latitude"),
    lon: float = Query(..., ge=-180, le=180, description="Longitude"),
    current_user: User = Depends(get_current_user),
):
    """Pollen for the pollen card. Europe comes from Open-Meteo (CAMS);
    everywhere else from the Google Pollen API, when a key is set.

    Only the card calls this, so Google's free monthly calls go to people
    looking at pollen, not to background jobs.
    """
    from services.air_outlook import get_pollen
    from services.natural_hazards import USER_AGENT
    from services.us_pollen import get_google_pollen
    async with retrying_client(headers={"User-Agent": USER_AGENT}) as client:
        try:
            europe = await get_pollen(client, lat, lon)
        except Exception as e:
            logger.warning(f"Open-Meteo pollen failed: {type(e).__name__}")
            europe = None
        if europe and europe.get("available"):
            return europe
        return await get_google_pollen(client, lat, lon)


@router.get("/smoke-map", response_model=Dict[str, Any])
async def get_smoke_map_endpoint(
    lat: float = Query(..., ge=-90, le=90, description="Latitude"),
    lon: float = Query(..., ge=-180, le=180, description="Longitude"),
    current_user: User = Depends(get_current_user),
):
    """NOAA smoke plumes around a location, for the map."""
    from services import smoke
    from services.natural_hazards import USER_AGENT
    if not smoke.in_coverage(lat, lon):
        return {"available": False, "note": smoke.NOT_COVERED, "plumes": []}
    try:
        async with retrying_client(headers={"User-Agent": USER_AGENT}) as client:
            hms = await smoke.fetch_hms(client)
    except Exception as e:
        logger.warning(f"HMS smoke map failed: {type(e).__name__}")
        return {"available": False, "note": "The NOAA smoke map did not respond. Try again in a few minutes.",
                "plumes": []}
    return {
        "available": hms.get("date") is not None,
        "map_date": hms.get("date"),
        "plumes": smoke.plumes_near(hms, lat, lon),
        "note": smoke.ALOFT_NOTE,
        "source": "NOAA Hazard Mapping System",
    }


@router.get("/history", response_model=List[AirQualityResponse])
async def get_air_quality_history(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    hours: int = Query(24, description="Hours of history to retrieve"),
    current_user: User = Depends(get_current_user)
):
    """Get historical air quality data"""
    db = get_db()
    
    try:
        since = datetime.utcnow() - timedelta(hours=hours)
        
        result = db.table("air_quality_data").select("*").gte("timestamp", since.isoformat()).order("timestamp", desc=True).execute()
        
        if not result.data:
            return []
        
        return [AirQualityResponse(**item) for item in result.data]
        
    except Exception as e:
        logger.error(f"Error fetching air quality history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch air quality history"
        )

@router.get("/forecast")
async def get_air_quality_forecast(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    days: int = Query(3, description="Days of forecast"),
    current_user: User = Depends(get_current_user)
):
    """Get air quality forecast using available weather APIs"""
    try:
        # Validate input parameters
        if days < 1 or days > 7:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Forecast days must be between 1 and 7"
            )

        service = get_air_quality_service()

        # Get forecast data from OpenWeather API
        forecast_data = await service._get_weather_forecast(lat, lon, days)

        if not forecast_data:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Forecast data temporarily unavailable"
            )

        return {
            "forecast": forecast_data,
            "location": {"lat": lat, "lon": lon},
            "days": days,
            "generated_at": datetime.utcnow().isoformat(),
            "source": "openweather"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating air quality forecast: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate air quality forecast"
        )
