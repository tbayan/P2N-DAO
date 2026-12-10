#!/usr/bin/env python3
"""Download daily USD prices from the Coinbase Exchange public candle API and
save them under data/prices/, so that every later script prices transactions
offline and reproducibly.

ETH-USD is fetched from 1 March 2024 (two weeks before Dencun) to the end
date, which covers the Base fee-history study and the 22 live transactions.
POL-USD is fetched for October 2025, the month of the Polygon block in the
baseline set. Earlier ETH dates are already covered by the Etherscan export.

Usage:  python3 analysis/fetch_prices.py [END_DATE]   (default 2026-11-30)
"""
import json
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

from common import DATA, write_csv

API = "https://api.exchange.coinbase.com/products/{pair}/candles?granularity=86400&start={s}&end={e}"


def candles(pair, start, end):
    rows, cur = {}, start
    while cur < end:
        stop = min(cur + timedelta(days=290), end)
        url = API.format(pair=pair, s=cur.strftime("%Y-%m-%dT00:00:00Z"),
                         e=stop.strftime("%Y-%m-%dT00:00:00Z"))
        req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0"})
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        for t, low, high, opn, close, vol in json.load(urllib.request.urlopen(req, timeout=60)):
            d = datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d")
            # Keep only days that have ended (UTC): the API also returns the
            # current day's partial candle, whose "close" is the latest trade.
            if d >= today or d >= end.strftime("%Y-%m-%d"):
                continue
            rows[d] = {"date": d, "open": opn, "high": high, "low": low,
                       "close": close, "volume": vol,
                       "source": f"Coinbase Exchange {pair} daily candle (UTC)"}
        cur = stop
        time.sleep(0.4)
    return [rows[k] for k in sorted(rows)]


if __name__ == "__main__":
    end = datetime.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else "2026-11-30").replace(tzinfo=timezone.utc)
    eth = candles("ETH-USD", datetime(2024, 3, 1, tzinfo=timezone.utc), end + timedelta(days=1))
    pol = candles("POL-USD", datetime(2025, 10, 1, tzinfo=timezone.utc), datetime(2025, 11, 1, tzinfo=timezone.utc))
    print("wrote", write_csv(DATA / "prices" / "eth_usd_daily_coinbase.csv", eth), len(eth), "days")
    print("wrote", write_csv(DATA / "prices" / "pol_usd_daily_coinbase.csv", pol), len(pol), "days")
