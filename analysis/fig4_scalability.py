#!/usr/bin/env python3
"""Figure 4 of the paper: gas of the DAO's operations as the DAO grows.

Reads data/scalability/scalability_gas.csv (the Foundry harness in scalability/).
Panel (a): twelve operations in DAOs of 10 to 1,000 members; a symbol is a
measurement and a horizontal line the mean of an operation. Panel (b): one
punishment call for b members, with its least-squares line, against b separate
transactions. Every value is the gas of a whole transaction, as in a receipt.
"""
import csv
import statistics as st

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, NullFormatter

from common import DATA
from figstyle import BLACK, BLUE, GREY, PURPLE, VERMILLION, WIDTH, plt, save

GROUPS = {"Admission": ("o", BLUE, {"attest": "Verify an identity", "joinDAO": "Join the DAO"}),
          "Governance": ("s", VERMILLION, {"createProposal": "Create a proposal", "vote": "Cast a vote",
                                           "executeProposal_penalty": "Execute a penalty",
                                           "executeProposal_removal": "Remove a member",
                                           "executeProposal_removal_reveal": "Remove with disclosure"}),
          "Disclosure": ("D", BLACK, {"submitOpening": "Submit an opening"}),
          "Deals": ("^", PURPLE, {"createDeal": "Create a deal", "markDelivered": "Declare delivery",
                                  "confirmDeal": "Confirm a deal", "initiateDealDispute": "Initiate a dispute"})}
rows = list(csv.DictReader(open(DATA / "scalability" / "scalability_gas.csv")))
size = {}
for r in rows:
    if r["experiment"] == "size":
        size.setdefault(r["operation"], {})[int(r["dao_size"])] = int(r["gas"]) / 1000

H, HEIGHT = 3.35, 0.76                                            # figure height; height of the axes
fig = plt.figure(figsize=(WIDTH, H))
a = fig.add_axes([0.075, 0.145, 0.33, HEIGHT])
b = fig.add_axes([0.705, 0.145, 0.28, HEIGHT])
plain = FuncFormatter(lambda v, _: f"{v:,.0f}")

# ---------------------------------------------------------------- panel (a)
a.set(xscale="log", yscale="log", xlim=(8, 1300), ylim=(40, 450))
ends = []
for marker, colour, ops in GROUPS.values():
    for op, name in ops.items():
        n = sorted(size[op])
        y = [size[op][k] for k in n]
        a.plot([n[0], n[-1]], [st.mean(y)] * 2, color=colour, lw=1.0, zorder=1)
        # Two operations nearly coincide: the small diamond leaves the circle behind it visible.
        a.scatter(n, y, marker=marker, s={"attest": 44, "submitOpening": 9}.get(op, 20), facecolors="white",
                  edgecolors=colour, linewidths=1.0, zorder={"attest": 1.8, "submitOpening": 3}.get(op, 2))
        ends.append((y[-1], name))
ends.sort()
# Names at the right end of the lines, stacked one text height apart where they would overlap.
lo, hi = np.log10(a.get_ylim())
gap = (hi - lo) * 11.0 / (HEIGHT * H * 72)
groups = [[np.log10(v)] for v, _ in ends]
place = lambda g: [sum(g) / len(g) + (i - (len(g) - 1) / 2) * gap for i in range(len(g))]
merged = True
while merged:
    merged = False
    for i in range(len(groups) - 1):
        if place(groups[i + 1])[0] - place(groups[i])[-1] < gap - 1e-12:
            groups[i:i + 2] = [groups[i] + groups[i + 1]]
            merged = True
            break
for (v, name), y in zip(ends, [y for g in groups for y in place(g)]):
    a.annotate(name, xy=(1000, v), xytext=(1750, 10 ** y), annotation_clip=False, ha="left", va="center", fontsize=8.7,
               arrowprops=dict(arrowstyle="-", lw=0.5, color=GREY, shrinkA=1.5, shrinkB=4))
a.set_xticks([10, 100, 1000])
a.set_yticks([50, 100, 200, 400])
for axis in (a.xaxis, a.yaxis):
    axis.set_major_formatter(plain)
    axis.set_minor_formatter(NullFormatter())
a.set_xlabel("DAO size, $n$ (members)")
a.set_ylabel("Gas per transaction (10$^3$ gas)")
a.legend(handles=[Line2D([], [], ls="none", marker=m, ms=4.8, mfc="white", mec=c, mew=1.0, label=g)
                  for g, (m, c, _) in GROUPS.items()],
         loc="lower left", bbox_to_anchor=(-0.02, 0.985), ncol=4, handletextpad=0.1, columnspacing=0.7, borderaxespad=0.1)

# ---------------------------------------------------------------- panel (b)
b.set(xscale="log", yscale="log", xlim=(0.85, 125), ylim=(0.02, 60))
xs = np.geomspace(1, 100, 100)
handles = []
for key, colour, marker, name in (("batch_restriction", VERMILLION, "s", "Restriction of dealings"),
                                  ("batch_penalty", BLUE, "o", "Reputation penalty")):
    d = {int(r["param"]): int(r["gas"]) for r in rows if r["experiment"] == key}
    n = np.array(sorted(d))
    y = np.array([d[k] for k in n])
    slope, start = np.polyfit(n, y, 1)
    res = y - (start + slope * n)
    print(f"{name}: {start:,.0f} + {slope:,.0f} b gas, R2 {1 - (res ** 2).sum() / ((y - y.mean()) ** 2).sum():.8f}, "
          f"largest residual {abs(res).max():.0f} gas; 100 members in one call save {100 * (1 - d[100] / (100 * d[1])):.1f}%")
    b.plot(xs, (start + slope * xs) / 1e6, color=colour, lw=1.1, zorder=2)
    b.plot(xs, xs * d[1] / 1e6, color=colour, lw=1.0, ls=(0, (4, 2.5)), zorder=1)
    b.scatter(n, y / 1e6, marker=marker, s=22, facecolors="white", edgecolors=colour, linewidths=1.0, zorder=3)
    handles.append(Line2D([], [], color=colour, lw=1.1, marker=marker, ms=4.6, mfc="white", mew=1.0, label=name))
handles.append(Line2D([], [], color=BLACK, lw=1.0, ls=(0, (4, 2.5)), label="$b$ separate transactions"))
b.set_xticks([1, 10, 100])
b.set_yticks([0.1, 1, 10])
b.xaxis.set_major_formatter(plain)
b.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
b.yaxis.set_minor_formatter(NullFormatter())
b.set_xlabel("Members punished, $b$")
b.set_ylabel("Total gas (10$^6$ gas)")
b.legend(handles=handles, loc="upper left", labelspacing=0.35, handlelength=2.2, borderaxespad=0.1)
for ax, label, dx in ((a, "(a)", -0.20), (b, "(b)", -0.22)):
    ax.text(dx, 1.06, label, transform=ax.transAxes, fontsize=10, ha="left", va="bottom")
save(fig, "Fig4")
