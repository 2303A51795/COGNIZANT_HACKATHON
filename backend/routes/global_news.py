"""Global News API — Returns 30 top global news headlines for the dashboard feed."""
import asyncio
import time
from fastapi import APIRouter
from backend.mcp.registry import invoke_tool


def _looks_english(text: str) -> bool:
    if not text:
        return False
    alpha = sum(1 for c in text if ("A" <= c <= "Z") or ("a" <= c <= "z"))
    non_ascii = sum(1 for c in text if ord(c) > 127)
    # Reject if there are non-ascii characters and not enough latin letters.
    if non_ascii > 0 and alpha < 10:
        return False
    return True

router = APIRouter(tags=["Global News"])


@router.get("/health")
async def api_health():
    """Health check alias under /api prefix for frontend compatibility."""
    return {"status": "ok", "timestamp": int(time.time())}

FALLBACK_NEWS = [
    "Politics: EU passes new trade bill affecting global supply chains - Reuters",
    "Wars: Ceasefire talks in Middle East enter critical phase - BBC",
    "Sports: India wins T20 World Cup semi-final in dramatic finish - ESPN",
    "Movies: New blockbuster 'Dune 3' breaks box office records - Variety",
    "Tech: NVIDIA unveils next-gen AI chip with 3x performance gains - TechCrunch",
    "Economy: US Federal Reserve signals potential rate cut in Q3 - Bloomberg",
    "Politics: UK Prime Minister announces new trade deal with India - The Guardian",
    "Wars: Ukraine conflict escalation reported in eastern Donetsk region - Al Jazeera",
    "Sports: Premier League title race heats up with 3-point gap - Sky Sports",
    "Tech: Apple launches mixed-reality headset in 12 new countries - The Verge",
    "Climate: UN warns 2026 on track to be hottest year on record - Nature",
    "Politics: China and Japan hold historic summit on trade relations - NHK",
    "Economy: Global semiconductor shortage easing, TSMC ramps production - Nikkei",
    "Movies: Oscar nominations announced, international films dominate - Hollywood Reporter",
    "Wars: Sudan humanitarian crisis deepens as famine spreads - UN News",
    "Sports: Olympics 2028: Los Angeles reveals new venue designs - LA Times",
    "Tech: OpenAI releases GPT-5 with multimodal reasoning - Wired",
    "Politics: Brazil and Argentina sign Mercosur supply chain pact - Folha de SP",
    "Economy: Oil prices surge 8% on OPEC+ production cut announcement - CNBC",
    "Climate: Typhoon season disrupts shipping routes across Pacific - Reuters",
    "Wars: Ethiopia peace talks stall as regional tensions rise - Africa News",
    "Tech: Samsung begins mass production of 2nm chips in Korea - Korea Herald",
    "Politics: US Congress passes bipartisan infrastructure bill - Washington Post",
    "Sports: Formula 1: Verstappen wins dramatic Monaco Grand Prix - Autosport",
    "Movies: Cannes Film Festival opens with record submissions - Screen Daily",
    "Economy: Eurozone inflation drops to 2.1%, ECB holds rates - Financial Times",
    "Wars: Iran nuclear negotiations resume in Vienna - DW",
    "Tech: Google DeepMind achieves breakthrough in protein folding - Science",
    "Politics: ASEAN leaders agree on South China Sea de-escalation framework - Straits Times",
    "Climate: Arctic ice melt reaches new low, shipping lanes open early - NOAA",
]


def _format_article(article: dict) -> dict:
    """Format an article dict into a structured news item with title and url."""
    title = article.get("title", "")
    source = article.get("source", "")
    if isinstance(source, dict):
        source = source.get("name", "")
    if not source:
        source = article.get("url", "")
    url = article.get("url", "")
    category = article.get("category", "")
    prefix = f"{category.title()}: " if category else ""
    full_title = f"{prefix}{title} - {source}" if source else f"{prefix}{title}"
    return {"title": full_title, "url": url}


@router.get("/global-news")
async def get_global_news():
    """Return 30 top global news items with title and url from integrated news APIs (Currents, GNews, GDELT) with fallback."""
    news_items = []

    # Prefer GDELT first because it requires no API key and returns real source article URLs.
    try:
        result = await asyncio.wait_for(
            invoke_tool(
                "gdelt_events",
                {"query": "global news", "max_records": 50},
            ),
            timeout=10.0,
        )
        if result and not result.get("mock"):
            events = result.get("events", [])
            for e in events[:50]:
                title = e.get("title", "") or e.get("name", "")
                url = e.get("url", "")
                language = (e.get("language", "") or "").lower()
                if not url:
                    continue
                if title and _looks_english(title) and language in {"", "en", "eng", "english"}:
                    # Keep GDELT titles as-is but add a consistent prefix.
                    news_items.append({"title": f"Geopolitics: {title}", "url": url})
    except Exception:
        pass

    # Try Currents API (requires key)
    try:
        result = await asyncio.wait_for(
            invoke_tool("currents_news_search", {"query": "world", "language": "en"}),
            timeout=3.0,
        )
        if result and not result.get("mock"):
            articles = result.get("articles", [])
            for a in articles[:15]:
                item = _format_article(a)
                if item["title"] and item.get("url") and _looks_english(item["title"]):
                    if item["title"] not in [n["title"] for n in news_items]:
                        news_items.append(item)
    except Exception:
        pass

    # Try GNews for additional headlines (requires key)
    if len(news_items) < 20:
        try:
            result = await asyncio.wait_for(
                invoke_tool(
                    "gnews_search",
                    {"query": "global news", "max_results": 10, "lang": "en"},
                ),
                timeout=3.0,
            )
            if result and not result.get("mock"):
                articles = result.get("articles", [])
                for a in articles[:10]:
                    item = _format_article(a)
                    if (
                        item["title"]
                        and item.get("url")
                        and _looks_english(item["title"])
                        and item["title"] not in [n["title"] for n in news_items]
                    ):
                        news_items.append(item)
        except Exception:
            pass

    # Option B: do not add search-link fallbacks. Only return items with real source URLs.
    return news_items[:30]
