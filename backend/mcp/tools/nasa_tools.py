"""NASA MCP Tools — NASA Earth and space data."""

import httpx
from backend.config import settings

NASA_BASE = "https://api.nasa.gov"


def _get_params() -> dict:
    return {"api_key": settings.nasa_api_key} if settings.nasa_api_key else {}


def _mock_nasa_data() -> dict:
    return {
        "date": "2025-01-15",
        "explanation": "Mock NASA image description",
        "url": "https://example.com/nasa.jpg",
        "title": "Mock NASA Image",
        "mock": True,
    }


async def nasa_apod(params: dict) -> dict:
    """Get NASA Astronomy Picture of the Day.

    Args:
        date: Date (YYYY-MM-DD), defaults to today
    """
    date = params.get("date", "")

    if not settings.nasa_api_key:
        return {**_mock_nasa_data(), "error": "No API key"}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{NASA_BASE}/planetary/apod",
                params={**_get_params(), "date": date} if date else _get_params(),
            )
            data = resp.json()

        return {
            "date": data.get("date", ""),
            "explanation": data.get("explanation", ""),
            "url": data.get("url", ""),
            "hdurl": data.get("hdurl", ""),
            "title": data.get("title", ""),
            "media_type": data.get("media_type", ""),
            "mock": False,
        }
    except Exception as e:
        return {**_mock_nasa_data(), "error": str(e)}


async def nasa_neo(params: dict) -> dict:
    """Get Near-Earth Objects (asteroids) data.

    Args:
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
    """
    start_date = params.get("start_date", "")
    end_date = params.get("end_date", "")

    if not settings.nasa_api_key:
        return {"error": "No API key", "mock": True}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{NASA_BASE}/neo/rest/v1/feed",
                params={
                    **_get_params(),
                    "start_date": start_date,
                    "end_date": end_date,
                },
            )
            data = resp.json()

        near_earth_objects = data.get("near_earth_objects", {})
        total_count = data.get("element_count", 0)

        return {
            "start_date": start_date,
            "end_date": end_date,
            "total_count": total_count,
            "mock": False,
        }
    except Exception as e:
        return {"error": str(e), "mock": True}


async def nasa_imagery(params: dict) -> dict:
    """Get satellite imagery of a location from NASA.

    Args:
        lat: Latitude
        lon: Longitude
        dim: Box dimension in degrees (default: 0.025)
    """
    lat = params.get("lat", 25.0)
    lon = params.get("lon", 121.5)
    dim = params.get("dim", 0.025)

    if not settings.nasa_api_key:
        return {"error": "No API key", "mock": True}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{NASA_BASE}/planetary/earth/imagery",
                params={
                    **_get_params(),
                    "lat": lat,
                    "lon": lon,
                    "dim": dim,
                },
            )

        return {
            "id": resp.json().get("id", ""),
            "url": resp.json().get("url", ""),
            "date": resp.json().get("date", ""),
            "mock": False,
        }
    except Exception as e:
        return {"error": str(e), "mock": True}


TOOLS = [
    {
        "name": "nasa_apod",
        "description": "Get NASA Astronomy Picture of the Day with explanation. Great for engaging visual content.",
        "input_schema": {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "description": "Date (YYYY-MM-DD)",
                    "default": "",
                },
            },
        },
        "handler": nasa_apod,
        "cache_ttl": 86400,
    },
    {
        "name": "nasa_neo",
        "description": "Get Near-Earth Objects (asteroids) data for supply chain risk (meteor strike risk).",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_date": {
                    "type": "string",
                    "description": "Start date (YYYY-MM-DD)",
                },
                "end_date": {"type": "string", "description": "End date (YYYY-MM-DD)"},
            },
            "required": ["start_date", "end_date"],
        },
        "handler": nasa_neo,
        "cache_ttl": 86400,
    },
    {
        "name": "nasa_imagery",
        "description": "Get satellite imagery of a location from NASA Earth observations.",
        "input_schema": {
            "type": "object",
            "properties": {
                "lat": {"type": "number", "description": "Latitude"},
                "lon": {"type": "number", "description": "Longitude"},
                "dim": {
                    "type": "number",
                    "description": "Box dimension in degrees",
                    "default": 0.025,
                },
            },
            "required": ["lat", "lon"],
        },
        "handler": nasa_imagery,
        "cache_ttl": 604800,
    },
]
