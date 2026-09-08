#!/usr/bin/env python3
"""Generate the PnR DAO architecture figure (Figure 1 of the paper).

Draws the full system as a layered diagram: onboarding flow (bottom),
the deployed PnRDAO contract suite with the dual NFT contracts and the
PnR governance layer (middle), and the Base L2 / Ethereum L1 stack (top).

Drawn in a restrained academic register: line work and type only, with no
decorative iconography. Identity is carried by the labels; colour carries one
piece of information and nothing else.

Colour code (Okabe-Ito, colourblind-safe):
  yellow #E69F00 = contributions of this work
  blue   #0072B2 = foundations (PnR paradigm, Base/Ethereum infrastructure)

Outputs: paper/figure_architecture.pdf (vector, used by LaTeX)
         paper/figure_architecture.png (600 dpi preview)
Designed at 6.5 in = \\textwidth of elsarticle 3p, so fonts print at true size.
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (FancyBboxPatch, FancyArrowPatch, Circle,
                                Wedge, Arc, Ellipse, Polygon, Rectangle)
from pathlib import Path

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Nimbus Roman", "Liberation Serif"],
    "mathtext.fontset": "stix",
    "text.color": "black",
    "svg.fonttype": "none",
})

BLUE = "#0072B2"
YELLOW = "#E69F00"
AMBER = "#B97D00"          # darker yellow for strokes/icons on white
INK = "black"
GREY = "#6e6e6e"


def tint(hexcolor, f):
    """Mix colour with white; f = fraction of colour kept."""
    h = hexcolor.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return tuple((1 - f) + f * v / 255 for v in (r, g, b))


BLUE_FILL = "white"
YELL_FILL = "white"
# retained for the legend swatches, where a fill still helps
BLUE_SWATCH = tint(BLUE, 0.10)
YELL_SWATCH = tint(YELLOW, 0.16)

W, H = 6.5, 5.15
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.set_aspect("equal")
ax.axis("off")


def box(x, y, w, h, edge, fill, lw=1.4, r=0.07, ls="solid"):
    p = FancyBboxPatch((x, y), w, h,
                       boxstyle=f"round,pad=0,rounding_size={r}",
                       linewidth=lw, edgecolor=edge, facecolor=fill,
                       linestyle=ls)
    ax.add_patch(p)
    return p


def arrow(x1, y1, x2, y2, color=GREY, lw=1.3, ms=11, style="-|>"):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                        mutation_scale=ms, linewidth=lw, color=color,
                        shrinkA=0, shrinkB=0)
    ax.add_patch(a)


def txt(x, y, s, size=11, weight="normal", ha="center", va="center",
        color="black", style="normal"):
    ax.text(x, y, s, fontsize=size, fontweight=weight, ha=ha, va=va,
            color=color, style=style)


def step_num(x, y, n, r=0.085):
    ax.add_patch(Circle((x, y), r, facecolor="white", edgecolor=INK, lw=1.0))
    txt(x, y - 0.004, str(n), size=8.5, weight="bold")


# ================================================================ layout
XL, XR = 0.35, 6.15
BW = XR - XL

# --- top: Ethereum L1 --------------------------------------------------
box(XL, 4.70, BW, 0.42, BLUE, BLUE_FILL)
txt(3.25, 4.91, "Ethereum mainnet: settlement and security", 11.5)

# --- Base L2 -----------------------------------------------------------
box(XL, 3.94, BW, 0.46, BLUE, BLUE_FILL)
txt(3.25, 4.17, "Base: Layer 2 optimistic rollup", 11.5)
txt(5.98, 4.17, "live, source-verified", 8.5, ha="right")

arrow(3.25, 4.40, 3.25, 4.70)
txt(3.42, 4.55, "transaction data + state commitments", 8.5, ha="left")

# --- container: deployed contract suite --------------------------------
box(XL, 1.56, BW, 2.06, GREY, "white", lw=1.1, ls=(0, (5, 3)))
txt(XL + 0.14, 3.50, "PnRDAO contract suite (deployed on Base)", 9.5,
    ha="left")
arrow(3.25, 3.62, 3.25, 3.94)

# dual NFT cards (contribution = yellow)
box(0.55, 2.74, 2.60, 0.70, YELLOW, YELL_FILL, lw=1.6)
txt(2.02, 3.24, r"$NFT_{auth}$  (ERC-721)", 11)
txt(2.02, 2.95, "soulbound, one per member", 9.5, color=INK)

box(3.35, 2.74, 2.60, 0.70, YELLOW, YELL_FILL, lw=1.6)
txt(4.82, 3.24, r"$NFT_{priv}$  (ERC-1155)", 11)
txt(4.82, 2.95, "private deals, types $T_1$–$T_5$", 9.5, color=INK)

arrow(1.85, 2.50, 1.85, 2.74, style="<|-|>")
arrow(4.65, 2.50, 4.65, 2.74, style="<|-|>")

# governance layer (foundation = blue)
box(0.55, 1.66, 5.40, 0.78, BLUE, BLUE_FILL, lw=1.6)
txt(0.78, 2.30, "PnR governance", 11, weight="bold", ha="left")
txt(2.32, 2.30, "one member, one vote", 9.5, ha="left")
txt(1.72, 2.02, "reputation $R_i(t)$", 9.5)
txt(1.72, 1.83, "starts at 100", 8)
txt(3.42, 2.02, "graduated punishment", 9.5)
txt(3.42, 1.83, "warning → restriction → removal", 8)
txt(5.12, 2.02, "conditional identity", 9.5)
txt(5.12, 1.83, "disclosure by vote", 8)

# --- bottom: onboarding flow (contribution = yellow) --------------------
oy, oh = 0.42, 0.62
box(XL, oy, 1.55, oh, YELLOW, YELL_FILL, lw=1.6)
txt(1.30, oy + 0.43, "participants", 10.5)
txt(1.30, oy + 0.19, r"$ID_1, \ldots, ID_n$", 9.5)

box(2.42, oy, 1.42, oh, YELLOW, YELL_FILL, lw=1.6)
txt(3.34, oy + 0.43, "DKYC", 10.5)
txt(3.34, oy + 0.19, "+ Sybil check", 9.5)

box(4.36, oy, 1.79, oh, YELLOW, YELL_FILL, lw=1.6)
txt(5.42, oy + 0.43, "wallet + commitment", 10.5)
txt(5.42, oy + 0.19, r"$C_i = com(ID_i;\, r_i)$", 9.5)

arrow(1.90, oy + oh / 2, 2.42, oy + oh / 2)
step_num(2.16, oy + oh / 2 + 0.17, 1)
arrow(3.84, oy + oh / 2, 4.36, oy + oh / 2)
step_num(4.10, oy + oh / 2 + 0.17, 2)

arrow(5.42, oy + oh, 5.42, 1.56)
step_num(5.20, 1.36, 3)
txt(5.10, 1.36, r"mint $NFT_{auth}$", 9, ha="right")

# --- legend -------------------------------------------------------------
lx = 1.30
ax.add_patch(FancyBboxPatch((lx, 0.10), 0.30, 0.14,
                            boxstyle="round,pad=0,rounding_size=0.03",
                            facecolor=YELL_SWATCH, edgecolor=YELLOW, lw=1.3))
txt(lx + 0.40, 0.17, "this work", 9.5, ha="left")
ax.add_patch(FancyBboxPatch((lx + 1.35, 0.10), 0.30, 0.14,
                            boxstyle="round,pad=0,rounding_size=0.03",
                            facecolor=BLUE_SWATCH, edgecolor=BLUE, lw=1.3))
txt(lx + 1.75, 0.17, "foundations (PnR paradigm, L1/L2 infrastructure)", 9.5,
    ha="left")

# ---------------------------------------------------------------- output
out = Path(__file__).resolve().parent.parent / "paper"
fig.savefig(out / "figure_architecture.pdf")
fig.savefig(out / "figure_architecture.png", dpi=600, transparent=True)
print("wrote", out / "figure_architecture.pdf", "and .png")
