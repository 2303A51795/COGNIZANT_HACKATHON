"""
Yahoo Finance MCP Tools
Provides real-time stock data using Yahoo Finance API
"""

import asyncio
import time
from typing import Dict, Any, Optional
import yfinance as yf


def _get_market_status() -> bool:
    """Check if US market is currently open."""
    import datetime
    from datetime import timezone

    now = datetime.datetime.now(timezone.utc)
    # Convert to Eastern Time (US market timezone)
    eastern_tz = datetime.timezone(datetime.timedelta(hours=-5))  # EST
    eastern_time = now.astimezone(eastern_tz)

    # Check if it's weekday
    if eastern_time.weekday() >= 5:  # Saturday (5) or Sunday (6)
        return False

    # Market hours: 9:30 AM - 4:00 PM ET
    market_open = eastern_time.replace(hour=9, minute=30, second=0, microsecond=0)
    market_close = eastern_time.replace(hour=16, minute=0, second=0, microsecond=0)

    return market_open <= eastern_time <= market_close


def _mock_stock_data(symbol: str) -> Dict[str, Any]:
    """Generate mock stock data for testing."""
    import random

    mock_prices = {
        "NVDA": 145.67,
        "TSM": 142.30,
        "ASML": 780.45,
        "AMD": 125.80,
        "AVGO": 680.20,
        "MU": 78.50,
        "QCOM": 155.30,
        "INTC": 42.15,
        "AMAT": 185.60,
        "LRCX": 245.80,
        "TSLA": 245.30,
        "TM": 185.40,
        "F": 12.45,
        "GM": 38.90,
        "STLA": 17.80,
        "HMC": 32.60,
        "LLY": 625.40,
        "JNJ": 158.70,
        "PFE": 28.90,
        "MRK": 132.80,
        "AZN": 78.50,
        "NVO": 105.30,
        "CAT": 312.40,
        "HON": 198.70,
        "GE": 178.90,
        "DE": 425.60,
        "AAPL": 178.60,
        "MSFT": 415.20,
        "AMZN": 178.30,
        "BABA": 87.50,
        "SONY": 98.40,
        "ZTO": 22.80,
        "FDX": 254.30,
        "UPS": 156.80,
        "MAERSK": 1680.50,
    }

    base_price = mock_prices.get(symbol, 100.0)
    change = round(random.uniform(-5, 5), 2)
    change_percent = round((change / base_price) * 100, 2)

    return {
        "symbol": symbol,
        "current_price": round(base_price + change, 2),
        "change": change,
        "change_percent": change_percent,
        "high": round(base_price + random.uniform(0, 10), 2),
        "low": round(base_price - random.uniform(0, 10), 2),
        "open": round(base_price, 2),
        "prev_close": base_price,
        "timestamp": time.time(),
        "data_freshness": "mock",
        "market_hours": _get_market_status(),
        "mock": True,
    }


async def yahoo_stock_quote(params: Dict[str, Any]) -> Dict[str, Any]:
    """Get real-time stock quote from Yahoo Finance.

    Args:
        symbol: Stock ticker symbol (e.g., 'NVDA', 'AAPL', 'TSLA', 'GC=F' for gold)
    """
    import time

    symbol = params.get("symbol", "AAPL").upper()
    current_time = time.time()
    latest = None

    try:
        # Use yfinance to get stock data
        ticker = yf.Ticker(symbol)

        # Get current market data - try multiple methods for commodities
        info = ticker.info
        history = ticker.history(period="1d", interval="1m")

        # For commodities/futures, try fast_info which has better data
        try:
            fast_info = ticker.fast_info
        except:
            fast_info = None

        current_price = None
        prev_close = None
        high = None
        low = None
        open_price = None

        # Method 1: Use history data if available
        if not history.empty:
            latest = history.iloc[-1]
            current_price = float(latest["Close"])
            prev_close = float(info.get("previousClose", current_price))
            high = float(latest["High"])
            low = float(latest["Low"])
            open_price = float(latest["Open"])

        # Method 2: For commodities, use fast_info (works best for futures)
        if fast_info:
            # Try last_price first (works for commodities/futures)
            lp = fast_info.last_price if hasattr(fast_info, "last_price") else None
            if lp:
                current_price = float(lp)

            # Get previous close
            pc = (
                fast_info.regular_market_previous_close
                if hasattr(fast_info, "regular_market_previous_close")
                else None
            )
            if not pc:
                pc = (
                    fast_info.previous_close
                    if hasattr(fast_info, "previous_close")
                    else None
                )
            if pc:
                prev_close = float(pc)

            # Get day high/low using the correct method
            try:
                # Try to get from history or use price data
                if not high and history.empty is False:
                    high = (
                        float(history["High"].max())
                        if "High" in history.columns
                        else None
                    )
                if not low and history.empty is False:
                    low = (
                        float(history["Low"].min())
                        if "Low" in history.columns
                        else None
                    )
            except:
                pass

            # Open price
            if not open_price:
                try:
                    op = (
                        fast_info.regular_market_open
                        if hasattr(fast_info, "regular_market_open")
                        else None
                    )
                    if op:
                        open_price = float(op)
                except:
                    pass

        # Method 3: Try info dictionary directly (works for some commodities)
        if (current_price is None or current_price == 0) and info:
            # Try various price fields in order of preference
            rm_price = info.get("regularMarketPrice")
            if rm_price:
                current_price = rm_price
            if not current_price:
                cp = info.get("currentPrice")
                if cp:
                    current_price = cp
            if not current_price:
                flp = info.get("lastPrice")
                if flp:
                    current_price = flp

            if prev_close is None:
                pc = info.get("previousClose")
                if pc:
                    prev_close = pc

            if high is None:
                dh = info.get("dayHigh")
                if dh:
                    high = dh
            if low is None:
                dl = info.get("dayLow")
                if dl:
                    low = dl
            if open_price is None:
                op = info.get("regularMarketOpen")
                if op:
                    open_price = op

        # If still no valid price, fallback to mock
        if current_price is None or current_price == 0:
            return _mock_stock_data(symbol)

        # Calculate change
        if prev_close is None or prev_close == 0:
            prev_close = current_price
        change = current_price - prev_close
        change_percent = (change / prev_close) * 100 if prev_close != 0 else 0

        # Determine data freshness
        data_freshness = "real_time"
        is_market_hours = _get_market_status()

        # If no current price or it's after hours, mark appropriately
        if current_price == prev_close:
            data_freshness = "market_closed" if not is_market_hours else "stale"

        return {
            "symbol": symbol,
            "current_price": round(float(current_price), 2),
            "change": round(float(change), 2),
            "change_percent": round(float(change_percent), 2),
            "high": round(float(high or current_price), 2),
            "low": round(float(low or current_price), 2),
            "open": round(float(open_price or current_price), 2),
            "prev_close": round(float(prev_close), 2),
            "timestamp": current_time,
            "data_freshness": data_freshness,
            "market_hours": is_market_hours,
            "mock": False,
            "company_name": info.get("shortName", ""),
            "sector": info.get("sector", ""),
            "volume": int(latest["Volume"])
            if latest is not None and not history.empty
            else 0,
        }

    except Exception as e:
        # Return mock data with error info
        mock_data = _mock_stock_data(symbol)
        mock_data["error"] = str(e)
        mock_data["data_freshness"] = "error"
        return mock_data


async def yahoo_multiple_quotes(params: Dict[str, Any]) -> Dict[str, Any]:
    """Get multiple stock quotes from Yahoo Finance.

    Args:
        symbols: List of stock ticker symbols
    """
    symbols = params.get("symbols", [])
    if not symbols:
        return {"stocks": [], "timestamp": time.time(), "count": 0}

    # Fetch all stock quotes concurrently
    tasks = [yahoo_stock_quote({"symbol": symbol}) for symbol in symbols]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    stocks = []
    for i, symbol in enumerate(symbols):
        result = results[i]
        if isinstance(result, Exception):
            stocks.append(_mock_stock_data(symbol))
        else:
            stocks.append(result)

    return {
        "stocks": stocks,
        "timestamp": time.time(),
        "count": len(stocks),
        "market_hours": any(
            s.get("market_hours", False) for s in stocks if isinstance(s, dict)
        ),
    }


async def yahoo_company_info(params: Dict[str, Any]) -> Dict[str, Any]:
    """Get detailed company information from Yahoo Finance.

    Args:
        symbol: Stock ticker symbol
    """
    symbol = params.get("symbol", "AAPL").upper()

    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info

        return {
            "symbol": symbol,
            "company_name": info.get("shortName", ""),
            "sector": info.get("sector", ""),
            "industry": info.get("industry", ""),
            "market_cap": info.get("marketCap", 0),
            "enterprise_value": info.get("enterpriseValue", 0),
            "trailing_pe": info.get("trailingPE", 0),
            "forward_pe": info.get("forwardPE", 0),
            "peg_ratio": info.get("pegRatio", 0),
            "price_to_sales": info.get("priceToSalesTrailing12Months", 0),
            "price_to_book": info.get("priceToBook", 0),
            "enterprise_to_revenue": info.get("enterpriseToRevenue", 0),
            "enterprise_to_ebitda": info.get("enterpriseToEbitda", 0),
            "profit_margins": info.get("profitMargins", 0),
            "gross_margins": info.get("grossMargins", 0),
            "operating_margins": info.get("operatingMargins", 0),
            "return_on_assets": info.get("returnOnAssets", 0),
            "return_on_equity": info.get("returnOnEquity", 0),
            "revenue_growth": info.get("revenueGrowth", 0),
            "earnings_growth": info.get("earningsGrowth", 0),
            "dividend_yield": info.get("dividendYield", 0),
            "dividend_rate": info.get("dividendRate", 0),
            "payout_ratio": info.get("payoutRatio", 0),
            "description": info.get("longBusinessSummary", ""),
            "website": info.get("website", ""),
            "employees": info.get("fullTimeEmployees", 0),
            "country": info.get("country", ""),
            "currency": info.get("currency", "USD"),
            "exchange": info.get("exchange", ""),
            "quote_type": info.get("quoteType", ""),
            "timestamp": time.time(),
        }

    except Exception as e:
        return {"symbol": symbol, "error": str(e), "timestamp": time.time()}


# Register tools
TOOLS = [
    {
        "name": "yahoo_stock_quote",
        "description": "Get real-time stock quote from Yahoo Finance",
        "input_schema": {
            "type": "object",
            "properties": {
                "symbol": {
                    "type": "string",
                    "description": "Stock ticker symbol (e.g., 'NVDA', 'AAPL', 'TSLA')",
                }
            },
            "required": ["symbol"],
        },
        "handler": yahoo_stock_quote,
        "cache_ttl": 60,
    },
    {
        "name": "yahoo_multiple_quotes",
        "description": "Get multiple stock quotes from Yahoo Finance",
        "input_schema": {
            "type": "object",
            "properties": {
                "symbols": {
                    "type": "array",
                    "description": "List of stock ticker symbols",
                }
            },
            "required": ["symbols"],
        },
        "handler": yahoo_multiple_quotes,
        "cache_ttl": 60,
    },
    {
        "name": "yahoo_company_info",
        "description": "Get detailed company information from Yahoo Finance",
        "input_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Stock ticker symbol"}
            },
            "required": ["symbol"],
        },
        "handler": yahoo_company_info,
        "cache_ttl": 3600,
    },
]


def register():
    """Register Yahoo Finance tools with the MCP registry."""
    from backend.mcp.registry import register_tool

    register_tool(
        name="yahoo_stock_quote",
        description="Get real-time stock quote from Yahoo Finance",
        input_schema={
            "type": "object",
            "properties": {
                "symbol": {
                    "type": "string",
                    "description": "Stock ticker symbol (e.g., 'NVDA', 'AAPL', 'TSLA')",
                }
            },
            "required": ["symbol"],
        },
        handler=yahoo_stock_quote,
        category="financial",
        cache_ttl=60,  # 1 minute cache for stock quotes
        allowed_agents=["finance", "market", "moderator"],
    )

    register_tool(
        name="yahoo_multiple_quotes",
        description="Get multiple stock quotes from Yahoo Finance",
        input_schema={
            "type": "object",
            "properties": {
                "symbols": {
                    "type": "array",
                    "description": "List of stock ticker symbols",
                }
            },
            "required": ["symbols"],
        },
        handler=yahoo_multiple_quotes,
        category="financial",
        cache_ttl=60,  # 1 minute cache for stock quotes
        allowed_agents=["finance", "market", "moderator"],
    )

    register_tool(
        name="yahoo_company_info",
        description="Get detailed company information from Yahoo Finance",
        input_schema={
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Stock ticker symbol"}
            },
            "required": ["symbol"],
        },
        handler=yahoo_company_info,
        category="financial",
        cache_ttl=3600,  # 1 hour cache for company info
        allowed_agents=["finance", "market", "moderator"],
    )
