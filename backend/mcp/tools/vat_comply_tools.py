"""VAT & Tax Validation MCP Tools — VATComply. No API key needed."""
import httpx

VATCOMPLY_BASE = "https://api.vatcomply.com"


async def vat_validate(params: dict) -> dict:
    """Validate a European VAT number using VATComply. No API key needed.

    Args:
        vat_number: VAT number including country code (e.g., 'NL123456789B01')
    """
    vat_number = params.get("vat_number", "NL001234567B01")

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(f"{VATCOMPLY_BASE}/vat/validate", params={
                "vat_number": vat_number,
            })
            data = resp.json()

        return {
            "vat_number": vat_number,
            "valid": data.get("valid", False),
            "country_code": data.get("country_code", ""),
            "name": data.get("name", ""),
            "address": data.get("address", ""),
            "mock": False,
        }
    except Exception:
        return {"vat_number": vat_number, "valid": False, "mock": True}


async def vat_rates(params: dict) -> dict:
    """Get VAT rates for EU countries from VATComply. No API key needed.

    Args:
        country_code: ISO 3166-1 alpha-2 country code (e.g., 'DE', 'NL', 'FR')
    """
    country_code = params.get("country_code", "DE")

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(f"{VATCOMPLY_BASE}/rates", params={
                "country": country_code,
            })
            data = resp.json()

        rates = data.get("rates", {})
        return {
            "country": data.get("country", country_code),
            "standard_rate": rates.get("standard", 0),
            "reduced_rate": rates.get("reduced", 0),
            "super_reduced_rate": rates.get("super_reduced", 0),
            "parking_rate": rates.get("parking", 0),
            "mock": False,
        }
    except Exception:
        return {"country": country_code, "standard_rate": 0, "mock": True}


async def vatcomply_exchange_rate(params: dict) -> dict:
    """Get exchange rates from VATComply (ECB-sourced). No API key needed.

    Args:
        base: Base currency (default: USD)
        date: Date in YYYY-MM-DD format (optional, defaults to latest)
    """
    base = params.get("base", "USD")
    date = params.get("date")

    try:
        req_params = {"base": base}
        if date:
            req_params["date"] = date

        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(f"{VATCOMPLY_BASE}/rates", params=req_params)
            data = resp.json()

        return {
            "base": data.get("base", base),
            "date": data.get("date", ""),
            "rates": data.get("rates", {}),
            "mock": False,
        }
    except Exception:
        return {"base": base, "rates": {}, "mock": True}


TOOLS = [
    {
        "name": "vat_validate",
        "description": "Validate a European VAT number using VATComply. No API key needed. Critical for supplier compliance verification.",
        "input_schema": {
            "type": "object",
            "properties": {
                "vat_number": {"type": "string", "description": "VAT number with country code (e.g., 'NL123456789B01')"},
            },
            "required": ["vat_number"],
        },
        "handler": vat_validate,
        "cache_ttl": 86400,
    },
    {
        "name": "vat_rates",
        "description": "Get VAT rates for EU countries from VATComply. No API key needed. Useful for cross-border supply chain cost calculation.",
        "input_schema": {
            "type": "object",
            "properties": {
                "country_code": {"type": "string", "description": "ISO country code (e.g., 'DE', 'NL', 'FR')", "default": "DE"},
            },
        },
        "handler": vat_rates,
        "cache_ttl": 86400,
    },
    {
        "name": "vatcomply_exchange_rate",
        "description": "Get ECB-sourced exchange rates from VATComply. No API key needed. Backup for Frankfurter forex data.",
        "input_schema": {
            "type": "object",
            "properties": {
                "base": {"type": "string", "description": "Base currency (e.g., 'USD')", "default": "USD"},
                "date": {"type": "string", "description": "Date (YYYY-MM-DD), optional"},
            },
        },
        "handler": vatcomply_exchange_rate,
        "cache_ttl": 3600,
    },
]
