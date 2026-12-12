"""One visual style for every figure, after the usual artwork rules of journals:

  width       190 mm, the double column (90 and 140 mm are the other two sizes)
  lettering   Arial, 8.5 to 10 pt at that width (minimum 7 pt, 6 pt for subscripts)
  lines       about 1 pt for data, between 0.25 and 1.5 pt throughout
  colour      RGB, a colour-blind safe palette (Okabe and Ito), and a different
              symbol for every series so that a greyscale print stays readable
  files       vector PDF with embedded fonts, named Fig1, Fig2, ...
  captions    title and description stay outside the image

No background, no frame, no grid, no top and right axis. Fills only in diagrams, for
one or two boxes. The PNG written beside
each PDF (1000 dpi, the resolution asked for line art) is for viewing.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

from common import FIGURES

WIDTH = 190 / 25.4                    # inches
_have = {f.name for f in font_manager.fontManager.ttflist}
# Arial, or Liberation Sans, which has the same letter widths.
FONT = next(f for f in ("Arial", "Liberation Sans", "Helvetica", "Nimbus Sans", "DejaVu Sans") if f in _have)

BLACK = "#000000"
BLUE = "#0072B2"
VERMILLION = "#D55E00"
PURPLE = "#CC79A7"
GREEN = "#009E73"
DARK_GREEN = "#00513B"
GREY = "#7f7f7f"                      # leaders and reference lines only
# Soft fills for one or two boxes of a diagram that deserve attention, taken from
# the architecture figure of Vaswani et al. (2017). Never behind data.
FILL_ORANGE = "#FFE2BB"
FILL_BLUE = "#C2E8F7"

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": [FONT], "font.size": 9,
    "mathtext.fontset": "custom", "mathtext.rm": FONT, "mathtext.it": f"{FONT}:italic",
    "mathtext.bf": f"{FONT}:bold", "mathtext.cal": FONT, "mathtext.sf": FONT,
    "axes.labelsize": 10, "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 9,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False, "axes.linewidth": 0.8,
    "xtick.direction": "out", "ytick.direction": "out",
    "xtick.major.size": 4, "ytick.major.size": 4, "xtick.minor.size": 2, "ytick.minor.size": 2,
    "xtick.major.width": 0.8, "ytick.major.width": 0.8, "xtick.minor.width": 0.5, "ytick.minor.width": 0.5,
    "lines.linewidth": 1.0, "legend.frameon": False,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "pdf.fonttype": 42})


def save(fig, name):
    """Write figures/<name>.pdf and figures/<name>.png at the size of the figure."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / f"{name}.pdf", metadata={"CreationDate": None})
    png = FIGURES / f"{name}.png"
    fig.savefig(png, dpi=1000)
    with Image.open(png) as im:
        flat = im.convert("RGB")                                  # no alpha channel
    flat.save(png, dpi=(1000, 1000), optimize=True)
    w, h = fig.get_size_inches()
    print(f"{name}: {w * 25.4:.0f} x {h * 25.4:.0f} mm, {FONT}")
    plt.close(fig)
