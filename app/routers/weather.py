# app/routers/weather.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import requests
from app.config import settings
from io import StringIO
import time

router = APIRouter(prefix="/api", tags=["weather"])

class WeatherIn(BaseModel):
    location: str
    date: Optional[str] = "today"  # 'today' or 'tomorrow' (tomorrow not implemented here)

class WeatherOut(BaseModel):
    ok: bool
    summary: str
    details: dict = {}

# Simple in-memory caches to avoid repeated network calls in short time
_geocode_cache = {}     # key: location lower -> {lat, lon, name, country, timestamp}
_weather_cache = {}     # key: f"{lat},{lon}" -> {response_json, timestamp}
CACHE_TTL = 60 * 5      # 5 minutes

# Helper: call OpenWeatherMap geocoding API to get lat/lon for a city name
def _geocode_openweathermap(location: str):
    key = settings.WEATHER_API_KEY
    if not key:
        raise HTTPException(status_code=500, detail="Weather API key not configured")

    q = location.strip()
    cache_key = q.lower()
    entry = _geocode_cache.get(cache_key)
    if entry and (time.time() - entry.get("ts", 0) < CACHE_TTL):
        return entry

    url = "http://api.openweathermap.org/geo/1.0/direct"
    params = {"q": q, "limit": 1, "appid": key}
    try:
        r = requests.get(url, params=params, timeout=6.0)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Geocoding call failed: {e}")

    if r.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Geocoding API failed: {r.status_code} {r.text}")
    data = r.json()
    if not data:
        # Nothing found
        return None

    # Use first result
    first = data[0]
    lat = first.get("lat")
    lon = first.get("lon")
    name = first.get("name") or location
    country = first.get("country") or ""
    res = {"lat": lat, "lon": lon, "name": name, "country": country, "ts": time.time()}
    _geocode_cache[cache_key] = res
    return res

def _owm_lookup_by_latlon(lat: float, lon: float):
    key = settings.WEATHER_API_KEY
    if not key:
        raise HTTPException(status_code=500, detail="Weather API key not configured")

    cache_key = f"{lat:.4f},{lon:.4f}"
    entry = _weather_cache.get(cache_key)
    if entry and (time.time() - entry.get("ts", 0) < CACHE_TTL):
        return entry["data"]

    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"lat": lat, "lon": lon, "appid": key, "units": "metric"}
    try:
        r = requests.get(url, params=params, timeout=6.0)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Weather API call failed: {e}")

    if r.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Weather API failed: {r.status_code} {r.text}")

    data = r.json()
    _weather_cache[cache_key] = {"data": data, "ts": time.time()}
    return data

def _build_summary_from_owm(data: dict, place_name: str):
    weather_desc = data.get("weather", [{}])[0].get("description", "No data")
    temp = data.get("main", {}).get("temp")
    feels = data.get("main", {}).get("feels_like")
    humidity = data.get("main", {}).get("humidity")
    wind_speed = data.get("wind", {}).get("speed")

    # Build a concise, friendly sentence
    parts = []
    if place_name:
        parts.append(f"Weather in {place_name}:")
    parts.append(f"{weather_desc}")
    if temp is not None:
        parts.append(f"{temp}°C")
    if feels is not None:
        parts.append(f"(feels like {feels}°C)")
    if humidity is not None:
        parts.append(f"Humidity {humidity}%")
    if wind_speed is not None:
        parts.append(f"Wind {wind_speed} m/s")

    summary = ", ".join(parts) + "."
    details = {
        "description": weather_desc,
        "temp_c": temp,
        "feels_like_c": feels,
        "humidity": humidity,
        "wind_m_s": wind_speed,
        "raw": data,
    }
    return summary, details

@router.post("/weather", response_model=WeatherOut)
def weather_lookup(payload: WeatherIn):
    location = (payload.location or "").strip()
    if not location:
        raise HTTPException(status_code=400, detail="location required")

    # 1) Geocode the location name to lat/lon
    geocoded = _geocode_openweathermap(location)
    if not geocoded:
        # No matches found — provide helpful hint
        raise HTTPException(status_code=404, detail=f"Location '{location}' not found. Try a larger region or 'City,CountryCode' (e.g., 'London,GB').")

    lat = geocoded["lat"]
    lon = geocoded["lon"]
    canonical_name = geocoded.get("name") or location
    country = geocoded.get("country")
    place_label = f"{canonical_name}" + (f", {country}" if country else "")

    # 2) Get weather by lat/lon
    try:
        data = _owm_lookup_by_latlon(lat, lon)
    except HTTPException as e:
        # bubble up the weather API error
        raise e
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Weather lookup failed: {e}")

    # 3) Build summary
    summary, details = _build_summary_from_owm(data, place_label)

    return WeatherOut(ok=True, summary=summary, details=details)
