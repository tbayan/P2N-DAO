#!/usr/bin/env python3
"""Figure 5 of the paper: how the gas of PnR DAO operations behaves as the DAO grows.

Reads data/scalability/scalability_gas.csv (the Foundry harness in scalability/).
Panel (a): gas of each operation at 10 to 1,000 members; none grows with
membership. Panel (b): one batched punishment call against the same
punishments sent as separate transactions. Every value includes the 21,000 gas
intrinsic cost of a transaction. Operation names are written at the right end
of their lines, outside the plot area, in the same words as Figure 3.
"""
import collections
import csv
import math

from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, NullFormatter

from figstyle import plt, INK, GREY, PNR, WIDTH, panel_label
from common import DATA, save_figure

INTRINSIC = 21_000
LABELS = {"attest": "Verify an identity", "joinDAO": "Join the DAO",
          "createDeal": "Create a deal", "markDelivered": "Declare delivery",
          "confirmDeal": "Confirm a deal", "initiateDealDispute": "Initiate a dispute",
          "createProposal": "Create a proposal", "vote": "Cast a vote",
          "executeProposal_penalty": "Execute a penalty",
          "executeProposal_removal": "Remove a member",
          "executeProposal_removal_reveal": "Remove with disclosure",
          "submitOpening": "Submit an opening"}

rows = list(csv.DictReader(open(DATA / "scalability" / "scalability_gas.csv")))
size = collections.defaultdict(dict)
for r in rows:
    if r["experiment"] != "size":
        continue
    n, g = int(r["dao_size"]), int(r["gas"]) + INTRINSIC
    if r["operation"] in LABELS:
        size[r["operation"]][n] = g
sizes = sorted(size["vote"])
batch = collections.defaultdict(dict)
for r in rows:
    if r["experiment"].startswith("batch_"):
        batch[r["experiment"]][int(r["param"])] = int(r["gas"]) + INTRINSIC
bs = sorted(batch["batch_penalty"])

fig = plt.figure(figsize=(WIDTH, 2.9))
axA = fig.add_axes([0.085, 0.16, 0.31, 0.77])
axB = fig.add_axes([0.71, 0.16, 0.285, 0.77])
plain = FuncFormatter(lambda v, _: f"{v:,.0f}")

# ---------------------------------------------------------------- panel (a)
for op in LABELS:
    axA.plot(sizes, [size[op][n] for n in sizes], color=GREY, lw=0.8,
             marker="o", ms=2.2, zorder=2)
axA.set_xscale("log")
axA.set_yscale("log")
axA.set_xlim(8, 1250)
axA.set_ylim(3e4, 5e5)
axA.set_xticks([10, 100, 1000])
axA.xaxis.set_major_formatter(plain)
axA.xaxis.set_minor_formatter(NullFormatter())
axA.set_yticks([50_000, 100_000, 200_000, 400_000])
axA.yaxis.set_major_formatter(plain)
axA.yaxis.set_minor_formatter(NullFormatter())
axA.set_xlabel("DAO members, $n$")
axA.set_ylabel("Gas per transaction")

# Names at the right end of each line, in the order of the lines. Labels that
# would overlap are stacked one text height apart around their mean position,
# so no two leaders cross; a thin grey rule joins each name to its line.
ends = sorted([(size[op][sizes[-1]], LABELS[op]) for op in LABELS])
y0, y1 = (math.log10(v) for v in axA.get_ylim())
gap = (y1 - y0) * 9.4 / (0.77 * 2.9 * 72)       # one 8.5 pt line, in log10 units
groups = [[math.log10(v)] for v, _ in ends]     # each group: original positions
def layout(g):
    mid = sum(g) / len(g)
    return [mid + (i - (len(g) - 1) / 2) * gap for i in range(len(g))]
merged = True
while merged:
    merged = False
    for i in range(len(groups) - 1):
        if layout(groups[i + 1])[0] - layout(groups[i])[-1] < gap - 1e-12:
            groups[i:i + 2] = [groups[i] + groups[i + 1]]
            merged = True
            break
placed = [y for g in groups for y in layout(g)]
for (v, lab), ly in zip(ends, placed):
    axA.annotate(lab, xy=(sizes[-1], v), xycoords="data",
                 xytext=(1700, 10 ** ly), textcoords="data", annotation_clip=False,
                 ha="left", va="center", fontsize=8.5, color=INK,
                 arrowprops=dict(arrowstyle="-", lw=0.4, color=GREY, shrinkA=1.5, shrinkB=2.5))
panel_label(axA, "a")

# ---------------------------------------------------------------- panel (b)
for key, colour in (("batch_penalty", INK), ("batch_restriction", PNR)):
    axB.plot(bs, [batch[key][b] for b in bs], color=colour, lw=1.0, marker="o", ms=2.6, zorder=3)
    axB.plot(bs, [b * batch[key][1] for b in bs], color=colour, lw=0.8, ls=(0, (4, 2.5)), zorder=2)
axB.set_xscale("log")
axB.set_yscale("log")
axB.set_xlim(0.85, 118)
axB.set_ylim(2.5e4, 2e8)                 # headroom so the legend clears the lines
axB.set_yticks([1e5, 1e6, 1e7])
axB.set_xticks(bs)
axB.xaxis.set_major_formatter(plain)
axB.xaxis.set_minor_formatter(NullFormatter())
axB.yaxis.set_major_formatter(plain)
axB.set_xlabel("Members punished, $b$")
axB.set_ylabel("Gas", labelpad=2)
axB.legend(handles=[Line2D([], [], color=INK, lw=1.0, label="Reputation penalty"),
                    Line2D([], [], color=PNR, lw=1.0, label="Interaction restriction"),
                    Line2D([], [], color=GREY, lw=1.0, label="One batched transaction"),
                    Line2D([], [], color=GREY, lw=0.8, ls=(0, (4, 2.5)), label="$b$ separate transactions")],
           loc="upper left", handlelength=2.2, borderaxespad=0.2, labelspacing=0.3)
panel_label(axB, "b")

print("wrote", save_figure(fig, "fig5_scalability.png"))
for key in ("batch_penalty", "batch_restriction"):
    one, sep = batch[key][100], 100 * batch[key][1]
    print(key, "b=100 batched", one, "separate", sep, f"saving {100 * (1 - one / sep):.1f}%")
for op in LABELS:
    print(op, size[op][10], size[op][1000])
