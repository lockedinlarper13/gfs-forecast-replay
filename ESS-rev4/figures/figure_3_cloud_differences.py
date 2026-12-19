"""Figure 3: cloud differences for switched selections at the three prespecified delays.
(a) distribution of case-mean differences per distinct comparison; (b) node-level differences (every node and
hourly member of every distinct comparison), shown as exceedance; (c) number of distinct comparisons at or above
a threshold, for the whole panel and each half. Inputs: analysis/distinct_comparisons.csv,
analysis/node_differences.csv, analysis/threshold_curve.csv, analysis/results.json."""
import csv
from collections import defaultdict
import numpy as np
from style import A, results, grid, label, save, plt, COLORS, LINES, MARKERS, MUTED

R = results()
D = (180, 210, 240)
cm, nd = defaultdict(list), defaultdict(list)
for r in csv.DictReader((A / 'distinct_comparisons.csv').open()):
    cm[int(r['delay_min'])].append(float(r['case_mae_pp']))
for r in csv.DictReader((A / 'node_differences.csv').open()):
    nd[int(r['delay_min'])].append(float(r['abs_difference_pp']))
th = list(csv.DictReader((A / 'threshold_curve.csv').open()))
for d in D:
    assert len(cm[d]) == R['magnitude'][str(d)]['distinct'] and len(nd[d]) == R['magnitude'][str(d)]['node']['rows']
fig = plt.figure(figsize=(7.2, 6.4))
a = fig.add_axes([.09, .58, .38, .37]); b = fig.add_axes([.59, .58, .38, .37]); c = fig.add_axes([.09, .08, .88, .36])
for d, col, ls in zip(D, COLORS, LINES):
    v = np.sort(cm[d]); n = len(v)
    a.step(np.r_[0, v, 20], np.r_[0, 100 * np.arange(1, n + 1) / n, 100], where='post', color=col, ls=ls, lw=1.5, label=f'{d} min ({n})')
    x = np.arange(1, 101); y = [100 * np.mean(np.array(nd[d]) >= t) for t in x]
    b.plot(x, y, color=col, ls=ls, lw=1.5, label=f'{d} min ({len(nd[d]):,} rows)')
a.axvline(10, color=MUTED, ls=(0, (3, 3)), lw=.8)
a.set(xlim=(0, 20), ylim=(0, 102), xlabel='Case-mean difference (percentage points)', ylabel='Distinct comparisons at or\nbelow difference (%)')
a.legend(loc='lower right', frameon=False, title='Delay (comparisons)', title_fontsize=7.5)
grid(a); label(a, '(a)')
b.set(xlim=(0, 100), ylim=(0, 40), xlabel='Node difference (percentage points)', ylabel='Node and member values at or\nabove difference (%)')
b.legend(loc='upper right', frameon=False)
grid(b); label(b, '(b)')
x = [float(r['threshold_pp']) for r in th]
for d, col, m in zip(D, COLORS, MARKERS):
    c.plot(x, [int(r[f'{d}_all']) for r in th], color=col, lw=1.6, marker=m, ms=3, label=f'{d} min, whole panel')
    if d != 240:
        c.plot(x, [int(r[f'{d}_original']) for r in th], color=col, lw=1, ls='--', label=f'{d} min, original half')
        c.plot(x, [int(r[f'{d}_added']) for r in th], color=col, lw=1, ls=':', label=f'{d} min, added half')
c.axvline(10, color=MUTED, ls=(0, (3, 3)), lw=.8)
c.set(xlim=(0, 20), ylim=(0, 240), xlabel='Threshold on case-mean difference (percentage points)',
      ylabel='Distinct comparisons at or\nabove threshold')
c.set_xticks(range(0, 21, 2))
c.legend(loc='upper right', frameon=False, ncol=3)
grid(c); label(c, '(c)')
save(fig, 'figure_3_cloud_differences')
