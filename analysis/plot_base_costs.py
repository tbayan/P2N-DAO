#!/usr/bin/env python3
"""Figure 3 of the paper: gas used by every PnR DAO transaction on Base mainnet.

Reads data/base_live/base_live_transactions_enriched.csv (written by
base_live_costs.py). Each dot is one transaction; the thin line spans the
values of one operation. Gas depends on the storage state the call meets (a
first write to a slot costs more than an update), so the figure shows every
value rather than a mean. Fees are given in Table 8 of the paper, not here.
"""
import statistics as st

from matplotlib.ticker import FuncFormatter

from figstyle import plt, GREY, PNR, WIDTH
from common import DATA, read_csv, save_figure

LABEL = {"simulateDKYC": "Verify an identity (DKYC)", "vote": "Cast a vote",
         "batchPunishMembers/1": "Batch punishment, one member",
         "batchPunishMembers/2": "Batch punishment, two members",
         "initiateDealDispute": "Initiate a dispute", "completeDeal": "Complete a deal",
         "createProposal": "Create a proposal", "createPrivateDeal": "Create a deal",
         "joinDAO": "Join the DAO"}


def key(r):
    """The two batch calls differ in the number of members punished; the
    calldata of the two-member call is one 32-byte word longer."""
    if r["operation"] != "batchPunishMembers":
        return r["operation"]
    return "batchPunishMembers/1" if int(r["calldata_bytes"]) < 250 else "batchPunishMembers/2"


rows = read_csv(DATA / "base_live" / "base_live_transactions_enriched.csv")
ops = {}
for r in rows:
    ops.setdefault(key(r), []).append(int(r["gas_used"]))
order = sorted(ops, key=lambda o: st.median(ops[o]))

fig, ax = plt.subplots(figsize=(WIDTH, 2.6))
for i, op in enumerate(order):
    g = sorted(ops[op])
    if len(g) > 1:
        ax.plot([g[0], g[-1]], [i, i], color=GREY, lw=0.8, zorder=1)
    ax.scatter(g, [i] * len(g), s=14, color=PNR, linewidths=0, zorder=2)
ax.set_yticks(range(len(order)), [LABEL.get(o, o) for o in order])
ax.set_ylim(-0.6, len(order) - 0.4)
ax.set_xlim(0, 400_000)
ax.set_xticks(range(0, 400_001, 50_000))
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax.set_xlabel("Gas used per transaction")
print("wrote", save_figure(fig, "figure4_measured_gas.png"))
