#!/usr/bin/env python3
"""Figure: what a PnR vote and a PnR admission would have cost on Base at each
sampled moment from Dencun (March 2024) to November 2026.

Reads data/base_fees/base_fee_samples.csv (base_fee_history.py) and the gas of
the representative live transactions. Each point is the typical price of a
1,024-block window (median base fee plus median priority fee) times the gas of
the operation, plus the L1 data fee of the same transaction at that block,
priced at the day's ETH close. Reference lines are named in the legend,
not labelled inside the plot.
"""
import statistics as st
from datetime import datetime

import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter

from figstyle import plt, INK, GREY, L1, BASE_DARK, BASE_LIGHT, WIDTH
from common import DATA, load_daily_prices, read_csv, save_figure

eth = load_daily_prices("ETH")
live = read_csv(DATA / "base_live" / "v2_transactions_enriched.csv")   # the live run of the deployed contract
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


fig, ax = plt.subplots(figsize=(WIDTH, 2.8))
for op, col in [("joinDAO", BASE_LIGHT), ("vote", BASE_DARK)]:
    x, y = series(op)
    name = "Join" if op == "joinDAO" else "Vote"
    ax.plot(x, y, color=col, lw=0.8, label=f"{name} ({gas[op]:,} gas)")
m = st.median(l1_votes)
ax.axhline(m, color=L1, ls=(0, (5, 3)), lw=0.8, label=f"Median Ethereum mainnet vote (\\${m:.2f})")
ax.axhline(0.01, color=GREY, ls=(0, (1, 2)), lw=0.8, label="One cent")
# The live run itself: the median typical fee of its votes and admissions,
# all sent on 10 December 2026, at the typical price of their own blocks.
for op, col in [("joinDAO", BASE_LIGHT), ("vote", BASE_DARK)]:
    fees = sorted(float(r["typical_fee_usd"]) for r in live if r["operation"] == op and r["typical_fee_usd"])
    ax.scatter([datetime(2026, 12, 10, 12)], [st.median(fees)], s=26, color=col, edgecolors=INK,
               linewidths=0.6, zorder=4)
ax.scatter([], [], s=26, color="white", edgecolors=INK, linewidths=0.6,
           label="Live run, 10 December 2026 (median)")
ax.set_yscale("log")
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
ax.set_ylabel("Fee at the typical price (USD)")
ax.set_xlim(datetime(2024, 3, 1), datetime(2027, 1, 10))
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
ax.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=[4, 10]))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3, handlelength=2.2, columnspacing=1.6)
print("wrote", save_figure(fig, "fig4_fee_history.png"))
print("median L1 vote", m, "gas", gas["joinDAO"], gas["vote"])
