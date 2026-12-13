#!/usr/bin/env python3
"""What the DAO operations cost on Base Mainnet under the fee conditions of 2026:
one sample a day from 1 January to 11 December 2026, the last day of the live
run. Base raised its minimum base fee three times in the first weeks of the year
(22 January, 2 and 19 February), so the samples cover the time before and after.

Gas is a deterministic function of the code, the call and the storage state
it touches, so repeating a transaction from the same state reproduces its gas
exactly. What varies between runs is the price. This script therefore takes
each operation's real transaction from the live run (data/base_live/) and
prices it against the Base fee market at many past moments:

  every day, at a pseudo-random time (seeded, so the samples cover all times
  of day), the script reads eth_feeHistory for the 1,024 blocks ending there,
  takes the median base fee and the median of the per-block median priority
  fees as the typical gas price, and asks the GasPriceOracle predeploy for the
  L1 data fee of the same unsigned transaction at that block and for the
  Ethereum base fee it knows at that moment. The fee is
      gas_used * typical_price + l1_fee,
  priced at the ETH/USD daily close of the sample date.

Writes data/base_fees/base_fee_samples.csv (one row per sample, resumable)
and data/base_live/pnr_cost_distribution.csv (one row per operation).

Usage:  python3 analysis/base_fee_history.py      (about 30 minutes on a public RPC)
"""
import random
import statistics as st
from datetime import datetime, timedelta, timezone

from base_live_costs import GET_L1_FEE, abi_bytes_call
from common import (BASE_GAS_PRICE_ORACLE, DATA, base_block_at, load_daily_prices, read_csv,
                    rpc, unsigned_eip1559, write_csv)

# (first day, last day, seed of the random times). The second period was sampled
# first; the first was added later with its own seed, so no sample changed.
PERIODS = [(datetime(2026, 1, 1, tzinfo=timezone.utc), datetime(2026, 2, 19, tzinfo=timezone.utc), 20260101),
           (datetime(2026, 2, 20, tzinfo=timezone.utc), datetime(2026, 12, 11, tzinfo=timezone.utc), 20260220)]
L1_BASE_FEE = "0x519b4bd3"   # GasPriceOracle.l1BaseFee()
SAMPLES = DATA / "base_fees" / "base_fee_samples.csv"
LIVE = DATA / "base_live" / "v2_transactions_enriched.csv"   # the live run of the deployed contract
RUN_DAY = "2026-12-10"
TX_SET = "deployed-2026-12"   # which live transactions the cached L1 fees belong to


FIELDS = ["sample_utc", "block", "base_fee_median_gwei", "base_fee_max_gwei", "tip_median_gwei",
          "ethereum_base_fee_gwei", "l1_tx_set"]


def ethereum_base_fee(block):
    """Ethereum's base fee as the Base network knew it at this block, in gwei."""
    return f"{int(rpc('base', 'eth_call', [{'to': BASE_GAS_PRICE_ORACLE, 'data': L1_BASE_FEE}, hex(block)]), 16) / 1e9:.6f}"


def representative_txs():
    """One live transaction per operation: the one with median gas."""
    rows = read_csv(LIVE)
    ops = {}
    for r in rows:
        ops.setdefault(r["operation"], []).append(r)
    rep = {}
    for op, g in ops.items():
        g = sorted(g, key=lambda r: int(r["gas_used"]))
        pick = g[(len(g) - 1) // 2]
        tx = rpc("base", "eth_getTransactionByHash", [pick["hash"]])
        rep[op] = {"gas": int(pick["gas_used"]), "unsigned": unsigned_eip1559(tx), "hash": pick["hash"]}
    return rep


def sample_times():
    """One moment per day of every period, at a time of day drawn from the period's seed."""
    for t, last, seed in PERIODS:
        rnd = random.Random(seed)
        while t <= last:
            yield t + timedelta(seconds=rnd.randrange(86400))
            t += timedelta(days=1)


def main():
    """Sample the days that are missing from the file, save it, and write the summary."""
    rep = representative_txs()
    ops = sorted(rep)
    done = {r["sample_utc"]: r for r in read_csv(SAMPLES)} if SAMPLES.exists() else {}
    rows = [r for r in done.values() if r.get("l1_tx_set") == TX_SET]
    for t in sample_times():
        key = t.strftime("%Y-%m-%d %H:%M:%S")
        if key in done and done[key].get("l1_tx_set") == TX_SET:
            if not done[key].get("ethereum_base_fee_gwei"):      # column added later
                done[key]["ethereum_base_fee_gwei"] = ethereum_base_fee(int(done[key]["block"]))
            continue
        if key in done:          # fee market already sampled; only the L1 fees are for other transactions
            old = done[key]
            block = int(old["block"])
            row = {k: old[k] for k in ("sample_utc", "block", "base_fee_median_gwei", "base_fee_max_gwei", "tip_median_gwei")}
        else:
            block = base_block_at(t.timestamp())
            fh = rpc("base", "eth_feeHistory", ["0x400", hex(block), [50]])
            base = [int(x, 16) for x in fh["baseFeePerGas"][:-1]]
            tips = [int(x[0], 16) for x in fh["reward"]]
            row = {"sample_utc": key, "block": block, "base_fee_median_gwei": f"{st.median(base) / 1e9:.6f}",
                   "base_fee_max_gwei": f"{max(base) / 1e9:.6f}", "tip_median_gwei": f"{st.median(tips) / 1e9:.6f}"}
        row["l1_tx_set"] = TX_SET
        row["ethereum_base_fee_gwei"] = ethereum_base_fee(block)
        for op in ops:
            l1 = int(rpc("base", "eth_call", [{"to": BASE_GAS_PRICE_ORACLE,
                                                "data": abi_bytes_call(GET_L1_FEE, rep[op]["unsigned"])}, hex(block)]), 16)
            row[f"l1fee_wei_{op}"] = l1
        rows.append(row)
        if len(rows) % 10 == 0:
            write_csv(SAMPLES, rows, FIELDS + [f"l1fee_wei_{op}" for op in ops])
            print("samples:", len(rows), key, flush=True)
    rows.sort(key=lambda r: r["sample_utc"])
    write_csv(SAMPLES, rows, FIELDS + [f"l1fee_wei_{op}" for op in ops])
    summarise(rows, rep)


def pct(xs, q):
    """Quantile q (0 to 1) of xs, with linear interpolation."""
    xs = sorted(xs)
    k = (len(xs) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def summarise(rows, rep=None):
    """Price every operation at every sample and write one row per operation."""
    eth = load_daily_prices()
    live = read_csv(LIVE)
    if rep is None:
        rep = {}
        for r in live:
            rep.setdefault(r["operation"], []).append(int(r["gas_used"]))
        rep = {op: {"gas": sorted(g)[(len(g) - 1) // 2]} for op, g in rep.items()}
    out = []
    for op in sorted(rep, key=lambda o: rep[o]["gas"]):
        usd, dates = [], []
        for r in rows:
            price = (float(r["base_fee_median_gwei"]) + float(r["tip_median_gwei"])) * 1e9
            fee_eth = (rep[op]["gas"] * price + int(r[f"l1fee_wei_{op}"])) / 1e18
            usd.append(fee_eth * eth[r["sample_utc"][:10]])
            dates.append(r["sample_utc"][:10])
        run = [u for u, d in zip(usd, dates) if d[:7] == RUN_DAY[:7]]
        out.append({"operation": op, "gas": rep[op]["gas"], "samples": len(usd),
                    "median_usd": f"{pct(usd, .5):.8f}", "p05_usd": f"{pct(usd, .05):.8f}",
                    "p25_usd": f"{pct(usd, .25):.8f}", "p75_usd": f"{pct(usd, .75):.8f}",
                    "p95_usd": f"{pct(usd, .95):.8f}", "max_usd": f"{max(usd):.8f}",
                    "max_on": dates[usd.index(max(usd))],
                    "share_below_1_cent": f"{sum(u < 0.01 for u in usd) / len(usd):.4f}",
                    "run_month_median_usd": f"{st.median(run):.8f}" if run else ""})
    write_csv(DATA / "base_live" / "pnr_cost_distribution.csv", out)
    for o in out:
        print(f"{o['operation']:<20} gas {o['gas']:>7,}  median ${o['median_usd']}  p5-p95 ${o['p05_usd']}-{o['p95_usd']}"
              f"  max ${o['max_usd']} ({o['max_on']})  <1c {float(o['share_below_1_cent']):.1%}  run month ${o['run_month_median_usd']}")


if __name__ == "__main__":
    main()
