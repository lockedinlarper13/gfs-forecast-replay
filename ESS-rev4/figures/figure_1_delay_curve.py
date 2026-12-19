"""Figure 1: (a) cycle-selection disagreement with Policy B versus fixed delay (every 5 min, 150-300 min),
split by direction; (b) disagreement by issue offset at 180, 210 and 240 min, split by direction.
Inputs: analysis/results.json (written by analysis/rev4_analysis.py)."""
import numpy as np
from style import results, grid, label, save, plt, NEWER, OLDER, MUTED, COLORS

R = results()
rows = R['curve']['rows']
d = np.array([r['delay_min'] for r in rows])
new = np.array([100 * r['newer'] / 1920 for r in rows]); old = np.array([100 * r['older'] / 1920 for r in rows])
dec = np.array([r['decoded'] for r in rows])
fig = plt.figure(figsize=(7.2, 6.0))
a = fig.add_axes([.09, .585, .88, .37]); b = fig.add_axes([.09, .085, .88, .37])
lo, hi = R['curve']['best_delays']
a.axvspan(lo - 2.5, hi + 2.5, color='#EEF2F5', zorder=0)
a.bar(d, new, width=3.6, color=NEWER, label='Fixed delay selects a newer cycle than Policy B')
a.bar(d, old, width=3.6, bottom=new, color=OLDER, label='Fixed delay selects an older cycle than Policy B')
for x, y, ok in zip(d, new + old, dec):
    if not ok:
        a.text(x, y + .6, '*', ha='center', va='bottom', fontsize=9, color=MUTED)
a.set(xlim=(146, 304), ylim=(0, 34), xlabel='Fixed delay after cycle initialization (min)', ylabel='Cases selecting a different\ncycle from Policy B (%)')
a.set_xticks(range(150, 301, 15))
a.text((lo + hi) / 2, 3.2, f'minimum\n{lo}–{hi} min', ha='center', fontsize=7.5, color=MUTED)
a.text(302, 21, '* switch rate only\n(cycles not decoded)', ha='right', fontsize=7, color=MUTED)
a.legend(loc='upper left', frameon=False)
grid(a); label(a, '(a)')
offs = sorted(int(o) for o in R['switching']['180']['by_offset'])
w = 7.4
from matplotlib.patches import Patch
for i, (dl, col) in enumerate(zip(('180', '210', '240'), COLORS)):
    s = R['switching'][dl]['by_offset']
    x = np.array(offs) + (i - 1) * (w + 1)
    nn = np.array([100 * s[str(o)]['newer'] / s[str(o)]['n'] for o in offs]); oo = np.array([100 * s[str(o)]['older'] / s[str(o)]['n'] for o in offs])
    b.bar(x, nn, width=w, color=col, lw=0)
    b.bar(x, oo, width=w, bottom=nn, facecolor='white', edgecolor=col, hatch='//////', lw=.8)
handles = [Patch(facecolor=c, label=f'{dl} min') for dl, c in zip(('180', '210', '240'), COLORS)]
handles += [Patch(facecolor='#777777', label='solid: newer than Policy B'), Patch(facecolor='white', edgecolor='#777777', hatch='//////', label='hatched: older than Policy B')]
b.set(xlim=(-20, 350), ylim=(0, 105), xlabel='Issue offset: issue time minus start of the most recent cycle (min)',
      ylabel='Cases selecting a different\ncycle from Policy B (%)')
b.set_xticks(offs)
b.legend(handles=handles, title='Fixed delay', loc='upper right', frameon=False, title_fontsize=7.5)
grid(b); label(b, '(b)')
save(fig, 'figure_1_delay_curve')
