"""Revision 4: generate the Supporting Information source and render manuscript + SI to PDF and DOCX.

Run with the render environment:  .build/venv/bin/python -B build_kit.py
- SI markdown is generated from analysis/results.json and analysis/delay_curve_5min.csv (no hand-typed numbers).
- Manuscript source: ESS_manuscript.md (hand-written revision 4).
- PDF: ReportLab text layout with running head, page numbers and continuous line numbers; figures merged as
  vector PDF pages via pypdf. DOCX: python-docx with 600-dpi PNG figures and Word line numbering.
- Inputs are read from $ESS_OUT (default: this folder); sources (Markdown) from this folder.
"""
import csv, datetime, hashlib, json, os, re
from pathlib import Path
from xml.sax.saxutils import escape
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, PageBreak, Flowable, Table, TableStyle, Spacer
from pypdf import PdfReader, PdfWriter, Transformation
from pypdf.generic import ArrayObject, ByteStringObject

rl_config.invariant = 1
FIXED = datetime.datetime(2026, 12, 9, 0, 0, 0)
ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ.get('ESS_OUT', ROOT)).resolve()
R = json.loads((OUT / 'analysis/results.json').read_text())
TITLE = 'How fixed delays and archive timestamps change GFS cloud inputs in historical forecast replay'
SI_TITLE = f'Supporting Information for "{TITLE}"'
AUTHOR = 'Leonardo Bertolucci'
HEADER = 'Bertolucci: Availability rules in GFS forecast replay'
WIDTH = 7.2
f1, f2 = (lambda x: f'{x:.1f}'), (lambda x: f'{x:.2f}')


# ------------------------------------------------------------------ Supporting Information source
def si_markdown():
    D = ('180', '210', '240'); L = ('30', '60', '90', '120', '180'); S, M = R['switching'], R['magnitude']
    o = [f'# {SI_TITLE}', 'Leonardo Bertolucci', 'Independent Researcher', '## Contents',
         'Tables S1–S8 and Figure S1. All tables are generated from the deposited analysis output; all interpretation '
         'and all cited references are in the main manuscript. A case is one target–lead pair (1,920 per rule); a '
         'distinct comparison is one (target time, fixed-delay cycle, Policy B cycle) triple; pp = percentage points.']
    o.append('## Table S1. Delay curve, 150–300 minutes in 5-minute steps')
    o.append('Switched cases select a different cycle from Policy B; newer and older give the direction of the '
             'fixed-delay cycle relative to Policy B. Cloud columns are given only where every switched selection uses '
             'decoded cycles; other delays are switch rates only (dash).')
    rows = ['| Delay (min) | Switched cases (%) | Newer | Older | Cycles decoded | Comparisons | Median pp | ≥10 pp: comparisons (cases) |', '|' + '---|' * 8]
    for r in R['curve']['rows']:
        dec = r['decoded']
        rows.append(f"| {r['delay_min']} | {r['switched']} ({f2(r['pct'])}) | {r['newer']} | {r['older']} | {'yes' if dec else 'no'} | "
                    + (f"{r['distinct']} | {f2(r['median_pp'])} | {r['ge10_comparisons']} ({r['ge10_cases']})" if dec else '– | – | –') + ' |')
    o.append('\n'.join(rows))
    c = R['curve']
    o.append(f"Minimum: {c['min_switched']} cases ({f2(c['min_pct'])}%) at {c['best_delays'][0]}–{c['best_delays'][1]} minutes; "
             f"date-cluster interval of the minimum rate {f2(c['min_pct_ci'][0])}–{f2(c['min_pct_ci'][1])}% (seed {c['boot_seed']}). "
             f"Across all 10,000 resamples the lowest best-match delay ranged from {c['best_lo_all'][0]} to {c['best_lo_all'][1]} minutes and the highest "
             f"from {c['best_hi_all'][0]} to {c['best_hi_all'][1]} minutes. "
             f"Delays within 1 percentage point of the minimum: {c['within_1pp'][0]}–{c['within_1pp'][1]} minutes. "
             f"The {len(c['rows'])} delays produce {c['distinct_selection_sets']} distinct sets of selections.")
    o.append('## Table S2. Switches and revisions of at least 10 pp by lead, per case and per distinct comparison')
    o.append('Part A counts cases (384 per lead). At a single lead, cases and comparisons coincide.')
    rows = ['| Lead (min) | ' + ' | '.join(f'{d} min: switched | {d} min: ≥10 pp' for d in D) + ' |', '|' + '---|' * 7]
    ge10_by_lead = {d: {l: 0 for l in L} for d in D}
    with (OUT / 'analysis/case_table.csv').open(newline='') as fh:
        for r in csv.DictReader(fh):
            for d in D:
                if r[f'direction_{d}'] != 'same' and float(r[f'case_mae_pp_{d}']) >= 10:
                    ge10_by_lead[d][r['lead_min']] += 1
    for l in L:
        rows.append(f'| {l} | ' + ' | '.join(f"{S[d]['by_lead'][l]} | {ge10_by_lead[d][l]}" for d in D) + ' |')
    rows.append('| All leads (cases) | ' + ' | '.join(f"{S[d]['switched']} | {M[d]['ge10_cases']}" for d in D) + ' |')
    o.append('\n'.join(rows))
    o.append('Part B lists each distinct comparison once, under the set of leads at which it is switched; all leads of one '
             'comparison share the same cloud difference.')
    sets = sorted({s for d in D for s in M[d]['lead_sets']}, key=lambda s: list(map(int, s.split('+'))))
    rows = ['| Leads switched (min) | ' + ' | '.join(f'{d} min: comparisons | {d} min: ≥10 pp' for d in D) + ' |', '|' + '---|' * 7]
    for s in sets:
        rows.append(f"| {s.replace('+', ', ')} | " + ' | '.join(
            (f"{M[d]['lead_sets'][s]['comparisons']} | {M[d]['lead_sets'][s]['ge10']}" if s in M[d]['lead_sets'] else '– | –') for d in D) + ' |')
    rows.append('| All (distinct comparisons) | ' + ' | '.join(f"{M[d]['distinct']} | {M[d]['ge10']}" for d in D) + ' |')
    o.append('\n'.join(rows))
    n = R['nesting']
    o.append(f"Every 210-minute comparison is also a 180-minute comparison with an identical cloud difference; the 180-minute "
             f"delay adds {n['extra_180']} comparisons (largest {f2(n['extra_180_max'])} pp) and reaches {n['shared_one_more_lead']} of "
             f"the shared comparisons at one additional lead. A dash means that the lead set does not occur at that delay.")
    o.append('## Table S3. Switches by issue offset and direction')
    o.append('Issue offset is the issue time minus the start of the most recent six-hourly cycle. Entries are newer/older '
             'switched cases. Policy A gives the cases in which selection by initialization time alone differs from Policy B.')
    rows = ['| Issue offset (min) | Cases | 180 min newer/older | 210 min newer/older | 240 min newer/older | Policy A changed | Leads at this offset |', '|' + '---|' * 7]
    for off in sorted(S['180']['by_offset'], key=int):
        x = {d: S[d]['by_offset'][off] for d in D}
        leads = ', '.join(l for l in L if int(off) in R['lead_offsets'][l])
        rows.append(f"| {off} | {x['180']['n']} | " + ' | '.join(f"{x[d]['newer']}/{x[d]['older']}" for d in D)
                    + f" | {R['policy_a']['by_offset'][off]} | {leads} |")
    o.append('\n'.join(rows))
    g = R['gate']
    o.append('## Table S4. Archive timestamps of the required GRIB files')
    o.append('LastModified minus cycle initialization, in minutes, for the 1,728 required GRIB files (432 per cycle hour, '
             '864 per year).')
    rows = ['| Group | Files | Minimum | 10th percentile | Median | 90th percentile | Maximum |', '|' + '---|' * 7]
    for lab, s in [('All files', g['objects'])] + [(f'{h} UTC cycles', g['by_cycle_hour'][h]) for h in ('00', '06', '12', '18')] + \
                  [(f'{y}', g['by_year'][y]) for y in ('2024', '2025')]:
        rows.append(f"| {lab} | {s['n']:,} | {f1(s['min'])} | {f1(s['q10'])} | {f1(s['median'])} | {f1(s['q90'])} | {f1(s['max'])} |")
    s = g['case_gate']
    rows.append(f"| Newest cycle per case (gate time) | {s['n']:,} | {f1(s['min'])} | {f1(s['q10'])} | {f1(s['median'])} | {f1(s['q90'])} | {f1(s['max'])} |")
    o.append('\n'.join(rows))
    o.append(f"Files at or before 210 minutes: {g['objects_le210']}; after 240 minutes: {g['objects_gt240']}; at or before 180 minutes: "
             f"{g['objects_le180']}. Index files followed their GRIB files by {g['index_lag_s']['min']}–{g['index_lag_s']['max']} s "
             f"(median {g['index_lag_s']['median']:.0f} s); no index preceded its GRIB file. All {g['etag_plain_form']:,} GRIB/index ETag pairs "
             f"are plain 32-digit hexadecimal strings. Saved listings for {R['listing_xml_files']} cycles match objects.csv for all "
             f"{R['listing_objects_matched']:,} files, and the HTTP receipts of all {R['receipts_checked']} decoded ranges report the "
             f"same LastModified and ETag.")
    o.append('## Table S5. Cycles with required files later than 240 minutes')
    rows = ['| Cycle (UTC) | Required files in panel | Of which >240 min | Late files (forecast hour = minutes) | Listed GRIB files f000–f099 | Of which >240 min | Listing median (min) |', '|' + '---|' * 7]
    for x in g['late_cycles']:
        rows.append(f"| {x['cycle'][:13].replace('T', ' ')} | {x['panel_objects']} | {x['panel_gt240']} | {x['late_objects'].replace(';', '; ')} | "
                    f"{x['listing_grib_objects']} | {x['listing_gt240']} | {f1(x['listing_median'])} |")
    o.append('\n'.join(rows))
    nw = R['newer_240_cases']
    o.append(f"The {len(nw)} newer switches at 240 minutes use the cycles " + ', '.join(sorted({x['fixed'][:13].replace('T', ' ') + ' UTC' for x in nw}))
             + '. Policy C (index timestamps also required) changed ' + str(R['policy_c']['changed']) + ' selections; in each, an index file was written '
             + f"{min(x['index_after_issue_s'] for x in R['policy_c']['cases'])}–{max(x['index_after_issue_s'] for x in R['policy_c']['cases'])} s after the issue time.")
    o.append('## Table S6. Sensitivity of revision counts to the panel half and the threshold')
    o.append('Distinct comparisons by half of the cycle blocks (original half: 00 and 12 UTC blocks in odd months, 06 and 18 UTC '
             'in even months; added half: the complementary blocks; 960 cases each).')
    rows = ['| Delay | Half | Switched cases | Distinct comparisons | Median pp | ≥9.5 pp | ≥10 pp | ≥10.5 pp |', '|' + '---|' * 8]
    for d in D:
        for h in ('original', 'added'):
            x = M[d]['halves'][h]; t = x['threshold_curve']
            rows.append(f"| {d} min | {h} | {x['switched']} | {x['comparisons']} | {f2(x['median'])} | {t['9.5']} | {t['10.0']} | {t['10.5']} |")
        t = M[d]['threshold_curve']
        rows.append(f"| {d} min | both | {S[d]['switched']} | {M[d]['distinct']} | {f2(M[d]['median'])} | {t['9.5']} | {t['10.0']} | {t['10.5']} |")
    o.append('\n'.join(rows))
    o.append('## Table S7. Intervals and Monte Carlo sensitivity')
    o.append(f"All intervals: 10,000 resamples of the 24 target dates, seed {R['bootstrap']['seed']}. The last column gives the range of each "
             f"endpoint over seeds {R['seed_sensitivity']['seeds'][0]}–{R['seed_sensitivity']['seeds'][1]}. Switch-rate intervals reflect only "
             "date-to-date variation in archive timestamps around the fixed issue offsets of this design.")
    B, SS = R['bootstrap']['primary'], R['seed_sensitivity']
    rows = ['| Statistic | Delay | Estimate | Interval | Endpoint ranges over seeds |', '|' + '---|' * 5]
    for d in D:
        b = B[f'switch_{d}']; ss = SS[d]
        rows.append(f"| Switched cases (%) | {d} min | {f2(100 * S[d]['share'])} | {f2(100 * b[0])}–{f2(100 * b[1])} | "
                    f"{f2(100 * ss['switch_lo'][0])}–{f2(100 * ss['switch_lo'][1])}; {f2(100 * ss['switch_hi'][0])}–{f2(100 * ss['switch_hi'][1])} |")
    for d in D:
        b = B[d]; ss = SS[d]
        rows.append(f"| Median per comparison (pp) | {d} min | {f2(M[d]['median'])} | {f2(b['median_ci'][0])}–{f2(b['median_ci'][1])} | "
                    f"{f2(ss['median_lo'][0])}–{f2(ss['median_lo'][1])}; {f2(ss['median_hi'][0])}–{f2(ss['median_hi'][1])} |")
    for d in D:
        b = B[d]
        rows.append(f"| Node values ≥50 pp (%) | {d} min | {f1(100 * M[d]['node']['ge50_share'])} | {f1(100 * b['node_ge50_ci'][0])}–{f1(100 * b['node_ge50_ci'][1])} | – |")
    o.append('\n'.join(rows))
    o.append(f"At 240 minutes, {B['240']['empty']} of 10,000 resamples (seed {R['bootstrap']['seed']}) contained no switched comparison and are omitted "
             f"from its conditional intervals; over seeds {SS['seeds'][0]}–{SS['seeds'][1]} this number ranged from {SS['240']['empty'][0]} to {SS['240']['empty'][1]}.")
    o.append('## Table S8. The 18 fixed extraction nodes')
    o.append('The nodes are the crossings of three latitudes (50°, 60° and 70°N) and six longitudes (150°W, 100°W, 50°W, 0°, 40°E and '
             '100°E), selected test locations on the 0.25° GFS grid listed in the study design note included in the deposited review '
             'package; they are not area-weighted and were not chosen by aurora occurrence or cloud climatology. Each value was read at the '
             'exact grid point, and all 18 nodes have equal weight in each case mean.')
    rows = ['| Node | Latitude (°N) | Longitude (°E, −180 to 180) | Longitude |', '|---|---|---|---|']
    lab = lambda x: '0°' if x == 0 else (f'{abs(x)}°W' if x < 0 else f'{x}°E')
    for i, (y, x) in enumerate(R['nodes'], 1):
        rows.append(f'| {i} | {y} | {x} | {lab(x)} |')
    o.append('\n'.join(rows))
    sw, gs = R['sweep'], R['grid_shift']
    o.append('![Figure S1](figures/figure_s1_delay_sweep.png)')
    o.append(f"**Figure S1.** Delay sweep at 1-minute resolution from {sw['range'][0]} to {sw['range'][1]} minutes. (a) Exact replay of the "
             f"panel: every delay from {sw['design_best_delays'][0]} to {sw['design_best_delays'][1]} minutes gives the minimum of "
             f"{sw['design_min_switched']} switched cases. (b) Uniform-offset model, holding each case's gate time and spreading the issue offset "
             f"uniformly over the six-hour cycle: the minimum is at {sw['uniform_best_delay'][0]} minutes ({f2(sw['uniform_min_pct'])}%); weighting each "
             f"file instead of each case gives {sw['per_object_weighting_best_delay']} minutes. Shifting all panel issue offsets by 0–29 minutes moves "
             f"the lowest best-match delay between {gs['best_lo_range'][0]} and {gs['best_lo_range'][1]} minutes and the highest between "
             f"{gs['best_hi_range'][0]} and {gs['best_hi_range'][1]} minutes.")
    return '\n\n'.join(o) + '\n'


# ------------------------------------------------------------------ markdown parsing
def parse(md):
    blocks = []
    for raw in md.split('\n\n'):
        t = raw.strip('\n')
        if not t.strip(): continue
        if t.startswith('# '): blocks.append(('title', t[2:]))
        elif t.startswith('## '): blocks.append(('head', t[3:]))
        elif t.startswith('### '): blocks.append(('sub', t[4:]))
        elif t.startswith('- '): blocks.append(('bullet', t[2:]))
        elif re.match(r'^\d+\. ', t):
            for item in t.split('\n'): blocks.append(('number', item))
        elif t.startswith('|'):
            rows = [[c.strip() for c in r.strip('|').split('|')] for r in t.split('\n') if not re.match(r'^\|(-+\|)+$', r)]
            blocks.append(('table', rows))
        elif t.startswith('!['):
            m = re.match(r'!\[(.*?)\]\((.*?)\)', t); blocks.append(('figure', (m[1], m[2])))
        elif t.startswith('**Figure'):
            m = re.match(r'\*\*(Figure S?\d+)\.\*\* (.*)', t, re.S); blocks.append(('caption', (m[1], m[2])))
        else: blocks.append(('body', t))
    return blocks


JOURNALS = ('Space Weather', 'Journal of Econometrics', 'Journal of Applied Meteorology', 'Bulletin of the American Meteorological Society',
            'Monthly Weather Review', 'Patterns', 'ACM Transactions on Knowledge Discovery from Data', 'Journal of Advances in Modeling Earth Systems',
            'Journal of Macroeconomics', 'Meteorological Applications', 'Tellus A: Dynamic Meteorology and Oceanography')
ITAL = re.compile(r'(' + '|'.join(map(re.escape, JOURNALS)) + r'), (\d+)')


def ref_segments(t):
    pos = 0
    for m in ITAL.finditer(t):
        yield t[pos:m.start()], False
        yield f'{m[1]}, {m[2]}', True
        pos = m.end()
    yield t[pos:], False


# ------------------------------------------------------------------ DOCX
def make_docx(path, blocks, title):
    doc = Document(); sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.left_margin = sec.right_margin = Inches(.75); sec.top_margin = sec.bottom_margin = Inches(.72)
    ln = OxmlElement('w:lnNumType'); ln.set(qn('w:countBy'), '1'); ln.set(qn('w:restart'), 'continuous'); ln.set(qn('w:distance'), '284')
    sec._sectPr.append(ln)
    normal = doc.styles['Normal']; normal.font.name = 'Arial'; normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(8); normal.paragraph_format.line_spacing = 1.17
    p = sec.header.paragraphs[0]; p.text = HEADER; p.runs[0].font.size = Pt(9)
    p = sec.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    fld = OxmlElement('w:fldSimple'); fld.set(qn('w:instr'), 'PAGE'); p._p.append(fld)
    cp = doc.core_properties
    cp.title = title; cp.author = AUTHOR; cp.created = FIXED; cp.modified = FIXED; cp.last_modified_by = AUTHOR; cp.revision = 1
    in_refs = False; pending = None
    for k, t in blocks:
        if k == 'head': in_refs = t == 'References'
        if k == 'title': doc.add_paragraph(t, 'Title')
        elif k == 'head': doc.add_paragraph(t, 'Heading 1')
        elif k == 'sub': doc.add_paragraph(t, 'Heading 2')
        elif k == 'bullet': doc.add_paragraph(t, 'List Bullet')
        elif k == 'number': doc.add_paragraph(re.sub(r'^\d+\. ', '', t), 'List Number')
        elif k == 'figure': pending = t
        elif k == 'caption':
            label, cap = t; doc.add_page_break()
            p = doc.add_paragraph(); p.paragraph_format.keep_with_next = True
            pic = p.add_run().add_picture(str(OUT / pending[1]), width=Inches(7.0)); pic._inline.docPr.set('descr', f'{label}. {cap}')
            p = doc.add_paragraph(style='Caption'); p.add_run(label + '. ').bold = True; p.add_run(cap)
        elif k == 'table':
            tb = doc.add_table(rows=len(t), cols=len(t[0])); tb.style = 'Table Grid'
            for i, row in enumerate(t):
                for j, c in enumerate(row):
                    cell = tb.cell(i, j); cell.text = c
                    for r in cell.paragraphs[0].runs:
                        r.font.size = Pt(8.5); r.bold = i == 0
            doc.add_paragraph()
        elif in_refs:
            p = doc.add_paragraph(); p.paragraph_format.left_indent = Inches(.25); p.paragraph_format.first_line_indent = Inches(-.25)
            for s, it in ref_segments(t): p.add_run(s).italic = it
        else: doc.add_paragraph(t)
    doc.save(path)
    normalize_zip(path)


def normalize_zip(path):
    import zipfile, io
    src = zipfile.ZipFile(path); buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for info in src.infolist():
            zi = zipfile.ZipInfo(info.filename, date_time=(2026, 12, 9, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED; zi.external_attr = 0o644 << 16
            z.writestr(zi, src.read(info.filename))
    src.close(); path.write_bytes(buf.getvalue())


# ------------------------------------------------------------------ PDF
ST = {
    'title': ParagraphStyle('T', fontName='Helvetica-Bold', fontSize=18, leading=22, spaceAfter=12, textColor=colors.HexColor('#13334a')),
    'head': ParagraphStyle('H', fontName='Helvetica-Bold', fontSize=14, leading=17, spaceBefore=11, spaceAfter=6, keepWithNext=1, textColor=colors.HexColor('#13334a')),
    'sub': ParagraphStyle('S', fontName='Helvetica-Bold', fontSize=11, leading=14, spaceBefore=8, spaceAfter=5, keepWithNext=1, textColor=colors.HexColor('#13334a')),
    'body': ParagraphStyle('B', fontName='Helvetica', fontSize=11, leading=15, spaceAfter=8),
    'ref': ParagraphStyle('R', fontName='Helvetica', fontSize=10.5, leading=13.5, spaceAfter=5, leftIndent=16, firstLineIndent=-16),
    'cap': ParagraphStyle('C', fontName='Helvetica', fontSize=10, leading=14, spaceBefore=7),
    'cell': ParagraphStyle('Cell', fontName='Helvetica', fontSize=7.8, leading=9.6),
    'cellb': ParagraphStyle('CellB', fontName='Helvetica-Bold', fontSize=7.8, leading=9.6),
}


class Numbered(Paragraph):
    """Paragraph that prints continuous line numbers in the left margin (shared counter per document)."""
    counter = [0]

    def draw(self):
        super().draw()
        st = self.style; lines = getattr(self, 'blPara', None)
        n = len(lines.lines) if lines is not None else 0
        c = self.canv; c.saveState(); c.setFont('Helvetica', 7); c.setFillColor(colors.HexColor('#7A8793'))
        for i in range(n):
            Numbered.counter[0] += 1
            y = self.height - st.fontSize - i * st.leading + 1
            c.drawRightString(-14 - st.leftIndent + (st.firstLineIndent if False else 0), y, str(Numbered.counter[0]))
        c.restoreState()


class VectorSpace(Flowable):
    def __init__(self, pdf, marks):
        super().__init__(); self.pdf = pdf; self.marks = marks
        box = PdfReader(pdf).pages[0].mediabox
        self.bw = float(box.width); self.width = WIDTH * 72; self.height = self.width * float(box.height) / self.bw

    def draw(self):
        x, y = self.canv.absolutePosition(0, 0)
        self.marks.append((self.canv.getPageNumber() - 1, self.pdf, x, y, self.width / self.bw))


def make_pdf(path, blocks, title):
    marks = []; flow = []; in_refs = False; pending = None; Numbered.counter[0] = 0
    P = lambda text, style: Numbered(text, style)

    def layout(c, doc):
        c.setFont('Helvetica', 8.5); c.setFillColor(colors.HexColor('#405362'))
        c.drawString(.75 * 72, 11 * 72 - 32, HEADER); c.drawRightString(8.5 * 72 - .65 * 72, 32, str(doc.page))
    for k, t in blocks:
        if k == 'head': in_refs = t == 'References'
        if k == 'figure': pending = t; continue
        if k == 'caption':
            label, cap = t
            flow += [PageBreak(), VectorSpace(str(OUT / pending[1].replace('.png', '.pdf')), marks), P(f'<b>{label}.</b> {escape(cap)}', ST['cap'])]
            continue
        if k == 'table':
            data = [[Paragraph(escape(c), ST['cellb' if i == 0 else 'cell']) for c in row] for i, row in enumerate(t)]
            n = len(t[0]); w0 = 1.2 if n > 4 else 1.0
            cw = [w0 * 72] + [((WIDTH - .2 - w0) / (n - 1)) * 72] * (n - 1)
            tb = Table(data, colWidths=cw, repeatRows=1)
            tb.setStyle(TableStyle([('GRID', (0, 0), (-1, -1), .4, colors.HexColor('#9AA8B2')),
                                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#DCEBF4')), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
            flow += [tb, Spacer(1, 8)]; continue
        if k == 'bullet': flow.append(P('• ' + escape(t), ST['body'])); continue
        if k == 'number': flow.append(P(escape(t), ST['body'])); continue
        if in_refs and k == 'body':
            flow.append(P(''.join(f'<i>{escape(s)}</i>' if it else escape(s) for s, it in ref_segments(t)), ST['ref'])); continue
        flow.append(P(escape(t), ST.get(k, ST['body'])))
    tmp = OUT / '.build' / (path.stem + '.layout.pdf'); tmp.parent.mkdir(exist_ok=True)
    SimpleDocTemplate(str(tmp), pagesize=(612, 792), leftMargin=.75 * 72, rightMargin=.6 * 72, topMargin=52,
                      bottomMargin=49, title=title, author=AUTHOR).build(flow, onFirstPage=layout, onLaterPages=layout)
    out = PdfWriter(clone_from=tmp)
    for no, pdf, x, y, sc in marks:
        out.pages[no].merge_transformed_page(PdfReader(pdf).pages[0], Transformation().scale(sc).translate(x, y))
    out.add_metadata({'/Title': title, '/Author': AUTHOR})
    fid = ByteStringObject(hashlib.md5(path.name.encode()).digest()); out._ID = ArrayObject([fid, fid])
    out.write(path)
    return marks, Numbered.counter[0]


if __name__ == '__main__':
    (OUT / 'ESS_supporting_information.md').write_text(si_markdown())
    for stem, title, src in (('ESS_manuscript', TITLE, ROOT / 'ESS_manuscript.md'), ('ESS_supporting_information', SI_TITLE, OUT / 'ESS_supporting_information.md')):
        blocks = parse(src.read_text())
        make_docx(OUT / f'{stem}.docx', blocks, title)
        marks, nlines = make_pdf(OUT / f'{stem}.pdf', blocks, title)
        print(stem, 'blocks', len(blocks), 'vector figures', len(marks), 'numbered lines', nlines)
