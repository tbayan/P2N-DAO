#!/usr/bin/env python3
"""Cost of reaching a decision, and of removing a member, as the DAO grows.

A decision in the deployed contract needs one proposal, floor(n/2) votes
(quorum counts votes cast, for or against; a passing proposal also needs
more votes for than against) and one execution. Gas per operation comes from
the like-for-like harness (data/scalability/governor_baseline_gas.csv), which
includes calldata and distinguishes the first vote on a proposal, which
writes a zero counter, from later votes. Removal gas is the linear fit from
the scaling harness, 104,860 + 2,556 n, for a target at the end of the
member list.

Prices: (a) the typical price on the day of the live run (median over the 22
live blocks of base fee + median priority fee, ETH at the day's close), and
(b) the distribution of typical prices over the Base fee history sampled by
base_fee_history.py (median and 95th percentile), each sample at its own
day's ETH price. The L1 data fee is added per transaction at the level
measured on the vote in the same sample.

Since Base's Azul upgrade (28 May 2026) a transaction may use at most
16,777,216 gas (EIP-7825), so a removal whose gas exceeds it cannot execute.
"""
import statistics as st

from common import DATA, load_daily_prices, read_csv, write_csv

TX_GAS_CAP = 16_777_216
REMOVAL_FIXED, REMOVAL_PER_MEMBER = 104_860, 2_556
SIZES = [100, 1_000, 10_000]


def harness_gas():
    g = {}
    for r in read_csv(DATA / "scalability" / "governor_baseline_gas.csv"):
        if r["system"] == "PnR DAO":
            g[(r["operation"], r["state"])] = int(r["tx_gas"])
    return {"propose": g[("propose", "first proposal")], "vote_first": g[("vote", "first vote for")],
            "vote_later": g[("vote", "later vote for")], "execute": g[("execute", "passed (reputation penalty)")]}


def decision_gas(n, g):
    votes = n // 2
    return g["propose"] + g["vote_first"] + (votes - 1) * g["vote_later"] + g["execute"], votes + 2


def main():
    g = harness_gas()
    eth = load_daily_prices("ETH")
    live = read_csv(DATA / "base_live" / "base_live_transactions_enriched.csv")
    run_price = st.median(float(r["block_base_fee_gwei"]) + float(r["block_median_tip_gwei"]) for r in live) * 1e-9
    run_l1 = st.median(float(r["l1_fee_eth"]) for r in live if r["operation"] == "vote")
    run_eth = eth["2026-06-22"]
    samples = read_csv(DATA / "base_fees" / "base_fee_samples.csv")

    out = []
    n_cap = (TX_GAS_CAP - REMOVAL_FIXED) // REMOVAL_PER_MEMBER
    for n in SIZES:
        gas, txs = decision_gas(n, g)
        run_usd = (gas * run_price + txs * run_l1) * run_eth
        hist = []
        for s in samples:
            price = (float(s["base_fee_median_gwei"]) + float(s["tip_median_gwei"])) * 1e-9
            l1 = int(s["l1fee_wei_vote"]) / 1e18
            hist.append((gas * price + txs * l1) * eth[s["sample_utc"][:10]])
        hist.sort()
        rem_gas = REMOVAL_FIXED + REMOVAL_PER_MEMBER * n
        out.append({"members": n, "votes_needed": n // 2, "transactions": txs, "decision_gas": gas,
                    "decision_usd_run_day": f"{run_usd:.4f}",
                    "decision_usd_history_median": f"{hist[len(hist) // 2]:.4f}",
                    "decision_usd_history_p95": f"{hist[int(0.95 * (len(hist) - 1))]:.4f}",
                    "removal_gas_worst_case": rem_gas, "removal_within_tx_cap": int(rem_gas <= TX_GAS_CAP),
                    "removal_usd_run_day": f"{rem_gas * run_price * run_eth:.4f}" if rem_gas <= TX_GAS_CAP else "not executable"})
    write_csv(DATA / "scalability" / "decision_cost.csv", out)
    print(f"run-day typical price {run_price * 1e9:.5f} gwei, ETH ${run_eth}; history samples {len(samples)}")
    print(f"largest membership at which a worst-case removal fits the {TX_GAS_CAP:,}-gas cap: {n_cap:,}")
    for o in out:
        print(o)


if __name__ == "__main__":
    main()
