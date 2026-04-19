"""OpenAQ MCP Tools — Global air quality data from OpenAQ."""

import httpx
from backend.config import settings

OPENAQ_BASE = "https://api.openaq.org/v3"


def _mock_openaq_data(lat: float, lon: float) -> dict:
    return {
        "latitude": lat,
        "longitude": lon,
        "pm2_5": 12.5,
        "pm10": 22.0,
        "o3": 45.0,
        "no2": 15.0,
        "so2": 5.0,
        "co": 300.0,
        "us_aqi": 45,
        "location": "Mock Location",
        "country": "XX",
        "mock": True,
    }


def _get_headers() -> dict:
    if settings.openaq_api_key:
        return {"apikey": settings.openaq_api_key}
    return {}


async def openaq_measurements(params: dict) -> dict:
    """Get air quality measurements from OpenAQ.

    Args:
        latitude: Location latitude
        longitude: Location longitude
        radius: Search radius in meters (default: 10000)
    """
    lat = params.get("latitude", 25.0)
    lon = params.get("longitude", 121.5)
    radius = params.get("radius", 10000)

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{OPENAQ_BASE}/latest",
                params={
                    "lat": lat,
                    "lon": lon,
                    "radius": radius,
                    "limit": 1,
                },
                headers=_get_headers(),
            )
            data = resp.json()

        results = data.get("results", [])
        if results:
            measurements = results[0].get("measurements", {})
            return {
                "latitude": lat,
                "longitude": lon,
                "pm2_5": next(
                    (m["value"] for m in measurements if m["parameter"] == "pm25"), None
                ),
                "pm10": next(
                    (m["value"] for m in measurements if m["parameter"] == "pm10"), None
                ),
                "o3": next(
                    (m["value"] for m in measurements if m["parameter"] == "o3"), None
                ),
                "no2": next(
                    (m["value"] for m in measurements if m["parameter"] == "no2"), None
                ),
                "so2": next(
                    (m["value"] for m in measurements if m["parameter"] == "so2"), None
                ),
                "co": next(
                    (m["value"] for m in measurements if m["parameter"] == "co"), None
                ),
                "us_aqi": next(
                    (m["value"] for m in measurements if m["parameter"] == "us-aqi"),
                    None,
                ),
                "location": results[0].get("location", ""),
                "country": results[0].get("country", ""),
                "mock": False,
            }
        return _mock_openaq_data(lat, lon)
    except Exception as e:
        return {**_mock_openaq_data(lat, lon), "error": str(e)}


async def openaq_history(params: dict) -> dict:
    """Get historical air quality data.

    Args:
        latitude: Location latitude
        longitude: Location longitude
        date_from: Start date (YYYY-MM-DD)
        date_to: End date (YYYY-MM-DD)
    """
    lat = params.get("latitude", 25.0)
    lon = params.get("longitude", 121.5)
    date_from = params.get("date_from", "")
    date_to = params.get("date_to", "")

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(
                f"{OPENAQ_BASE}/measurements",
                params={
                    "lat": lat,
                    "lon": lon,
                    "date_from": date_from,
                    "date_to": date_to,
                    "limit": 100,
                },
                headers=_get_headers(),
            )
            data = resp.json()

        results = data.get("results", [])
        return {
            "latitude": lat,
            "longitude": lon,
            "measurements_count": len(results),
            "date_from": date_from,
            "date_to": date_to,
            "mock": False,
        }
    except Exception as e:
        return {**_mock_openaq_data(lat, lon), "error": str(e)}


async def openaq_countries(params: dict) -> dict:
    """Get list of countries with air quality data."""
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{OPENAQ_BASE}/countries", headers=_get_headers())
            data = resp.json()

        countries = data.get("results", [])
        return {
            "countries_count": len(countries),
            "countries": [c.get("code") for c in countries[:20]],
            "mock": False,
        }
    except Exception as e:
        return {"error": str(e), "mock": True}


TOOLS = [
    {
        "name": "openaq_measurements",
        "description": "Get current air quality measurements (PM2.5, PM10, O3, NO2, SO2, CO, AQI) for a location. Uses OpenAQ global database.",
        "input_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number", "description": "Location latitude"},
                "longitude": {"type": "number", "description": "Location longitude"},
                "radius": {
                    "type": "integer",
                    "description": "Search radius in meters",
                    "default": 10000,
                },
            },
            "required": ["latitude", "longitude"],
        },
        "handler": openaq_measurements,
        "cache_ttl": 1800,
    },
    {
        "name": "openaq_history",
        "description": "Get historical air quality data for a location over a date range.",
        "input_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number", "description": "Location latitude"},
                "longitude": {"type": "number", "description": "Location longitude"},
                "date_from": {
                    "type": "string",
                    "description": "Start date (YYYY-MM-DD)",
                },
                "date_to": {"type": "string", "description": "End date (YYYY-MM-DD)"},
            },
            "required": ["latitude", "longitude", "date_from", "date_to"],
        },
        "handler": openaq_history,
        "cache_ttl": 86400,
    },
    {
        "name": "openaq_countries",
        "description": "Get list of countries with air quality data in OpenAQ database.",
        "input_schema": {
            "type": "object",
            "properties": {},
        },
        "handler": openaq_countries,
        "cache_ttl": 86400,
    },
]
