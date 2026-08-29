#!/usr/bin/env python3
"""Generate the PnR DAO architecture figure (Figure 1 of the paper).

Draws the full system as a layered diagram: onboarding flow (bottom),
the deployed PnRDAO contract suite with the dual NFT contracts and the
PnR governance layer (middle), and the Base L2 / Ethereum L1 stack (top).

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


BLUE_FILL = tint(BLUE, 0.075)
YELL_FILL = tint(YELLOW, 0.12)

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


# ----------------------------------------------------------------- icons
def icon_people(x, y, s=0.34, c=AMBER):
    for dx, scale in ((-0.10 * s, 0.85), (0.10 * s, 1.0)):
        ax.add_patch(Circle((x + dx, y + 0.16 * s * scale), 0.11 * s * scale,
                            facecolor="white", edgecolor=c, lw=1.3, zorder=3 + scale))
        ax.add_patch(Wedge((x + dx, y - 0.22 * s * scale), 0.22 * s * scale,
                           0, 180, facecolor="white", edgecolor=c, lw=1.3,
                           zorder=3 + scale))


def icon_shield(x, y, s=0.36, c=AMBER):
    pts = [(x - 0.30 * s, y + 0.28 * s), (x + 0.30 * s, y + 0.28 * s),
           (x + 0.30 * s, y - 0.02 * s), (x, y - 0.34 * s),
           (x - 0.30 * s, y - 0.02 * s)]
    ax.add_patch(Polygon(pts, closed=True, facecolor="white",
                         edgecolor=c, lw=1.3))
    ax.plot([x - 0.13 * s, x - 0.03 * s, x + 0.15 * s],
            [y + 0.00 * s, y - 0.11 * s, y + 0.12 * s],
            color=c, lw=1.5, solid_capstyle="round")


def icon_lock(x, y, s=0.36, c=AMBER):
    ax.add_patch(FancyBboxPatch((x - 0.24 * s, y - 0.30 * s), 0.48 * s, 0.34 * s,
                                boxstyle="round,pad=0,rounding_size=0.03",
                                facecolor="white", edgecolor=c, lw=1.3))
    ax.add_patch(Arc((x, y + 0.04 * s), 0.32 * s, 0.40 * s,
                     theta1=0, theta2=180, color=c, lw=1.3))
    ax.add_patch(Circle((x, y - 0.13 * s), 0.045 * s, facecolor=c, edgecolor="none"))


def icon_badge(x, y, s=0.36, c=AMBER):
    ax.add_patch(FancyBboxPatch((x - 0.34 * s, y - 0.24 * s), 0.68 * s, 0.48 * s,
                                boxstyle="round,pad=0,rounding_size=0.04",
                                facecolor="white", edgecolor=c, lw=1.3))
    ax.add_patch(Circle((x - 0.15 * s, y + 0.05 * s), 0.085 * s,
                        facecolor="white", edgecolor=c, lw=1.1))
    for dy in (0.07, -0.03, -0.13):
        ax.plot([x + 0.03 * s, x + 0.26 * s], [y + dy * s, y + dy * s],
                color=c, lw=1.1, solid_capstyle="round")


def icon_tokens(x, y, s=0.36, c=AMBER):
    for i, dx in enumerate((-0.22, 0.0, 0.22)):
        ax.add_patch(Circle((x + dx * s, y), 0.15 * s, facecolor="white",
                            edgecolor=c, lw=1.3, zorder=3 + i))
        ax.add_patch(Circle((x + dx * s, y), 0.085 * s, facecolor="none",
                            edgecolor=c, lw=0.8, zorder=3 + i))


def icon_layers(x, y, s=0.36, c=BLUE):
    for i, dy in enumerate((-0.14, 0.0, 0.14)):
        pts = [(x - 0.30 * s, y + dy * s), (x, y + (dy + 0.13) * s),
               (x + 0.30 * s, y + dy * s), (x, y + (dy - 0.13) * s)]
        ax.add_patch(Polygon(pts, closed=True, facecolor="white",
                             edgecolor=c, lw=1.2, zorder=3 + i))


def icon_link(x, y, s=0.36, c=BLUE):
    ax.add_patch(Ellipse((x - 0.11 * s, y - 0.08 * s), 0.42 * s, 0.20 * s,
                         angle=45, facecolor="none", edgecolor=c, lw=1.4))
    ax.add_patch(Ellipse((x + 0.11 * s, y + 0.08 * s), 0.42 * s, 0.20 * s,
                         angle=45, facecolor="none", edgecolor=c, lw=1.4))


def icon_gauge(x, y, s=0.36, c=BLUE):
    ax.add_patch(Arc((x, y - 0.08 * s), 0.56 * s, 0.56 * s,
                     theta1=0, theta2=180, color=c, lw=1.4))
    ax.plot([x, x + 0.17 * s], [y - 0.08 * s, y + 0.10 * s], color=c, lw=1.4,
            solid_capstyle="round")
    ax.add_patch(Circle((x, y - 0.08 * s), 0.05 * s, facecolor=c, edgecolor="none"))


def icon_steps(x, y, s=0.36, c=BLUE):
    ax.plot([x - 0.30 * s, x - 0.06 * s, x - 0.06 * s, x + 0.14 * s,
             x + 0.14 * s, x + 0.32 * s],
            [y + 0.16 * s, y + 0.16 * s, y - 0.02 * s, y - 0.02 * s,
             y - 0.20 * s, y - 0.20 * s],
            color=c, lw=1.5, solid_capstyle="round")


def icon_eye(x, y, s=0.36, c=BLUE):
    ax.add_patch(Arc((x, y - 0.14 * s), 0.62 * s, 0.52 * s,
                     theta1=28, theta2=152, color=c, lw=1.3))
    ax.add_patch(Arc((x, y + 0.14 * s), 0.62 * s, 0.52 * s,
                     theta1=208, theta2=332, color=c, lw=1.3))
    ax.add_patch(Circle((x, y), 0.08 * s, facecolor="white", edgecolor=c, lw=1.2))
    ax.add_patch(Circle((x, y), 0.032 * s, facecolor=c, edgecolor="none"))


def icon_ballot(x, y, s=0.36, c=BLUE):
    ax.add_patch(Rectangle((x - 0.26 * s, y - 0.26 * s), 0.52 * s, 0.30 * s,
                           facecolor="white", edgecolor=c, lw=1.3))
    ax.plot([x - 0.12 * s, x + 0.12 * s], [y + 0.04 * s, y + 0.04 * s],
            color=c, lw=1.6)
    ax.add_patch(Polygon([(x - 0.08 * s, y + 0.06 * s), (x + 0.08 * s, y + 0.06 * s),
                          (x + 0.13 * s, y + 0.30 * s), (x - 0.03 * s, y + 0.30 * s)],
                         closed=True, facecolor="white", edgecolor=c, lw=1.1))


# ================================================================ layout
XL, XR = 0.35, 6.15
BW = XR - XL

# --- top: Ethereum L1 --------------------------------------------------
box(XL, 4.70, BW, 0.42, BLUE, BLUE_FILL)
icon_link(0.78, 4.91)
txt(3.25, 4.91, "Ethereum mainnet  —  settlement & security", 11.5)

# --- Base L2 -----------------------------------------------------------
box(XL, 3.94, BW, 0.46, BLUE, BLUE_FILL)
icon_layers(0.78, 4.17)
txt(3.25, 4.17, "Base  —  Layer 2 optimistic rollup", 11.5)
txt(5.98, 4.17, "live · source-verified", 8.5, ha="right")

arrow(3.25, 4.40, 3.25, 4.70)
txt(3.42, 4.55, "transaction data + state commitments", 8.5, ha="left")

# --- container: deployed contract suite --------------------------------
box(XL, 1.42, BW, 2.26, GREY, "white", lw=1.1, ls=(0, (5, 3)))
txt(XL + 0.14, 3.55, "PnRDAO contract suite (deployed on Base)", 9.5,
    ha="left")
arrow(3.25, 3.68, 3.25, 3.94)

# dual NFT cards (contribution = yellow)
box(0.55, 2.74, 2.60, 0.70, YELLOW, YELL_FILL, lw=1.6)
icon_badge(0.92, 3.09)
txt(2.02, 3.24, r"$NFT_{auth}$  (ERC-721)", 11)
txt(2.02, 2.95, "soulbound · one per member", 9.5, color=INK)

box(3.35, 2.74, 2.60, 0.70, YELLOW, YELL_FILL, lw=1.6)
icon_tokens(3.72, 3.09)
txt(4.82, 3.24, r"$NFT_{priv}$  (ERC-1155)", 11)
txt(4.82, 2.95, r"private deals · types $T_1$–$T_5$", 9.5, color=INK)

arrow(1.85, 2.50, 1.85, 2.74, style="<|-|>")
arrow(4.65, 2.50, 4.65, 2.74, style="<|-|>")

# governance layer (foundation = blue)
box(0.55, 1.60, 5.40, 0.90, BLUE, BLUE_FILL, lw=1.6)
icon_ballot(0.92, 2.05)
txt(1.30, 2.28, "PnR governance", 11, weight="bold", ha="left")
txt(1.30, 2.06, "one member, one vote", 9.5, ha="left")

icon_gauge(2.90, 2.14)
txt(2.90, 1.87, "reputation $R_i(t)$", 9.5)
txt(2.90, 1.70, "starts at 100", 8)

icon_steps(4.14, 2.14)
txt(4.14, 1.87, "graduated punishment", 9.5)
txt(4.14, 1.70, "warning → restriction → removal", 8)

icon_eye(5.42, 2.14, s=0.40)
txt(5.42, 1.87, "conditional identity", 9.5)
txt(5.42, 1.70, "disclosure by vote", 8)

# --- bottom: onboarding flow (contribution = yellow) --------------------
oy, oh = 0.42, 0.62
box(XL, oy, 1.55, oh, YELLOW, YELL_FILL, lw=1.6)
icon_people(0.68, oy + 0.33)
txt(1.30, oy + 0.43, "participants", 10.5)
txt(1.30, oy + 0.19, r"$ID_1, \ldots, ID_n$", 9.5)

box(2.42, oy, 1.42, oh, YELLOW, YELL_FILL, lw=1.6)
icon_shield(2.74, oy + 0.31)
txt(3.34, oy + 0.43, "DKYC", 10.5)
txt(3.34, oy + 0.19, "+ Sybil check", 9.5)

box(4.36, oy, 1.79, oh, YELLOW, YELL_FILL, lw=1.6)
icon_lock(4.68, oy + 0.31)
txt(5.42, oy + 0.43, "wallet + commitment", 10.5)
txt(5.42, oy + 0.19, r"$C_i = com(ID_i;\, r_i)$", 9.5)

arrow(1.90, oy + oh / 2, 2.42, oy + oh / 2)
step_num(2.16, oy + oh / 2 + 0.17, 1)
arrow(3.84, oy + oh / 2, 4.36, oy + oh / 2)
step_num(4.10, oy + oh / 2 + 0.17, 2)

arrow(5.42, oy + oh, 5.42, 1.42)
step_num(5.20, 1.24, 3)
txt(5.10, 1.24, r"mint $NFT_{auth}$", 9, ha="right")

# --- legend -------------------------------------------------------------
lx = 1.30
ax.add_patch(FancyBboxPatch((lx, 0.10), 0.30, 0.14,
                            boxstyle="round,pad=0,rounding_size=0.03",
                            facecolor=YELL_FILL, edgecolor=YELLOW, lw=1.3))
txt(lx + 0.40, 0.17, "this work", 9.5, ha="left")
ax.add_patch(FancyBboxPatch((lx + 1.35, 0.10), 0.30, 0.14,
                            boxstyle="round,pad=0,rounding_size=0.03",
                            facecolor=BLUE_FILL, edgecolor=BLUE, lw=1.3))
txt(lx + 1.75, 0.17, "foundations (PnR paradigm, L1/L2 infrastructure)", 9.5,
    ha="left")

# ---------------------------------------------------------------- output
out = Path(__file__).resolve().parent.parent / "paper"
fig.savefig(out / "figure_architecture.pdf")
fig.savefig(out / "figure_architecture.png", dpi=600, transparent=True)
print("wrote", out / "figure_architecture.pdf", "and .png")
