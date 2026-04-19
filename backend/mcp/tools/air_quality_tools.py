"""Air Quality & Environmental Risk MCP Tools — Open-Meteo Air Quality. No API key needed."""
import httpx

OPEN_METEO_AQ_BASE = "https://air-quality-api.open-meteo.com/v1"


def _mock_air_quality(lat: float, lon: float) -> dict:
    return {
        "latitude": lat, "longitude": lon,
        "pm2_5": 15.0, "pm10": 25.0, "us_aqi": 50,
        "european_aqi": 40,
        "forecast": [],
        "mock": True,
    }


async def air_quality_forecast(params: dict) -> dict:
    """Get air quality forecast from Open-Meteo. No API key needed.

    Args:
        latitude: Location latitude
        longitude: Location longitude
        days: Forecast days (default: 3)
    """
    lat = params.get("latitude", 25.0)
    lon = params.get("longitude", 121.5)
    days = params.get("days", 3)

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{OPEN_METEO_AQ_BASE}/air-quality", params={
                "latitude": lat,
                "longitude": lon,
                "hourly": "pm2_5,pm10,us_aqi,european_aqi,nitrogen_dioxide,ozone",
                "timezone": "auto",
                "forecast_days": days,
            })
            data = resp.json()

        hourly = data.get("hourly", {})
        times = hourly.get("time", [])
        forecast = []
        for i, t in enumerate(times):
            forecast.append({
                "time": t,
                "pm2_5": hourly.get("pm2_5", [])[i] if i < len(hourly.get("pm2_5", [])) else None,
                "pm10": hourly.get("pm10", [])[i] if i < len(hourly.get("pm10", [])) else None,
                "us_aqi": hourly.get("us_aqi", [])[i] if i < len(hourly.get("us_aqi", [])) else None,
                "european_aqi": hourly.get("european_aqi", [])[i] if i < len(hourly.get("european_aqi", [])) else None,
                "no2": hourly.get("nitrogen_dioxide", [])[i] if i < len(hourly.get("nitrogen_dioxide", [])) else None,
                "ozone": hourly.get("ozone", [])[i] if i < len(hourly.get("ozone", [])) else None,
            })

        current = forecast[0] if forecast else {}
        return {
            "latitude": lat, "longitude": lon,
            "current_pm2_5": current.get("pm2_5"),
            "current_us_aqi": current.get("us_aqi"),
            "current_european_aqi": current.get("european_aqi"),
            "forecast": forecast[:24],
            "mock": False,
        }
    except Exception:
        return _mock_air_quality(lat, lon)


async def air_quality_current(params: dict) -> dict:
    """Get current air quality for a location from Open-Meteo. No API key needed.

    Args:
        latitude: Location latitude
        longitude: Location longitude
    """
    lat = params.get("latitude", 25.0)
    lon = params.get("longitude", 121.5)

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{OPEN_METEO_AQ_BASE}/air-quality", params={
                "latitude": lat,
                "longitude": lon,
                "current": "pm2_5,pm10,us_aqi,european_aqi,nitrogen_dioxide,ozone,sulphur_dioxide,carbon_monoxide",
                "timezone": "auto",
            })
            data = resp.json()

        current = data.get("current", {})
        return {
            "latitude": lat, "longitude": lon,
            "pm2_5": current.get("pm2_5"),
            "pm10": current.get("pm10"),
            "us_aqi": current.get("us_aqi"),
            "european_aqi": current.get("european_aqi"),
            "no2": current.get("nitrogen_dioxide"),
            "ozone": current.get("ozone"),
            "so2": current.get("sulphur_dioxide"),
            "co": current.get("carbon_monoxide"),
            "mock": False,
        }
    except Exception:
        return _mock_air_quality(lat, lon)


TOOLS = [
    {
        "name": "air_quality_forecast",
        "description": "Get air quality forecast (PM2.5, PM10, AQI, NO2, O3) for any location. No API key needed. Useful for environmental risk and factory shutdown risk analysis.",
        "input_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number", "description": "Location latitude", "default": 25.0},
                "longitude": {"type": "number", "description": "Location longitude", "default": 121.5},
                "days": {"type": "integer", "description": "Forecast days (default: 3)", "default": 3},
            },
            "required": ["latitude", "longitude"],
        },
        "handler": air_quality_forecast,
        "cache_ttl": 1800,
    },
    {
        "name": "air_quality_current",
        "description": "Get current air quality readings (PM2.5, PM10, AQI, NO2, O3, SO2, CO). No API key needed. Critical for factory region health monitoring.",
        "input_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number", "description": "Location latitude", "default": 25.0},
                "longitude": {"type": "number", "description": "Location longitude", "default": 121.5},
            },
            "required": ["latitude", "longitude"],
        },
        "handler": air_quality_current,
        "cache_ttl": 900,
    },
]
