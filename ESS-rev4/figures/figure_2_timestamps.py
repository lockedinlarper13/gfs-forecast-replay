"""Figure 2: archive timestamps relative to cycle initialization.
(a) histogram of LastModified minus initialization for the 1,728 required GRIB objects (1-min bins), with the
three prespecified delays and the sampled issue offsets marked; (b) latest required-object offset per cycle
(192 cycles) by cycle hour. Inputs: analysis/objects_table.csv, analysis/gate_by_cycle.csv, analysis/results.json."""
import csv
import numpy as np
from style import A, results, grid, label, save, plt, MUTED, COLORS, INK

R = results()
off = np.array([float(r['grib_offset_min']) for r in csv.DictReader((A / 'objects_table.csv').open())])
cyc = list(csv.DictReader((A / 'gate_by_cycle.csv').open()))
fig = plt.figure(figsize=(7.2, 5.8))
a = fig.add_axes([.09, .57, .88, .38]); b = fig.add_axes([.09, .085, .88, .36])
bins = np.arange(175, 321, 1)
a.hist(off, bins=bins, color='#5B6F80', lw=0)
for dl, col, ls in zip((180, 210, 240), COLORS, ('-', '--', ':')):
    a.axvline(dl, color=col, ls=ls, lw=1.3, label=f'{dl}-min fixed delay')
best = R['sweep']['uniform_best_delay'][0]
a.axvline(best, color=INK, lw=.9, ls=(0, (1, 1.5)), label=f'{best} min: best match for uniform issue offsets')
for o in range(180, 320, 30):
    a.plot(o, 6, marker='^', ms=5.5, color=MUTED, zorder=5)
a.plot([], [], marker='^', ms=6, color=MUTED, ls='none', label='issue offsets sampled by the panel')
a.set(xlim=(175, 320), ylim=(0, None), xlabel='GRIB object LastModified minus cycle initialization (min)', ylabel='Files per 1-min bin')
a.set_ylim(bottom=0)
a.legend(loc='upper right', frameon=False)
grid(a); label(a, '(a)')
hours = ('00', '06', '12', '18')
rng = np.random.default_rng(0)
for i, h in enumerate(hours):
    v = np.array([float(r['max_offset_min']) for r in cyc if r['cycle_utc'][11:13] == h])
    x = i + rng.uniform(-.18, .18, v.size)
    b.scatter(x, v, s=9, color='#5B6F80', lw=0)
for r in cyc:
    v = float(r['max_offset_min'])
    if v > 240:
        i = hours.index(r['cycle_utc'][11:13])
        b.annotate(f"{r['cycle_utc'][:10]} {r['cycle_utc'][11:13]} UTC", (i + .2, v), fontsize=7, color=INK, va='center')
for dl, col, ls in zip((180, 210, 240), COLORS, ('-', '--', ':')):
    b.axhline(dl, color=col, ls=ls, lw=1.1)
b.set(xlim=(-.5, 3.9), ylim=(175, 320), ylabel='Latest required object\nper cycle (min after initialization)', xlabel='Cycle (UTC)')
b.set_xticks(range(4), [f'{h} UTC' for h in hours])
grid(b); label(b, '(b)')
save(fig, 'figure_2_timestamps')
