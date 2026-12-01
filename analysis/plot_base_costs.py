#!/usr/bin/env python3
"""Figure: gas and fee of every PnR DAO transaction executed on Base mainnet.

Reads data/base_live/base_live_transactions_enriched.csv (written by
base_live_costs.py). Each dot is one transaction. Gas depends on the storage
state the call meets (a first write to a slot costs more than an update), so
the figure shows every value rather than a mean. The annotation gives the fee
actually paid and the fee at the block's typical price, both in USD.
"""
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from common import DATA, read_csv, save_figure

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Nimbus Roman", "Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 9, "axes.labelsize": 9.5,
    "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "axes.linewidth": 0.8,
    "savefig.dpi": 600, "savefig.bbox": "tight",
})
BLUE, ORANGE = "#0072B2", "#E69F00"
LABEL = {"simulateDKYC": "Verify identity (DKYC)", "vote": "Cast a vote",
         "batchPunishMembers": "Batch punishment", "initiateDealDispute": "Initiate a dispute",
         "completeDeal": "Complete a deal", "createProposal": "Create a proposal",
         "createPrivateDeal": "Create a deal", "joinDAO": "Join (mint soulbound token)"}

rows = read_csv(DATA / "base_live" / "base_live_transactions_enriched.csv")
ops = {}
for r in rows:
    ops.setdefault(r["operation"], []).append(r)
order = sorted(ops, key=lambda o: st.median(int(r["gas_used"]) for r in ops[o]))

fig, ax = plt.subplots(figsize=(6.5, 2.9))
xmax = max(int(r["gas_used"]) for r in rows)
for i, op in enumerate(order):
    g = sorted(int(r["gas_used"]) for r in ops[op])
    paid = [float(r["paid_fee_usd"]) for r in ops[op]]
    typ = st.median(float(r["typical_fee_usd"]) for r in ops[op])
    ax.plot([g[0], g[-1]], [i, i], color=BLUE, lw=1.2, alpha=0.6)
    ax.scatter(g, [i] * len(g), s=22, color=BLUE, zorder=3, edgecolors="white", linewidths=0.5)
    paid_txt = f"\\${min(paid):.4f}" if len(paid) == 1 else f"\\${min(paid):.4f}\u2013{max(paid):.4f}"
    ax.text(xmax * 1.04, i, f"n={len(g)}   paid {paid_txt}   typical \\${typ:.4f}", va="center", fontsize=7.4)
ax.set_yticks(range(len(order)), [LABEL.get(o, o) for o in order])
ax.set_xlim(0, xmax * 1.75)
ax.set_xlabel("Gas used per transaction (each dot is one transaction on Base mainnet)")
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1000:.0f}k" if v else "0"))
ax.set_xticks([0, 100_000, 200_000, 300_000, 400_000])
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="x", alpha=0.3, linewidth=0.6)
ax.set_axisbelow(True)
plt.tight_layout()
print("wrote", save_figure(fig, "figure4_measured_gas.png"))
