#!/usr/bin/env python3
"""Figure 1 of the paper: architecture of the DAO.

Left, the parties that stay off-chain. Right, the contracts on Base Mainnet: the
DAO contract with its four groups of functions and the record it keeps of each
member, and the two token contracts it controls. Below, the Ethereum Mainnet that
Base posts to. Orange arrows follow the identity commitment C_i; the numbers are
the steps of the disclosure protocol (Figure 2). The two fills mark what is specific
to the model: the two tokens and the disclosure. The names in the boxes are
functions of contracts/PnRDAOv2.sol. Coordinates are in inches.
"""
from matplotlib.patches import FancyArrowPatch, Rectangle

from figstyle import BLACK, FILL_BLUE, FILL_ORANGE, VERMILLION, WIDTH, plt, save

H = 3.45
fig = plt.figure(figsize=(WIDTH, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, WIDTH)
ax.set_ylim(0, H)
ax.axis("off")
mid = lambda r: (r[0] + r[1]) / 2


def text(x, y, s, size=9, **kw):
    """Centred text at (x, y)."""
    ax.text(x, y, s, ha=kw.pop("ha", "center"), va="center", fontsize=size, zorder=5, **kw)


def box(x, y, title, lines=(), step=0.158, fill="white"):
    """A box with a bold title and lines of text; x and y are (low, high) pairs."""
    (x0, x1), (y0, y1) = x, y
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fill, ec=BLACK, lw=0.9, zorder=2))
    top = (y0 + y1) / 2 + step * len(lines) / 2
    text((x0 + x1) / 2, top, title, 9.5, fontweight="bold")
    for k, line in enumerate(lines, 1):
        text((x0 + x1) / 2, top - k * step, line, 8.7)


def arrow(*pts, colour=BLACK, ls="-"):
    """A straight or right-angled arrow through the given points."""
    for p, q in zip(pts[:-2], pts[1:-1]):
        ax.plot(*zip(p, q), color=colour, lw=1.0, ls=ls, solid_capstyle="projecting", zorder=1.5)
    ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>,head_length=4.2,head_width=1.9", mutation_scale=1,
                                 lw=1.0, color=colour, shrinkA=0, shrinkB=0, zorder=4))


def number(x, y, n):
    """A step of the disclosure protocol, as in Figure 2."""
    text(x, y, f"({n})", 9, color=VERMILLION)


# ---------------------------------------------------------------- layout
OFF, BASE, DAO = (0.20, 1.98), (2.52, 7.45), (2.63, 5.86)
L, R, TOK = (2.74, 4.18), (4.38, 5.75), (6.02, 7.34)
R1, R2, R3 = (2.30, 2.87), (1.47, 2.04), (0.64, 1.21)
for x, y, ls in ((BASE, (0.45, 3.19), "-"), (DAO, (0.54, 3.11), (0, (4, 2.5)))):
    ax.add_patch(Rectangle((x[0], y[0]), x[1] - x[0], y[1] - y[0], fc="none", ec=BLACK, lw=0.7, ls=ls, zorder=0))
text(mid(OFF), 3.32, "Off-chain", 10)
text(mid(BASE), 3.32, "Base Mainnet (Layer 2)", 10)
text(mid(DAO), 2.99, "DAO contract")
text(mid(TOK), 2.99, "Token contracts")

box(OFF, R1, "DKYC verifier", ["checks the identity $ID_i$,", "computes $h_i$ and $C_i$"])
box(OFF, R2, "Participant", ["identity $ID_i$,", "wallet address $U_i$"])
box(OFF, R3, "Custodian", ["keeps the opening $(h_i, r_i)$", "and the record $(ID_i, \\sigma_i)$"])
box(L, R1, "Admission", ["attest$(U_i, C_i)$", "joinDAO$(C_i)$"])
box(R, R1, "Member record", ["commitment $C_i$,", "reputation, standing"])
box((L[0], R[1]), R2, "Governance", ["createProposal, vote, executeProposal", "one vote per member, quorum of 50%"])
box(L, R3, "Disclosure", ["submitOpening,", "check against $C_i$"], fill=FILL_BLUE)
box(R, R3, "Deals", ["escrow, delivery,", "refund, dispute"])
HALF = mid(R2)                                                    # the token boxes share the height
box(TOK, (HALF + 0.06, R1[1]), "$NFT_{auth}$", ["ERC-721,", "soulbound,", "one per member,", "burned on removal"],
    fill=FILL_ORANGE)
box(TOK, (R3[0], HALF - 0.06), "$NFT_{deal}$", ["ERC-1155,", "two types of deal,", "disputes and", "completed deals"],
    fill=FILL_ORANGE)
box(BASE, (0.03, 0.26), "Ethereum Mainnet (Layer 1)")

# ---------------------------------------------------------------- arrows
gx, V = mid((OFF[1], BASE[0])), VERMILLION                        # the gap between the two worlds
arrow((mid(OFF), R2[1]), (mid(OFF), R1[0]), colour=V)             # 1 identity checked
number(mid(OFF) + 0.17, mid((R2[1], R1[0])), 1)
arrow((OFF[1], R1[1] - 0.14), (L[0], R1[1] - 0.14), colour=V)     # 2 attestation
number(gx, R1[1] - 0.045, 2)
arrow((OFF[1], R2[1] - 0.14), (gx, R2[1] - 0.14), (gx, R1[0] + 0.14), (L[0], R1[0] + 0.14), colour=V)
number(gx + 0.15, mid((R2[1], R1[0])), 3)                         # 3 admission
arrow((OFF[1], R2[0] + 0.15), (L[0], R2[0] + 0.15))               # members propose and vote
arrow((mid(L), R2[0]), (mid(L), R3[1]), colour=V)                 # 4 authorisation
number(mid(L) + 0.17, mid((R3[1], R2[0])), 4)
arrow((OFF[1], mid(R3)), (L[0], mid(R3)), colour=V)               # 5 opening
number(gx, mid(R3) + 0.095, 5)
arrow((OFF[0], mid(R1)), (0.07, mid(R1)), (0.07, mid(R3)), (OFF[0], mid(R3)), colour=V, ls=(0, (3, 2)))
arrow((L[1], mid(R1)), (R[0], mid(R1)), colour=V)                 # C_i is stored
arrow((mid(R), R2[1]), (mid(R), R1[0]))                           # sanctions change the record
arrow((mid(R), R2[0]), (mid(R), R3[1]))                           # disputes resolved by vote
arrow((R[1], mid(R1)), (TOK[0], mid(R1)))
arrow((R[1], mid(R3)), (TOK[0], mid(R3)))
arrow((mid(BASE), 0.45), (mid(BASE), 0.26))                       # data and state commitments

arrow((0.20, 0.30), (0.52, 0.30), colour=V)
text(0.60, 0.30, "identity commitment", ha="left")
arrow((0.20, 0.11), (0.52, 0.11))
text(0.60, 0.11, "other interaction", ha="left")
save(fig, "Fig1")
