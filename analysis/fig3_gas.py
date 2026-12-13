#!/usr/bin/env python3
"""Figure 3 of the paper: gas of every live transaction on Base Mainnet.

Circles: the 37 transactions of the DAO. Squares: the 14 transactions of the
standard governor, run by the same accounts. Both files are written by
base_live_costs.py. A line joins the lowest and the highest value of one
operation. Gas depends on the storage state a call meets (a first write to a
slot costs more than an update), so every value is shown and not a mean.
"""
import statistics as st

from matplotlib.lines import Line2D

from common import DATA, read_csv
from figstyle import BLUE, VERMILLION, WIDTH, plt, save

ROW = {"attest": "Verify an identity", "joinDAO": "Join the DAO", "createDeal": "Create a deal",
       "markDelivered": "Declare delivery", "confirmDeal": "Confirm a deal", "claimPayment": "Claim payment after silence",
       "refundExpired": "Refund after the deadline", "initiateDealDispute": "Initiate a dispute",
       "proposeDisputeResolution": "Propose a dispute resolution", "createProposal": "Create a proposal",
       "vote": "Cast a vote", "executeProposal": "Execute a proposal", "submitOpening": "Submit an opening",
       "batchPunishMembers": "Batch punishment, one member",
       # standard governor
       "safeMint": "Mint a membership token", "delegate": "Delegate the vote to oneself",
       "propose": "Create a proposal", "castVote": "Cast a vote", "execute": "Execute a proposal"}


def by_row(name):
    """Gas values (in thousands) of one run, grouped by the row they belong to."""
    out = {}
    for r in read_csv(DATA / "base_live" / name):
        out.setdefault(ROW[r["operation"]], []).append(int(r["gas_used"]) / 1000)
    return out


dao, gov = by_row("v2_transactions_enriched.csv"), by_row("governor_transactions_enriched.csv")
assert sum(map(len, dao.values())) == 37 and sum(map(len, gov.values())) == 14
rows = sorted(set(dao) | set(gov), key=lambda o: st.median(dao.get(o) or gov[o]))

fig = plt.figure(figsize=(WIDTH, 3.75))
ax = fig.add_axes([0.262, 0.125, 0.728, 0.87])
for i, op in enumerate(rows):
    both = op in dao and op in gov
    for data, dy, colour, marker, kw in ((dao, 0.18, BLUE, "o", dict(facecolors=BLUE, linewidths=0, s=28)),
                                         (gov, -0.18, VERMILLION, "s", dict(facecolors="white", linewidths=1.1, s=22))):
        g, y = sorted(data.get(op, [])), i + (dy if both else 0)
        if len(g) > 1:
            ax.plot([g[0], g[-1]], [y, y], color=colour, lw=1.0, zorder=1)
        ax.scatter(g, [y] * len(g), marker=marker, edgecolors=colour, zorder=2, **kw)
ax.set_yticks(range(len(rows)), rows)
ax.tick_params(axis="y", length=0)
ax.set_ylim(-0.6, len(rows) - 0.4)
ax.set_xlim(0, 360)
ax.set_xticks([0, 100, 200, 300])
ax.set_xticks(range(0, 351, 50), minor=True)
ax.set_xlabel("Gas used per transaction (10$^3$ gas)")
ax.legend(handles=[Line2D([], [], ls="none", marker="o", ms=5.3, color=BLUE, label="P2N-DAO (37 transactions)"),
                   Line2D([], [], ls="none", marker="s", ms=4.7, mfc="white", mec=VERMILLION, mew=1.1,
                          label="Standard governor (14 transactions)")],
          loc="lower right", handletextpad=0.4, labelspacing=0.6, bbox_to_anchor=(1.0, 0.05))
save(fig, "Fig3")
