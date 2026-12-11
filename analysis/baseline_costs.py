#!/usr/bin/env python3
"""Governance transaction costs of existing DAOs, rebuilt from the chain.

Input: the explorer exports under data/baseline/ (transaction hashes only are
trusted). For every hash the script reads the receipt and the block from a
public RPC endpoint, so the date, gas used, gas price and fee all come from
the chain itself. Each fee is priced in USD at the daily price of the day the
transaction was mined.

Correction (December 2026). An earlier version of this script dated the
Ethereum transactions by subtracting the explorer's relative "Age" column from
a fixed reference date of 15 March 2024 and priced POL at a fixed 1.00 USD. The
transactions were in fact mined between June 2024 and October 2025. This
version takes every date from the block timestamp and every price from the
day of execution.

Outputs:
  data/baseline/baseline_transactions_enriched.csv   one row per transaction
  data/baseline/summary_statistics.csv               per DAO and per network
  figures/fig2_vote_costs.png  (fee and gas per vote, with the PnR votes)

Usage:  python3 analysis/baseline_costs.py [--refresh]
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np

from common import DATA, DENCUN_UTC, load_daily_prices, read_csv, rpc, save_figure, utc, write_csv

SOURCES = [  # file, chain, DAO label, method of the votes in the file
    ("ethereum_makerdao_votes.csv", "ethereum", "MakerDAO", "vote (DSChief)"),
    ("ethereum_compound_votes.csv", "ethereum", "Compound", "castVote (GovernorBravo)"),
    ("ethereum_uniswap_votes.csv", "ethereum", "Uniswap", "castVote (GovernorBravo)"),
    ("arbitrum_dao_votes.csv", "arbitrum", "Arbitrum DAO", "castVote (OpenZeppelin Governor)"),
    ("polygon_block_77712841_txs.csv", "polygon", "Polygon PoS (one block, general txs)", "mixed, not governance"),
    # Base DAOs (BaseScan exports of each contract's transactions; only vote calls are kept)
    ("base_seamless_short_votes.csv", "base", "Seamless (Base)", "castVote (OpenZeppelin Governor)"),
    ("base_seamless_long_votes.csv", "base", "Seamless (Base)", "castVote (OpenZeppelin Governor)"),
    ("base_moonwell_votes.csv", "base", "Moonwell (Base)", "castVote (Multichain Vote Collection)"),
]
NATIVE = {"ethereum": "ETH", "arbitrum": "ETH", "polygon": "POL", "base": "ETH"}
VOTE_METHODS = {"vote", "cast vote", "cast vote with reason", "cast vote by sig",
                "cast vote with reason and params", "cast vote with reason and params by sig"}
ENRICHED = DATA / "baseline" / "baseline_transactions_enriched.csv"
RNG = np.random.default_rng(20261201)


def enrich(refresh=False):
    cache = {} if refresh or not ENRICHED.exists() else {r["hash"]: r for r in read_csv(ENRICHED)}
    price = {"ETH": load_daily_prices("ETH"), "POL": load_daily_prices("POL")}
    rows, block_ts = [], {}
    for fname, chain, dao, method in SOURCES:
        path = DATA / "baseline" / fname
        if not path.exists() or sum(1 for _ in open(path)) < 2:
            continue  # not downloaded yet, or an empty export
        for src in read_csv(path):
            m = (src.get("Method") or src.get("Method ") or "").strip().lower()
            if chain == "base" and m not in VOTE_METHODS:
                continue  # BaseScan exports list every call; keep only votes
            h = src["Transaction Hash"].strip()
            if h in cache:
                r = cache[h]                      # chain data cached; price from the current price file
                p = price[r["native"]][r["timestamp_utc"][:10]]
                r["price_usd"], r["fee_usd"] = p, f"{float(r['fee_native']) * p:.8f}"
                rows.append(r)
                continue
            rc = rpc(chain, "eth_getTransactionReceipt", [h])
            bn = int(rc["blockNumber"], 16)
            if (chain, bn) not in block_ts:
                block_ts[(chain, bn)] = int(rpc(chain, "eth_getBlockByNumber", [hex(bn), False])["timestamp"], 16)
            ts = block_ts[(chain, bn)]
            gas, gp = int(rc["gasUsed"], 16), int(rc["effectiveGasPrice"], 16)
            # OP Stack receipts (Base) carry a separate L1 data fee; other chains have none here
            fee = (gas * gp + int(rc.get("l1Fee", "0x0"), 16)) / 1e18
            day = utc(ts).strftime("%Y-%m-%d")
            sym = NATIVE[chain]
            explorer = float(src.get("Txn Fee") or src.get("TxnFee(ETH)"))
            rows.append({
                "hash": h, "chain": chain, "dao": dao, "method": method,
                "block": bn, "timestamp_utc": utc(ts).strftime("%Y-%m-%d %H:%M:%S"),
                "after_dencun": int(utc(ts) >= DENCUN_UTC), "status": int(rc["status"], 16),
                "gas_used": gas, "gas_price_gwei": f"{gp / 1e9:.6f}",
                "fee_native": f"{fee:.12f}", "native": sym,
                "price_usd": price[sym][day], "fee_usd": f"{fee * price[sym][day]:.8f}",
                "explorer_fee_native": explorer,
                # the explorer export prints fees to 8 decimal places
                "fee_matches_explorer": int(abs(fee - explorer) <= max(1e-8, 0.005 * explorer)),
            })
    write_csv(ENRICHED, rows)
    return rows


def boot_ci(x, n=10000):
    """Percentile bootstrap 95% interval for the mean (seeded)."""
    x = np.asarray(x)
    means = RNG.choice(x, size=(n, len(x)), replace=True).mean(axis=1)
    return np.percentile(means, [2.5, 97.5])


def summarise(rows):
    groups = {}
    for r in rows:
        groups.setdefault(("dao", r["dao"]), []).append(r)
        net = {"ethereum": "Ethereum L1 (3 DAOs)", "arbitrum": "Arbitrum One",
               "polygon": "Polygon PoS", "base": "Base (DAOs)"}[r["chain"]]
        groups.setdefault(("network", net), []).append(r)
    out = []
    for (level, name), g in groups.items():
        usd = np.array([float(r["fee_usd"]) for r in g])
        gas = np.array([int(r["gas_used"]) for r in g])
        lo, hi = boot_ci(usd)
        out.append({
            "level": level, "name": name, "n": len(g),
            "first_utc": min(r["timestamp_utc"] for r in g),
            "last_utc": max(r["timestamp_utc"] for r in g),
            "mean_usd": f"{usd.mean():.4f}", "ci95_low_usd": f"{lo:.4f}", "ci95_high_usd": f"{hi:.4f}",
            "median_usd": f"{np.median(usd):.4f}", "min_usd": f"{usd.min():.4f}", "max_usd": f"{usd.max():.4f}",
            "sd_usd": f"{usd.std(ddof=1):.4f}",
            "gas_median": int(np.median(gas)), "gas_min": int(gas.min()), "gas_max": int(gas.max()),
            "all_after_dencun": int(all(int(r["after_dencun"]) for r in g)),
            "fees_match_explorer": sum(int(r["fee_matches_explorer"]) for r in g),
        })
    write_csv(DATA / "baseline" / "summary_statistics.csv", out)
    return out


def figures(rows, summ):
    """Figure 2 of the paper: every vote of the comparison set and the PnR
    votes on Base. (a) fee per vote, log scale; (b) gas per vote. Each dot is
    one transaction; the short vertical bar marks the median. Colours mark the
    chain, and the PnR DAO's own votes are drawn larger in the accent colour.
    Arbitrum One charges L1 data cost in L2 gas, so its gas is left out. The
    PnR votes are those of the live run (data/base_live/v2_*), or of the earlier
    deployment until that run has been priced."""
    import matplotlib.lines as mlines
    from matplotlib.ticker import FuncFormatter
    from figstyle import INK, L1, ARB, BASE, PNR, WIDTH, panel_label
    run = DATA / "base_live" / "v2_transactions_enriched.csv"
    if not run.exists():
        run = DATA / "base_live" / "base_live_transactions_enriched.csv"
    live = [r for r in read_csv(run) if r["operation"] == "vote"]
    sets = [("MakerDAO", L1, "MakerDAO"), ("Compound", L1, "Compound"), ("Uniswap", L1, "Uniswap"),
            ("Arbitrum DAO", ARB, "Arbitrum DAO"), ("Seamless", BASE, "Seamless (Base)"),
            ("Moonwell", BASE, "Moonwell (Base)")]
    groups = [(lab, c, [r for r in rows if r["dao"] == key], "fee_usd")
              for lab, c, key in sets if any(r["dao"] == key for r in rows)]
    groups.append(("PnR DAO (this work)", PNR, live, "paid_fee_usd"))
    rng = np.random.default_rng(7)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(WIDTH, 3.0), sharey=True,
                                 gridspec_kw={"width_ratios": [1.25, 1], "wspace": 0.11})
    n = len(groups)
    for i, (lab, c, g, col) in enumerate(groups):
        y = n - 1 - i
        ours = lab.startswith("PnR")
        size, alpha = (18, 0.95) if ours else (9, 0.6)
        jit = rng.uniform(-0.22, 0.22, len(g))
        fee = np.array([float(r[col]) for r in g])
        a1.scatter(fee, y + jit, s=size, color=c, alpha=alpha, linewidths=0, zorder=2)
        a1.plot([np.median(fee)] * 2, [y - 0.34, y + 0.34], color=INK, lw=1.3, zorder=3)
        if lab != "Arbitrum DAO":
            gas = np.array([int(r["gas_used"]) for r in g])
            a2.scatter(gas, y + jit, s=size, color=c, alpha=alpha, linewidths=0, zorder=2)
            a2.plot([np.median(gas)] * 2, [y - 0.34, y + 0.34], color=INK, lw=1.3, zorder=3)
    a1.set_yticks(range(n), [g[0] for g in reversed(groups)])
    a1.set_ylim(-0.6, n - 0.4)
    a1.set_xscale("log")
    a1.set_xlim(2.5e-4, 12)
    a1.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    a1.set_xlabel("Fee per vote (USD, log scale)")
    a2.set_xlim(40_000, 200_000)
    a2.set_xticks([50_000, 100_000, 150_000, 200_000])
    a2.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    a2.set_xlabel("Gas per vote")
    a2.tick_params(axis="y", length=0)
    panel_label(a1, "a")
    panel_label(a2, "b")
    dot = lambda c, l, ms=4.5: mlines.Line2D([], [], ls="none", marker="o", ms=ms, color=c, label=l)
    fig.legend(handles=[dot(L1, "Ethereum mainnet"), dot(ARB, "Arbitrum One"), dot(BASE, "Base"),
                        dot(PNR, "PnR DAO on Base", 6),
                        mlines.Line2D([], [], ls="none", marker="|", ms=9, mew=1.3, color=INK, label="Median")],
               loc="upper center", ncol=5, bbox_to_anchor=(0.5, -0.0), handletextpad=0.3, columnspacing=1.5)
    save_figure(fig, "fig2_vote_costs.png")
    plt.close(fig)


if __name__ == "__main__":
    rows = enrich(refresh="--refresh" in sys.argv)
    summ = summarise(rows)
    print(f"{len(rows)} transactions; fees matching the explorer export: "
          f"{sum(int(r['fee_matches_explorer']) for r in rows)}; all mined after Dencun: "
          f"{all(int(r['after_dencun']) for r in rows)}")
    for r in summ:
        print(f"{r['level']:8} {r['name']:38} n={r['n']:>3} {r['first_utc'][:10]}..{r['last_utc'][:10]} "
              f"mean ${r['mean_usd']} [{r['ci95_low_usd']},{r['ci95_high_usd']}] median ${r['median_usd']} "
              f"range ${r['min_usd']}-{r['max_usd']}  gas median {r['gas_median']:,} ({r['gas_min']:,}-{r['gas_max']:,})")
    figures(rows, summ)
    print("figures written to figures/")
