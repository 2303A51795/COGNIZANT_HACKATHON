"""AviationStack MCP Tools — Real-time flight tracking data."""

import httpx
from backend.config import settings

AVIATIONSTACK_BASE = "http://api.aviationstack.com/v1"


def _get_params() -> dict:
    return (
        {"access_key": settings.aviationstack_api_key}
        if settings.aviationstack_api_key
        else {}
    )


def _mock_flight_data(flight_number: str) -> dict:
    return {
        "flight_number": flight_number,
        "airline": "Mock Airline",
        "departure_airport": "LAX",
        "arrival_airport": "JFK",
        "departure_time": "10:00",
        "arrival_time": "18:30",
        "status": "scheduled",
        "delay": 0,
        "mock": True,
    }


async def flight_track(params: dict) -> dict:
    """Track a specific flight by flight number.

    Args:
        flight_iata: IATA flight code (e.g., 'AA123', 'BA456')
    """
    flight_iata = params.get("flight_iata", "")

    if not settings.aviationstack_api_key:
        return {**_mock_flight_data(flight_iata), "error": "No API key"}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{AVIATIONSTACK_BASE}/flights",
                params={**_get_params(), "flight_iata": flight_iata},
                headers={"Accept": "application/json"},
            )
            data = resp.json()

        flight = data.get("data", {}).get("flight", {})
        if flight:
            return {
                "flight_number": flight.get("iata", flight_iata),
                "airline": flight.get("airline", {}).get("name", ""),
                "departure_airport": flight.get("departure", {}).get("airport", ""),
                "arrival_airport": flight.get("arrival", {}).get("airport", ""),
                "departure_time": flight.get("departure", {}).get("scheduled", ""),
                "arrival_time": flight.get("arrival", {}).get("scheduled", ""),
                "status": flight.get("flight_status", ""),
                "delay": flight.get("departure", {}).get("delay", 0),
                "mock": False,
            }
        return _mock_flight_data(flight_iata)
    except Exception as e:
        return {**_mock_flight_data(flight_iata), "error": str(e)}


async def flight_search(params: dict) -> dict:
    """Search flights by route.

    Args:
        dep_iata: Departure airport IATA code
        arr_iata: Arrival airport IATA code
    """
    dep_iata = params.get("dep_iata", "LAX")
    arr_iata = params.get("arr_iata", "JFK")

    if not settings.aviationstack_api_key:
        return {"error": "No API key", "mock": True}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{AVIATIONSTACK_BASE}/flights",
                params={**_get_params(), "dep_iata": dep_iata, "arr_iata": arr_iata},
            )
            data = resp.json()

        flights = data.get("data", [])
        return {
            "departure": dep_iata,
            "arrival": arr_iata,
            "flights_count": len(flights),
            "flights": [
                {
                    "flight": f.get("flight", {}).get("iata", ""),
                    "airline": f.get("airline", {}).get("name", ""),
                    "status": f.get("flight_status", ""),
                }
                for f in flights[:5]
            ],
            "mock": False,
        }
    except Exception as e:
        return {"error": str(e), "mock": True}


async def airport_info(params: dict) -> dict:
    """Get airport information.

    Args:
        iata: Airport IATA code (e.g., 'LAX', 'JFK')
    """
    iata = params.get("iata", "LAX")

    if not settings.aviationstack_api_key:
        return {
            "iata": iata,
            "name": "Mock Airport",
            "city": "Mock City",
            "country": "XX",
            "mock": True,
        }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"{AVIATIONSTACK_BASE}/airports",
                params={**_get_params(), "iata": iata},
            )
            data = resp.json()

        airport = data.get("data", {})
        return {
            "iata": iata,
            "name": airport.get("name", ""),
            "city": airport.get("city", ""),
            "country": airport.get("country", ""),
            "lat": airport.get("latitude"),
            "lon": airport.get("longitude"),
            "mock": False,
        }
    except Exception as e:
        return {"error": str(e), "mock": True}


TOOLS = [
    {
        "name": "flight_track",
        "description": "Track a real-time flight by IATA flight number (e.g., AA123, BA456). Returns departure/arrival times, status, delays.",
        "input_schema": {
            "type": "object",
            "properties": {
                "flight_iata": {
                    "type": "string",
                    "description": "IATA flight code (e.g., 'AA123')",
                },
            },
            "required": ["flight_iata"],
        },
        "handler": flight_track,
        "cache_ttl": 300,
    },
    {
        "name": "flight_search",
        "description": "Search flights between two airports by IATA codes.",
        "input_schema": {
            "type": "object",
            "properties": {
                "dep_iata": {
                    "type": "string",
                    "description": "Departure airport IATA code",
                },
                "arr_iata": {
                    "type": "string",
                    "description": "Arrival airport IATA code",
                },
            },
            "required": ["dep_iata", "arr_iata"],
        },
        "handler": flight_search,
        "cache_ttl": 600,
    },
    {
        "name": "airport_info",
        "description": "Get information about an airport by IATA code.",
        "input_schema": {
            "type": "object",
            "properties": {
                "iata": {
                    "type": "string",
                    "description": "Airport IATA code (e.g., 'LAX')",
                },
            },
            "required": ["iata"],
        },
        "handler": airport_info,
        "cache_ttl": 86400,
    },
]
