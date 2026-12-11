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

from common import DATA, load_daily_prices, read_csv, write_csv

LIVE = DATA / "base_live" / "v2_transactions_enriched.csv"
SIZES = [100, 1_000, 10_000]


def harness_gas():
    g = {}
    for r in read_csv(DATA / "scalability" / "governor_baseline_gas.csv"):
        if r["system"] == "PnR DAO":
            g[(r["operation"], r["state"])] = int(r["tx_gas"])
    return {"propose": g[("propose", "first proposal")], "vote_first": g[("vote", "first vote for")],
            "vote_later": g[("vote", "later vote for")], "execute": g[("execute", "passed (reputation penalty)")]}


# Live transactions made from the same storage state as each harness
# measurement (session, step in data/base_live/pnr_v2_transactions.csv).
SAME_STATE = [("verify identity", "member 10", 1, 2), ("join", "first member", 1, 5),
              ("join", "member 10", 1, 6), ("propose", "first proposal", 1, 17),
              ("vote", "first vote for", 1, 20), ("vote", "later vote for", 1, 21),
              ("vote", "first vote against", 1, 23), ("execute", "passed (reputation penalty)", 2, 3)]


def harness_agreement():
    """Gas of the harness (calldata included) against the live receipt of the
    transaction made from the same storage state; writes one row per pair."""
    h = {(r["operation"], r["state"]): int(r["tx_gas"])
         for r in read_csv(DATA / "scalability" / "governor_baseline_gas.csv") if r["system"] == "PnR DAO"}
    live = {(r["session"], r["step"]): r for r in read_csv(DATA / "base_live" / "pnr_v2_transactions.csv")}
    out = []
    for op, state, sess, step in SAME_STATE:
        r = live[(str(sess), str(step))]
        g = int(r["gas_used"])
        out.append({"operation": op, "state": state, "harness_gas": h[(op, state)], "live_gas": g,
                    "live_label": r["label"], "deviation_pct": f"{100 * (h[(op, state)] - g) / g:.2f}"})
    write_csv(DATA / "scalability" / "harness_vs_live.csv", out)
    dev = [abs(float(o["deviation_pct"])) for o in out]
    print(f"harness vs live, {len(out)} pairs: mean absolute deviation {st.mean(dev):.2f}%, largest {max(dev):.2f}%")
    for o in out:
        print(f"  {o['operation']:16s} {o['state']:28s} harness {o['harness_gas']:>7,} live {o['live_gas']:>7,} ({o['deviation_pct']}%)")


def decision_gas(n, g):
    votes = n // 2
    return g["propose"] + g["vote_first"] + (votes - 1) * g["vote_later"] + g["execute"], votes + 2


def main():
    g = harness_gas()
    eth = load_daily_prices("ETH")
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
                    "decision_usd_run_day": f"{run_usd:.4f}",
                    "decision_usd_history_median": f"{hist[len(hist) // 2]:.4f}",
                    "decision_usd_history_p95": f"{hist[int(0.95 * (len(hist) - 1))]:.4f}"})
    write_csv(DATA / "scalability" / "decision_cost.csv", out)
    print(f"run typical price {run_price * 1e9:.5f} gwei, ETH ${run_eth} ({run_day}); history samples {len(samples)}")
    for o in out:
        print(o)


if __name__ == "__main__":
    harness_agreement()
    main()
