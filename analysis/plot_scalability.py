#!/usr/bin/env python3
"""Figure 5 of the paper: how the gas of PnR DAO operations behaves as the DAO grows.

Reads data/scalability/scalability_gas.csv (the Foundry harness in scalability/).
Panel (a): gas of each operation at 10 to 1,000 members; seven operations do
not depend on membership, member removal does (worst case: the removed member
is last in the list). Panel (b): one batched punishment call against the same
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
LABELS = {"simulateDKYC": "Verify an identity", "vote": "Cast a vote",
          "initiateDealDispute": "Initiate a dispute", "completeDeal": "Complete a deal",
          "createProposal": "Create a proposal", "joinDAO": "Join the DAO",
          "createPrivateDeal": "Create a deal"}

rows = list(csv.DictReader(open(DATA / "scalability" / "scalability_gas.csv")))
size = collections.defaultdict(dict)
for r in rows:
    if r["experiment"] != "size":
        continue
    n, g = int(r["dao_size"]), int(r["gas"]) + INTRINSIC
    if r["operation"] == "executeProposal_removal" and int(r["param"]) != 3:
        size["removal"][n] = g          # worst case: target at the list tail
    elif r["operation"] in LABELS:
        size[r["operation"]][n] = g
sizes = sorted(size["vote"])
batch = collections.defaultdict(dict)
for r in rows:
    if r["experiment"].startswith("batch_"):
        batch[r["experiment"]][int(r["param"])] = int(r["gas"]) + INTRINSIC
bs = sorted(batch["batch_penalty"])

fig = plt.figure(figsize=(WIDTH, 2.6))
axA = fig.add_axes([0.075, 0.17, 0.33, 0.76])
axB = fig.add_axes([0.70, 0.17, 0.295, 0.76])
plain = FuncFormatter(lambda v, _: f"{v:,.0f}")

# ---------------------------------------------------------------- panel (a)
for op in LABELS:
    axA.plot(sizes, [size[op][n] for n in sizes], color=GREY, lw=0.8,
             marker="o", ms=2.2, zorder=2)
axA.plot(sizes, [size["removal"][n] for n in sizes], color=PNR, lw=1.0,
         marker="o", ms=2.6, zorder=3)
axA.set_xscale("log")
axA.set_yscale("log")
axA.set_xlim(8, 1250)
axA.set_ylim(3e4, 4e6)
axA.set_xticks([10, 100, 1000])
axA.xaxis.set_major_formatter(plain)
axA.xaxis.set_minor_formatter(NullFormatter())
axA.yaxis.set_major_formatter(plain)
axA.set_xlabel("DAO members, $n$")
axA.set_ylabel("Gas per transaction")

# Names at the right end of each line. Lines closer than one text height are
# moved apart and joined to their line by a short thin rule.
ends = sorted([(size[op][sizes[-1]], LABELS[op]) for op in LABELS]
              + [(size["removal"][sizes[-1]], "Remove a member")])
y0, y1 = (math.log10(v) for v in axA.get_ylim())
gap = (y1 - y0) * 8.6 / (0.76 * 2.6 * 72)       # one 8 pt line, in log10 units
placed = []
for v, _ in ends:
    ly = math.log10(v)
    placed.append(max(ly, placed[-1] + gap) if placed else ly)
shift = max(0.0, placed[-1] - math.log10(ends[-1][0]))   # keep the top label level with its line
placed = [p - shift * (i + 1) / len(placed) for i, p in enumerate(placed)]
for (v, lab), ly in zip(ends, placed):
    colour = PNR if lab.startswith("Remove") else INK
    axA.annotate(lab, xy=(sizes[-1], v), xycoords="data",
                 xytext=(1800, 10 ** ly), textcoords="data", annotation_clip=False,
                 ha="left", va="center", fontsize=7.5, color=colour,
                 arrowprops=dict(arrowstyle="-", lw=0.4, color=GREY, shrinkA=1, shrinkB=2))
panel_label(axA, "a")

# ---------------------------------------------------------------- panel (b)
for key, colour in (("batch_penalty", INK), ("batch_restriction", PNR)):
    axB.plot(bs, [batch[key][b] for b in bs], color=colour, lw=1.0, marker="o", ms=2.6, zorder=3)
    axB.plot(bs, [b * batch[key][1] for b in bs], color=colour, lw=0.8, ls=(0, (4, 2.5)), zorder=2)
axB.set_xscale("log")
axB.set_yscale("log")
axB.set_xlim(0.85, 118)
axB.set_ylim(2.5e4, 3e7)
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

print("wrote", save_figure(fig, "figure6_scalability.png"))
for key in ("batch_penalty", "batch_restriction"):
    one, sep = batch[key][100], 100 * batch[key][1]
    print(key, "b=100 batched", one, "separate", sep, f"saving {100 * (1 - one / sep):.1f}%")
for op in LABELS:
    print(op, size[op][10], size[op][1000])
