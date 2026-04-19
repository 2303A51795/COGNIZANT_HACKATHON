"""Flight & Air Cargo Tracking MCP Tools — OpenSky Network. No API key needed."""
import httpx
from datetime import datetime

OPENSKY_BASE = "https://opensky-network.org/api"


def _mock_flights(params: dict) -> dict:
    return {
        "flights": [
            {"callsign": "TWA123", "origin": "KJFK", "destination": "KLAX", "mock": True},
        ],
        "total": 1,
        "mock": True,
    }


async def flight_tracker(params: dict) -> dict:
    """Get real-time flight data from OpenSky Network. No API key needed.

    Args:
        lamin: Lower bound latitude
        lamax: Upper bound latitude
        lomin: Lower bound longitude
        lomax: Upper bound longitude
    """
    lamin = params.get("lamin", 20.0)
    lamax = params.get("lamax", 50.0)
    lomin = params.get("lomin", -130.0)
    lomax = params.get("lomax", -60.0)

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{OPENSKY_BASE}/states/all", params={
                "lamin": lamin,
                "lamax": lamax,
                "lomin": lomin,
                "lomax": lomax,
            })
            data = resp.json()

        states = data.get("states", [])
        flights = []
        for s in states[:50]:
            flights.append({
                "callsign": s[1].strip() if s[1] else "",
                "origin_country": s[2],
                "latitude": s[5],
                "longitude": s[6],
                "altitude_m": s[7],
                "velocity_m_s": s[9],
                "heading": s[10],
                "on_ground": s[8],
            })

        return {
            "flights": flights,
            "total": len(flights),
            "time": data.get("time", 0),
            "mock": False,
        }
    except Exception:
        return _mock_flights(params)


async def flight_arrivals(params: dict) -> dict:
    """Get arrivals for an airport from OpenSky Network. No API key needed.

    Args:
        airport: ICAO airport code (e.g., 'KJFK', 'KLAX', 'VTBS')
        begin: Start time as Unix timestamp (default: 1 hour ago)
        end: End time as Unix timestamp (default: now)
    """
    import time as _time
    airport = params.get("airport", "KJFK")
    now = int(_time.time())
    begin = params.get("begin", now - 3600)
    end = params.get("end", now)

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{OPENSKY_BASE}/flights/arrival", params={
                "airport": airport,
                "begin": begin,
                "end": end,
            })
            data = resp.json()

        flights = []
        for f in data[:30]:
            flights.append({
                "callsign": f.get("callsign", ""),
                "origin_airport": f.get("estDepartureAirport", ""),
                "destination_airport": f.get("estArrivalAirport", ""),
                "first_seen": f.get("firstSeen", 0),
                "last_seen": f.get("lastSeen", 0),
            })

        return {"airport": airport, "arrivals": flights, "total": len(flights), "mock": False}
    except Exception:
        return {"airport": airport, "arrivals": [], "total": 0, "mock": True}


async def flight_departures(params: dict) -> dict:
    """Get departures for an airport from OpenSky Network. No API key needed.

    Args:
        airport: ICAO airport code (e.g., 'KJFK', 'VTBS')
        begin: Start time as Unix timestamp (default: 1 hour ago)
        end: End time as Unix timestamp (default: now)
    """
    import time as _time
    airport = params.get("airport", "KJFK")
    now = int(_time.time())
    begin = params.get("begin", now - 3600)
    end = params.get("end", now)

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{OPENSKY_BASE}/flights/departure", params={
                "airport": airport,
                "begin": begin,
                "end": end,
            })
            data = resp.json()

        flights = []
        for f in data[:30]:
            flights.append({
                "callsign": f.get("callsign", ""),
                "origin_airport": f.get("estDepartureAirport", ""),
                "destination_airport": f.get("estArrivalAirport", ""),
                "first_seen": f.get("firstSeen", 0),
                "last_seen": f.get("lastSeen", 0),
            })

        return {"airport": airport, "departures": flights, "total": len(flights), "mock": False}
    except Exception:
        return {"airport": airport, "departures": [], "total": 0, "mock": True}


TOOLS = [
    {
        "name": "flight_tracker",
        "description": "Track real-time flights in a bounding box from OpenSky Network. No API key needed. Useful for air cargo and logistics disruption monitoring.",
        "input_schema": {
            "type": "object",
            "properties": {
                "lamin": {"type": "number", "description": "Lower bound latitude", "default": 20.0},
                "lamax": {"type": "number", "description": "Upper bound latitude", "default": 50.0},
                "lomin": {"type": "number", "description": "Lower bound longitude", "default": -130.0},
                "lomax": {"type": "number", "description": "Upper bound longitude", "default": -60.0},
            },
        },
        "handler": flight_tracker,
        "cache_ttl": 300,
    },
    {
        "name": "flight_arrivals",
        "description": "Get flight arrivals for an airport from OpenSky Network. No API key needed. Track air cargo arrivals.",
        "input_schema": {
            "type": "object",
            "properties": {
                "airport": {"type": "string", "description": "ICAO airport code (e.g., 'KJFK', 'VTBS')", "default": "KJFK"},
                "begin": {"type": "integer", "description": "Start time (Unix timestamp)"},
                "end": {"type": "integer", "description": "End time (Unix timestamp)"},
            },
            "required": ["airport"],
        },
        "handler": flight_arrivals,
        "cache_ttl": 300,
    },
    {
        "name": "flight_departures",
        "description": "Get flight departures for an airport from OpenSky Network. No API key needed. Track air cargo departures.",
        "input_schema": {
            "type": "object",
            "properties": {
                "airport": {"type": "string", "description": "ICAO airport code (e.g., 'KJFK', 'VTBS')", "default": "KJFK"},
                "begin": {"type": "integer", "description": "Start time (Unix timestamp)"},
                "end": {"type": "integer", "description": "End time (Unix timestamp)"},
            },
            "required": ["airport"],
        },
        "handler": flight_departures,
        "cache_ttl": 300,
    },
]
