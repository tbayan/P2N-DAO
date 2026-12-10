#!/usr/bin/env python3
"""Figure 1 of the paper: architecture of the PnR DAO model.

Read from bottom to top: the onboarding flow (steps 1 to 3), the contract
suite deployed on Base (the two NFT contracts and the governance layer), and
the Base rollup that settles to Ethereum. Thin black outlines and arrows;
shading carries one piece of information: yellow for this work's
contributions, blue for the foundations the design builds on.

Outputs figures/figure_architecture.pdf (vector) and figure_architecture.png
(600 dpi, white background), copied to paper/ when that folder exists.
Drawn at the 6.5 in text width, so type prints at its true size.
"""
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

from figstyle import plt, INK, GREY
from common import save_figure

OURS = "#fbe8c0"        # this work: light yellow
BASIS = "#dbe7f3"       # foundations: light blue
LW = 0.8

W, H = 6.5, 4.55
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.set_aspect("equal")
ax.axis("off")


def box(x, y, w, h, fill, lw=LW, ls="solid", edge=INK):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.04",
                                linewidth=lw, edgecolor=edge, facecolor=fill, linestyle=ls))
    return x + w / 2


def arrow(x1, y1, x2, y2, both=False):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="<|-|>" if both else "-|>",
                                 mutation_scale=7, linewidth=LW, color=INK, shrinkA=0, shrinkB=0))


def txt(x, y, s, size=9, ha="center", va="center", color=INK):
    ax.text(x, y, s, fontsize=size, ha=ha, va=va, color=color)


def step(x, y, n):
    ax.add_patch(Circle((x, y), 0.075, facecolor="white", edgecolor=INK, lw=0.6))
    txt(x, y - 0.005, str(n), size=7.5)


XL, XR = 0.30, 6.20
MID = (XL + XR) / 2

# Ethereum and Base -------------------------------------------------------
box(XL, 4.13, XR - XL, 0.36, BASIS)
txt(MID, 4.31, "Ethereum mainnet: settlement and security", 10)
box(XL, 3.45, XR - XL, 0.38, BASIS)
txt(MID, 3.64, "Base: Layer 2 optimistic rollup", 10)
txt(XR - 0.12, 3.64, "contracts live and source-verified", 8, ha="right")
arrow(MID, 3.83, MID, 4.13)
txt(MID + 0.10, 3.98, "transaction data and state commitments", 8, ha="left")

# Contract suite on Base --------------------------------------------------
box(XL, 1.33, XR - XL, 1.84, "white", lw=0.6, ls=(0, (4, 2.5)), edge=GREY)
txt(XL + 0.12, 3.03, "PnRDAO contract suite on Base", 8.5, ha="left")
arrow(MID, 3.17, MID, 3.45)

c1 = box(0.50, 2.30, 2.65, 0.58, OURS)
txt(c1, 2.69, r"$NFT_{auth}$ (ERC-721)", 9.5)
txt(c1, 2.45, "soulbound, one per verified address", 8.5)
c2 = box(3.35, 2.30, 2.65, 0.58, OURS)
txt(c2, 2.69, r"$NFT_{deal}$ (ERC-1155)", 9.5)
txt(c2, 2.45, r"deal records, types $T_1$ to $T_5$", 8.5)
arrow(c1, 2.12, c1, 2.30, both=True)
arrow(c2, 2.12, c2, 2.30, both=True)

box(0.50, 1.43, 5.50, 0.69, BASIS)
txt(0.66, 1.96, "PnR governance", 9.5, ha="left")
txt(1.70, 1.96, "one member, one vote", 8.5, ha="left")
for x, top, sub in ((1.55, r"reputation $R_i(t)$", "starts at 100"),
                    (3.25, "graduated punishment", "warning, restriction, removal"),
                    (4.95, "conditional identity", "disclosure by vote")):
    txt(x, 1.71, top, 8.5)
    txt(x, 1.53, sub, 8)

# Onboarding --------------------------------------------------------------
oy, oh = 0.36, 0.54
b1 = box(XL, oy, 1.55, oh, OURS)
txt(b1, oy + 0.36, "participants", 9.5)
txt(b1, oy + 0.16, r"$ID_1, \ldots, ID_n$", 8.5)
b2 = box(2.42, oy, 1.42, oh, OURS)
txt(b2, oy + 0.36, "DKYC", 9.5)
txt(b2, oy + 0.16, "and Sybil check", 8.5)
b3 = box(4.36, oy, XR - 4.36, oh, OURS)
txt(b3, oy + 0.36, "wallet and commitment", 9.5)
txt(b3, oy + 0.16, r"$C_i = com(ID_i;\, r_i)$", 8.5)

ym = oy + oh / 2
arrow(XL + 1.55, ym, 2.42, ym)
step((XL + 1.55 + 2.42) / 2, ym + 0.15, 1)
arrow(3.84, ym, 4.36, ym)
step((3.84 + 4.36) / 2, ym + 0.15, 2)
arrow(b3, oy + oh, b3, 1.33)
step(b3 - 0.17, 1.11, 3)
txt(b3 - 0.30, 1.11, r"mint $NFT_{auth}$", 8.5, ha="right")

# Key ---------------------------------------------------------------------
ax.add_patch(Rectangle((1.25, 0.07), 0.26, 0.13, facecolor=OURS, edgecolor=INK, lw=0.6))
txt(1.59, 0.135, "this work", 8.5, ha="left")
ax.add_patch(Rectangle((2.55, 0.07), 0.26, 0.13, facecolor=BASIS, edgecolor=INK, lw=0.6))
txt(2.89, 0.135, "foundations (PnR paradigm, L1 and L2 infrastructure)", 8.5, ha="left")

print("wrote", save_figure(fig, "figure_architecture.pdf"))
print("wrote", save_figure(fig, "figure_architecture.png", dpi=600))
