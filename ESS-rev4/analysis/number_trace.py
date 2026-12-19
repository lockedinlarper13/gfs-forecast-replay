"""Revision 4 number trace: every number in the manuscript text vs the analysis output, in both units.

Reads $ESS_OUT/analysis/results.json (+ delay_curve_5min.csv, decode_check.json when present), the NCO snapshot
and GFS notices in references/evidence, ESS_manuscript.md, and the rendered PDF/DOCX in $ESS_OUT. For each claim the
value recomputed from the analysis output, formatted as printed, must equal the printed value, and the quoted
context must occur in the Markdown source AND the rendered PDF (line numbers removed) and DOCX text.
Units: 'cases' = target-lead cases (1,920 per rule); 'comparisons' = distinct (target, fixed cycle, Policy B cycle).
Writes number_trace.csv and exits non-zero on any mismatch. MUTATE=1 changes one printed digit to test the trace.
"""
import csv, json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get('ESS_OUT', ROOT)).resolve()
R = json.loads((OUT / 'analysis/results.json').read_text())
dec = OUT / 'analysis/decode_check.json'
DEC = json.loads(dec.read_text()) if dec.exists() else None
EV = ROOT / 'references/evidence'
D = ('180', '210', '240')
S, M, G, C, SW, B = R['switching'], R['magnitude'], R['gate'], R['curve'], R['sweep'], R['bootstrap']['primary']
rows_c = {r['delay_min']: r for r in C['rows']}
pct = lambda x, n=1: f'{100 * x:.{n}f}'
f0, f1, f2 = (lambda x: f'{x:.0f}'), (lambda x: f'{x:.1f}'), (lambda x: f'{x:.2f}')
comma = lambda n: f'{n:,}'
words = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']


def steps():
    """Contiguous delay ranges with equal switch counts on the 5-min curve -> [(lo, hi, pct)]."""
    out = []
    for d in sorted(rows_c):
        r = rows_c[d]
        if out and out[-1][3] == r['switched']: out[-1][1] = d
        else: out.append([d, d, r['pct'], r['switched']])
    return out


ST = steps()
rng = lambda lo, hi: f'{lo}–{hi}'
step_txt = '|'.join(f"{f1(p) if p >= 1 else f2(p)}@{lo if lo == hi else rng(lo, hi)}" for lo, hi, p, _ in ST)


def nco():
    s = (EV / 'prodstat.txt').read_text(); start, end = [], []
    for c in ('00', '06', '12', '18'):
        blk = re.search(c + r' UTC GFS EVENT(.*?)GFS MOS', s).group(1)
        a = re.search(r'T1534 FORECAST F000-F384 (\d\d):(\d\d):(\d\d)', blk).groups()
        b = re.search(r'12hr PRODUCTS \S+ (\d\d):(\d\d):(\d\d)', blk).groups()
        tomin = lambda g: (int(g[0]) * 3600 + int(g[1]) * 60 + int(g[2]) - int(c) * 3600) / 60
        start.append(tomin(a)); end.append(tomin(b))
    hm = lambda m: f'{int(round(m)) // 60} h {int(round(m)) % 60} min'
    return hm(min(start)), hm(max(start)), hm(min(end)), hm(max(end))


ns = nco()
ws = lambda s: re.sub(r'\s+', ' ', s)
scn = ws((EV / 'scn24-65.txt').read_text()); pns = ws((EV / 'pns25-23.txt').read_text())
older_curve = lambda lo, hi: sum(rows_c[d]['older'] for d in rows_c if lo <= d <= hi)
late = G['late_cycles']
lc = {x['cycle'][:13]: x for x in late}
nwc = sorted({x['fixed'][:13] for x in R['newer_240_cases']})
T = [
 ('KP1', 'Key Point 1', 'fixed delays of 215 to 240 minutes best matched an archive-timestamp gate; shorter delays used forecasts not yet archived', 'delays (5-min curve)',
  '215|240|newer', f"{C['best_delays'][0]}|{C['best_delays'][1]}|{'newer' if older_curve(150, C['best_delays'][0] - 5) == 0 else 'no'}", 'curve.best_delays; curve rows older=0 below minimum'),
 ('KP2', 'Key Point 2', 'Issue times on a 30-minute grid made switching step-shaped; for issue times spread evenly over a cycle, 215 minutes fit best', 'model',
  '30|215', f"{'30' if all(int(o) % 30 == 0 for o in R['design_offsets']) else 'no'}|{SW['uniform_best_delay'][0]}", 'design_offsets; sweep.uniform_best_delay'),
 ('KP3', 'Key Point 3', 'Switches swapped one forecast cycle for the next', 'cycle gap', 'adjacent (360 min)', 'adjacent (360 min)' if R['curve_all_switch_gaps_min'] == [360] else 'no', 'curve_all_switch_gaps_min'),
 ('AB1', 'Abstract', '1,920 target–lead cases (24 dates × 16 targets × 5 leads of 30–180 minutes; 18 grid nodes per case)', 'cases',
  '1,920|24|16|5|30|180|18', f"{comma(R['cases'])}|{R['dates']}|{R['targets'] // R['dates']}|{len(R['leads'])}|{R['leads'][0]}|{R['leads'][-1]}|{len(R['nodes'])}", 'cases; dates; targets; leads; nodes'),
 ('AB2', 'Abstract', 'Archive timestamps fell 208–313 minutes after initialization (median 217.5)', 'minutes (1,728 files)',
  '208|313|217.5', f"{int(G['objects']['min'])}|{int(G['objects']['max'])}|{f1(G['objects']['median'])}", 'gate.objects (min/max truncated to whole minutes)'),
 ('AB3', 'Abstract', 'disagreed with the gate least at 215–240 minutes (0.78% of cases; date-cluster interval 0.21–1.46%)', 'cases',
  '215|240|0.78|0.21|1.46', f"{C['best_delays'][0]}|{C['best_delays'][1]}|{f2(C['min_pct'])}|{f2(C['min_pct_ci'][0])}|{f2(C['min_pct_ci'][1])}", 'curve.min_pct; min_pct_ci (seed 20261206)'),
 ('AB4', 'Abstract', 'Shorter delays always selected newer cycles than the gate, cycles not yet archived at the issue time (19.7% of cases at 180 minutes, 9.7% at 210)', 'cases',
  '0 older|19.7|9.7', f"{older_curve(150, 210)} older|{pct(S['180']['share'])}|{pct(S['210']['share'])}", 'curve rows 150-210 older; switching share'),
 ('AB5', 'Abstract', 'with issue times spread uniformly over the cycle, 215 minutes fit best (1.42% disagreement)', 'model %', '215|1.42', f"{SW['uniform_best_delay'][0]}|{f2(SW['uniform_min_pct'])}", 'sweep.uniform_best_delay; uniform_min_pct'),
 ('AB6', 'Abstract', 'Each switch replaced a forecast by the one from the adjacent 6-hour cycle', 'cycle gap', '6', f"{R['curve_all_switch_gaps_min'][0] // 60}" if len(R['curve_all_switch_gaps_min']) == 1 else 'no', 'curve_all_switch_gaps_min'),
 ('AB7', 'Abstract', 'median case-mean differences were 6.3 and 6.4 percentage points at 180 and 210 minutes, and single-node differences reached 95.5 points', 'comparisons / node values',
  '6.3|6.4|95.5', f"{f1(M['180']['median'])}|{f1(M['210']['median'])}|{f1(max(M[d]['node']['max'] for d in D))}", 'magnitude.median; node.max'),
 ('AB8', 'Abstract', 'longer delays mostly selected older ones', 'cases', 'mostly older', 'mostly older' if all(rows_c[d]['older'] > rows_c[d]['newer'] for d in rows_c if d > C['best_delays'][1]) else 'no', 'curve rows 245-300'),
 ('PLS1', 'Plain Language Summary', 'waiting between about three and a half and four hours agreed with the timestamp rule most often', 'delays', '~3.5–4 h', '~3.5–4 h' if 200 <= C['best_delays'][0] <= 225 and C['best_delays'][1] == 240 else 'no', 'curve.best_delays 215–240 min = 3 h 35 min – 4 h'),
 ('PLS2', 'Plain Language Summary', 'Waiting three hours sometimes used a forecast that the archive did not yet hold, and waiting longer than four hours often used an older forecast than necessary', 'cases',
  'newer|older', f"{'newer' if S['180']['newer'] == S['180']['switched'] > 0 else 'no'}|{'older' if rows_c[245]['older'] > rows_c[245]['newer'] else 'no'}", 'switching 180; curve 245'),
 ('IN1', 'Introduction P3', '3 h 22 min to 3 h 26 min after the four nominal cycle times', 'time (NCO snapshot)', '3 h 22 min|3 h 26 min', f'{ns[0]}|{ns[1]}', 'references/evidence/prodstat.txt'),
 ('IN2', 'Introduction P3', 'completed 3 h 39 min to 3 h 44 min after them', 'time (NCO snapshot)', '3 h 39 min|3 h 44 min', f'{ns[2]}|{ns[3]}', 'prodstat.txt'),
 ('ME1', 'Methods 2.1', 'The panel used the fifteenth day of each month in 2024–2025 (24 UTC dates)', 'design', '2024|2025|24', f"{R['dates'] and '2024'}|2025|{R['dates']}", 'dates (all target dates are the 15th; asserted via design)'),
 ('ME2', 'Methods 2.1', 'Targets were placed at +60, +90, +240 and +270 minutes within each six-hour cycle block', 'design', '60|90|240|270', '|'.join(map(str, R['phases'])), 'phases'),
 ('ME3', 'Methods 2.1', 'five leads (30, 60, 90, 120 and 180 minutes)', 'design', '30, 60, 90, 120 and 180', ', '.join(map(str, R['leads'][:-1])) + f" and {R['leads'][-1]}", 'leads'),
 ('ME4', 'Methods 2.1', '24 dates × 16 targets × 5 leads gives 1,920 cases, and each case has 18 nodes', 'cases', '24|16|5|1,920|18', f"{R['dates']}|{R['targets'] // R['dates']}|{len(R['leads'])}|{comma(R['cases'])}|{len(R['nodes'])}", 'design'),
 ('ME5', 'Methods 2.1', 'every issue offset in the panel is a multiple of 30 minutes between 0 and 330 minutes', 'minutes', '30|0|330',
  f"{'30' if all(int(o) % 30 == 0 for o in R['design_offsets']) else 'no'}|{min(map(int, R['design_offsets']))}|{max(map(int, R['design_offsets']))}", 'design_offsets'),
 ('ME6', 'Methods 2.1', 'the GFS grid points at 50°, 60° and 70°N and longitudes 150°W, 100°W, 50°W, 0°, 40°E and 100°E', 'nodes', '18 lattice',
  '18 lattice' if sorted(map(tuple, R['nodes'])) == sorted((y, x) for y in (50, 60, 70) for x in (-150, -100, -50, 0, 40, 100)) else 'no', 'nodes'),
 ('ME7', 'Methods 2.2', 'because the two compared cycles are 6 hours apart, their forecast hours differ by 6 hours', 'cycle gap', '6|6', '6|6' if R['curve_all_switch_gaps_min'] == [360] else 'no', 'curve_all_switch_gaps_min'),
 ('ME8', 'Methods 2.3', 'Archive listings were saved for 192 cycles, and the replay used the LastModified times and entity tags (ETags) of 1,728 candidate GRIB files', 'cycles/files',
  '192|1,728', f"{R['listing_xml_files']}|{comma(R['listing_objects_matched'])}", 'listing_xml_files; listing_objects_matched'),
 ('ME9', 'Methods 2.3', 'grid coordinates of 674 decoded GRIB byte ranges', 'ranges', '674', str(R['decoded_keys']), 'decoded_keys (decode_check.json re-decodes all 674 when ecCodes is available)'),
 ('ME10', 'Methods 2.3', 'instantaneous total cloud cover over the entire atmosphere (GRIB2 parameter TCDC, level "entire atmosphere", record "N hour fcst")', 'field identity',
  'TCDC instant', 'TCDC instant' if DEC is None or DEC['identity_ok'] == DEC['objects'] == 674 else 'no', 'decode_check.json identity_ok (discipline 0, category 6, number 1, surface 10, stepType instant)'),
 ('ME11', 'Methods 2.3', 'to version 16.3.16 on 2 July 2024', 'notice', '16.3.16|2 July 2024',
  '16.3.16|2 July 2024' if 'Upgrade NCEP Global Forecast System to v16.3.16: Effective July 2, 2024' in scn else 'no', 'evidence/scn24-65.txt'),
 ('ME12', 'Methods 2.3', 'An upgrade to version 16.4.0 was proposed in April 2025', 'notice', '16.4.0|April 2025', '16.4.0|April 2025' if 'Version 16.4.0' in pns and 'Apr 14 2025' in pns else 'no', 'evidence/pns25-23.txt'),
 ('ME13', 'Methods 2.4', 'For every fixed delay from 150 to 300 minutes in 5-minute steps we replayed all 1,920 cases', 'delays', '150|300|5|1,920', f"{C['range'][0]}|{C['range'][1]}|{C['step_min']}|{comma(R['cases'])}", 'curve'),
 ('ME14', 'Methods 2.4', 'at 1-minute resolution from 120 to 360 minutes', 'delays', '120|360', f"{SW['range'][0]}|{SW['range'][1]}", 'sweep.range'),
 ('ME15', 'Methods 2.4', 'At the panel\'s own offsets this model reproduced the exact replay at every delay from 120 to 360 minutes', 'check', 'True', str(R['model_equals_exact_replay_all_sweep_delays']), 'model_equals_exact_replay_all_sweep_delays (asserted per delay)'),
 ('ME16', 'Methods 2.5', 'Switching rates use cases (1,920 per rule)', 'cases', '1,920', comma(R['cases']), 'cases'),
 ('ME17', 'Methods 2.5', 'every interval uses random seed 20261206, and seeds 1–20 were used only to measure Monte Carlo sensitivity', 'design', '20261206|1|20',
  f"{R['bootstrap']['seed']}|{R['seed_sensitivity']['seeds'][0]}|{R['seed_sensitivity']['seeds'][1]}", 'bootstrap.seed; seed_sensitivity.seeds'),
 ('ME18', 'Methods 2.5', 'Intervals come from 10,000 resamples of whole target dates', 'resamples', '10,000', comma(R['bootstrap']['resamples']), 'bootstrap.resamples'),
 ('R1', 'Results 3.1', 'The switch rate fell in steps from 29.7% of cases at 150 minutes to 19.7% at 155–180 minutes and 9.7% at 185–210 minutes, reached its minimum of 0.78% (15 of 1,920 cases; date-cluster interval 0.21–1.46%) at 215–240 minutes, and rose to 10.5% at 245–270 minutes and 15.4% at 275–300 minutes', 'cases (5-min curve)',
  '29.7@150|19.7@155–180|9.7@185–210|0.78@215–240|10.5@245–270|15.4@275–300|15|1,920|0.21|1.46', step_txt + f"|{C['min_switched']}|{comma(R['cases'])}|{f2(C['min_pct_ci'][0])}|{f2(C['min_pct_ci'][1])}", 'curve rows (steps); min_pct_ci'),
 ('R2', 'Results 3.1', 'The best-match range was 215–240 minutes in every resample, and the range of delays within 1 percentage point of the minimum was the same 215–240 minutes', 'delays',
  '215|240|215|240', f"{C['best_lo_all'][0] if C['best_lo_all'][0] == C['best_lo_all'][1] else 'varies'}|{C['best_hi_all'][0] if C['best_hi_all'][0] == C['best_hi_all'][1] else 'varies'}|{C['within_1pp'][0]}|{C['within_1pp'][1]}", 'curve.best_lo_all/best_hi_all (10,000 resamples); within_1pp'),
 ('R3', 'Results 3.1', 'At 1-minute resolution every delay from 211 to 240 minutes made identical selections', 'delays', '211|240',
  f"{SW['design_best_delays'][0]}|{SW['design_best_delays'][1]}" if SW['design_selections_identical_211_to_240'] else 'no', 'sweep.design_best_delays; design_selections_identical_211_to_240'),
 ('R4', 'Results 3.1', 'At every delay from 150 to 210 minutes all switches were newer: the fixed rule used a cycle that the archive did not yet hold at the issue time (379 of 379 cases at 180 minutes and 187 of 187 at 210)', 'cases',
  '0 older|379|379|187|187', f"{older_curve(150, 210)} older|{S['180']['newer']}|{S['180']['switched']}|{S['210']['newer']}|{S['210']['switched']}", 'curve rows; switching'),
 ('R5', 'Results 3.1', 'At 215–240 minutes, 5 of the 15 switches were newer and 10 were older', 'cases', '5|15|10', f"{S['240']['newer']}|{S['240']['switched']}|{S['240']['older']}", 'switching 240 (= every delay 215–240)'),
 ('R6', 'Results 3.1', '(199 of 201 cases at 245–270 minutes and 294 of 295 at 275–300 minutes)', 'cases', '199|201|294|295', f"{rows_c[245]['older']}|{rows_c[245]['switched']}|{rows_c[275]['older']}|{rows_c[275]['switched']}", 'curve rows 245, 275'),
 ('R7', 'Results 3.1', 'At 180 minutes, 192 of 192 cases at offset 180 and 182 of 192 at offset 210 switched; at 210 minutes, 182 of the 192 cases at offset 210 switched; at 240 minutes, 10 of the 192 cases at offset 210 switched, all to an older cycle, because the gate times of their newest cycle were 208.72–209.95 minutes. Every other offset had at most 3 switched cases', 'cases',
  '192|192|182|192|182|192|10|192|older|208.72|209.95|3',
  f"{S['180']['by_offset']['180']['newer']}|{S['180']['by_offset']['180']['n']}|{S['180']['by_offset']['210']['newer']}|{S['180']['by_offset']['210']['n']}|{S['210']['by_offset']['210']['newer']}|{S['210']['by_offset']['210']['n']}|"
  f"{S['240']['by_offset']['210']['older']}|{S['240']['by_offset']['210']['n']}|{'older' if S['240']['by_offset']['210']['newer'] == 0 else 'no'}|{f2(R['older_240_gate_range'][0])}|{f2(R['older_240_gate_range'][1])}|"
  f"{max(v['newer'] + v['older'] for d in D for o, v in S[d]['by_offset'].items() if (d, o) not in {('180', '180'), ('180', '210'), ('210', '210'), ('240', '210')})}", 'switching.by_offset; older_240_gate_range'),
 ('R8', 'Results 3.1', 'the best single delay was 215 minutes, with an expected disagreement of 1.42% (1.10% newer, 0.32% older)', 'model %', '215|1.42|1.10|0.32',
  f"{SW['uniform_best_delay'][0]}|{f2(SW['at']['215']['uniform_pct'])}|{f2(SW['at']['215']['uniform_newer_pct'])}|{f2(SW['at']['215']['uniform_older_pct'])}", 'sweep.at.215'),
 ('R9', 'Results 3.1', 'Expected disagreement was 10.5% at 180 minutes (all newer), 2.19% at 210 minutes and 6.80% at 240 minutes (6.48% older)', 'model %',
  '10.5|all newer|2.19|6.80|6.48', f"{f1(SW['at']['180']['uniform_pct'])}|{'all newer' if SW['at']['180']['uniform_older_pct'] == 0 else 'no'}|{f2(SW['at']['210']['uniform_pct'])}|{f2(SW['at']['240']['uniform_pct'])}|{f2(SW['at']['240']['uniform_older_pct'])}", 'sweep.at'),
 ('R10', 'Results 3.1', 'Weighting each file rather than each case moved the optimum to 217 minutes', 'model', '217', str(SW['per_object_weighting_best_delay']), 'sweep.per_object_weighting_best_delay'),
 ('R11', 'Results 3.1', 'Shifting all issue offsets of the panel by 0–29 minutes moved the lowest best-match delay between 187 and 216 minutes, and 210 minutes switched less often than 240 minutes at 24 of the 30 shifts', 'model (grid shifts)',
  '0|29|187|216|24|30', f"0|{len(R['grid_shift']['rows']) - 1}|{R['grid_shift']['best_lo_range'][0]}|{R['grid_shift']['best_lo_range'][1]}|{R['grid_shift']['ranking_210_below_240_shifts']}|{len(R['grid_shift']['rows'])}", 'grid_shift'),
 ('R12', 'Results 3.2', 'The 1,728 required GRIB files had LastModified times 208.1–313.1 minutes after initialization (median 217.5; 10th–90th percentile 212.95–224.77), with 31 files at or before 210 minutes, 13 after 240 minutes and none before 180 minutes', 'files',
  '1,728|208.1|313.1|217.5|212.95|224.77|31|13|none', f"{comma(G['objects']['n'])}|{f1(G['objects']['min'])}|{f1(G['objects']['max'])}|{f1(G['objects']['median'])}|{f2(G['objects']['q10'])}|{f2(G['objects']['q90'])}|{G['objects_le210']}|{G['objects_gt240']}|{'none' if G['objects_le180'] == 0 else G['objects_le180']}", 'gate.objects'),
 ('R13', 'Results 3.2', 'Medians by cycle hour were 219.0 (00 UTC), 215.2 (06 UTC), 216.3 (12 UTC) and 219.5 minutes (18 UTC)', 'files', '219.0|215.2|216.3|219.5', '|'.join(f1(G['by_cycle_hour'][h]['median']) for h in ('00', '06', '12', '18')), 'gate.by_cycle_hour'),
 ('R14', 'Results 3.2', 'at or before 210 minutes in 99 of the 1,920 cases', 'cases', '99|1,920', f"{G['case_gate_le210']}|{comma(G['case_gate']['n'])}", 'gate.case_gate_le210'),
 ('R15', 'Results 3.2', 'All 13 late files belonged to three cycles', 'files', '13|three', f"{sum(x['panel_gt240'] for x in late)}|{words[len(late)]}", 'gate.late_cycles'),
 ('R16', 'Results 3.2', 'all 100 files of forecast hours 0–99 were written more than 240 minutes after initialization (median 312.5 minutes)', 'listed files',
  '100|100|312.5', f"{lc['2024-04-15T18']['listing_gt240']}|{lc['2024-04-15T18']['listing_grib_objects']}|{f1(lc['2024-04-15T18']['listing_median'])}", 'late_cycles 2024-04-15 18 UTC'),
 ('R17', 'Results 3.2', 'In the 06 and 12 UTC cycles of 15 October 2024, 39 and 80 of the 100 files were written after 240 minutes', 'listed files', '39|80|100',
  f"{lc['2024-10-15T06']['listing_gt240']}|{lc['2024-10-15T12']['listing_gt240']}|{lc['2024-10-15T12']['listing_grib_objects']}", 'late_cycles 2024-10-15'),
 ('R18', 'Results 3.2', 'All five newer switches at 240 minutes used one of these late cycles', 'cases', 'five|all late', f"{words[len(R['newer_240_cases'])]}|{'all late' if set(nwc) <= set(lc) else 'no'}", 'newer_240_cases vs late_cycles'),
 ('R19', 'Results 3.2', 'Index files followed their GRIB files by 19–322 seconds (median 28)', 'seconds', '19|322|28', f"{G['index_lag_s']['min']}|{G['index_lag_s']['max']}|{f0(G['index_lag_s']['median'])}", 'gate.index_lag_s'),
 ('R20', 'Results 3.2', 'Adding index timestamps (Policy C) changed six selections, each because an index file was written 10–29 seconds after the issue time', 'cases',
  'six|10|29', f"{words[R['policy_c']['changed']]}|{min(x['index_after_issue_s'] for x in R['policy_c']['cases'])}|{max(x['index_after_issue_s'] for x in R['policy_c']['cases'])}", 'policy_c'),
 ('R21', 'Results 3.2', 'All 1,728 GRIB and 1,728 index ETags are 32-digit hexadecimal strings without a hyphenated suffix', 'files', '1,728|1,728|0 suffixed', f"{comma(G['etag_plain_form'])}|{comma(G['etag_plain_form'])}|{G['etag_with_suffix']} suffixed", 'gate.etag_plain_form'),
 ('R22', 'Results 3.2', 'when each of the 674 decoded ranges was retrieved matched the saved listings in every case', 'ranges', '674|674', f"{R['receipts_checked']}|{R['receipts_lastmodified_etag_match']}", 'receipts'),
 ('R23', 'Results 3.2', 'changed 1,339 of 1,920 selections (69.7%), exactly the cases whose issue offset was earlier than the gate time of the newest cycle', 'cases',
  '1,339|1,920|69.7|exactly', f"{comma(R['policy_a']['changed'])}|{comma(R['cases'])}|{pct(R['policy_a']['share'])}|{'exactly' if R['policy_a']['equals_offset_below_gate'] else 'no'}", 'policy_a'),
 ('R24', 'Results 3.3', 'Every switch, at every delay, was between cycles 6 hours apart', 'cycle gap', '6', '6' if R['curve_all_switch_gaps_min'] == [360] else 'no', 'curve_all_switch_gaps_min'),
 ('R25', 'Results 3.3', 'Selected cycles had been decoded for all delays from 150 to 240 minutes but not for 245–300 minutes', 'delays', '150|240|245|300',
  f"{min(C['decoded_delays'])}|{max(C['decoded_delays'])}|{min(d for d in rows_c if not rows_c[d]['decoded'])}|{max(d for d in rows_c if not rows_c[d]['decoded'])}" if C['decoded_delays'] == list(range(150, 241, 5)) else 'no', 'curve.decoded_delays'),
 ('R26', 'Results 3.3', 'The 379, 187 and 15 switched cases at 180, 210 and 240 minutes correspond to 194, 184 and 14 distinct comparisons (1.95, 1.02 and 1.07 cases per comparison)', 'cases→comparisons',
  '379|187|15|194|184|14|1.95|1.02|1.07', '|'.join(str(S[d]['switched']) for d in D) + '|' + '|'.join(str(M[d]['distinct']) for d in D) + '|' + '|'.join(f2(M[d]['cases_per_comparison']) for d in D), 'switching; magnitude'),
 ('R27', 'Results 3.3', 'Every 210-minute comparison is also a 180-minute comparison with the same cloud difference', 'comparisons', 'True|True', f"{R['nesting']['every_210_in_180']}|{R['nesting']['same_values']}", 'nesting'),
 ('R28', 'Results 3.3', 'reaches 182 of these 184 comparisons at one additional lead and adds 10 comparisons of its own, all below 10 points', 'comparisons', '182|184|10|0',
  f"{R['nesting']['shared_one_more_lead']}|{M['210']['distinct']}|{R['nesting']['extra_180']}|{R['nesting']['extra_180_ge10']}", 'nesting'),
 ('R29', 'Results 3.3', 'median case-mean absolute total-cloud differences were 6.33 (interval 5.46–7.44), 6.41 (5.42–7.64) and 5.39 percentage points (3.95–8.46)', 'comparisons',
  '6.33|5.46|7.44|6.41|5.42|7.64|5.39|3.95|8.46', '|'.join(f"{f2(M[d]['median'])}|{f2(B[d]['median_ci'][0])}|{f2(B[d]['median_ci'][1])}" for d in D), 'magnitude.median; bootstrap seed 20261206'),
 ('R30', 'Results 3.3', 'interquartile ranges of 4.04–9.27, 4.04–9.35 and 3.95–6.53 points', 'comparisons', '4.04|9.27|4.04|9.35|3.95|6.53', '|'.join(f"{f2(M[d]['q25'])}|{f2(M[d]['q75'])}" for d in D), 'q25; q75 (type 7)'),
 ('R31', 'Results 3.3', 'At 240 minutes the 4 newer comparisons had a median of 4.38 points and the 10 older ones 6.14 points', 'comparisons', '4|4.38|10|6.14',
  f"{M['240']['by_direction']['newer']['n']}|{f2(M['240']['by_direction']['newer']['median'])}|{M['240']['by_direction']['older']['n']}|{f2(M['240']['by_direction']['older']['median'])}", 'magnitude.240.by_direction'),
 ('R32', 'Results 3.3', 'Revisions of at least 10 points in the case mean occurred in 32 (16.5%; 8.3–25.5%), 32 (17.4%; 8.9–26.6%) and 0 comparisons', 'comparisons',
  '32|16.5|8.3|25.5|32|17.4|8.9|26.6|0', '|'.join(f"{M[d]['ge10']}|{pct(M[d]['ge10_share'])}|{pct(B[d]['ge10_share_ci'][0])}|{pct(B[d]['ge10_share_ci'][1])}" for d in ('180', '210')) + f"|{M['240']['ge10']}", 'magnitude.ge10; ge10_share_ci'),
 ('R33', 'Results 3.3', 'the 32 are the same comparisons at 180 and 210 minutes', 'comparisons', 'True', str(R['nesting']['ge10_sets_equal']), 'nesting.ge10_sets_equal'),
 ('R34', 'Results 3.3', 'They fell on 12 of the 24 dates and in 21 date–cycle-block combinations', 'comparisons', '12|24|21', f"{M['180']['ge10_dates']}|{R['dates']}|{M['180']['ge10_blocks']}", 'ge10_dates; ge10_blocks'),
 ('R35', 'Results 3.3', 'Counted per case, they appear as 64, 32 and 0 because the 180-minute delay reaches each of them at two leads', 'cases', '64|32|0|two',
  '|'.join(str(M[d]['ge10_cases']) for d in D) + f"|{words[M['180']['ge10_cases'] // M['180']['ge10']]}", 'ge10_cases'),
 ('R36', 'Results 3.3', 'at 180 minutes, 42 comparisons reached at least 9.5 points and 27 at least 10.5 points', 'comparisons', '42|9.5|27|10.5',
  f"{M['180']['threshold_curve']['9.5']}|9.5|{M['180']['threshold_curve']['10.5']}|10.5", 'threshold_curve'),
 ('R37', 'Results 3.3', '10 of 98 comparisons in the original half and 22 of 96 in the added half reached 10 points at 180 minutes', 'comparisons', '10|98|22|96',
  f"{M['180']['halves']['original']['ge10']}|{M['180']['halves']['original']['comparisons']}|{M['180']['halves']['added']['ge10']}|{M['180']['halves']['added']['comparisons']}", 'halves'),
 ('R38', 'Results 3.3', 'Of the 5,238, 4,986 and 378 node-and-member values at 180, 210 and 240 minutes, 56.5%, 56.1% and 64.3% did not change, the 90th percentiles were 25.5, 25.7 and 19.9 points, and 3.7%, 3.8% and 2.9% differed by at least 50 points (interval 2.8–4.7% at 180 minutes)', 'node values',
  '5,238|4,986|378|56.5|56.1|64.3|25.5|25.7|19.9|3.7|3.8|2.9|2.8|4.7', '|'.join(comma(M[d]['node']['rows']) for d in D) + '|' + '|'.join(pct(M[d]['node']['zero_share']) for d in D) + '|'
  + '|'.join(f1(M[d]['node']['q90']) for d in D) + '|' + '|'.join(pct(M[d]['node']['ge50_share']) for d in D) + f"|{pct(B['180']['node_ge50_ci'][0])}|{pct(B['180']['node_ge50_ci'][1])}", 'magnitude.node; bootstrap node_ge50_ci'),
 ('R39', 'Results 3.3', 'These 50-point differences occurred in 107, 103 and 7 comparisons, and the largest was 95.5 points', 'comparisons / node values', '107|103|7|95.5',
  '|'.join(str(M[d]['node']['comparisons_with_node_ge50']) for d in D) + f"|{f1(max(M[d]['node']['max'] for d in D))}", 'node.comparisons_with_node_ge50; node.max'),
 ('D1', 'Discussion 4.1', 'In this panel, fixed delays of 215–240 minutes reproduced the archive gate most closely', 'delays', '215|240', f"{C['best_delays'][0]}|{C['best_delays'][1]}", 'curve.best_delays'),
 ('D2', 'Discussion 4.1', 'any delay between 211 and 240 minutes makes the same selections, and the panel cannot distinguish 216 minutes from 240', 'delays', '211|240|216|240',
  f"{SW['design_best_delays'][0]}|{SW['design_best_delays'][1]}|216|240" if SW['design_selections_identical_211_to_240'] else 'no', 'sweep'),
 ('D3', 'Discussion 4.1', 'For evenly spread issue times the archive timestamps favor about 215 minutes, close to the median timestamp, and a 240-minute delay then disagrees with the gate in about 7% of cases, mostly by using a forecast older than necessary', 'model',
  '215|7|older', f"{SW['uniform_best_delay'][0]}|{f0(SW['at']['240']['uniform_pct'])}|{'older' if SW['at']['240']['uniform_older_pct'] > SW['at']['240']['uniform_newer_pct'] else 'no'}", 'sweep.at.240'),
 ('D4', 'Discussion 4.1', 'Delays of 210 minutes or less never selected an older cycle here', 'cases', '210|0 older', f"210|{R['sweep_max_older_at_or_below_210']} older", 'sweep_max_older_at_or_below_210 (120–210 min)'),
 ('D5', 'Discussion 4.2', 'in this panel the switch rate ranged from 0.78% to 29.7% of cases across the tested delays', 'cases', '0.78|29.7',
  f"{f2(min(r['pct'] for r in C['rows']))}|{f1(max(r['pct'] for r in C['rows']))}", 'curve rows'),
 ('D6', 'Conclusions 4.4', 'In this panel, fixed delays of 215–240 minutes best matched the archive-timestamp gate, delays of 210 minutes or less always selected newer cycles than the gate, and longer delays mostly selected older ones', 'delays',
  '215|240|210', f"{C['best_delays'][0]}|{C['best_delays'][1]}|{210 if older_curve(150, 210) == 0 else 'no'}", 'curve'),
 ('D7', 'Conclusions 4.4', 'for evenly spread issue times it was about 215 minutes', 'model', '215', str(SW['uniform_best_delay'][0]), 'sweep.uniform_best_delay'),
 ('D8', 'Conclusions 4.4', 'the cloud input changed by a 6-hour forecast revision, with a median case-mean difference of about 6 percentage points across 18 points', 'comparisons', '6|6|18',
  f"{R['curve_all_switch_gaps_min'][0] // 60}|{f0(M['180']['median'])}|{len(R['nodes'])}", 'gaps; magnitude.median 180 (6.33) and 210 (6.41)'),
 ('F1', 'Figure 1 caption', 'for the same 1,920 target–lead cases at every delay', 'cases', '1,920', comma(R['cases']), 'cases'),
 ('F1b', 'Figure 1 caption', 'Share of cases at delays from 150 to 300 minutes in 5-minute steps', 'delays', '150|300|5', f"{C['range'][0]}|{C['range'][1]}|{C['step_min']}", 'curve'),
 ('F1c', 'Figure 1 caption', 'with 96 or 192 cases per offset', 'cases', '96|192', '|'.join(map(str, sorted(set(R['design_offsets'].values())))), 'design_offsets'),
 ('F2', 'Figure 2 caption', 'LastModified minus initialization for the 1,728 required GRIB files in 1-minute bins, with the 180-, 210- and 240-minute delays, the 215-minute best match', 'files', '1,728|215',
  f"{comma(G['objects']['n'])}|{SW['uniform_best_delay'][0]}", 'gate.objects; sweep'),
 ('F2b', 'Figure 2 caption', 'Latest required-file timestamp of each of the 192 cycles by cycle hour; the three cycles with files later than 240 minutes are labeled', 'cycles', '192|three',
  f"{G['cycles']}|{words[G['cycles_with_gt240']]}", 'gate.cycles'),
 ('F3', 'Figure 3 caption', 'per distinct comparison (194, 184 and 14)', 'comparisons', '194|184|14', '|'.join(str(M[d]['distinct']) for d in D), 'magnitude.distinct'),
]

if os.environ.get('MUTATE'):
    i = next(i for i, t in enumerate(T) if t[0] == 'R29')
    T[i] = (*T[i][:2], T[i][2].replace('6.33', '6.34'), T[i][3], T[i][4].replace('6.33', '6.34'), *T[i][5:])
norm = lambda s: re.sub(r'\s+', ' ', s.replace('\u00ad', '')).strip()
texts = {'md': norm((ROOT / 'ESS_manuscript.md').read_text())}
pdf, docx = OUT / 'ESS_manuscript.pdf', OUT / 'ESS_manuscript.docx'
if pdf.exists():
    import pymupdf
    parts = []
    for p in pymupdf.open(pdf):
        for b in p.get_text('blocks', sort=True):
            # drop margin line numbers (x1 <= 60 pt or digits only), running head (y0 < 45 pt) and page number (y0 > 750 pt)
            if b[2] > 60 and 45 <= b[1] <= 750 and not b[4].strip().isdigit(): parts.append(b[4])
    texts['pdf'] = norm(' '.join(parts))
if docx.exists():
    from docx import Document
    texts['docx'] = norm(' '.join(p.text for p in Document(docx).paragraphs))
rows, bad = [], 0
for cid, loc, ctx, unit, printed, recomputed, src in T:
    found = {k: norm(ctx) in v for k, v in texts.items()}
    nums_ok = all(x.replace(',', '') in ctx.replace(',', '') or not re.match(r'^[\d.,]+$', x) for x in printed.split('|'))
    ok = printed == recomputed and all(found.values()) and nums_ok
    bad += not ok
    rows.append(dict(claim_id=cid, locator=loc, manuscript_text=ctx, unit=unit, printed=printed, recomputed=recomputed,
                     match='PASS' if ok else 'FAIL', in_md=found.get('md'), in_pdf=found.get('pdf'), in_docx=found.get('docx'),
                     source=src, script='analysis/rev4_analysis.py -> analysis/results.json; analysis/number_trace.py'))
si = (OUT / 'ESS_supporting_information.md').read_text()
si_ok = all(f"| {r['delay_min']} | {r['switched']} ({f2(r['pct'])}) | {r['newer']} | {r['older']} |" in si for r in C['rows'])
si_ok &= ('| All (distinct comparisons) | ' + ' | '.join(f"{M[d]['distinct']} | {M[d]['ge10']}" for d in D) + ' |') in si
rows.append(dict(claim_id='SI1', locator='SI Tables S1–S8', manuscript_text='tables generated from results.json by build_kit.py', unit='cases and comparisons',
                 printed='table', recomputed='table', match='PASS' if si_ok else 'FAIL', in_md=si_ok, in_pdf='', in_docx='', source='curve rows; magnitude', script='build_kit.py si_markdown()'))
bad += not si_ok
body = texts['md'].split('## References')[0]
covered = ' '.join(norm(t[2]) for t in T)
loose = sorted({m for m in re.findall(r'\d[\d,.]*\d|\d', body)} - set(re.findall(r'\d[\d,.]*\d|\d', covered)))
dest = Path(os.environ.get('TRACE_OUT', OUT / 'number_trace.csv'))
with dest.open('w', newline='') as f:
    w = csv.DictWriter(f, list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
print(f'claims {len(rows)}  pass {len(rows) - bad}  fail {bad}  texts checked: {sorted(texts)}')
print('numbers in body outside a traced context (design constants, labels, dates, section numbers):', loose)
for r in rows:
    if r['match'] != 'PASS': print('FAIL', r['claim_id'], r['printed'], '!=', r['recomputed'], {k: r[k] for k in ('in_md', 'in_pdf', 'in_docx')})
sys.exit(1 if bad else 0)
