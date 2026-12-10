"""One visual style for every figure in the paper.

Plain and minimal: Times type at the printed size (figures are drawn at the
6.5 in text width of the elsarticle 3p layout, so nothing is rescaled), thin
lines, no shadows, no titles inside plots (captions carry the explanation), and
a few muted colours with the same meaning in every figure.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager


def _times():
    """Times New Roman if installed, otherwise its metric-identical clones."""
    have = {f.name for f in font_manager.fontManager.ttflist}
    for name in ("Times New Roman", "Nimbus Roman", "TeX Gyre Termes", "Liberation Serif"):
        if name in have:
            return name
    return "serif"


FONT = _times()
WIDTH = 6.5          # inches, the text width of the page

# Colours: one meaning each, used the same way in every figure.
INK = "#1a1a1a"      # text, axes, neutral marks
GREY = "#8c8c8c"     # reference lines and secondary marks
L1 = "#2b4c7e"       # Ethereum mainnet
ARB = "#7ea6d3"      # Arbitrum One
BASE = "#4f8a5b"     # other DAOs on Base
PNR = "#b0472f"      # this work (PnR DAO)
PNR_LIGHT = "#e3a08f"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": [FONT, "Nimbus Roman", "DejaVu Serif"],
    "mathtext.fontset": "custom",
    "mathtext.rm": FONT,
    "mathtext.it": f"{FONT}:italic",
    "mathtext.bf": f"{FONT}:bold",
    "mathtext.cal": FONT,
    "mathtext.sf": FONT,
    "font.size": 8.5,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "axes.linewidth": 0.6,
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.minor.width": 0.4,
    "ytick.minor.width": 0.4,
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "xtick.minor.size": 1.8,
    "ytick.minor.size": 1.8,
    "lines.linewidth": 1.0,
    "lines.markersize": 3.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "legend.frameon": False,
    "legend.handlelength": 1.6,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.dpi": 600,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.03,
    "pdf.fonttype": 42,
})


def panel_label(ax, letter):
    """A small '(a)' at the top left of a panel, outside the plot area."""
    ax.text(-0.02, 1.03, f"({letter})", transform=ax.transAxes, ha="right", va="bottom",
            fontsize=8.5)
