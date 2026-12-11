#!/usr/bin/env python3
"""Figure 1 of the paper: architecture of the PnR DAO, read from left to right.

Three zones: what stays off-chain (the participant, the DKYC verifier and the
opening of each identity commitment), the contracts on Base, and the Ethereum
mainnet that Base settles to. Red arrows trace the identity commitment C_i from
admission to disclosure; the numbers match the steps given in the caption.
Drawn with matplotlib in the shared style; coordinates are in inches.
"""
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from figstyle import plt, INK, GREY, PNR, TINT_OFF, TINT_BASE, TINT_L1, WIDTH
from common import save_figure

H = 2.42
fig = plt.figure(figsize=(WIDTH, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, WIDTH)
ax.set_ylim(0, H)
ax.axis("off")

EDGE_OFF, EDGE_BASE = "#b9b9b4", "#86bba6"
TOKEN_FILL = "#cfe6dc"
TOP = 2.10                                    # top of the zones


def zone(x0, x1, tint, title):
    ax.add_patch(FancyBboxPatch((x0, 0.04), x1 - x0, TOP - 0.04, boxstyle="round,pad=0,rounding_size=0.06",
                                fc=tint, ec="none", zorder=0))
    ax.text((x0 + x1) / 2, TOP + 0.15, title, ha="center", va="center", fontsize=9.5, color=INK)


def text_block(cx, cy, title, lines, step=0.155):
    n = 1 + len(lines)
    top = cy + step * (n - 1) / 2
    if title:
        ax.text(cx, top, title, ha="center", va="center", fontsize=9, fontweight="bold", color=INK, zorder=3)
    for k, line in enumerate(lines, start=1 if title else 0):
        ax.text(cx, top - k * step, line, ha="center", va="center", fontsize=8.5, color=INK, zorder=3)


def box(x, y, edge, title, lines, fill="white"):
    (x0, x1), (y0, y1) = x, y
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=0.035",
                                fc=fill, ec=edge, lw=0.7, zorder=2))
    text_block((x0 + x1) / 2, (y0 + y1) / 2, title, lines)


def arrow(p, q, colour=GREY, lw=0.8):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=7, lw=lw, color=colour,
                                 shrinkA=0, shrinkB=0, zorder=4))


def step(x, y, n, colour=INK):
    ax.text(x, y, f"({n})", ha="center", va="center", fontsize=8.5, color=colour, zorder=5)


# ------------------------------------------------------------------ layout
OFFZ, BASZ, ETHZ = (0.04, 1.42), (1.52, 5.12), (5.24, 6.46)
OFFX = (0.12, 1.34)                  # off-chain boxes
C1, C2 = (1.70, 3.24), (3.46, 4.98)  # DAO functions; token contracts and deals
RA, RB, RC = (1.58, 1.98), (0.84, 1.40), (0.14, 0.62)
mid = lambda r: (r[0] + r[1]) / 2

zone(*OFFZ, TINT_OFF, "Off-chain")
zone(*BASZ, TINT_BASE, "Base, an Ethereum rollup (L2)")
zone(*ETHZ, TINT_L1, "Ethereum (L1)")

box(OFFX, RA, EDGE_OFF, "Participant", ["identity $ID_i$, address $U_i$"])
box(OFFX, RB, EDGE_OFF, "DKYC verifier", ["checks $ID_i$; one", "address per person"])
box(OFFX, RC, EDGE_OFF, "Opening of $C_i$", ["$(h_i, r_i)$, kept off-chain"])

box(C1, RA, EDGE_BASE, "Admission", ["attest($U_i$, $C_i$), joinDAO($C_i$)"])
box(C1, RB, EDGE_BASE, "Governance", ["proposals and votes;", "reputation, punishment"])
box(C1, RC, EDGE_BASE, "Disclosure", ["opening checked against $C_i$"])
box(C2, RA, EDGE_BASE, "$NFT_{auth}$", ["ERC-721, soulbound"], TOKEN_FILL)
box(C2, RB, EDGE_BASE, "Deals and disputes", ["escrow; disputes", "resolved by vote"])
box(C2, RC, EDGE_BASE, "$NFT_{deal}$", ["ERC-1155, deal records"], TOKEN_FILL)

text_block(mid(ETHZ), mid(RB) + 0.05, "Settlement", ["transaction data", "and state", "commitments", "of Base"])

# ------------------------------------------------------------------ arrows
ocx = mid(OFFX)
arrow((ocx, RA[0]), (ocx, RB[1]))                                    # (1) identity checked
step(ocx + 0.14, mid((RB[1], RA[0])), 1)
arrow((OFFX[1], RB[1] - 0.10), (C1[0], RA[0] + 0.05), PNR, 0.9)       # (2) attestation with C_i
step(1.605, RB[1] - 0.06, 2, PNR)
arrow((OFFX[1], mid(RA) + 0.08), (C1[0], mid(RA) + 0.08), PNR, 0.9)  # (3) join with C_i
step(mid((OFFX[1], C1[0])), mid(RA) + 0.19, 3, PNR)
arrow((mid(C1), RB[0]), (mid(C1), RC[1]), PNR, 0.9)                  # (4) removal vote passes
step(mid(C1) + 0.14, mid((RC[1], RB[0])), 4, PNR)
arrow((OFFX[1], mid(RC)), (C1[0], mid(RC)), PNR, 0.9)                # (5) opening submitted
step(mid((OFFX[1], C1[0])), mid(RC) + 0.11, 5, PNR)
arrow((C1[1], mid(RA)), (C2[0], mid(RA)))                            # mint the membership token
arrow((C1[1], mid(RB)), (C2[0], mid(RB)))                            # disputes resolved by vote
arrow((mid(C2), RB[0]), (mid(C2), RC[1]))                            # deal records
arrow((BASZ[1] - 0.05, mid(RB)), (ETHZ[0] + 0.10, mid(RB)))           # Base settles to Ethereum

print("wrote", save_figure(fig, "fig1_architecture.png"))
