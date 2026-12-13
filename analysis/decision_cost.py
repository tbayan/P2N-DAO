#!/usr/bin/env python3
"""Cost of reaching a decision as the DAO grows.

A decision in the deployed contract needs one proposal, floor(n/2) votes
(quorum counts votes cast, for or against; a passing proposal also needs
more votes for than against) and one execution. Gas per operation comes from
the like-for-like harness (data/scalability/governor_baseline_gas.csv), which
includes calldata and distinguishes the first vote on a proposal, which
writes a zero counter, from later votes.

Prices: (a) the typical price of the live run (median over its blocks of base
fee + median priority fee, ETH at the close of the first day), and
(b) the distribution of typical prices over the Base fee history sampled by
base_fee_history.py (median and 95th percentile), each sample at its own
day's ETH price. The L1 data fee is added per transaction at the level
measured on the vote in the same sample.
"""
import statistics as st

import numpy as np

from common import DATA, ROOT, load_daily_prices, read_csv, write_csv

LIVE = DATA / "base_live" / "v2_transactions_enriched.csv"
SIZES = [100, 1_000, 10_000]


def harness_gas():
    """Gas of a proposal, a first vote, a later vote and an execution, from the harness."""
    g = {}
    for r in read_csv(DATA / "scalability" / "governor_baseline_gas.csv"):
        if r["system"] == "P2N-DAO":
            g[(r["operation"], r["state"])] = int(r["tx_gas"])
    return {"propose": g[("propose", "first proposal")], "vote_first": g[("vote", "first vote for")],
            "vote_later": g[("vote", "later vote for")], "execute": g[("execute", "passed (reputation penalty)")]}


def harness_agreement():
    """The live run replayed in the harness (scalability/test/Replay.t.sol):
    gas of each of the 37 transactions against its receipt. The replay is the
    output of "forge test"; without it the committed comparison stays as it is."""
    replay = ROOT / "scalability" / "out" / "replay.csv"
    if not replay.exists():
        print("no replay.csv in scalability/out (run forge test there): harness_vs_live.csv left as it is")
        return
    rows = read_csv(replay)
    live = {f"{r['session']}.{r['step']}": r["label"] for r in read_csv(ROOT / "deployment" / "v2" / "transactions.csv")}
    out = [{"step": r["step"], "label": live[r["step"]], "harness_gas": r["replay_gas"], "live_gas": r["live_gas"]} for r in rows]
    write_csv(DATA / "scalability" / "harness_vs_live.csv", out)
    print(f"replay of the live run: {sum(r['harness_gas'] == r['live_gas'] for r in out)} of {len(out)} transactions match their receipt exactly")


def decision_gas(n, g):
    """Gas and number of transactions of one complete decision in a DAO of n members."""
    votes = n // 2
    return g["propose"] + g["vote_first"] + (votes - 1) * g["vote_later"] + g["execute"], votes + 2


def main():
    """Price one decision at each DAO size, on the day of the run and over the fee samples."""
    g = harness_gas()
    eth = load_daily_prices()
    live = read_csv(LIVE)
    run_price = st.median(float(r["block_base_fee_gwei"]) + float(r["block_median_tip_gwei"]) for r in live) * 1e-9
    run_l1 = st.median(float(r["l1_fee_eth"]) for r in live if r["operation"] == "vote")
    run_day = min(r["timestamp_utc"][:10] for r in live)
    run_eth = eth[run_day]
    samples = read_csv(DATA / "base_fees" / "base_fee_samples.csv")

    out = []
    for n in SIZES:
        gas, txs = decision_gas(n, g)
        run_usd = (gas * run_price + txs * run_l1) * run_eth
        hist = []
        for s in samples:
            price = (float(s["base_fee_median_gwei"]) + float(s["tip_median_gwei"])) * 1e-9
            l1 = int(s["l1fee_wei_vote"]) / 1e18
            hist.append((gas * price + txs * l1) * eth[s["sample_utc"][:10]])
        hist.sort()
        out.append({"members": n, "votes_needed": n // 2, "transactions": txs, "decision_gas": gas,
                    "decision_usd_run_day": f"{run_usd:.6f}",
                    "decision_usd_history_median": f"{st.median(hist):.6f}",
                    "decision_usd_history_p95": f"{np.percentile(hist, 95):.6f}"})
    write_csv(DATA / "scalability" / "decision_cost.csv", out)
    print(f"run typical price {run_price * 1e9:.5f} gwei, ETH ${run_eth} ({run_day}); history samples {len(samples)}")
    for o in out:
        print(o)


if __name__ == "__main__":
    harness_agreement()
    main()
