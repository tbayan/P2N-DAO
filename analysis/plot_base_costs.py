#!/usr/bin/env python3
"""Figure 3 of the paper: gas used by every PnR DAO transaction on Base mainnet.

Reads data/base_live/v2_transactions_enriched.csv (the live run of the deployed
contract) and data/base_live/base_live_transactions_enriched.csv (the 22
transactions of the earlier deployment), both written by base_live_costs.py.
Each dot is one transaction: filled for the live run, open for the earlier
deployment, on the row of the operation they perform; a thin line spans the
values of one operation. Gas depends on the storage state the call meets (a
first write to a slot costs more than an update), so every value is shown
rather than a mean. Fees are given in a table of the paper, not here.
"""
import statistics as st

import matplotlib.lines as mlines
from matplotlib.ticker import FuncFormatter

from figstyle import plt, GREY, GREY_LIGHT, PNR, PNR_LIGHT, WIDTH
from common import DATA, read_csv, save_figure

# operation name in each contract -> row of the figure
ROW = {"attest": "Verify an identity", "simulateDKYC": "Verify an identity",
       "joinDAO": "Join the DAO",
       "createDeal": "Create a deal", "createPrivateDeal": "Create a deal",
       "markDelivered": "Declare delivery", "confirmDeal": "Confirm a deal",
       "claimPayment": "Claim payment after silence", "refundExpired": "Refund after the deadline",
       "completeDeal": "Complete a deal (seller)",
       "initiateDealDispute": "Initiate a dispute",
       "proposeDisputeResolution": "Propose a dispute resolution",
       "createProposal": "Create a proposal", "vote": "Cast a vote",
       "executeProposal": "Execute a proposal", "submitOpening": "Submit an opening",
       "batchPunishMembers/1": "Batch punishment, one member",
       "batchPunishMembers/2": "Batch punishment, two members"}


def key(r):
    """The batch calls differ in the number of members punished; a two-member
    call carries one more 32-byte word of calldata."""
    if r["operation"] != "batchPunishMembers":
        return ROW.get(r["operation"], r["operation"])
    return ROW["batchPunishMembers/1" if int(r["calldata_bytes"]) < 250 else "batchPunishMembers/2"]


def by_row(path):
    out = {}
    for r in read_csv(path):
        out.setdefault(key(r), []).append(int(r["gas_used"]))
    return out


live = by_row(DATA / "base_live" / "v2_transactions_enriched.csv")
early = by_row(DATA / "base_live" / "base_live_transactions_enriched.csv")
rows = sorted(set(live) | set(early), key=lambda o: st.median(live.get(o) or early[o]))
n_live, n_early = sum(map(len, live.values())), sum(map(len, early.values()))

fig, ax = plt.subplots(figsize=(WIDTH, 0.2 * len(rows) + 0.75))
for i, op in enumerate(rows):
    for gas, dy, line, kw in ((live.get(op), 0.14, PNR_LIGHT, dict(color=PNR, linewidths=0)),
                              (early.get(op), -0.14, GREY_LIGHT,
                               dict(facecolors="white", edgecolors=GREY, linewidths=0.8))):
        if not gas:
            continue
        g = sorted(gas)
        if len(g) > 1:
            ax.plot([g[0], g[-1]], [i + dy] * 2, color=line, lw=1.0, zorder=1)
        ax.scatter(g, [i + dy] * len(g), s=16, zorder=2, **kw)
ax.set_yticks(range(len(rows)), rows)
ax.tick_params(axis="y", length=0)
ax.set_ylim(-0.6, len(rows) - 0.4)
ax.set_xlim(0, 400_000)
ax.set_xticks(range(0, 400_001, 50_000))
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax.set_xlabel("Gas used per transaction")
ax.legend(handles=[
    mlines.Line2D([], [], ls="none", marker="o", ms=4.5, color=PNR,
                  label=f"Deployed contract, December 2026 ({n_live} transactions)"),
    mlines.Line2D([], [], ls="none", marker="o", ms=4.5, mfc="white", mec=GREY, mew=0.8,
                  label=f"Earlier deployment, June 2026 ({n_early} transactions)")],
    loc="lower right", borderaxespad=0.3, handletextpad=0.3)
print("wrote", save_figure(fig, "fig3_measured_gas.png"))
