"""Revision 4 analysis: rebuild every selection from archive listings, then the new analyses.

Inputs (SHA-256 pinned in common.py; read-only):
  runs/AUR-028-review-package.zip  S3 listings (192 cycle XMLs), objects.csv (1,728 candidate GRIB objects with
                                   GRIB/index LastModified and ETags), phase_cutoffs.csv (Policy A/B/C from the
                                   original replay code), member_nodes.csv (original-half decoded node values),
                                   original-half GRIB ranges and their HTTP receipts (.hdr)
  AUR-042b/manifest.jsonl          added-half GRIB ranges: LastModified, ETag, decoded node values
  AUR-042b/aur042b-weather-ranges.tar  added-half GRIB ranges and HTTP receipts
  AUR-042b/full_panel.csv          revision-3 case table (fixed delays vs Policy B); used only as a regression target
Selection logic is re-implemented here (not imported from the replay code) and must reproduce
phase_cutoffs.csv (A, B, C) and full_panel.csv (fixed, B, case values) exactly.

Definitions
  issue offset tau = issue time minus the start of the most recent 6-hourly cycle (minutes, 0 <= tau < 360).
  gate time g(c, members) = max over required GRIB objects of (LastModified - c), minutes.
  Policy B admits c iff c <= LastModified <= issue for every required GRIB object (ties admitted).
  fixed delay d admits c iff c <= issue - d.   newer: fixed cycle later than B (B had not yet admitted it);
  older: fixed cycle earlier than B (B had already admitted a later cycle).
  Uniform-offset model: for each case keep its newest cycle's gate time g and let tau be uniform on [0, 360);
  the fixed rule and the gate then disagree on a set of measure |d - g| (newer if d < g, older if d > g).
  At the design offsets this model must equal the exact replay (checked for every delay in the sweep).
Bootstrap: whole target dates (24) resampled with replacement, 10,000 draws, one seed (20261206) for every
interval; seeds 1-20 are used only to report Monte Carlo sensitivity of interval endpoints.
"""
import csv, io, json, re, statistics, tarfile, zipfile
from collections import Counter, defaultdict
from datetime import datetime as DT, timedelta as TD, timezone
from xml.etree import ElementTree as ET
import numpy as np
from common import inp, out

UTC = timezone.utc
LEADS, DELAYS = (30, 60, 90, 120, 180), (180, 210, 240)
SWEEP = range(120, 361)
SEED, SENS_SEEDS, NBOOT = 20261206, tuple(range(1, 21)), 10000
COORDS = [(y, x) for y in (50, 60, 70) for x in (-150, -100, -50, 0, 40, 100)]
NS = {'s': 'http://s3.amazonaws.com/doc/2006-03-01/'}
mins = lambda td: td.total_seconds() / 60
iso = lambda t: t.isoformat() if t is not None else ''


def q7(v, q):
    v = sorted(v); n = len(v); h = (n - 1) * q; lo = int(h); hi = min(lo + 1, n - 1)
    return v[lo] + (h - lo) * (v[hi] - v[lo])


assert q7([1, 2, 3, 4], .5) == 2.5 and q7([0, 10], .25) == 2.5


def stem(c): return f'gfs.{c:%Y%m%d}/{c:%H}/atmos/gfs.t{c:%H}z.pgrb2.0p25.f'
def members(t):
    lo = t.replace(minute=0)
    return (lo, lo + TD(hours=1)) if t.minute else (lo,)
def key(c, v):
    h, r = divmod(int((v - c).total_seconds()), 3600); assert h > 0 and r == 0
    return stem(c) + f'{h:03d}'
def candidates(t, l):
    cut = t - TD(minutes=l); c = cut.replace(hour=cut.hour // 6 * 6, minute=0)
    return tuple(c - TD(hours=6 * k) for k in range(5) if cut - TD(hours=24) <= c - TD(hours=6 * k) < min(members(t)))


# ---- fixtures (hand-computed) ----------------------------------------------------------------------
_t = DT(2024, 1, 15, 4, 30, tzinfo=UTC)
assert candidates(_t, 30)[0] == DT(2024, 1, 15, 0, tzinfo=UTC) and len(members(_t)) == 2
assert key(DT(2024, 1, 15, 0, tzinfo=UTC), DT(2024, 1, 15, 5, tzinfo=UTC)).endswith('t00z.pgrb2.0p25.f005')
# model: d=180, g=215: disagreement (newer) for tau in [180, 215) -> 35/360 of a uniform cycle
assert max(0, 215 - 180) / 360 == 35 / 360
print('fixtures passed')

# ---- inputs -----------------------------------------------------------------------------------------
Z = zipfile.ZipFile(inp('runs/AUR-028-review-package.zip'))
zrows = lambda n: list(csv.DictReader(io.StringIO(Z.read(n).decode())))
zsums = dict((n, h) for h, n in (l.split('  ', 1) for l in Z.read('SHA256SUMS').decode().splitlines()))
import hashlib
zip_member_ok = sum(hashlib.sha256(Z.read(n)).hexdigest() == h for n, h in zsums.items())
assert zip_member_ok == len(zsums), 'zip member hash mismatch'
objs = {r['object']: r for r in zrows('runs/AUR-027-v2-phase/objects.csv')}
assert len(objs) == 1728 and all(r['status'] == 'complete' for r in objs.values())
phase = {(r['target_utc'], int(r['lead_min'])): r for r in zrows('runs/AUR-027-v2-phase/phase_cutoffs.csv')}
mn = zrows('runs/AUR-028-v1/member_nodes.csv')
manifest = [json.loads(l) for l in inp('AUR-042b/manifest.jsonl').read_text().splitlines()]
panel = {(r['target_utc'], int(r['lead_min']), int(r['delay_min'])): r
         for r in csv.DictReader(inp('AUR-042b/full_panel.csv').open(newline=''))}
assert len(panel) == 5760

# raw S3 listings: every object's LastModified and ETag must equal objects.csv
listing = {}
xmls = sorted(n for n in Z.namelist() if n.startswith('runs/AUR-027-v2-phase/evidence/') and n.endswith('.xml'))
for n in xmls:
    root = ET.fromstring(Z.read(n))
    assert root.findtext('s:IsTruncated', namespaces=NS) == 'false'
    for c in root.findall('s:Contents', NS):
        listing[c.findtext('s:Key', namespaces=NS)] = (DT.fromisoformat(c.findtext('s:LastModified', namespaces=NS).replace('Z', '+00:00')),
                                                      c.findtext('s:ETag', namespaces=NS), int(c.findtext('s:Size', namespaces=NS)))
P = lambda s: DT.fromisoformat(s)
listing_match = sum(listing[k][0] == P(r['grib_modified_utc']) and listing[k][1] == r['grib_etag']
                    and listing[k + '.idx'][0] == P(r['index_modified_utc']) and listing[k + '.idx'][1] == r['index_etag']
                    for k, r in objs.items())
assert listing_match == 1728

# HTTP receipts of the decoded ranges: Last-Modified at retrieval must equal the listing value
def hdr_lm(text):
    """Last-Modified and ETag of the final HTTP response block in a saved receipt."""
    from email.utils import parsedate_to_datetime
    block = [b for b in re.split(r'\r?\n\r?\n', text) if re.search(r'^HTTP/', b, re.M)][-1]
    m = re.search(r'^Last-Modified: (.+?)\r?$', block, re.M | re.I); e = re.search(r'^ETag: (.+?)\r?$', block, re.M | re.I)
    assert re.match(r'HTTP/\S+ 206', block)
    return parsedate_to_datetime(m[1]), e[1]
rkey = lambda name: re.sub(r'^gfs\.(\d{8})_(\d\d)_atmos_', r'gfs.\1/\2/atmos/', name.split('/')[-1][:-4])
receipts = {}
for n in Z.namelist():
    if n.startswith('runs/AUR-028-v1/evidence/') and n.endswith('.hdr'):
        receipts[rkey(n)] = hdr_lm(Z.read(n).decode())
with tarfile.open(inp('AUR-042b/aur042b-weather-ranges.tar')) as T:
    for m in T:
        if m.name.endswith('.hdr'):
            receipts[rkey(m.name)] = hdr_lm(T.extractfile(m).read().decode())
assert len(receipts) == 674
receipt_match = sum(listing[k][0] == lm and listing[k][1] == et for k, (lm, et) in receipts.items())

# decoded node values (original half from member_nodes; added half from manifest)
grid = {}
for r in mn:
    for a in 'AB':
        k = (r[f'{a}_key'], int(r['lat']), int(r['lon'])); v = float(r[a]); assert grid.get(k, v) == v; grid[k] = v
for r in manifest:
    assert P(r['last_modified']) == listing[r['key']][0] and r['etag'] == listing[r['key']][1]
    for (y, x), v in zip(COORDS, r['values'], strict=True):
        k = (r['key'], y, x); assert k not in grid; grid[k] = v
decoded_keys = sorted({k[0] for k in grid})
assert len(decoded_keys) == 674
original_targets = {r['target'] for r in mn}

LM = lambda k: P(objs[k]['grib_modified_utc'])
ILM = lambda k: P(objs[k]['index_modified_utc'])


def point(c, v, y, x): return grid[(key(c, v), y, x)]


# ---- rebuild every case ----------------------------------------------------------------------------
cases = []
for (ts, l), pr in sorted(phase.items(), key=lambda kv: (kv[0][0], kv[0][1])):
    t = P(ts); issue = t - TD(minutes=l); cs = candidates(t, l); mem = members(t)
    keys = {c: [key(c, v) for v in mem] for c in cs}
    gate = {c: mins(max(LM(k) for k in keys[c]) - c) for c in cs}
    ok = lambda c, idx=False: all(c <= LM(k) <= issue for k in keys[c]) and (not idx or all(c <= ILM(k) <= issue for k in keys[c]))
    A = cs[0]; B = next((c for c in cs if ok(c)), None); C = next((c for c in cs if ok(c, True)), None)
    assert (iso(A), iso(B), iso(C)) == (pr['a'], pr['b'], pr['c']), ts
    c0 = issue.replace(hour=issue.hour // 6 * 6, minute=0); assert c0 == cs[0]
    tau = mins(issue - c0); assert tau % 30 == 0 and 0 <= tau < 360
    half = 'original' if ts in original_targets else 'added'
    blk = t.hour // 6 * 6
    assert (half == 'original') == ((t.month % 2 == 1 and blk in (0, 12)) or (t.month % 2 == 0 and blk in (6, 18)))
    rec = dict(t=t, ts=ts, l=l, issue=issue, cs=cs, mem=mem, keys=keys, gate=gate, A=A, B=B, C=C, c0=c0, tau=tau,
               g=gate[c0], half=half, date=ts[:10], phase=(t.hour % 6) * 60 + t.minute, fixed={}, val={}, dirn={})
    for d in DELAYS:
        F = next(c for c in cs if c <= issue - TD(minutes=d))
        pf = panel[(ts, l, d)]; assert (iso(F), iso(B)) == (pf['fixed'], pf['policy_b'])
        v = float(np.mean([abs(point(F, h, y, x) - point(B, h, y, x)) for h in mem for y, x in COORDS]))
        assert repr(v) == pf['case_mae_pp'] or float(pf['case_mae_pp']) == v, (ts, l, d)
        rec['fixed'][d] = F; rec['val'][d] = v
        rec['dirn'][d] = 'same' if F == B else 'newer' if F > B else 'older'
    cases.append(rec)
assert len(cases) == 1920
dates = sorted({c['date'] for c in cases}); assert len(dates) == 24
R = dict(inputs_verified=True, zip_members_hash_checked=zip_member_ok, listing_xml_files=len(xmls),
         listing_objects_matched=listing_match, receipts_checked=len(receipts), receipts_lastmodified_etag_match=receipt_match,
         decoded_keys=len(decoded_keys), cases=len(cases), dates=len(dates), targets=len({c['ts'] for c in cases}),
         leads=list(LEADS), phases=sorted({c['phase'] for c in cases}), selections_reproduced='A,B,C vs phase_cutoffs 1920/1920; fixed,B,value vs full_panel 5760/5760')

# ---- design: issue offsets -------------------------------------------------------------------------
R['design_offsets'] = {str(int(o)): n for o, n in sorted(Counter(c['tau'] for c in cases).items())}
R['lead_offsets'] = {str(l): sorted({int(c['tau']) for c in cases if c['l'] == l}) for l in LEADS}

# ---- switching at the three delays: direction, offsets, leads ----------------------------------------
def boot_draws(seed): return np.random.default_rng(seed).integers(0, 24, size=(NBOOT, 24))
DI = {d: i for i, d in enumerate(dates)}
sw = {}
for d in DELAYS:
    s = [c for c in cases if c['dirn'][d] != 'same']
    sw[d] = dict(switched=len(s), share=len(s) / 1920, newer=sum(c['dirn'][d] == 'newer' for c in s),
                 older=sum(c['dirn'][d] == 'older' for c in s),
                 by_lead={str(l): sum(c['l'] == l for c in s) for l in LEADS},
                 by_offset={str(int(o)): dict(n=sum(c['tau'] == o for c in cases), newer=sum(c['tau'] == o and c['dirn'][d] == 'newer' for c in cases),
                                              older=sum(c['tau'] == o and c['dirn'][d] == 'older' for c in cases)) for o in sorted({c['tau'] for c in cases})},
                 cycle_gap_h=dict(Counter(int(abs(mins(c['fixed'][d] - c['B'])) // 60) for c in s)),
                 per_date_pct=[100 * sum(c['date'] == x for c in s) / 80 for x in dates])
    sw[d]['per_date_min_max'] = [min(sw[d]['per_date_pct']), max(sw[d]['per_date_pct'])]
R['switching'] = {str(d): v for d, v in sw.items()}

# ---- 1-minute delay sweep: exact replay on the design and the uniform-offset model --------------------
sweep = []
for d in SWEEP:
    new = old = 0; mnew = mold = 0
    for c in cases:
        F = next(x for x in c['cs'] if x <= c['issue'] - TD(minutes=d))
        new += F > c['B']; old += F < c['B']
        mnew += d <= c['tau'] < c['g']; mold += c['g'] <= c['tau'] < d
    assert (new, old) == (mnew, mold), ('model differs from exact replay at design offsets', d)
    un = sum(max(0.0, c['g'] - d) for c in cases) / 1920 / 360; uo = sum(max(0.0, d - c['g']) for c in cases) / 1920 / 360
    sweep.append(dict(delay_min=d, design_switched=new + old, design_newer=new, design_older=old,
                      uniform_pct=100 * (un + uo), uniform_newer_pct=100 * un, uniform_older_pct=100 * uo))
R['model_equals_exact_replay_all_sweep_delays'] = True
dmin = min(r['design_switched'] for r in sweep)
best_design = [r['delay_min'] for r in sweep if r['design_switched'] == dmin]
umin = min(r['uniform_pct'] for r in sweep)
best_uniform = [r['delay_min'] for r in sweep if r['uniform_pct'] == umin]
gs = sorted(c['g'] for c in cases)
obj_off = sorted(mins(LM(k) - P(r['cycle_utc'])) for k, r in objs.items())
uobj = {d: sum(abs(d - x) for x in obj_off) / len(obj_off) / 360 * 100 for d in SWEEP}
best_obj = min(uobj, key=lambda d: (uobj[d], d))
R['sweep'] = dict(range=[SWEEP[0], SWEEP[-1]], design_min_switched=dmin, design_best_delays=[best_design[0], best_design[-1]],
                  design_best_contiguous=best_design == list(range(best_design[0], best_design[-1] + 1)),
                  uniform_min_pct=umin, uniform_best_delay=best_uniform, case_gate_median=statistics.median(gs),
                  per_object_weighting_best_delay=best_obj, per_object_weighting_min_pct=uobj[best_obj],
                  at={str(r['delay_min']): r for r in sweep if r['delay_min'] in (180, 210, 240, best_uniform[0], best_obj)})
# identical selections on the design for all delays in (210, 240]
sel = lambda d: [next(x for x in c['cs'] if x <= c['issue'] - TD(minutes=d)) for c in cases]
R['sweep']['design_selections_identical_211_to_240'] = all(sel(d) == sel(240) for d in range(211, 241))
# grid phase: shift every issue offset by s minutes (0-29), holding each case's gate time
shifts = []
for s in range(30):
    cnt = {d: sum((c['tau'] + s >= d) != (c['tau'] + s >= c['g']) for c in cases) for d in SWEEP}
    m = min(cnt.values()); b = [d for d in SWEEP if cnt[d] == m]
    shifts.append(dict(shift_min=s, min_switched=m, min_pct=100 * m / 1920, best_lo=b[0], best_hi=b[-1],
                       contiguous=b == list(range(b[0], b[-1] + 1)), pct_180=100 * cnt[180] / 1920, pct_210=100 * cnt[210] / 1920, pct_240=100 * cnt[240] / 1920))
R['grid_shift'] = dict(rows=shifts, best_lo_range=[min(r['best_lo'] for r in shifts), max(r['best_lo'] for r in shifts)],
                       best_hi_range=[min(r['best_hi'] for r in shifts), max(r['best_hi'] for r in shifts)],
                       ranking_210_below_240_shifts=sum(r['pct_210'] < r['pct_240'] for r in shifts),
                       all_contiguous=all(r['contiguous'] for r in shifts))
# ---- delay curve every 5 min, 150-300 (the reported curve) ---------------------------------------------
CURVE = range(150, 301, 5)
WITHIN_PP = 1.0
selmap = {d: [next(x for x in c['cs'] if x <= c['issue'] - TD(minutes=d)) for c in cases] for d in CURVE}
dirs = {d: ['same' if F == c['B'] else 'newer' if F > c['B'] else 'older' for F, c in zip(selmap[d], cases)] for d in CURVE}
dmat = {d: np.array([[sum(1 for c, x in zip(cases, dirs[d]) if c['date'] == dt and x != 'same')] for dt in dates]).ravel() for d in CURVE}
curve = []
for d in CURVE:
    s = int(dmat[d].sum())
    curve.append(dict(delay_min=d, switched=s, pct=100 * s / 1920, newer=dirs[d].count('newer'), older=dirs[d].count('older')))
cmin = min(r['pct'] for r in curve)
best_c = [r['delay_min'] for r in curve if r['pct'] == cmin]
within = [r['delay_min'] for r in curve if r['pct'] <= cmin + WITHIN_PP]
# date-cluster interval for the minimum rate and for the best-match delays (one seed)
dr = boot_draws(SEED)
M = np.stack([dmat[d] for d in CURVE])                      # delays x dates
rates = M[:, dr].sum(2) / (80 * 24) * 100                   # delays x draws
mins_ = rates.min(0); lo_best = []; hi_best = []; lo_w = []; hi_w = []
D_ = np.array(list(CURVE))
for j in range(NBOOT):
    b = D_[rates[:, j] == mins_[j]]; w_ = D_[rates[:, j] <= mins_[j] + WITHIN_PP]
    lo_best.append(b.min()); hi_best.append(b.max()); lo_w.append(w_.min()); hi_w.append(w_.max())
pc = lambda a: [float(x) for x in np.percentile(a, [2.5, 97.5])]
# cloud differences only where every switched case's two cycles are already decoded
for r, d in zip(curve, CURVE):
    need = {(key(F, h)) for F, c, x in zip(selmap[d], cases, dirs[d]) if x != 'same' for h in c['mem']} | \
           {key(c['B'], h) for c, x in zip(cases, dirs[d]) if x != 'same' for h in c['mem']}
    miss = need - set(decoded_keys)
    r['decoded'] = not miss; r['undecoded_objects'] = len(miss)
    r['same_selections_as'] = next((dd for dd in DELAYS if selmap[d] == [next(x for x in c['cs'] if x <= c['issue'] - TD(minutes=dd)) for c in cases]), '')
    if not miss:
        vals = {}; ncases = ge10c = 0
        for F, c, x in zip(selmap[d], cases, dirs[d]):
            if x == 'same': continue
            v = float(np.mean([abs(point(F, h, y, xx) - point(c['B'], h, y, xx)) for h in c['mem'] for y, xx in COORDS]))
            vals.setdefault((c['ts'], F, c['B']), v); ncases += 1; ge10c += v >= 10
        vv = sorted(vals.values())
        r.update(distinct=len(vv), median_pp=q7(vv, .5) if vv else '', ge10_comparisons=sum(v >= 10 for v in vv), ge10_cases=ge10c)
    else:
        r.update(distinct='', median_pp='', ge10_comparisons='', ge10_cases='')
gaps = {int(abs(mins(F - c['B']))) for d in CURVE for F, c in zip(selmap[d], cases) if F != c['B']}
R['curve_all_switch_gaps_min'] = sorted(gaps)
R['sweep_max_older_at_or_below_210'] = max(r['design_older'] for r in sweep if r['delay_min'] <= 210)
R['curve'] = dict(step_min=5, range=[150, 300], rows=curve, min_pct=cmin, min_switched=min(r['switched'] for r in curve),
                  best_delays=[best_c[0], best_c[-1]], best_contiguous=best_c == list(range(best_c[0], best_c[-1] + 1, 5)),
                  within_1pp=[within[0], within[-1]], within_1pp_contiguous=within == list(range(within[0], within[-1] + 1, 5)),
                  boot_seed=SEED, min_pct_ci=pc(mins_), best_lo_ci=pc(lo_best), best_hi_ci=pc(hi_best),
                  within_lo_ci=pc(lo_w), within_hi_ci=pc(hi_w), best_lo_all=[int(min(lo_best)), int(max(lo_best))], best_hi_all=[int(min(hi_best)), int(max(hi_best))],
                  within_lo_all=[int(min(lo_w)), int(max(lo_w))], within_hi_all=[int(min(hi_w)), int(max(hi_w))], distinct_selection_sets=len({tuple(v) for v in selmap.values()}),
                  decoded_delays=[r['delay_min'] for r in curve if r['decoded']])
with out('analysis/delay_curve_5min.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, list(curve[0]), lineterminator='\n'); w.writeheader(); w.writerows(curve)
with out('analysis/delay_sweep.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, list(sweep[0]), lineterminator='\n'); w.writeheader(); w.writerows(sweep)
with out('analysis/grid_shift.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, list(shifts[0]), lineterminator='\n'); w.writeheader(); w.writerows(shifts)

# ---- gate characterization ---------------------------------------------------------------------------
def summ(v):
    v = sorted(v)
    return dict(n=len(v), min=v[0], q10=q7(v, .1), q25=q7(v, .25), median=q7(v, .5), q75=q7(v, .75), q90=q7(v, .9), max=v[-1])
orows = []
for k, r in sorted(objs.items()):
    c = P(r['cycle_utc']); rc = receipts.get(k)
    orows.append(dict(object=k, cycle_utc=r['cycle_utc'], cycle_hour=f'{c:%H}', forecast_hour=int(k[-3:]), member_valid_utc=r['member_valid_utc'],
                      grib_lastmodified_utc=r['grib_modified_utc'], grib_offset_min=repr(mins(LM(k) - c)),
                      index_lastmodified_utc=r['index_modified_utc'], index_lag_s=int((ILM(k) - LM(k)).total_seconds()),
                      grib_etag=r['grib_etag'].strip('"'), index_etag=r['index_etag'].strip('"'),
                      etag_plain_md5_form=bool(re.fullmatch(r'"[0-9a-f]{32}"', r['grib_etag'])) and bool(re.fullmatch(r'"[0-9a-f]{32}"', r['index_etag'])),
                      listing_match=True, decoded=k in set(decoded_keys),
                      receipt_lastmodified_equal=('' if rc is None else rc[0] == LM(k) and rc[1] == r['grib_etag'])))
with out('analysis/objects_table.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, list(orows[0]), lineterminator='\n'); w.writeheader(); w.writerows(orows)
off = {r['object']: float(r['grib_offset_min']) for r in orows}
lag = [r['index_lag_s'] for r in orows]
by_hour = {h: summ([off[r['object']] for r in orows if r['cycle_hour'] == h]) for h in ('00', '06', '12', '18')}
by_year = {y: summ([off[r['object']] for r in orows if r['cycle_utc'][:4] == y]) for y in ('2024', '2025')}
for h in by_hour:
    by_hour[h]['gt240'] = sum(off[r['object']] > 240 for r in orows if r['cycle_hour'] == h)
    by_hour[h]['le210'] = sum(off[r['object']] <= 210 for r in orows if r['cycle_hour'] == h)
cyc = defaultdict(list)
for r in orows: cyc[r['cycle_utc']].append(off[r['object']])
late_cycles = []
for c, v in sorted(cyc.items()):
    if max(v) > 240:
        cc = P(c); st_ = stem(cc)
        lst = [mins(lm - cc) for k_, (lm, e, s) in listing.items() if k_.startswith(st_) and not k_.endswith('.idx')]
        late_cycles.append(dict(cycle=c, panel_objects=len(v), panel_gt240=sum(x > 240 for x in v), panel_max=max(v), panel_median=statistics.median(v),
                                listing_grib_objects=len(lst), listing_gt240=sum(x > 240 for x in lst), listing_median=statistics.median(lst),
                                late_objects=';'.join(f"{k[-4:]}={off[k]:.1f}" for k in sorted(off) if P(objs[k]['cycle_utc']) == cc and off[k] > 240)))
allcyc = [statistics.median([mins(lm - P(c)) for k_, (lm, e, s) in listing.items() if k_.startswith(stem(P(c))) and not k_.endswith('.idx')]) for c in cyc]
R['gate'] = dict(objects=summ(obj_off), objects_le180=sum(x <= 180 for x in obj_off), objects_le210=sum(x <= 210 for x in obj_off),
                 objects_210_240=sum(210 < x <= 240 for x in obj_off), objects_gt240=sum(x > 240 for x in obj_off),
                 objects_before_init=sum(x < 0 for x in obj_off), by_cycle_hour=by_hour, by_year=by_year,
                 case_gate=summ(gs), case_gate_le210=sum(x <= 210 for x in gs), case_gate_gt240=sum(x > 240 for x in gs),
                 cycles=len(cyc), cycles_with_gt240=len(late_cycles), late_cycles=late_cycles,
                 listing_cycle_median_offsets=summ(allcyc),
                 index_lag_s=summ(lag), index_before_grib=sum(x < 0 for x in lag),
                 etag_plain_form=sum(r['etag_plain_md5_form'] for r in orows), etag_with_suffix=sum('-' in r['grib_etag'] + r['index_etag'] for r in orows))
with out('analysis/gate_by_cycle.csv').open('w', newline='') as f:
    w = csv.writer(f, lineterminator='\n'); w.writerow(('cycle_utc', 'panel_objects', 'min_offset_min', 'median_offset_min', 'max_offset_min'))
    for c, v in sorted(cyc.items()): w.writerow((c, len(v), repr(min(v)), repr(statistics.median(v)), repr(max(v))))
# which cycles produce the 240-minute 'newer' switches
R['newer_240_cases'] = [dict(target=c['ts'], lead=c['l'], issue_offset=c['tau'], fixed=iso(c['fixed'][240]), gate=iso(c['B']),
                             fixed_cycle_gate_min=c['gate'][c['fixed'][240]]) for c in cases if c['dirn'][240] == 'newer']
R['older_240_offsets'] = dict(Counter(int(c['tau']) for c in cases if c['dirn'][240] == 'older'))
R['older_240_gate_range'] = [min(c['g'] for c in cases if c['dirn'][240] == 'older'), max(c['g'] for c in cases if c['dirn'][240] == 'older')]

# ---- Policies A and C ---------------------------------------------------------------------------------
pa = [c for c in cases if c['A'] != c['B']]
R['policy_a'] = dict(changed=len(pa), share=len(pa) / 1920, equals_offset_below_gate=sum(c['tau'] < c['g'] for c in cases) == len(pa)
                     and all(c['tau'] < c['g'] for c in pa), by_lead={str(l): sum(c['l'] == l for c in pa) for l in LEADS},
                     by_offset={str(int(o)): sum(c['tau'] == o for c in pa) for o in sorted({c['tau'] for c in cases})})
pc_ = [c for c in cases if c['B'] != c['C']]
R['policy_c'] = dict(changed=len(pc_), cases=[dict(target=c['ts'], lead=c['l'], issue=iso(c['issue']), b=iso(c['B']), c=iso(c['C']),
                     index_after_issue_s=max(int((ILM(k) - c['issue']).total_seconds()) for k in c['keys'][c['B']])) for c in pc_])

# ---- magnitudes: distinct comparisons, node level, thresholds, halves ---------------------------------
comp = {}; node_rows = []
for d in DELAYS:
    cmp_ = {}
    for c in cases:
        if c['dirn'][d] == 'same': continue
        k = (c['ts'], c['fixed'][d], c['B'])
        e = cmp_.setdefault(k, dict(target=c['ts'], date=c['date'], fixed=c['fixed'][d], b=c['B'], value=c['val'][d], leads=[], half=c['half'],
                                    dirn=c['dirn'][d], mem=c['mem'], block=c['ts'][:11] + f"{c['t'].hour // 6 * 6:02d}"))
        assert e['value'] == c['val'][d]; e['leads'].append(c['l'])
    comp[d] = cmp_
    for k, e in sorted(cmp_.items()):
        e['nodes'] = [abs(point(e['fixed'], h, y, x) - point(e['b'], h, y, x)) for h in e['mem'] for y, x in COORDS]
        for i, h in enumerate(e['mem']):
            for j, (y, x) in enumerate(COORDS):
                node_rows.append(dict(delay_min=d, target_utc=e['target'], fixed_cycle=iso(e['fixed']), policy_b_cycle=iso(e['b']), member_valid_utc=iso(h),
                                      lat=y, lon=x, fixed_value=point(e['fixed'], h, y, x), policy_b_value=point(e['b'], h, y, x), abs_difference_pp=e['nodes'][i * 18 + j]))
with out('analysis/node_differences.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, list(node_rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(node_rows)
with out('analysis/distinct_comparisons.csv').open('w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(('delay_min', 'target_utc', 'fixed_cycle', 'policy_b_cycle', 'direction', 'half', 'switched_leads_min', 'case_mae_pp', 'node_max_pp'))
    for d in DELAYS:
        for k, e in sorted(comp[d].items()):
            w.writerow((d, e['target'], iso(e['fixed']), iso(e['b']), e['dirn'], e['half'], '+'.join(map(str, sorted(e['leads']))), repr(e['value']), repr(max(e['nodes']))))

THR = [x / 2 for x in range(0, 41)]
mag = {}
for d in DELAYS:
    v = sorted(e['value'] for e in comp[d].values()); nd = sorted(x for e in comp[d].values() for x in e['nodes'])
    ge10 = [e for e in comp[d].values() if e['value'] >= 10]
    mag[d] = dict(distinct=len(v), cases_per_comparison=sw[d]['switched'] / len(v), median=q7(v, .5), q25=q7(v, .25), q75=q7(v, .75), max=v[-1], min=v[0],
                  ge10=len(ge10), ge10_share=len(ge10) / len(v), ge10_cases=sum(1 for c in cases if c['dirn'][d] != 'same' and c['val'][d] >= 10),
                  ge10_dates=len({e['date'] for e in ge10}), ge10_blocks=len({e['block'] for e in ge10}),
                  by_direction={dn: dict(n=sum(e['dirn'] == dn for e in comp[d].values()),
                                         median=q7([e['value'] for e in comp[d].values() if e['dirn'] == dn], .5) if any(e['dirn'] == dn for e in comp[d].values()) else None)
                                for dn in ('newer', 'older')},
                  lead_sets={'+'.join(map(str, s)): dict(comparisons=n, ge10=sum(1 for e in ge10 if tuple(sorted(e['leads'])) == s))
                             for s, n in sorted(Counter(tuple(sorted(e['leads'])) for e in comp[d].values()).items())},
                  node=dict(rows=len(nd), median=q7(nd, .5), q25=q7(nd, .25), q75=q7(nd, .75), q90=q7(nd, .9), max=nd[-1],
                            zero_share=sum(x == 0 for x in nd) / len(nd), ge10_share=sum(x >= 10 for x in nd) / len(nd),
                            ge25_share=sum(x >= 25 for x in nd) / len(nd), ge50_share=sum(x >= 50 for x in nd) / len(nd),
                            ge50_rows=sum(x >= 50 for x in nd), comparisons_with_node_ge50=sum(max(e['nodes']) >= 50 for e in comp[d].values())),
                  threshold_curve={f'{x:.1f}': sum(e['value'] >= x for e in comp[d].values()) for x in THR},
                  halves={h: dict(cases=960, switched=sum(c['half'] == h and c['dirn'][d] != 'same' for c in cases),
                                  comparisons=sum(e['half'] == h for e in comp[d].values()),
                                  ge10=sum(e['half'] == h and e['value'] >= 10 for e in comp[d].values()),
                                  median=q7([e['value'] for e in comp[d].values() if e['half'] == h], .5),
                                  threshold_curve={f'{x:.1f}': sum(e['half'] == h and e['value'] >= x for e in comp[d].values()) for x in THR})
                          for h in ('original', 'added')})
    mag[d]['node']['ge_curve_pct'] = {str(x): 100 * sum(y >= x for y in nd) / len(nd) for x in range(0, 101, 5)}
k180, k210 = set(comp[180]), set(comp[210])
R['nesting'] = dict(every_210_in_180=k210 <= k180, extra_180=len(k180 - k210), extra_180_max=max(comp[180][k]['value'] for k in k180 - k210),
                    extra_180_ge10=sum(comp[180][k]['value'] >= 10 for k in k180 - k210),
                    same_values=all(comp[180][k]['value'] == comp[210][k]['value'] for k in k210),
                    ge10_sets_equal={k for k in k180 if comp[180][k]['value'] >= 10} == {k for k in k210 if comp[210][k]['value'] >= 10},
                    shared_one_more_lead=sum(len(comp[180][k]['leads']) == len(comp[210][k]['leads']) + 1 for k in k210))
with out('analysis/threshold_curve.csv').open('w', newline='') as f:
    w = csv.writer(f, lineterminator='\n'); w.writerow(('threshold_pp', *(f'{d}_{h}' for d in DELAYS for h in ('all', 'original', 'added'))))
    for x in THR:
        s = f'{x:.1f}'
        w.writerow((s, *(v for d in DELAYS for v in (mag[d]['threshold_curve'][s], mag[d]['halves']['original']['threshold_curve'][s], mag[d]['halves']['added']['threshold_curve'][s]))))


# ---- bootstrap (one seed for every interval; seeds 1-20 for Monte Carlo sensitivity) -------------------
def boot(seed):
    dr = boot_draws(seed); res = {}
    for d in DELAYS:
        s = np.array([sum(c['date'] == x and c['dirn'][d] != 'same' for c in cases) for x in dates])
        res[f'switch_{d}'] = [float(x) for x in np.percentile(s[dr].sum(1) / (80 * 24), [2.5, 97.5])]
        by = [np.array([e['value'] for e in comp[d].values() if e['date'] == x]) for x in dates]
        bn = [np.array([y for e in comp[d].values() if e['date'] == x for y in e['nodes']]) for x in dates]
        med, sh, nmed, n50, empty = [], [], [], [], 0
        for ix in dr:
            v = np.concatenate([by[i] for i in ix])
            if v.size == 0: empty += 1; continue
            nv = np.concatenate([bn[i] for i in ix])
            med.append(np.median(v)); sh.append((v >= 10).mean()); nmed.append(np.median(nv)); n50.append((nv >= 50).mean())
        pct = lambda a: [float(x) for x in np.percentile(a, [2.5, 97.5])]
        res[d] = dict(median_ci=pct(med), ge10_share_ci=pct(sh), node_median_ci=pct(nmed), node_ge50_ci=pct(n50), empty=empty)
    return res
B0 = boot(SEED)
SENS = {s: boot(s) for s in SENS_SEEDS}
R['bootstrap'] = dict(seed=SEED, resamples=NBOOT, primary={str(k): v for k, v in B0.items()})
rng_ = lambda f: [min(f(SENS[s]) for s in SENS_SEEDS), max(f(SENS[s]) for s in SENS_SEEDS)]
R['seed_sensitivity'] = dict(seeds=[SENS_SEEDS[0], SENS_SEEDS[-1]], **{str(d): dict(
    switch_lo=rng_(lambda b: b[f'switch_{d}'][0]), switch_hi=rng_(lambda b: b[f'switch_{d}'][1]),
    median_lo=rng_(lambda b: b[d]['median_ci'][0]), median_hi=rng_(lambda b: b[d]['median_ci'][1]),
    empty=rng_(lambda b: b[d]['empty'])) for d in DELAYS})
R['magnitude'] = {str(d): v for d, v in mag.items()}
R['nodes'] = [list(x) for x in COORDS]

# ---- full case table (deposit) -------------------------------------------------------------------------
cols = ['target_utc', 'lead_min', 'issue_utc', 'target_phase_min', 'issue_offset_min', 'half', 'member_valid_utc', 'candidate_cycles',
        'newest_cycle', 'newest_cycle_objects', 'newest_cycle_grib_lastmodified_utc', 'newest_cycle_index_lastmodified_utc', 'newest_cycle_gate_offset_min',
        'policy_a', 'policy_b', 'policy_c', 'policy_b_objects', 'policy_b_grib_lastmodified_utc', 'policy_b_slack_min',
        'all_candidates_grib_lastmodified_utc', 'all_candidates_index_lastmodified_utc']
for d in DELAYS: cols += [f'fixed_{d}', f'direction_{d}', f'case_mae_pp_{d}']
with out('analysis/case_table.csv').open('w', newline='') as f:
    w = csv.writer(f, lineterminator='\n'); w.writerow(cols)
    for c in cases:
        b = c['B']; row = [c['ts'], c['l'], iso(c['issue']), c['phase'], int(c['tau']), c['half'], ';'.join(map(iso, c['mem'])), ';'.join(map(iso, c['cs'])),
                           iso(c['c0']), ';'.join(c['keys'][c['c0']]), ';'.join(objs[k]['grib_modified_utc'] for k in c['keys'][c['c0']]),
                           ';'.join(objs[k]['index_modified_utc'] for k in c['keys'][c['c0']]), repr(c['g']), iso(c['A']), iso(b), iso(c['C']),
                           ';'.join(c['keys'][b]), ';'.join(objs[k]['grib_modified_utc'] for k in c['keys'][b]), repr(mins(c['issue'] - max(LM(k) for k in c['keys'][b]))),
                           ' / '.join(iso(x) + '=' + ';'.join(objs[k]['grib_modified_utc'] for k in c['keys'][x]) for x in c['cs']),
                           ' / '.join(iso(x) + '=' + ';'.join(objs[k]['index_modified_utc'] for k in c['keys'][x]) for x in c['cs'])]
        for d in DELAYS: row += [iso(c['fixed'][d]), c['dirn'][d], repr(c['val'][d])]
        w.writerow(row)
out('analysis/results.json').write_text(json.dumps(R, indent=1, sort_keys=True, default=str) + '\n')
print(json.dumps({k: R[k] for k in ('sweep', 'gate')}, indent=1, default=str)[:6000])
for d in DELAYS:
    print(d, {k: R['switching'][str(d)][k] for k in ('switched', 'newer', 'older')}, {k: mag[d][k] for k in ('distinct', 'median', 'ge10')}, mag[d]['node'])
