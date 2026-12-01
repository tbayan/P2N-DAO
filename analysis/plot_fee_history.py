#!/usr/bin/env python3
"""Figure: what a PnR vote and a PnR admission would have cost on Base at each
sampled moment from Dencun (March 2024) to November 2026.

Reads data/base_fees/base_fee_samples.csv (base_fee_history.py) and the gas of
the representative live transactions. Each point is the typical price of a
1,024-block window (median base fee plus median priority fee) times the gas of
the operation, plus the L1 data fee of the same transaction at that block,
priced at the day's ETH close.
"""
import statistics as st
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from common import DATA, load_daily_prices, read_csv, save_figure

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Nimbus Roman", "Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 9, "axes.labelsize": 9.5, "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5, "legend.fontsize": 8, "axes.linewidth": 0.8,
    "savefig.dpi": 600, "savefig.bbox": "tight",
})
BLUE, ORANGE, GREY = "#0072B2", "#E69F00", "#777777"

eth = load_daily_prices("ETH")
live = read_csv(DATA / "base_live" / "base_live_transactions_enriched.csv")
gas = {}
for r in live:
    gas.setdefault(r["operation"], []).append(int(r["gas_used"]))
gas = {op: sorted(g)[(len(g) - 1) // 2] for op, g in gas.items()}
samples = sorted(read_csv(DATA / "base_fees" / "base_fee_samples.csv"), key=lambda r: r["sample_utc"])
l1_votes = [float(r["fee_usd"]) for r in read_csv(DATA / "baseline" / "baseline_transactions_enriched.csv")
            if r["chain"] == "ethereum"]


def series(op):
    xs, ys = [], []
    for s in samples:
        price = (float(s["base_fee_median_gwei"]) + float(s["tip_median_gwei"])) * 1e-9
        fee = gas[op] * price + int(s[f"l1fee_wei_{op}"]) / 1e18
        xs.append(datetime.strptime(s["sample_utc"], "%Y-%m-%d %H:%M:%S"))
        ys.append(fee * eth[s["sample_utc"][:10]])
    return xs, ys


fig, ax = plt.subplots(figsize=(6.5, 2.8))
for op, col, lab in [("joinDAO", ORANGE, "join (314,637 gas)"), ("vote", BLUE, "vote (80,547 gas)")]:
    x, y = series(op)
    ax.plot(x, y, color=col, lw=0.8, alpha=0.9, label=lab)
ax.axhline(st.median(l1_votes), color=GREY, ls="--", lw=0.9)
ax.text(datetime(2024, 4, 10), st.median(l1_votes) * 1.35, f"median L1 vote in our 2024-25 sample (\\${st.median(l1_votes):.2f})",
        fontsize=7.5, color=GREY)
ax.axhline(0.01, color=GREY, ls=":", lw=0.8)
ax.text(datetime(2026, 11, 1), 0.0118, "1 cent", fontsize=7.5, color=GREY)
ax.axvline(datetime(2026, 6, 22), color="black", lw=0.7)
ax.text(datetime(2026, 6, 29), 1.5, "live run\n22 Jun 2026", fontsize=7.5, va="top")
ax.set_yscale("log")
ax.set_ylabel("Fee at the typical price (USD, log)")
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", alpha=0.25, linewidth=0.5)
ax.legend(loc="upper right", frameon=False)
plt.tight_layout()
print("wrote", save_figure(fig, "figure5_fee_history.png"))
