import time
import yfinance as yf

commodities = [
    {"name": "Gold", "symbol": "GC=F"},
    {"name": "Silver", "symbol": "SI=F"},
    {"name": "Copper", "symbol": "HG=F"},
    {"name": "Platinum", "symbol": "PL=F"},
    {"name": "Crude Oil", "symbol": "CL=F"},
    {"name": "Diesel", "symbol": "HO=F"},
]

usd_inr_rate = 83.50
inr_ticker = yf.Ticker("INR=X")
inr_info = inr_ticker.info
if inr_info and inr_info.get("regularMarketPrice"):
    usd_inr_rate = inr_info.get("regularMarketPrice", 83.50)

print(f"USD/INR rate: {usd_inr_rate}")
print("-" * 50)

for c in commodities:
    ticker = yf.Ticker(c["symbol"])
    fast_info = ticker.fast_info

    current_price = (
        fast_info.last_price
        if hasattr(fast_info, "last_price") and fast_info.last_price
        else None
    )
    prev_close = (
        fast_info.regular_market_previous_close
        if hasattr(fast_info, "regular_market_previous_close")
        and fast_info.regular_market_previous_close
        else None
    )

    print(f"{c['name']}: current=${current_price}, prev=${prev_close}")

    if current_price and current_price > 0:
        if prev_close is None or prev_close == 0:
            prev_close = current_price
        change = current_price - prev_close
        change_percent = (change / prev_close) * 100 if prev_close != 0 else 0

        inr_price = round(float(current_price) * usd_inr_rate, 2)
        inr_change = round(float(change) * usd_inr_rate, 2)

        print(f"  INR price: ₹{inr_price}")
        print(f"  INR change: ₹{inr_change}")
        print(f"  Change %: {round(float(change_percent), 2)}%")
        print(f"  Freshness: real_time")
    else:
        print(f"  FAILED - no price data")
    print()
