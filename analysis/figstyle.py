"""One visual style for every figure in the paper.

Plain and minimal: Times New Roman (or Liberation Serif, its metric-identical
TrueType clone) at the printed size, since figures are drawn at the 6.5 in
text width; thin lines, no shadows, no titles inside
plots (captions carry the explanation), and four colours with the same meaning
in every figure. The four were checked for colour-blind separation (OKLab
Delta E >= 8 between neighbours) and for 3:1 contrast against white.
Figures are saved as vector PDF for the paper and as PNG for the repository.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager


def _times():
    """Times New Roman if installed, otherwise its metric-identical clones."""
    have = {f.name for f in font_manager.fontManager.ttflist}
    # TrueType faces first: they embed cleanly in PDF (Type 42). Liberation
    # Serif has the metrics of Times New Roman; Nimbus Roman (OpenType/CFF)
    # would be embedded with a mismatched font type.
    for name in ("Times New Roman", "Liberation Serif", "Nimbus Roman", "TeX Gyre Termes"):
        if name in have:
            return name
    return "serif"


FONT = _times()
WIDTH = 6.5          # inches, the text width of the page

# Colours: one meaning each, used the same way in every figure.
INK = "#1a1a1a"        # text, axes, neutral marks
GREY = "#8c8c8c"       # reference lines and secondary marks
GREY_LIGHT = "#c8c8c8"
L1 = "#2f5597"         # Ethereum mainnet
ARB = "#5f93d3"        # Arbitrum One
BASE = "#2a8c6e"       # Base: its DAOs and its fee market
BASE_DARK = "#1b5e49"
BASE_LIGHT = "#79b9a2"
PNR = "#d0622a"        # this work: the PnR DAO's own transactions
PNR_LIGHT = "#eab196"
# Background tints for the architecture diagram, from the same hues.
TINT_OFF = "#f1f1ef"
TINT_BASE = "#e4f1ec"
TINT_L1 = "#e6ecf6"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": [FONT, "Nimbus Roman", "DejaVu Serif"],
    "mathtext.fontset": "custom",
    "mathtext.rm": FONT,
    "mathtext.it": f"{FONT}:italic",
    "mathtext.bf": f"{FONT}:bold",
    "mathtext.cal": FONT,
    "mathtext.sf": FONT,
    "font.size": 9,
    "axes.labelsize": 9.5,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 9,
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
            fontsize=10)
