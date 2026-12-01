#!/usr/bin/env python3
"""Governance transaction costs of existing DAOs, rebuilt from the chain.

Input: the explorer exports under data/baseline/ (transaction hashes only are
trusted). For every hash the script reads the receipt and the block from a
public RPC endpoint, so the date, gas used, gas price and fee all come from
the chain itself. Each fee is priced in USD at the daily price of the day the
transaction was mined.

Correction (R4, December 2026). An earlier version of this script dated the
Ethereum transactions by subtracting the explorer's relative "Age" column from
a fixed reference date of 15 March 2024, priced POL at a fixed 1.00 USD, and
the manuscript therefore stated a January-March 2024 collection window. The
transactions were in fact mined between June 2024 and October 2025. This
version takes every date from the block timestamp and every price from the
day of execution.

Outputs:
  data/baseline/baseline_transactions_enriched.csv   one row per transaction
  data/baseline/summary_statistics.csv               per DAO and per network
  figures/figure1_cost_comparison.png  (fee and gas per vote, with the PnR votes)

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
]
NATIVE = {"ethereum": "ETH", "arbitrum": "ETH", "polygon": "POL"}
ENRICHED = DATA / "baseline" / "baseline_transactions_enriched.csv"
RNG = np.random.default_rng(20261201)


def enrich(refresh=False):
    cache = {} if refresh or not ENRICHED.exists() else {r["hash"]: r for r in read_csv(ENRICHED)}
    price = {"ETH": load_daily_prices("ETH"), "POL": load_daily_prices("POL")}
    rows, block_ts = [], {}
    for fname, chain, dao, method in SOURCES:
        for src in read_csv(DATA / "baseline" / fname):
            h = src["Transaction Hash"].strip()
            if h in cache:
                rows.append(cache[h])
                continue
            rc = rpc(chain, "eth_getTransactionReceipt", [h])
            bn = int(rc["blockNumber"], 16)
            if (chain, bn) not in block_ts:
                block_ts[(chain, bn)] = int(rpc(chain, "eth_getBlockByNumber", [hex(bn), False])["timestamp"], 16)
            ts = block_ts[(chain, bn)]
            gas, gp = int(rc["gasUsed"], 16), int(rc["effectiveGasPrice"], 16)
            fee = gas * gp / 1e18
            day = utc(ts).strftime("%Y-%m-%d")
            sym = NATIVE[chain]
            explorer = float(src["Txn Fee"])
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
               "polygon": "Polygon PoS"}[r["chain"]]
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
    """One figure, two panels, for the four governance sets and the PnR votes on
    Base: (a) fee per vote in USD, log scale; (b) gas per vote. The Polygon
    block is general traffic rather than governance and is not plotted."""
    plt.rcParams.update({"font.family": "serif",
                         "font.serif": ["Nimbus Roman", "Times New Roman", "DejaVu Serif"],
                         "mathtext.fontset": "stix", "font.size": 9, "axes.linewidth": 0.8,
                         "savefig.dpi": 600, "savefig.bbox": "tight"})
    live = [r for r in read_csv(DATA / "base_live" / "base_live_transactions_enriched.csv") if r["operation"] == "vote"]
    sets = [("MakerDAO", "#0072B2", [r for r in rows if r["dao"] == "MakerDAO"], "fee_usd"),
            ("Compound", "#0072B2", [r for r in rows if r["dao"] == "Compound"], "fee_usd"),
            ("Uniswap", "#0072B2", [r for r in rows if r["dao"] == "Uniswap"], "fee_usd"),
            ("Arbitrum DAO", "#56B4E9", [r for r in rows if r["dao"] == "Arbitrum DAO"], "fee_usd"),
            ("PnR DAO on Base", "#E69F00", live, "paid_fee_usd")]
    period = {"MakerDAO": "Jun 2024 - Mar 2025", "Compound": "Jan - Feb 2025", "Uniswap": "Sep 2025",
              "Arbitrum DAO": "Jan 2025", "PnR DAO on Base": "Jun 2026"}
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.5, 2.7), gridspec_kw={"width_ratios": [1.25, 1]}, sharey=True)
    for i, (name, c, g, feecol) in enumerate(sets):
        y = len(sets) - 1 - i
        fees = [float(r[feecol]) for r in g]
        gas = [int(r["gas_used"]) for r in g]
        jit = RNG.normal(0, 0.06, len(g))
        ax1.scatter(fees, y + jit, s=10, alpha=0.6, color=c, edgecolors="none")
        ax1.scatter([np.mean(fees)], [y], marker="D", s=30, color=c, edgecolors="black", linewidths=0.6, zorder=3)
        if name != "Arbitrum DAO":
            ax2.scatter(gas, y + jit, s=10, alpha=0.6, color=c, edgecolors="none")
            ax2.scatter([np.median(gas)], [y], marker="|", s=160, color="black", zorder=3)
        else:
            ax2.text(60_000, y, "not comparable (L1 data cost\ncharged in L2 gas)", va="center", fontsize=6.8, color="#555555")
    ax1.set_yticks(range(len(sets)), [f"{n}\n({period[n]})" for n, *_ in reversed(sets)], fontsize=7.6)
    ax1.set_xscale("log")
    ax1.set_xlabel("(a) Fee per vote, USD (log); diamond = mean")
    ax2.set_xlabel("(b) Gas per vote; bar = median")
    ax2.set_xlim(40_000, 140_000)
    ax2.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v/1000:.0f}k"))
    for ax in (ax1, ax2):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x", alpha=0.25, linewidth=0.5)
        ax.set_axisbelow(True)
    plt.tight_layout()
    save_figure(fig, "figure1_cost_comparison.png")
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
