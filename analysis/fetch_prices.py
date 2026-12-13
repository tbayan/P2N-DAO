#!/usr/bin/env python3
"""Download the daily ETH close in USD for 2026 from the Coinbase Exchange public
candle API and save it as data/eth_usd_daily.csv, so that every later script
prices transactions offline and reproducibly. Days already in the file are kept
as they are, because Coinbase now and then revises an old candle.

Usage:  python3 analysis/fetch_prices.py [END_DATE]   (default: yesterday, UTC)
"""
import json
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

from common import DATA, read_csv, write_csv

API = "https://api.exchange.coinbase.com/products/{pair}/candles?granularity=86400&start={s}&end={e}"


def candles(pair, start, end):
    """Daily candles of a pair from start to end, requested 290 days at a time."""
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
    out = DATA / "eth_usd_daily.csv"
    have = {r["date"]: r for r in read_csv(out)} if out.exists() else {}
    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    end = datetime.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else yesterday).replace(tzinfo=timezone.utc)
    new = {r["date"]: r for r in candles("ETH-USD", datetime(2026, 1, 1, tzinfo=timezone.utc), end + timedelta(days=1))}
    rows = {**new, **have}
    print("wrote", write_csv(out, [rows[d] for d in sorted(rows)]), len(rows), "days,", len(set(new) - set(have)), "new")
