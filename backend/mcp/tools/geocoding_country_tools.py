"""Geocoding & Supplier Mapping MCP Tools — REST Countries, Nominatim, ip-api, GeoJS. No API key needed."""
import httpx

REST_COUNTRIES_BASE = "https://restcountries.com/v3.1"
NOMINATIM_BASE = "https://nominatim.openstreetmap.org"
IP_API_BASE = "http://ip-api.com/json"
GEOJS_BASE = "https://get.geojs.io/v1"


async def country_info(params: dict) -> dict:
    """Get country data (capital, currencies, flags, region) from REST Countries. No API key needed.

    Args:
        name: Country name or code (e.g., 'Taiwan', 'US', 'China')
    """
    name = params.get("name", "Taiwan")

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(f"{REST_COUNTRIES_BASE}/name/{name}")
            if resp.status_code != 200:
                resp = await client.get(f"{REST_COUNTRIES_BASE}/alpha/{name}")
            data = resp.json()

        if not data:
            return {"name": name, "mock": True}

        c = data[0]
        currencies = c.get("currencies", {})
        currency_list = [{"code": k, "name": v.get("name", ""), "symbol": v.get("symbol", "")} for k, v in currencies.items()]

        return {
            "name": c.get("name", {}).get("common", name),
            "official_name": c.get("name", {}).get("official", ""),
            "cca2": c.get("cca2", ""),
            "cca3": c.get("cca3", ""),
            "capital": c.get("capital", []),
            "region": c.get("region", ""),
            "subregion": c.get("subregion", ""),
            "population": c.get("population", 0),
            "area_km2": c.get("area", 0),
            "currencies": currency_list,
            "languages": list(c.get("languages", {}).values()),
            "borders": c.get("borders", []),
            "timezones": c.get("timezones", []),
            "flag_url": c.get("flags", {}).get("png", ""),
            "latlng": c.get("latlng", []),
            "mock": False,
        }
    except Exception:
        return {"name": name, "mock": True}


async def countries_by_region(params: dict) -> dict:
    """Get all countries in a region from REST Countries. No API key needed.

    Args:
        region: Region name ('Africa', 'Americas', 'Asia', 'Europe', 'Oceania')
    """
    region = params.get("region", "Asia")

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(f"{REST_COUNTRIES_BASE}/region/{region}", params={
                "fields": "name,cca2,cca3,capital,population,area",
            })
            data = resp.json()

        countries = [{
            "name": c.get("name", {}).get("common", ""),
            "cca2": c.get("cca2", ""),
            "capital": c.get("capital", []),
            "population": c.get("population", 0),
            "area_km2": c.get("area", 0),
        } for c in (data or [])]

        return {"region": region, "countries": countries, "total": len(countries), "mock": False}
    except Exception:
        return {"region": region, "countries": [], "mock": True}


async def nominatim_geocode(params: dict) -> dict:
    """Geocode an address using Nominatim (OpenStreetMap). No API key needed. Rate limit: 1 req/sec.

    Args:
        address: Address to geocode (e.g., 'Shanghai Port, China')
        limit: Max results (default: 5)
    """
    address = params.get("address", "Shanghai Port, China")
    limit = params.get("limit", 5)

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(f"{NOMINATIM_BASE}/search", params={
                "q": address,
                "format": "json",
                "limit": limit,
                "addressdetails": 1,
            }, headers={"User-Agent": "SupplyChainGPT/1.0 (research@supplychaingpt.ai)"})
            data = resp.json()

        results = [{
            "display_name": r.get("display_name", ""),
            "lat": float(r.get("lat", 0)),
            "lon": float(r.get("lon", 0)),
            "type": r.get("type", ""),
            "importance": r.get("importance", 0),
            "address": r.get("address", {}),
        } for r in (data or [])]

        return {"address": address, "results": results, "total": len(results), "mock": False}
    except Exception:
        return {"address": address, "results": [], "mock": True}


async def nominatim_reverse(params: dict) -> dict:
    """Reverse geocode coordinates to address using Nominatim. No API key needed.

    Args:
        latitude: Latitude
        longitude: Longitude
    """
    lat = params.get("latitude", 25.0)
    lon = params.get("longitude", 121.5)

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(f"{NOMINATIM_BASE}/reverse", params={
                "lat": lat,
                "lon": lon,
                "format": "json",
                "addressdetails": 1,
            }, headers={"User-Agent": "SupplyChainGPT/1.0 (research@supplychaingpt.ai)"})
            data = resp.json()

        return {
            "latitude": lat, "longitude": lon,
            "display_name": data.get("display_name", ""),
            "address": data.get("address", {}),
            "mock": False,
        }
    except Exception:
        return {"latitude": lat, "longitude": lon, "display_name": "", "mock": True}


async def ip_geolocation(params: dict) -> dict:
    """Get IP geolocation from ip-api.com. No API key needed.

    Args:
        ip: IP address (leave empty for caller's IP)
    """
    ip = params.get("ip", "")

    try:
        url = f"{IP_API_BASE}/{ip}" if ip else f"{IP_API_BASE}/"
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params={"fields": "status,country,countryCode,region,regionName,city,lat,lon,timezone,isp,org,as"})
            data = resp.json()

        if data.get("status") != "success":
            return {"ip": ip, "mock": True}

        return {
            "ip": ip,
            "country": data.get("country", ""),
            "country_code": data.get("countryCode", ""),
            "region": data.get("regionName", ""),
            "city": data.get("city", ""),
            "latitude": data.get("lat", 0),
            "longitude": data.get("lon", 0),
            "timezone": data.get("timezone", ""),
            "isp": data.get("isp", ""),
            "org": data.get("org", ""),
            "mock": False,
        }
    except Exception:
        return {"ip": ip, "mock": True}


async def geojs_ip_lookup(params: dict) -> dict:
    """Get IP geolocation from GeoJS. No API key needed.

    Args:
        ip: IP address (leave empty for caller's IP)
    """
    ip = params.get("ip", "")

    try:
        url = f"{GEOJS_BASE}/ip/geo/{ip}.json" if ip else f"{GEOJS_BASE}/ip/geo.json"
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url)
            data = resp.json()

        return {
            "ip": data.get("ip", ip),
            "country": data.get("country", ""),
            "country_code": data.get("country_code", ""),
            "region": data.get("region", ""),
            "city": data.get("city", ""),
            "latitude": data.get("latitude", 0),
            "longitude": data.get("longitude", 0),
            "timezone": data.get("timezone", ""),
            "organization": data.get("organization", ""),
            "mock": False,
        }
    except Exception:
        return {"ip": ip, "mock": True}


TOOLS = [
    {
        "name": "country_info",
        "description": "Get country data (capital, currencies, borders, timezones, population) from REST Countries. No API key needed. Useful for supplier country risk assessment.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Country name or code (e.g., 'Taiwan', 'US', 'CN')", "default": "Taiwan"},
            },
            "required": ["name"],
        },
        "handler": country_info,
        "cache_ttl": 86400,
    },
    {
        "name": "countries_by_region",
        "description": "List all countries in a region with key stats. No API key needed. Useful for regional supply chain mapping.",
        "input_schema": {
            "type": "object",
            "properties": {
                "region": {"type": "string", "description": "Region: Africa, Americas, Asia, Europe, Oceania", "default": "Asia"},
            },
            "required": ["region"],
        },
        "handler": countries_by_region,
        "cache_ttl": 86400,
    },
    {
        "name": "nominatim_geocode",
        "description": "Geocode an address to coordinates using Nominatim/OpenStreetMap. No API key needed. Rate limit: 1 req/sec.",
        "input_schema": {
            "type": "object",
            "properties": {
                "address": {"type": "string", "description": "Address to geocode (e.g., 'Shanghai Port, China')"},
                "limit": {"type": "integer", "description": "Max results (default: 5)", "default": 5},
            },
            "required": ["address"],
        },
        "handler": nominatim_geocode,
        "cache_ttl": 86400,
    },
    {
        "name": "nominatim_reverse",
        "description": "Reverse geocode coordinates to address using Nominatim. No API key needed.",
        "input_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number", "description": "Latitude"},
                "longitude": {"type": "number", "description": "Longitude"},
            },
            "required": ["latitude", "longitude"],
        },
        "handler": nominatim_reverse,
        "cache_ttl": 86400,
    },
    {
        "name": "ip_geolocation",
        "description": "Get IP geolocation (country, city, lat/lon, ISP) from ip-api.com. No API key needed. Useful for supplier network mapping.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ip": {"type": "string", "description": "IP address (leave empty for caller IP)"},
            },
        },
        "handler": ip_geolocation,
        "cache_ttl": 3600,
    },
    {
        "name": "geojs_ip_lookup",
        "description": "Get IP geolocation from GeoJS. No API key needed. Backup for ip-api.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ip": {"type": "string", "description": "IP address (leave empty for caller IP)"},
            },
        },
        "handler": geojs_ip_lookup,
        "cache_ttl": 3600,
    },
]
