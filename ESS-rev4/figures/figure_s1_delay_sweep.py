"""Figure S1 (Supporting Information): 1-min delay sweep, 120-360 min.
(a) exact replay on the panel's 30-min issue grid; (b) uniform-issue-offset model (each case's gate time held,
issue offset uniform over the 6-h cycle), split by direction. Inputs: analysis/delay_sweep.csv."""
import csv
import numpy as np
from style import A, results, grid, label, save, plt, NEWER, OLDER, INK

R = results()
s = list(csv.DictReader((A / 'delay_sweep.csv').open()))
d = np.array([int(r['delay_min']) for r in s])
fig = plt.figure(figsize=(7.2, 5.4))
a = fig.add_axes([.1, .58, .87, .36]); b = fig.add_axes([.1, .09, .87, .36])
a.step(d, [100 * int(r['design_newer']) / 1920 for r in s], where='post', color=NEWER, lw=1.4, label='newer than Policy B')
a.step(d, [100 * int(r['design_older']) / 1920 for r in s], where='post', color=OLDER, lw=1.4, label='older than Policy B')
a.step(d, [100 * int(r['design_switched']) / 1920 for r in s], where='post', color=INK, lw=.9, ls='--', label='total')
a.set(xlim=(120, 360), ylim=(0, 60), ylabel='Panel cases (%)', xlabel='Fixed delay (min)')
a.legend(loc='upper center', frameon=False, ncol=3)
grid(a); label(a, '(a)')
b.plot(d, [float(r['uniform_newer_pct']) for r in s], color=NEWER, lw=1.4, label='newer than Policy B')
b.plot(d, [float(r['uniform_older_pct']) for r in s], color=OLDER, lw=1.4, label='older than Policy B')
b.plot(d, [float(r['uniform_pct']) for r in s], color=INK, lw=.9, ls='--', label='total')
best = R['sweep']['uniform_best_delay'][0]
b.axvline(best, color=INK, lw=.7, ls=':')
b.set(xlim=(120, 360), ylim=(0, 40), ylabel='Uniform issue offsets (%)', xlabel='Fixed delay (min)')
b.legend(loc='upper center', frameon=False, ncol=3)
grid(b); label(b, '(b)')
save(fig, 'figure_s1_delay_sweep')
