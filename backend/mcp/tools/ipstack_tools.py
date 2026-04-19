"""IPStack MCP Tools — IP geolocation."""

import httpx
from backend.config import settings

IPSTACK_BASE = "http://api.ipstack.com"


def _get_params() -> dict:
    return {"access_key": settings.ipstack_api_key} if settings.ipstack_api_key else {}


def _mock_ip_data(ip: str) -> dict:
    return {
        "ip": ip,
        "city": "Mock City",
        "region": "Mock Region",
        "country": "XX",
        "latitude": 25.0,
        "longitude": 121.5,
        "isp": "Mock ISP",
        "mock": True,
    }


async def ip_geolocation(params: dict) -> dict:
    """Get geolocation data for an IP address.

    Args:
        ip: IP address (e.g., '8.8.8.8') or 'auto' for current
    """
    ip = params.get("ip", "auto")

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{IPSTACK_BASE}/{ip}", params=_get_params())
            data = resp.json()

        return {
            "ip": data.get("ip", ip),
            "city": data.get("city", ""),
            "region": data.get("region_name", ""),
            "country": data.get("country_code", ""),
            "latitude": data.get("latitude"),
            "longitude": data.get("longitude"),
            "isp": data.get("isp", ""),
            "timezone": data.get("timezone", {}).get("id", ""),
            "mock": False,
        }
    except Exception as e:
        return {**_mock_ip_data(ip), "error": str(e)}


TOOLS = [
    {
        "name": "ip_geolocation",
        "description": "Get geolocation data for an IP address. Returns city, region, country, coordinates, ISP, timezone.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ip": {
                    "type": "string",
                    "description": "IP address or 'auto'",
                    "default": "auto",
                },
            },
        },
        "handler": ip_geolocation,
        "cache_ttl": 86400,
    },
]
