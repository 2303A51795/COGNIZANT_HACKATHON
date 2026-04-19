"""OpenUV MCP Tools — UV radiation data and sun information."""

import httpx
from backend.config import settings

OPENUV_BASE = "https://api.openuv.io/api/v1"


def _get_headers() -> dict:
    return (
        {"x-access-token": settings.openuv_api_key} if settings.openuv_api_key else {}
    )


def _mock_uv_data(lat: float, lon: float) -> dict:
    return {
        "latitude": lat,
        "longitude": lon,
        "uv_index": 5.2,
        "uv_index_max": 7.5,
        "ozone": 300,
        "ozone_layer": {"thickest_altitude": 250, "column": 300},
        "sun_info": {
            "sunrise": "06:15",
            "sunset": "18:45",
            "solar_noon": "12:30",
            "day_length": 12.5,
        },
        "protection_required": True,
        "safe_exposure_time": 30,
        "mock": True,
    }


async def uv_forecast(params: dict) -> dict:
    """Get UV forecast and sun information for a location.

    Args:
        latitude: Location latitude
        longitude: Location longitude
    """
    lat = params.get("latitude", 25.0)
    lon = params.get("longitude", 121.5)

    if not settings.openuv_api_key:
        return {**_mock_uv_data(lat, lon), "error": "No API key"}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{OPENUV_BASE}/forecast",
                params={"lat": lat, "lng": lon},
                headers=_get_headers(),
            )
            data = resp.json()

        return {
            "latitude": lat,
            "longitude": lon,
            "uv_index": data.get("result", {}).get("uv"),
            "uv_index_max": data.get("result", {}).get("uv_max"),
            "ozone": data.get("result", {}).get("ozone"),
            "sunrise": data.get("result", {})
            .get("sun_info", {})
            .get("sunrise", {})
            .get("value", ""),
            "sunset": data.get("result", {})
            .get("sun_info", {})
            .get("sunset", {})
            .get("value", ""),
            "mock": False,
        }
    except Exception as e:
        return {**_mock_uv_data(lat, lon), "error": str(e)}


async def current_uv(params: dict) -> dict:
    """Get current UV index for a location.

    Args:
        latitude: Location latitude
        longitude: Location longitude
    """
    lat = params.get("latitude", 25.0)
    lon = params.get("longitude", 121.5)

    if not settings.openuv_api_key:
        return {**_mock_uv_data(lat, lon), "error": "No API key"}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{OPENUV_BASE}/uv",
                params={"lat": lat, "lng": lon},
                headers=_get_headers(),
            )
            data = resp.json()

        return {
            "latitude": lat,
            "longitude": lon,
            "uv_index": data.get("result", {}).get("uv"),
            "uv_index_max": data.get("result", {}).get("uv_max"),
            "ozone": data.get("result", {}).get("ozone"),
            "safe_exposure_time": data.get("result", {})
            .get("safe_exposure_time", {})
            .get("st1"),
            "protection_required": data.get("result", {}).get(
                "protection_required", True
            ),
            "mock": False,
        }
    except Exception as e:
        return {**_mock_uv_data(lat, lon), "error": str(e)}


async def sun_info(params: dict) -> dict:
    """Get sunrise, sunset, and sun position information.

    Args:
        latitude: Location latitude
        longitude: Location longitude
    """
    lat = params.get("latitude", 25.0)
    lon = params.get("longitude", 121.5)

    if not settings.openuv_api_key:
        return {**_mock_uv_data(lat, lon), "error": "No API key"}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{OPENUV_BASE}/sun",
                params={"lat": lat, "lng": lon},
                headers=_get_headers(),
            )
            data = resp.json()

        return {
            "latitude": lat,
            "longitude": lon,
            "sunrise": data.get("result", {}).get("sunrise", {}).get("value", ""),
            "sunset": data.get("result", {}).get("sunset", {}).get("value", ""),
            "solar_noon": data.get("result", {}).get("solar_noon", {}).get("value", ""),
            "day_length": data.get("result", {}).get("day_length", ""),
            "mock": False,
        }
    except Exception as e:
        return {**_mock_uv_data(lat, lon), "error": str(e)}


TOOLS = [
    {
        "name": "uv_forecast",
        "description": "Get UV index forecast for a location. Includes UV index, max UV, ozone levels, and sun times. Critical for supply chain risk (weather, logistics timing).",
        "input_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number", "description": "Location latitude"},
                "longitude": {"type": "number", "description": "Location longitude"},
            },
            "required": ["latitude", "longitude"],
        },
        "handler": uv_forecast,
        "cache_ttl": 3600,
    },
    {
        "name": "current_uv",
        "description": "Get current UV index, safe exposure time, and sun protection requirements for a location.",
        "input_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number", "description": "Location latitude"},
                "longitude": {"type": "number", "description": "Location longitude"},
            },
            "required": ["latitude", "longitude"],
        },
        "handler": current_uv,
        "cache_ttl": 1800,
    },
    {
        "name": "sun_info",
        "description": "Get sunrise, sunset, solar noon, and day length information for any location.",
        "input_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number", "description": "Location latitude"},
                "longitude": {"type": "number", "description": "Location longitude"},
            },
            "required": ["latitude", "longitude"],
        },
        "handler": sun_info,
        "cache_ttl": 86400,
    },
]
