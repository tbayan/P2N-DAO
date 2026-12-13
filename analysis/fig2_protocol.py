#!/usr/bin/env python3
"""Figure 2 of the paper: the commitment and disclosure protocol as a sequence chart.

One vertical line per party, time from top to bottom. Solid arrows are transactions
on Base Mainnet, dashed arrows are messages off-chain. The numbers are the steps of
Figure 1. The calls and conditions are those of contracts/PnRDAOv2.sol (attest,
joinDAO, createProposal, vote, executeProposal, submitOpening, reportOpeningOverdue).
Coordinates are in mm.
"""
from matplotlib.patches import FancyArrowPatch, Rectangle

from figstyle import BLACK, FILL_BLUE, FILL_ORANGE, VERMILLION, WIDTH, plt, save

W, H = WIDTH * 25.4, 122
fig = plt.figure(figsize=(WIDTH, H / 25.4))
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0, W), ylim=(0, H))
ax.axis("off")
LINES = {"recipients": (17.6, "Recipients", "named in the rules"), "verifier": (56.2, "Verifier", "also the custodian"),
         "participant": (94.8, "Participant", "wallet address $U_i$"), "contract": (133.4, "DAO contract", "on Base Mainnet"),
         "members": (172.0, "Members", "one vote each")}
X = {k: v[0] for k, v in LINES.items()}


def text(x, y, s, size=8.7, **kw):
    """Centred text at (x, y)."""
    ax.text(x, y, s, ha=kw.pop("ha", "center"), va="center", fontsize=size, zorder=5, **kw)


def note(who, y, lines, width, fill="white"):
    """What a party does by itself, as a box on its line. y is the top; returns the bottom."""
    h = 3.7 * len(lines) + 2.2
    ax.add_patch(Rectangle((X[who] - width / 2, y - h), width, h, fc=fill, ec=BLACK, lw=0.8, zorder=3))
    for k, s in enumerate(lines):
        text(X[who], y - 1.1 - 3.7 * (k + 0.5), s)
    return y - h


def message(a, b, y, lines, step=None, off_chain=False):
    """An arrow from a to b at height y with its text above it."""
    x0, x1 = X[a], X[b]
    back = x1 - 2.2 if x1 > x0 else x1 + 2.2
    ax.plot([x0, back], [y, y], color=BLACK, lw=1.0, ls=(0, (4, 2.5)) if off_chain else "-", zorder=4)
    ax.add_patch(FancyArrowPatch((back, y), (x1, y), arrowstyle="-|>,head_length=4.2,head_width=1.9", mutation_scale=1,
                                 lw=1.0, color=BLACK, shrinkA=0, shrinkB=0, zorder=4))
    near = X["participant"] if {a, b} == {"verifier", "contract"} else None      # keep the text off the line it crosses
    cx = (x0 + near) / 2 if near else (x0 + x1) / 2
    for k, s in enumerate(reversed(lines)):
        text(cx, y + 2.4 + 3.7 * k, s, bbox=dict(fc="white", ec="none", pad=0.6))
    if step:
        out = -1 if x1 > x0 else 1
        text(x0 + 4.2 * out, y, f"({step})", 9, color=VERMILLION, bbox=dict(fc="white", ec="none", pad=0.4))


def phase(y, s):
    """A dotted line across the chart with the name of the phase that starts there."""
    ax.plot([0.4, W - 0.4], [y, y], color=BLACK, lw=0.5, ls=(0, (1, 2)), zorder=1)
    text(0.6, y - 3.0, s, 9, ha="left", fontweight="bold", bbox=dict(fc="white", ec="none", pad=0.6))


for x, name, sub in LINES.values():
    ax.plot([x, x], [1, H - 11], color=BLACK, lw=0.6, zorder=0.5)
    ax.add_patch(Rectangle((x - 17.2, H - 11.4), 34.4, 11, fc="white", ec=BLACK, lw=0.9, zorder=3))
    text(x, H - 4.0, name, 9.5, fontweight="bold")
    text(x, H - 8.4, sub, 8.5)

phase(H - 14, "Admission")
message("participant", "verifier", 100, ["identity record $ID_i$"], 1, off_chain=True)
note("verifier", 97.5, ["checks $ID_i$, draws $\\sigma_i$, $r_i$,", "computes $h_i$ and $C_i$"], 37)
message("verifier", "participant", 81.5, ["$C_i$ and the opening"], off_chain=True)
message("verifier", "contract", 74, ["attest$(U_i, C_i)$"], 2)
message("participant", "contract", 66.5, ["joinDAO$(C_i)$"], 3)
note("contract", 64, ["accepts only the attested $C_i$,", "stores it, mints $NFT_{auth}$"], 45, FILL_ORANGE)

phase(51.5, "Disclosure")
message("members", "contract", 42, ["createProposal, vote,", "executeProposal"], 4)
note("contract", 39.5, ["only if the vote has passed:", "removes $U_i$, authorises disclosure"], 51)
message("verifier", "contract", 25.5, ["submitOpening$(U_i, h_i, r_i)$"], 5)
note("contract", 23, ["accepts only if authorised and", "the opening reproduces $C_i$"], 45, FILL_BLUE)
message("verifier", "recipients", 17.5, ["$ID_i$ and $\\sigma_i$"], off_chain=True)
note("recipients", 15, ["check $H(ID_i\\,\\|\\,\\sigma_i) = h_i$"], 34.6)
message("members", "contract", 2.2, ["reportOpeningOverdue,", "after 14 days"], 6)
save(fig, "Fig2")
