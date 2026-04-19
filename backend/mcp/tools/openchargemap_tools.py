"""OpenChargeMap MCP Tools — EV charging station locations."""
import httpx
from backend.config import settings

OPENCHARGEMAP_BASE = "https://api.openchargemap.io/v3"


def _get_params() -> dict:
    return {"key": settings.openchargemap_api_key} if settings.openchargemap_api_key else {}


def _mock_charging_stations(lat: float, lon: float) -> dict:
    return {
        "latitude": lat,
        "longitude": lon,
        "stations": [
            {
                "id": 1,
                "name": "Mock EV Charging Station",
                "network": "Mock Network",
                "status": "available",
                "connectors": [{"type": " CCS", "power": 50}],
                "distance": 0.5,
            }
        ],
        "count": 1,
        "mock": True,
    }


async def charging_stations_nearby(params: dict) -> dict:
    """Get EV charging stations near a location.

    Args:
        latitude: Location latitude
        longitude: Location longitude
        radius: Search radius in km (default: 5)
    """
    lat = params.get("latitude", 25.0)
    lon = params.get("longitude", 121.5)
    radius = params.get("radius", 5)

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{OPENCHARGEMAP_BASE}/poi/",
                params={
                    ** _get_params(),
                    "latitude": lat,
                    "longitude": lon,
                    "distance": radius,
                    "maxresults": 10,
                }
            )
            data = resp.json()

        stations = data or []
        return {
            "latitude": lat,
            "longitude": lon,
            "radius": radius,
            "count": len(stations),
            "stations": [
                {
                    "id": s.get("ID"),
                    "name": s.get("OperatorInfo", {}).get("Title", ""),
                    "network": s.get("OperatorInfo", {}).get("Title", ""),
                    "status": "available",
                    "connectors": [
                        {"type": c.get("Type"), "power": c.get("Power")}
                        for c in s.get("Connections", [])
                    ],
                }
                for s in stations[:10]
            ],
            "mock": False,
        }
    except Exception as e:
        return {**_mock_charging_stations(lat, lon), "error": str(e)}


async def charging_station_details(params: dict) -> dict:
    """Get details of a specific charging station.

    Args:
        station_id: OpenChargeMap station ID
    """
    station_id = params.get("station_id", 0)

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{OPENCHARGEMAP_BASE}/poi/{station_id}",
                params=_get_params()
            )
            data = resp.json()

        return {
            "id": data.get("ID"),
            "name": data.get("OperatorInfo", {}).get("Title", ""),
            "address": data.get("AddressInfo", {}).get("Address", ""),
            "lat": data.get("AddressInfo", {}).get("Latitude"),
            "lon": data.get("AddressInfo", {}).get("Longitude"),
            "connectors": [
                {"type": c.get("Type"), "power": c.get("Power"), "quantity": c.get("Quantity")}
                for c in data.get("Connections", [])
            ],
            "mock": False,
        }
    except Exception as e:
        return {"error": str(e), "mock": True}


TOOLS = [
    {
        "name": "charging_stations_nearby",
        "description": "Find EV charging stations within radius of a location. Returns station names, networks, connector types, and power levels.",
        "input_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number", "description": "Location latitude"},
                "longitude": {"type": "number", "description": "Location longitude"},
                "radius": {"type": "integer", "description": "Search radius in km", "default": 5},
            },
            "required": ["latitude", "longitude"],
        },
        "handler": Charging Stations_nearby,
        "cache_ttl": 3600,
    },
    {
        "name": "charging_station_details",
        "description": "Get detailed information about a specific EV charging station.",
        "input_schema": {
            "type": "object",
            "properties": {
                "station_id": {"type": "integer", "description": "OpenChargeMap station ID"},
            },
            "required": ["station_id"],
        },
        "handler": charging_station_details,
        "cache_ttl": 86400,
    },
]