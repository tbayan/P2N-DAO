#!/usr/bin/env python3
"""Plot how the gas cost of PnR DAO operations behaves as the DAO grows.

Reads the CSV produced by the Foundry harness in scalability/ and writes the
paper figure. Panel (a) separates the operations whose cost does not depend on
membership from the one that does; panel (b) shows the batch punishment path.
"""
import csv, os, collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['Nimbus Roman', 'Times New Roman', 'DejaVu Serif'],
    'mathtext.fontset': 'stix',
    'font.size': 9,
    'axes.labelsize': 9.5,
    'xtick.labelsize': 8.5,
    'ytick.labelsize': 8.5,
    'legend.fontsize': 8.5,
    'axes.linewidth': 0.8,
    'savefig.dpi': 600,
    'savefig.bbox': 'tight',
})

BLUE = '#0072B2'    # Okabe-Ito blue, as in Figure 1
ORANGE = '#E69F00'  # Okabe-Ito orange, this work's accent
GREY = '#8C8C8C'
# One hue, ordered light-to-dark by cost, so the seven read as a single family;
# marker shape carries the identity so the lines stay traceable in greyscale.
RAMP = ['#9ECAE1', '#7CB0D6', '#5A96CA', '#3B7DBE', '#2166AC', '#174F86', '#0D3A63']
MARKERS = ['o', 's', '^', 'D', 'v', '<', '>']
INK = '#222222'
INTRINSIC = 21_000  # EIP-2028 base cost of a transaction

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_IN = os.path.join(HERE, "..", "data", "scalability", "scalability_gas.csv")
OUT = "figure6_scalability.png"  # written to figures/ (and paper/ if present)

LABELS = {
    'simulateDKYC': 'verify identity',
    'vote': 'cast a vote',
    'initiateDealDispute': 'initiate a dispute',
    'completeDeal': 'complete a deal',
    'createProposal': 'create a proposal',
    'createPrivateDeal': 'create a private deal',
    'joinDAO': 'join the DAO',
}

rows = list(csv.DictReader(open(CSV_IN)))
size = collections.defaultdict(dict)
for r in rows:
    if r['experiment'] != 'size':
        continue
    n, g = int(r['dao_size']), int(r['gas'])
    if r['operation'] == 'executeProposal_removal':
        if int(r['param']) != 3:            # worst case: target at the list tail
            size['removal'][n] = g
    elif r['operation'] in LABELS:
        size[r['operation']][n] = g
sizes = sorted(size['vote'])

fig, (axA, axB) = plt.subplots(1, 2, figsize=(6.5, 2.95))

# ---------------------------------------------------------------- panel (a)
# order the seven by cost so ramp step and vertical position agree
flat_ops = sorted(LABELS, key=lambda o: size[o][sizes[-1]])
style = {op: (RAMP[i], MARKERS[i]) for i, op in enumerate(flat_ops)}
for op in flat_ops:
    colour, mk = style[op]
    axA.plot(sizes, [size[op][n] + INTRINSIC for n in sizes],
             color=colour, lw=1.0, marker=mk, ms=3.0, zorder=2,
             markeredgecolor='white', markeredgewidth=0.35)
axA.plot(sizes, [size['removal'][n] + INTRINSIC for n in sizes],
         color=ORANGE, lw=1.8, marker='o', ms=4.0, zorder=3)

# direct labels at the right edge, pushed apart so none collide
import math
ends = sorted(((size[op][sizes[-1]] + INTRINSIC, LABELS[op], op) for op in LABELS),
              key=lambda t: t[0])
# Minimum vertical gap between right-edge labels, in log10 units. The axes are
# about 2.4 in tall over 2.5 decades, so 8.5 pt of clearance for a 7.2 pt font
# is roughly 0.125 decades; below that the labels overprint each other.
placed, MINSEP = [], 0.125
for y, lab, op in ends:
    ly = math.log10(y)
    if placed and ly - placed[-1][0] < MINSEP:
        ly = placed[-1][0] + MINSEP
    placed.append((ly, lab, op))
for (ly, lab, op), (y, _, _) in zip(placed, ends):
    colour, mk = style[op]
    axA.annotate(lab, xy=(sizes[-1], y), xytext=(1420, 10 ** ly),
                 fontsize=7.2, color=INK, va='center', ha='left',
                 annotation_clip=False,
                 arrowprops=dict(arrowstyle='-', lw=0.4, color=colour,
                                 shrinkA=1.5, shrinkB=0.5))
    axA.plot([1270], [10 ** ly], marker=mk, ms=3.0, color=colour,
             markeredgecolor='white', markeredgewidth=0.35,
             clip_on=False, zorder=4)
axA.annotate('remove a member', xy=(sizes[-1], size['removal'][sizes[-1]] + INTRINSIC),
             xytext=(1250, size['removal'][sizes[-1]] + INTRINSIC),
             fontsize=7.4, color=ORANGE, va='center', ha='left',
             annotation_clip=False, fontweight='bold')

axA.set_xscale('log'); axA.set_yscale('log')
axA.set_xlim(8, 5600); axA.set_ylim(1.7e4, 5.5e6)
axA.set_xticks([10, 100, 1000]); axA.set_xticklabels(['10', '100', '1000'])
axA.set_xticks(sizes, minor=True); axA.set_xticklabels([], minor=True)
axA.set_xlabel('DAO members $n$')
axA.set_ylabel('Transaction gas')
axA.set_title('(a) Cost per operation as the DAO grows', fontsize=9, pad=6)
axA.grid(True, which='major', alpha=0.25, lw=0.5)
axA.set_axisbelow(True)
for s in ('top', 'right'):
    axA.spines[s].set_visible(False)
axA.legend(handles=[
    Line2D([], [], color=RAMP[3], lw=1.0, marker='o', ms=3.0,
           label='independent of $n$ (7 operations)'),
    Line2D([], [], color=ORANGE, lw=1.8, marker='o', ms=4.0,
           label='linear in $n$ (worst case)'),
], loc='lower left', frameon=False, handlelength=1.8, borderpad=0.1,
   labelspacing=0.3)

# ---------------------------------------------------------------- panel (b)
batch = collections.defaultdict(dict)
for r in rows:
    if r['experiment'].startswith('batch_'):
        batch[r['experiment']][int(r['param'])] = int(r['gas'])
bs = sorted(batch['batch_penalty'])
series = [('batch_penalty', BLUE, 'reputation penalty'),
          ('batch_restriction', ORANGE, 'interaction restriction')]
for key, colour, name in series:
    one = [batch[key][b] + INTRINSIC for b in bs]
    sep = [b * (batch[key][1] + INTRINSIC) for b in bs]
    axB.plot(bs, sep, color=colour, lw=1.1, ls=(0, (3, 2)), zorder=2)
    axB.plot(bs, one, color=colour, lw=1.8, marker='o', ms=3.4, zorder=3)
    saving = 100 * (1 - one[-1] / sep[-1])
    axB.annotate(f'{saving:.0f}% cheaper', xy=(bs[-1], (one[-1] * sep[-1]) ** 0.5),
                 xytext=(6, 0), textcoords='offset points',
                 fontsize=7.4, color=colour, ha='left', va='center',
                 annotation_clip=False)

axB.set_xscale('log'); axB.set_yscale('log')
axB.set_xlim(0.85, 108)
axB.set_xticks(bs); axB.set_xticklabels([str(b) for b in bs])
axB.set_xlabel('Members punished in one call, $b$')
axB.set_ylabel('Transaction gas')
axB.set_title('(b) Batch punishment against separate calls', fontsize=9, pad=6)
axB.grid(True, which='major', alpha=0.25, lw=0.5)
axB.set_axisbelow(True)
for s in ('top', 'right'):
    axB.spines[s].set_visible(False)
axB.legend(handles=[
    Line2D([], [], color=BLUE, lw=1.8, label='reputation penalty'),
    Line2D([], [], color=ORANGE, lw=1.8, label='interaction restriction'),
    Line2D([], [], color=INK, lw=1.1, ls=(0, (3, 2)), label='$b$ separate transactions'),
    Line2D([], [], color=INK, lw=1.8, label='one batched transaction'),
], loc='upper left', frameon=False, handlelength=1.6, borderpad=0.1,
   labelspacing=0.22, fontsize=7.6)

fig.subplots_adjust(wspace=0.62)
from common import save_figure
print("wrote", save_figure(plt.gcf(), OUT))
