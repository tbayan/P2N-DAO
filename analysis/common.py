"""Shared paths and helpers for the PnR DAO analysis scripts.

Everything the scripts read comes from three places: the CSV files under
data/, public JSON-RPC endpoints of the four chains, and the Coinbase Exchange
public candle API for daily prices. Fetched values are written back under
data/ so that every figure and table can be rebuilt offline.
"""
import csv
import json
import shutil
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FIGURES = ROOT / "figures"
PAPER = ROOT / "paper"  # local manuscript folder; not part of the public repository

# Public endpoints, tried in order. Some load-balanced public nodes return
# null for receipts they have not indexed, so a null answer to a query that
# must have one is treated as a failure and the next endpoint is tried.
RPC = {
    "ethereum": ["https://eth.drpc.org", "https://ethereum-rpc.publicnode.com"],
    "arbitrum": ["https://arb1.arbitrum.io/rpc"],
    "polygon": ["https://polygon.drpc.org"],
    "base": ["https://mainnet.base.org"],
}
MUST_EXIST = {"eth_getTransactionReceipt", "eth_getBlockByNumber", "eth_getTransactionByHash"}

# Base produced a block every two seconds from genesis (block 0) until the
# Denim upgrade of 5 November 2026, and five blocks per second after it
# (block timestamps stay in whole seconds). The boundary below was located
# on-chain: block 53,556,127 is the last block that satisfies
# timestamp == genesis + 2 * number.
BASE_GENESIS_TS = 1686789347
BASE_DENIM_LAST_2S_BLOCK = 53556127
BASE_DENIM_TS = 1793901601
BASE_GAS_PRICE_ORACLE = "0x420000000000000000000000000000000000000F"

# Ethereum mainnet activated EIP-4844 (Dencun) at 13:55 UTC on 13 March 2024.
DENCUN_UTC = datetime(2024, 3, 13, 13, 55, tzinfo=timezone.utc)


def rpc(chain, method, params, retries=6):
    """One JSON-RPC call with fallback endpoints and exponential back-off.
    Some public endpoints reject the default Python user agent, hence the
    explicit header."""
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                       "params": params}).encode()
    last = None
    for attempt in range(retries):
        for url in RPC[chain]:
            try:
                req = urllib.request.Request(
                    url, data=body,
                    headers={"Content-Type": "application/json",
                             "User-Agent": "curl/8.0"})
                out = json.load(urllib.request.urlopen(req, timeout=60))
                if "error" in out:
                    raise RuntimeError(out["error"])
                if out.get("result") is None and method in MUST_EXIST:
                    raise RuntimeError(f"null result from {url}")
                return out["result"]
            except Exception as e:  # rate limit, timeout, null, node error
                last = e
        time.sleep(1.5 * 2 ** attempt)
    raise RuntimeError(f"{method} failed on all endpoints: {last}")


def base_block_at(ts):
    """Number of the Base block produced at Unix time ts: 2 s blocks up to the
    Denim upgrade, 200 ms blocks after it (accurate to about one second)."""
    ts = int(ts)
    if ts <= BASE_DENIM_TS:
        return (ts - BASE_GENESIS_TS) // 2
    return BASE_DENIM_LAST_2S_BLOCK + 5 * (ts - BASE_DENIM_TS)


def utc(ts):
    return datetime.fromtimestamp(int(ts), tz=timezone.utc)


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return path


def save_figure(fig, name, **kw):
    """Write a figure to figures/ and, when the local manuscript folder
    exists, copy it there as well so LaTeX picks up the same file."""
    FIGURES.mkdir(exist_ok=True)
    path = FIGURES / name
    fig.savefig(path, **kw)
    if PAPER.is_dir():
        shutil.copy2(path, PAPER / name)
    return path


# ---------------------------------------------------------------- prices
def load_daily_prices(symbol):
    """Daily close in USD keyed by 'YYYY-MM-DD'.

    ETH before 15 October 2025 comes from the Etherscan daily price export
    (data/prices/eth_usd_daily_etherscan.csv). Later ETH dates, and POL, come
    from Coinbase Exchange daily candles saved by fetch_prices.py. Where both
    sources cover a date, Etherscan is used, so the 2025 baselines are priced
    exactly as before the correction."""
    prices = {}
    cb = DATA / "prices" / f"{symbol.lower()}_usd_daily_coinbase.csv"
    if cb.exists():
        for r in read_csv(cb):
            prices[r["date"]] = float(r["close"])
    if symbol.upper() == "ETH":
        for r in read_csv(DATA / "prices" / "eth_usd_daily_etherscan.csv"):
            m, d, y = r["Date(UTC)"].split("/")
            v = float(r["Value"])
            if v > 0:
                prices[f"{int(y):04d}-{int(m):02d}-{int(d):02d}"] = v
    return prices


# ---------------------------------------------------------------- RLP
def _rlp_bytes(b):
    if len(b) == 1 and b[0] < 0x80:
        return b
    return _rlp_len(len(b), 0x80) + b


def _rlp_len(n, offset):
    if n < 56:
        return bytes([offset + n])
    nb = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([offset + 55 + len(nb)]) + nb


def rlp(item):
    if isinstance(item, list):
        body = b"".join(rlp(x) for x in item)
        return _rlp_len(len(body), 0xc0) + body
    if isinstance(item, int):
        item = b"" if item == 0 else item.to_bytes((item.bit_length() + 7) // 8, "big")
    return _rlp_bytes(item)


def _h(x):
    return int(x, 16) if isinstance(x, str) else int(x)


def unsigned_eip1559(tx):
    """Unsigned type-2 transaction bytes rebuilt from eth_getTransactionByHash.

    This is the input GasPriceOracle.getL1Fee(bytes) expects: since the Fjord
    upgrade it adds 68 bytes for the signature itself, so passing a signed
    transaction would count the signature twice."""
    assert int(tx["type"], 16) == 2, "only EIP-1559 transactions are handled"
    access = [[bytes.fromhex(a["address"][2:]),
               [bytes.fromhex(k[2:]) for k in a["storageKeys"]]]
              for a in tx.get("accessList", [])]
    fields = [_h(tx["chainId"]), _h(tx["nonce"]), _h(tx["maxPriorityFeePerGas"]),
              _h(tx["maxFeePerGas"]), _h(tx["gas"]), bytes.fromhex(tx["to"][2:]),
              _h(tx["value"]), bytes.fromhex(tx["input"][2:]), access]
    return b"\x02" + rlp(fields)
