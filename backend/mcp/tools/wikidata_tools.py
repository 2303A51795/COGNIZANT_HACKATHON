"""Wikidata MCP Tools — Structured Wikipedia data. No API key needed."""
import httpx

WIKIDATA_BASE = "https://www.wikidata.org/w/api.php"
WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"


async def wikidata_search(params: dict) -> dict:
    """Search for entities on Wikidata. No API key needed.

    Args:
        query: Search query (e.g., 'TSMC', 'Samsung Electronics')
        language: Language code (default: 'en')
        limit: Max results (default: 10)
    """
    query = params.get("query", "TSMC")
    language = params.get("language", "en")
    limit = params.get("limit", 10)

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(WIKIDATA_BASE, params={
                "action": "wbsearchentities",
                "search": query,
                "language": language,
                "limit": limit,
                "format": "json",
                "type": "item",
            }, headers={"User-Agent": "SupplyChainGPT/1.0 (research@supplychaingpt.ai)"})
            data = resp.json()

        results = []
        for item in data.get("search", []):
            results.append({
                "id": item.get("id", ""),
                "label": item.get("label", ""),
                "description": item.get("description", ""),
                "url": f"https://www.wikidata.org/wiki/{item.get('id', '')}",
            })

        return {"query": query, "results": results, "total": len(results), "mock": False}
    except Exception:
        return {"query": query, "results": [], "mock": True}


async def wikidata_entity(params: dict) -> dict:
    """Get entity details from Wikidata. No API key needed.

    Args:
        entity_id: Wikidata entity ID (e.g., 'Q2540318' for TSMC)
    """
    entity_id = params.get("entity_id", "Q2540318")

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(WIKIDATA_BASE, params={
                "action": "wbgetentities",
                "ids": entity_id,
                "format": "json",
                "props": "labels|descriptions|claims",
                "languages": "en",
            }, headers={"User-Agent": "SupplyChainGPT/1.0 (research@supplychaingpt.ai)"})
            data = resp.json()

        entities = data.get("entities", {})
        entity = entities.get(entity_id, {})
        labels = entity.get("labels", {})
        label = labels.get("en", {}).get("value", "")
        descriptions = entity.get("descriptions", {})
        description = descriptions.get("en", {}).get("value", "")
        claims = entity.get("claims", {})

        key_props = {}
        prop_map = {
            "P159": "headquarters_location",
            "P112": "founded_by",
            "P571": "inception",
            "P17": "country",
            "P452": "industry",
            "P214": "viaf_id",
            "P244": "lccn_id",
            "P213": "isni_id",
            "P749": "parent_organisation",
            "P355": "subsidiaries",
            "P127": "owned_by",
            "P1365": "replaces",
            "P1366": "replaced_by",
        }

        for prop_id, prop_name in prop_map.items():
            if prop_id in claims:
                try:
                    mainsnak = claims[prop_id][0].get("mainsnak", {})
                    datavalue = mainsnak.get("datavalue", {})
                    value = datavalue.get("value", "")
                    if isinstance(value, dict):
                        if "text" in value:
                            value = value["text"]
                        elif "time" in value:
                            value = value["time"]
                        elif "id" in value:
                            value = value["id"]
                    key_props[prop_name] = str(value) if value else ""
                except Exception:
                    pass

        return {
            "entity_id": entity_id,
            "label": label,
            "description": description,
            "properties": key_props,
            "url": f"https://www.wikidata.org/wiki/{entity_id}",
            "mock": False,
        }
    except Exception:
        return {"entity_id": entity_id, "label": "", "description": "", "mock": True}


async def wikidata_sparql(params: dict) -> dict:
    """Run a SPARQL query on Wikidata. No API key needed.

    Args:
        query: SPARQL query string
    """
    query = params.get("query", """SELECT ?company ?companyLabel ?countryLabel WHERE {
  ?company wdt:P452 wd:Q2866577 .
  ?company wdt:P17 ?country .
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en" }
} LIMIT 10""")

    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            resp = await client.get(WIKIDATA_SPARQL, params={
                "query": query,
                "format": "json",
            }, headers={"User-Agent": "SupplyChainGPT/1.0 (research@supplychaingpt.ai)"})
            data = resp.json()

        bindings = data.get("results", {}).get("bindings", [])
        results = []
        for b in bindings[:20]:
            row = {}
            for key, val in b.items():
                row[key] = val.get("value", "")
            results.append(row)

        return {"results": results, "total": len(results), "mock": False}
    except Exception:
        return {"results": [], "mock": True}


TOOLS = [
    {
        "name": "wikidata_search",
        "description": "Search for entities on Wikidata (companies, people, locations). No API key needed. Useful for supplier identification.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query (e.g., 'TSMC', 'Samsung Electronics')"},
                "language": {"type": "string", "description": "Language code", "default": "en"},
                "limit": {"type": "integer", "description": "Max results (default: 10)", "default": 10},
            },
            "required": ["query"],
        },
        "handler": wikidata_search,
        "cache_ttl": 86400,
    },
    {
        "name": "wikidata_entity",
        "description": "Get structured entity details from Wikidata (headquarters, industry, parent org, country). No API key needed.",
        "input_schema": {
            "type": "object",
            "properties": {
                "entity_id": {"type": "string", "description": "Wikidata entity ID (e.g., 'Q2540318' for TSMC)"},
            },
            "required": ["entity_id"],
        },
        "handler": wikidata_entity,
        "cache_ttl": 86400,
    },
    {
        "name": "wikidata_sparql",
        "description": "Run SPARQL query on Wikidata for complex structured queries. No API key needed. Powerful for supply chain graph analysis.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "SPARQL query string"},
            },
            "required": ["query"],
        },
        "handler": wikidata_sparql,
        "cache_ttl": 3600,
    },
]
