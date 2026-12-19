"""Independent standard-library check of the revision-4 headline numbers (no numpy, no shared code).

Different computational path from rev4_analysis.py:
  - the fixed-delay cycle is computed as floor-to-6-h of (issue time - delay), not by scanning candidates;
  - Policy B is taken from the original replay output (phase_cutoffs.csv), not recomputed;
  - gate offsets are read from objects.csv; node values from member_nodes.csv and manifest.jsonl.
Compares each value with analysis/results.json and exits non-zero on any mismatch.
"""
import csv, io, json, statistics, zipfile
from datetime import datetime as DT, timedelta as TD
from common import inp, out

Z = zipfile.ZipFile(inp('runs/AUR-028-review-package.zip'))
rows = lambda n: list(csv.DictReader(io.StringIO(Z.read(n).decode())))
R = json.loads(out('analysis/results.json').read_text())
P = DT.fromisoformat
floor6 = lambda t: t.replace(hour=t.hour // 6 * 6, minute=0, second=0)
pc = rows('runs/AUR-027-v2-phase/phase_cutoffs.csv')
obj = {r['object']: r for r in rows('runs/AUR-027-v2-phase/objects.csv')}
checks = []
def chk(name, mine, theirs):
    checks.append((name, mine, theirs, mine == theirs))

# delay curve with direction
for d in range(150, 301, 5):
    new = old = 0
    for r in pc:
        f = floor6(P(r['target_utc']) - TD(minutes=int(r['lead_min']) + d)); b = P(r['b'])
        new += f > b; old += f < b
    row = next(x for x in R['curve']['rows'] if x['delay_min'] == d)
    chk(f'curve {d}: newer/older', (new, old), (row['newer'], row['older']))
# Policy A, C
chk('Policy A changed', sum(r['a'] != r['b'] for r in pc), R['policy_a']['changed'])
chk('Policy C changed', sum(r['b'] != r['c'] for r in pc), R['policy_c']['changed'])
# gate offsets
off = sorted((P(r['grib_modified_utc']) - P(r['cycle_utc'])).total_seconds() / 60 for r in obj.values())
chk('objects', len(off), R['gate']['objects']['n'])
chk('object offset median', round(statistics.median(off), 9), round(R['gate']['objects']['median'], 9))
chk('object offset min/max', (round(off[0], 9), round(off[-1], 9)), (round(R['gate']['objects']['min'], 9), round(R['gate']['objects']['max'], 9)))
chk('objects <=210 / >240', (sum(x <= 210 for x in off), sum(x > 240 for x in off)), (R['gate']['objects_le210'], R['gate']['objects_gt240']))
# per-case gate of the newest cycle and the uniform-offset optimum (median minimizes mean |d - g|)
g = []
for r in pc:
    t = P(r['target_utc']); issue = t - TD(minutes=int(r['lead_min'])); c = floor6(issue)
    mem = [t.replace(minute=0)] + ([t.replace(minute=0) + TD(hours=1)] if t.minute else [])
    keys = [f'gfs.{c:%Y%m%d}/{c:%H}/atmos/gfs.t{c:%H}z.pgrb2.0p25.f{int((v - c).total_seconds() // 3600):03d}' for v in mem]
    g.append(max((P(obj[k]['grib_modified_utc']) - c).total_seconds() / 60 for k in keys))
chk('case gate median', round(statistics.median(g), 9), round(R['gate']['case_gate']['median'], 9))
ex = {d: sum(abs(d - x) for x in g) / len(g) / 360 * 100 for d in range(120, 361)}
chk('uniform-offset best integer delay', min(ex, key=lambda d: (ex[d], d)), R['sweep']['uniform_best_delay'][0])
chk('uniform-offset % at 180/210/240', tuple(round(ex[d], 9) for d in (180, 210, 240)),
    tuple(round(R['sweep']['at'][str(d)]['uniform_pct'], 9) for d in (180, 210, 240)))
# node-level differences for the 180-minute distinct comparisons
grid = {}
for r in rows('runs/AUR-028-v1/member_nodes.csv'):
    for a in 'AB': grid[(r[f'{a}_key'], int(r['lat']), int(r['lon']))] = float(r[a])
C = [(y, x) for y in (50, 60, 70) for x in (-150, -100, -50, 0, 40, 100)]
for l in inp('AUR-042b/manifest.jsonl').read_text().splitlines():
    m = json.loads(l)
    for (y, x), v in zip(C, m['values']): grid[(m['key'], y, x)] = v
for d in (180, 210, 240):
    seen = set(); nd = []; cm = []
    for r in pc:
        t = P(r['target_utc']); f = floor6(t - TD(minutes=int(r['lead_min']) + d)); b = P(r['b'])
        if f == b or (r['target_utc'], f, b) in seen: continue
        seen.add((r['target_utc'], f, b))
        mem = [t.replace(minute=0)] + ([t.replace(minute=0) + TD(hours=1)] if t.minute else [])
        k = lambda c, v: f'gfs.{c:%Y%m%d}/{c:%H}/atmos/gfs.t{c:%H}z.pgrb2.0p25.f{int((v - c).total_seconds() // 3600):03d}'
        vals = [abs(grid[(k(f, v), y, x)] - grid[(k(b, v), y, x)]) for v in mem for y, x in C]
        nd += vals; cm.append(sum(vals) / len(vals))
    M = R['magnitude'][str(d)]
    chk(f'{d}: distinct comparisons', len(seen), M['distinct'])
    chk(f'{d}: median case-mean (2 dp)', f'{statistics.median(cm):.2f}', f"{M['median']:.2f}")
    chk(f'{d}: >=10 pp comparisons', sum(v >= 10 for v in cm), M['ge10'])
    chk(f'{d}: node rows, >=50 pp rows, max', (len(nd), sum(v >= 50 for v in nd), max(nd)), (M['node']['rows'], M['node']['ge50_rows'], M['node']['max']))
bad = [c for c in checks if not c[3]]
with out('analysis/independent_check.csv').open('w', newline='') as f:
    w = csv.writer(f, lineterminator='\n'); w.writerow(('check', 'independent', 'rev4_analysis', 'match'))
    for c in checks: w.writerow((c[0], c[1], c[2], 'PASS' if c[3] else 'FAIL'))
print(f'independent checks {len(checks)}  pass {len(checks) - len(bad)}  fail {len(bad)}')
for c in bad: print('FAIL', c)
raise SystemExit(1 if bad else 0)
