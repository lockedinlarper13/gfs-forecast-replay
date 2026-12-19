import csv, hashlib, io, json, os, zipfile
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
source=Path(os.environ['AUR_ROOT'])/'runs/AUR-028-review-package.zip'
with source.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()=='1f9378699dd34d0036001e80b7ee2ec0fa2b5e9641d1547b006d7299445a2178'
def cluster(a,ix): return a[ix].reshape(len(ix),-1)
assert cluster(np.array([[1,2],[7,8]]), np.array([[1,1],[0,1]])).tolist()==[[7,8,7,8],[1,2,7,8]]
print('Fixture passed: dates are jointly resampled as intact row blocks, with replacement')
grid={}; coords=[(y,x) for y in (50,60,70) for x in (-150,-100,-50,0,40,100)]
with zipfile.ZipFile(source) as z:
 for row in csv.DictReader(io.StringIO(z.read('runs/AUR-028-v1/member_nodes.csv').decode())):
  for a in 'AB':
   k=(row[f'{a}_key'],int(row['lat']),int(row['lon']));v=float(row[a]);assert grid.get(k,v)==v;grid[k]=v
old=len({k[0] for k in grid});assert old==386
range_rows=[json.loads(l) for l in (here/'manifest.jsonl').read_text().splitlines()];assert len({r['key'] for r in range_rows})==len(range_rows)==288
for r in range_rows:
 stem=here/'ranges'/r['key'].replace('/','_');
 for suf,want in [('.grb',r['sha256']),('.hdr',r['headers_sha256'])]: assert hashlib.sha256(Path(str(stem)+suf).read_bytes()).hexdigest()==want
 for (y,x),v in zip(coords,r['values'],strict=True):
  k=(r['key'],y,x);assert k not in grid and 0<=v<=100;grid[k]=v

def point(c,v,y,x):
 h,rem=divmod(int((v-c).total_seconds()),3600);assert h>0 and not rem
 return grid[(f'gfs.{c:%Y%m%d}/{c:%H}/atmos/gfs.t{c:%H}z.pgrb2.0p25.f{h:03}',y,x)]
comparison=here.parent/'AUR-042/comparisons.csv'; by=defaultdict(lambda:defaultdict(list)); rows=[]
for r in csv.DictReader(comparison.open()):
 t=datetime.fromisoformat(r['target_utc']); lo=t.replace(minute=0); times=[lo,lo+timedelta(hours=1)] if t.minute else [lo];a,b=map(datetime.fromisoformat,(r['fixed'],r['policy_b']));v=float(np.mean([abs(point(a,h,y,x)-point(b,h,y,x)) for h in times for y,x in coords]));changed=int(a!=b);assert changed==int(r['changed']) and (changed or v==0)
 if r['decoded']=='1': assert abs(v-float(r['case_mae_pp']))<1e-10
 by[int(r['delay_min'])][t.date().isoformat()].append((changed,v));rows.append(dict(target_utc=r['target_utc'],lead_min=r['lead_min'],delay_min=r['delay_min'],fixed=r['fixed'],policy_b=r['policy_b'],changed=changed,case_mae_pp=v))
assert len(rows)==5760
with (here/'full_panel.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
idx=np.random.default_rng(4202).integers(0,24,size=(10000,24)); out=[]
for lag,d in sorted(by.items()):
 assert len(d)==24 and set(map(len,d.values()))=={80}; a=np.array([d[k] for k in sorted(d)]);v=a[:,:,1].ravel(); change=a[:,:,0].ravel().astype(bool)
 boot=cluster(a[:,:,1],idx); changed_boot=cluster(a[:,:,0],idx)
 q=np.quantile(boot,[.25,.5,.75],axis=1); interval=lambda b:[float(x) for x in np.quantile(b,[.025,.975])]
 out.append(dict(delay=lag,n=len(v),changed=int(change.sum()),date_clusters=24,bootstrap_seed=4202,resamples=10000,changed_share=float(change.mean()),changed_share_ci=interval(changed_boot.mean(axis=1)),quartiles=np.quantile(v,[.25,.5,.75]).tolist(),quartile_cis=[interval(k) for k in q],ge10_n=int((v>=10).sum()),ge10_share=float((v>=10).mean()),ge10_ci=interval((boot>=10).mean(axis=1)),changed_only_quartiles=np.quantile(v[change],[.25,.5,.75]).tolist(),changed_only_ge10_n=int((v[change]>=10).sum())))
(here/'summary.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
