#!/usr/bin/env python3
"""Figure 4 of the paper: what a vote and an admission would have cost on each
day of 2026 up to 11 December, on Base Mainnet and on Ethereum Mainnet.

Reads data/base_fees/base_fee_samples.csv (base_fee_history.py) and the gas of
the live transactions. On Base a point is the typical price of a 1,024-block
window (median base fee plus median priority fee) times the gas of the operation,
plus the L1 data fee of the same transaction at that block. On Ethereum it is the
same gas at Ethereum's base fee of the same moment, without a priority fee and
therefore a lower bound. Both are priced at the day's ETH close.
"""
import statistics as st
from datetime import datetime

import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter, NullFormatter

from common import DATA, load_daily_prices, read_csv
from figstyle import BLACK, BLUE, DARK_GREEN, GREEN, GREY, WIDTH, plt, save

eth = load_daily_prices()
live = read_csv(DATA / "base_live" / "v2_transactions_enriched.csv")
gas = {}
for r in live:
    gas.setdefault(r["operation"], []).append(int(r["gas_used"]))
gas = {op: sorted(g)[(len(g) - 1) // 2] for op, g in gas.items()}
samples = sorted(read_csv(DATA / "base_fees" / "base_fee_samples.csv"), key=lambda r: r["sample_utc"])
when = [datetime.strptime(s["sample_utc"], "%Y-%m-%d %H:%M:%S") for s in samples]
usd = [eth[s["sample_utc"][:10]] for s in samples]


def on_base(op):
    """Fee of one operation on Base in USD, at every sample."""
    return [(gas[op] * (float(s["base_fee_median_gwei"]) + float(s["tip_median_gwei"])) * 1e-9
             + int(s[f"l1fee_wei_{op}"]) / 1e18) * p for s, p in zip(samples, usd)]


ethereum = [gas["vote"] * float(s["ethereum_base_fee_gwei"]) * 1e-9 * p for s, p in zip(samples, usd)]
join, vote = on_base("joinDAO"), on_base("vote")

fig = plt.figure(figsize=(WIDTH, 3.45))
ax = fig.add_axes([0.085, 0.235, 0.905, 0.75])
ax.plot(when, ethereum, color=BLUE, lw=0.9, zorder=2, label="Vote on Ethereum Mainnet")
ax.plot(when, join, color=GREEN, lw=1.0, zorder=3, label="Join on Base Mainnet")
ax.plot(when, vote, color=DARK_GREEN, lw=1.0, zorder=4, label="Vote on Base Mainnet")
ax.axhline(0.01, color=GREY, ls=(0, (1, 2)), lw=0.9, zorder=1, label="One cent")
for op, colour in (("joinDAO", GREEN), ("vote", DARK_GREEN)):     # the live run, 10 December
    m = st.median(float(r["typical_fee_usd"]) for r in live if r["operation"] == op)
    ax.plot([datetime(2026, 12, 10, 15)], [m], ls="none", marker="o", ms=5.5, mfc=colour, mec=BLACK, mew=0.8, zorder=6)
ax.plot([], [], ls="none", marker="o", ms=5.5, mfc="white", mec=BLACK, mew=0.8, label="Live run, 10 December")
ax.set_yscale("log")
ax.set_ylim(2e-4, 2)
ax.set_yticks([0.001, 0.01, 0.1, 1])
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
ax.yaxis.set_minor_formatter(NullFormatter())
ax.set_ylabel("Fee per transaction (USD)")
ax.set_xlim(datetime(2025, 12, 28), datetime(2026, 12, 18))
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 3, 5, 7, 9, 11]))
ax.xaxis.set_minor_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.set_xlabel("Date (2026)")
h, l = ax.get_legend_handles_labels()
order = [0, 3, 2, 4, 1]                                           # column by column
ax.legend([h[i] for i in order], [l[i] for i in order], loc="upper center", bbox_to_anchor=(0.47, -0.155), ncol=3,
          handlelength=2.4, columnspacing=2.2, labelspacing=0.4)
save(fig, "Fig4")

ratio = [a / b for a, b in zip(ethereum, vote)]
for name, y in (("vote, Ethereum", ethereum), ("join, Base", join), ("vote, Base", vote)):
    print(f"{name:15} median {st.median(y):.5f}  min {min(y):.5f}  max {max(y):.5f} on {when[y.index(max(y))]:%d %b}")
print(f"{len(samples)} days; Ethereum / Base for a vote: median {st.median(ratio):.1f}, lowest {min(ratio):.1f}")
