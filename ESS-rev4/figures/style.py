"""Shared figure styling and deterministic export (vector PDF without dates + 600-dpi PNG).

No in-figure titles, subtitles or footnotes: that information is in the manuscript captions.
Inputs are read from $ESS_OUT/analysis (default: the revision-4 root); outputs go to $ESS_OUT/figures.
"""
import json, os, sys
from pathlib import Path
import matplotlib as mpl

mpl.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get('ESS_OUT', ROOT)).resolve()
A = OUT / 'analysis'
F = OUT / 'figures'; F.mkdir(parents=True, exist_ok=True)
COLORS = ('#0072B2', '#C54F00', '#007557')
NEWER, OLDER = '#B2182B', '#2166AC'
INK, MUTED, GRID = '#18232E', '#475569', '#E1E7EB'
MARKERS, LINES = ('o', 's', 'D'), ('-', '--', ':')
mpl.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.labelsize': 9,
                     'axes.titlesize': 9.5, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
                     'legend.fontsize': 7.5, 'text.color': INK, 'axes.labelcolor': INK,
                     'xtick.color': INK, 'ytick.color': INK, 'axes.edgecolor': MUTED,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.axisbelow': True,
                     'pdf.fonttype': 42, 'pdf.compression': 6, 'savefig.facecolor': 'white',
                     'svg.hashsalt': 'ess-rev4', 'path.simplify': False})


def results():
    return json.loads((A / 'results.json').read_text())


def grid(ax, axis='y'):
    ax.grid(axis=axis, color=GRID, lw=.7)
    ax.tick_params(length=3, width=.7)


def label(ax, text):
    ax.set_title(text, loc='left', weight='bold', pad=6)


def save(fig, stem):
    fig.savefig(F / f'{stem}.pdf', metadata={'Title': stem, 'Creator': None, 'Producer': None, 'CreationDate': None, 'ModDate': None})
    fig.savefig(F / f'{stem}.png', dpi=600, metadata={'Software': None})
    plt.close(fig)
