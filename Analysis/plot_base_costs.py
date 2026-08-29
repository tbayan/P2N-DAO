#!/usr/bin/env python3
"""Plot the measured per-operation cost of the PnR DAO contracts on Base mainnet.
Reads the summary produced by base_live_costs.py and writes the paper figure.
"""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['Times New Roman', 'DejaVu Serif'],
    'mathtext.fontset': 'stix',
    'font.size': 12,
    'axes.labelsize': 12,
    'xtick.labelsize': 11,
    'ytick.labelsize': 11,
    'axes.linewidth': 0.9,
    'savefig.dpi': 400,
    'savefig.bbox': 'tight',
})

ETH_BLUE = '#1f4e79'
ARB_GOLD = '#e69f00'

HERE = os.path.dirname(__file__)
CSV_IN = os.path.join(HERE, "..", "On-Chain Data", "base_live_cost_summary.csv")
OUT = os.path.join(HERE, "..", "paper", "figure4_measured_gas.png")

ops, gas, usd = [], [], []
with open(CSV_IN) as f:
    for r in csv.DictReader(f):
        ops.append(r["operation"])
        gas.append(int(r["mean_gas"]))
        usd.append(float(r["mean_fee_usd"]))

# sort by gas ascending
order = sorted(range(len(ops)), key=lambda i: gas[i])
ops = [ops[i] for i in order]
gas = [gas[i] for i in order]
usd = [usd[i] for i in order]

# highlight the two heaviest operations in gold, rest deep blue
bar_colors = [ARB_GOLD if g >= sorted(gas)[-2] else ETH_BLUE for g in gas]

fig, ax = plt.subplots(figsize=(8, 4.6))
bars = ax.barh(ops, gas, color=bar_colors)
ax.set_xlabel("Gas used (mean over executed transactions)")
ax.set_xlim(0, max(gas) * 1.22)
for b, g, u in zip(bars, gas, usd):
    ax.text(b.get_width() + max(gas) * 0.012, b.get_y() + b.get_height() / 2,
            f"{g:,} gas  (\\${u:.4f})", va="center", fontsize=10)
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.set_axisbelow(True)
ax.grid(axis="x", alpha=0.3, linewidth=0.6)
plt.tight_layout()
plt.savefig(OUT)
print("wrote", OUT)
