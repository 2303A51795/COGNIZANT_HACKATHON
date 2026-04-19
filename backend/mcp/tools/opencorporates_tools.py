"""Government & Open Data MCP Tools — OpenCorporates. No API key needed (limited free)."""
import httpx

OPENCORPORATES_BASE = "https://api.opencorporates.com/v0.4"


async def company_search(params: dict) -> dict:
    """Search for companies in OpenCorporates database. No API key needed (limited free).

    Args:
        query: Company name to search
        jurisdiction: Jurisdiction code (e.g., 'us_de', 'gb', 'de_bw')
        limit: Max results (default: 10)
    """
    query = params.get("query", "Samsung")
    jurisdiction = params.get("jurisdiction", "")
    limit = params.get("limit", 10)

    try:
        req_params = {"q": query, "per_page": limit}
        if jurisdiction:
            req_params["jurisdiction_code"] = jurisdiction

        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(f"{OPENCORPORATES_BASE}/companies/search", params=req_params)
            data = resp.json()

        results = []
        for c in data.get("results", {}).get("companies", [])[:limit]:
            comp = c.get("company", {})
            results.append({
                "name": comp.get("name", ""),
                "jurisdiction": comp.get("jurisdiction_code", ""),
                "company_number": comp.get("company_number", ""),
                "status": comp.get("current_status", ""),
                "incorporation_date": comp.get("incorporation_date", ""),
                "dissolution_date": comp.get("dissolution_date", ""),
                "registered_address": comp.get("registered_address_in_full", ""),
                "opencorporates_url": comp.get("opencorporates_url", ""),
            })

        return {"query": query, "companies": results, "total": len(results), "mock": False}
    except Exception:
        return {"query": query, "companies": [], "mock": True}


async def company_details(params: dict) -> dict:
    """Get company details from OpenCorporates. No API key needed.

    Args:
        jurisdiction: Jurisdiction code (e.g., 'kr')
        company_number: Company registration number
    """
    jurisdiction = params.get("jurisdiction", "kr")
    company_number = params.get("company_number", "")

    if not company_number:
        return {"error": "company_number is required", "mock": True}

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(f"{OPENCORPORATES_BASE}/companies/{jurisdiction}/{company_number}")
            data = resp.json()

        comp = data.get("results", {}).get("company", {})
        return {
            "name": comp.get("name", ""),
            "jurisdiction": comp.get("jurisdiction_code", ""),
            "company_number": comp.get("company_number", ""),
            "status": comp.get("current_status", ""),
            "incorporation_date": comp.get("incorporation_date", ""),
            "dissolution_date": comp.get("dissolution_date", ""),
            "registered_address": comp.get("registered_address_in_full", ""),
            "officers": [
                {"name": o.get("officer", {}).get("name", ""), "position": o.get("officer", {}).get("position", "")}
                for o in comp.get("officers", [])[:10]
            ],
            "opencorporates_url": comp.get("opencorporates_url", ""),
            "mock": False,
        }
    except Exception:
        return {"jurisdiction": jurisdiction, "company_number": company_number, "mock": True}


TOOLS = [
    {
        "name": "opencorporates_search",
        "description": "Search for companies in OpenCorporates global database. No API key needed. Useful for supplier verification and corporate structure analysis.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Company name to search"},
                "jurisdiction": {"type": "string", "description": "Jurisdiction code (e.g., 'us_de', 'gb')"},
                "limit": {"type": "integer", "description": "Max results (default: 10)", "default": 10},
            },
            "required": ["query"],
        },
        "handler": company_search,
        "cache_ttl": 86400,
    },
    {
        "name": "opencorporates_details",
        "description": "Get detailed company info (officers, status, address) from OpenCorporates. No API key needed.",
        "input_schema": {
            "type": "object",
            "properties": {
                "jurisdiction": {"type": "string", "description": "Jurisdiction code (e.g., 'kr', 'us_de')"},
                "company_number": {"type": "string", "description": "Company registration number"},
            },
            "required": ["jurisdiction", "company_number"],
        },
        "handler": company_details,
        "cache_ttl": 86400,
    },
]
