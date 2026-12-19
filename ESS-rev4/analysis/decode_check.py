"""Optional raw-byte check: re-decode every GRIB2 range behind the cloud values (needs ecCodes).

For all 674 decoded objects (386 original-half ranges inside the review ZIP, 288 added-half ranges in the
AUR-042b ranges TAR): verify the stored bytes' SHA-256 against the pre-existing manifests, decode the message,
confirm field identity (total cloud cover, entire atmosphere, instantaneous, reference time = cycle,
forecast hour = key) and compare the 18 node values, read by explicit grid index, with the values used
by rev4_analysis.py (member_nodes.csv and manifest.jsonl). Writes analysis/decode_check.json.
Run with a Python that has eccodes (e.g. /Users/leo/Aurora_Data_v3/.venv/bin/python).
"""
import csv, hashlib, io, json, tarfile, zipfile
import eccodes as ec
from common import inp, out

COORDS = [(y, x) for y in (50, 60, 70) for x in (-150, -100, -50, 0, 40, 100)]
Z = zipfile.ZipFile(inp('runs/AUR-028-review-package.zip'))
zsums = dict((n, h) for h, n in (l.split('  ', 1) for l in Z.read('SHA256SUMS').decode().splitlines()))
want = {}
for r in csv.DictReader(io.StringIO(Z.read('runs/AUR-028-v1/member_nodes.csv').decode())):
    for a in 'AB':
        want.setdefault(r[f'{a}_key'], {})[(int(r['lat']), int(r['lon']))] = float(r[a])
man = {}
for l in inp('AUR-042b/manifest.jsonl').read_text().splitlines():
    r = json.loads(l); man[r['key']] = r
    want[r['key']] = dict(zip(COORDS, r['values'], strict=True))
assert len(want) == 674


def check(key, data):
    g = ec.codes_new_from_message(data)
    try:
        cyc = key.split('/')[0][4:] + key.split('/')[1]
        ident = (ec.codes_get(g, 'discipline'), ec.codes_get(g, 'parameterCategory'), ec.codes_get(g, 'parameterNumber'),
                 ec.codes_get(g, 'typeOfFirstFixedSurface', int), ec.codes_get(g, 'stepType'),
                 f"{ec.codes_get(g, 'dataDate'):08d}{ec.codes_get(g, 'dataTime') // 100:02d}", ec.codes_get(g, 'endStep'))
        ok_id = ident == (0, 6, 1, 10, 'instant', cyc, int(key[-3:]))
        assert ec.codes_get(g, 'scanningMode') == 0 and ec.codes_get(g, 'latitudeOfFirstGridPointInDegrees') == 90
        v = ec.codes_get_values(g)
        ok_v = all(v[(90 - y) * 4 * 1440 + (x % 360) * 4] == want[key][(y, x)] for y, x in COORDS)
        return ok_id, ok_v
    finally:
        ec.codes_release(g)


res = dict(objects=0, hash_ok=0, identity_ok=0, values_exact=0, ecCodes=ec.codes_get_api_version())
for n in sorted(Z.namelist()):
    if n.startswith('runs/AUR-028-v1/evidence/') and n.endswith('.grb'):
        b = Z.read(n); k = n.split('/')[-1][:-4]
        k = k.replace('_atmos_', '/atmos/').replace('_', '/', 1)
        res['objects'] += 1; res['hash_ok'] += hashlib.sha256(b).hexdigest() == zsums[n]
        i, v = check(k, b); res['identity_ok'] += i; res['values_exact'] += v
with tarfile.open(inp('AUR-042b/aur042b-weather-ranges.tar')) as T:
    for m in T:
        if m.name.endswith('.grb'):
            b = T.extractfile(m).read(); k = m.name.split('/')[-1][:-4].replace('_atmos_', '/atmos/').replace('_', '/', 1)
            res['objects'] += 1; res['hash_ok'] += hashlib.sha256(b).hexdigest() == man[k]['sha256']
            i, v = check(k, b); res['identity_ok'] += i; res['values_exact'] += v
res['pass'] = res['objects'] == res['hash_ok'] == res['identity_ok'] == res['values_exact'] == 674
out('analysis/decode_check.json').write_text(json.dumps(res, indent=1, sort_keys=True) + '\n')
print(res)
raise SystemExit(0 if res['pass'] else 1)
