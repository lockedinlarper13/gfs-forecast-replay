import csv, hashlib, io, os, statistics as s, zipfile
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

def delta(a,b):return s.mean(abs(x-y) for x,y in zip(a,b,strict=True))
def key(c,h):return f'gfs.{c:%Y%m%d}/{c:%H}/atmos/gfs.t{c:%H}z.pgrb2.0p25.f{h:03}'
def q(a,p):
    b=sorted(a);i=(len(b)-1)*p;j=int(i);return b[j]+(i-j)*(b[min(j+1,len(b)-1)]-b[j])
assert delta([0,30],[20,30])==10 and q([0,20],.25)==5
now=datetime.fromisoformat('2024-01-01T04:00:00+00:00'); assert now-timedelta(hours=4)==datetime.fromisoformat('2024-01-01T00:00:00+00:00')
print('Fixture checks passed: absolute values, quartile interpolation, inclusive four-hour boundary')
p=Path(os.environ['AUR_ROOT'])/'runs/AUR-028-review-package.zip'; out=Path(__file__).parent
with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='1f9378699dd34d0036001e80b7ee2ec0fa2b5e9641d1547b006d7299445a2178'
z=zipfile.ZipFile(p)
def read(run,name):return list(csv.DictReader(io.StringIO(z.read(f'runs/{run}/{name}.csv').decode())))
def write(name,rows):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
phase=read('AUR-027-v2-phase','phase_cutoffs'); lag=read('AUR-028-v1','fixed_lag_rows'); nodes=read('AUR-028-v1','member_nodes'); objects={x['object']:x for x in read('AUR-027-v2-phase','objects')}; available=defaultdict(dict)
for o in objects.values():
    if o['status']=='complete': available[datetime.fromisoformat(o['cycle_utc'])][datetime.fromisoformat(o['member_valid_utc'])]=o
spec={}; grid={}; cases=defaultdict(list)
for x in nodes:
    cases[x['target'],int(x['lead'])].append(x)
    for a in 'AB':
        k=x[a+'_key'],x['lat'],x['lon'];v=float(x[a]);assert grid.get(k,v)==v;grid[k]=v
for x in lag:spec[x['target'],int(x['lead']),int(x['fixed_lag_min'])]=x
assert len(spec)==5760 and len(cases)==960
rows=[]; channels=[]; phase_counts=Counter(); example=[]
for x in phase:
    k=x['target_utc'],int(x['lead_min']); t=datetime.fromisoformat(k[0]); lead=k[1]; issue=t-timedelta(minutes=lead); lo=t.replace(minute=0); members=(lo,lo+timedelta(hours=1)) if t.minute else (lo,)
    admissible={c:[available[c][v] for v in members] for c in available if issue-timedelta(hours=24)<=c<=issue and c<lo and all(v in available[c] for v in members)}
    def stamp(s):return datetime.fromisoformat(s)
    def fits(c,fields):return all(c<=stamp(o[f])<=issue for o in admissible[c] for f in fields)
    a=max(admissible);b=max(c for c in admissible if fits(c,('grib_modified_utc',)));c=max(c for c in admissible if fits(c,('grib_modified_utc','index_modified_utc')))
    assert [v.isoformat() for v in (a,b,c)]==[x[j] for j in 'abc']
    phase_counts[lead,int(x['phase_min']),a!=b]+=1
    if t.isoformat()=='2024-01-15T04:00:00+00:00' and lead in (60,120):example.append((lead,issue,max(stamp(o['grib_modified_utc']) for o in admissible[a]),a!=b))
    for delay in (180,210,240):
        f=max(v for v in admissible if v<=issue-timedelta(minutes=delay));assert f.isoformat()==spec[*k,delay]['selection']
        vals=[]; positions=cases.get(k)
        if positions is not None:
            for n in positions:
                v=stamp(n['member']); h,extra=divmod(int((v-f).total_seconds()),3600);assert not extra and h>0
                fk=key(f,h);assert fk==available[f][v]['object'];vals.append((float(n['B']),grid[fk,n['lat'],n['lon']]))
        rows.append(dict(target_utc=k[0],lead_min=lead,delay_min=delay,fixed=f.isoformat(),policy_b=b.isoformat(),changed=int(f!=b),decoded=int(bool(vals)),case_mae_pp=delta(*zip(*vals)) if vals else ''))
write('comparisons.csv',rows)
for delay in (180,210,240):
    r=[x for x in rows if x['delay_min']==delay]; d=[x for x in r if x['decoded']];assert len(r)==1920 and len(d)==960
    for label,data in [('all decoded',d),('changed decoded',[x for x in d if x['changed']])]:
        v=[x['case_mae_pp'] for x in data]; assert all(x['case_mae_pp']==0 for x in d if not x['changed'])
        channels.append(dict(delay_min=delay,scope=label,phase_n=len(r),phase_changed=sum(x['changed'] for x in r),decoded_n=len(v),decoded_changed=sum(x['changed'] for x in data),p25_pp=q(v,.25),median_pp=q(v,.5),p75_pp=q(v,.75),ge10_n=sum(t>=10 for t in v),ge10_share=sum(t>=10 for t in v)/len(v)))
write('summary.csv',channels)
pr=[]
for (l,p),unused in sorted({(i,j):1 for i,j,_ in phase_counts}.items()):pr.append(dict(lead_min=l,phase_min=p,shifted=phase_counts[l,p,True],total=phase_counts[l,p,True]+phase_counts[l,p,False]))
write('phase_breakdown.csv',pr)
assert len(example)==2
# SVG: data-derived worked case and phase denominators.
lines=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 890 430"><rect width="890" height="430" fill="white"/><g font-family="sans-serif" fill="#15283b">']
def text(x,y,t,size=17):lines.append(f'<text x="{x}" y="{y}" font-size="{size}">{t}</text>')
text(24,33,'Why the lead changes which GFS cycle can be selected',23);text(24,62,'Example: January 15, 2024, 04:00 UTC target; current archive timestamps, not first receipt',15)
x0=140; step=160; y=122
lines.append(f'<path d="M{x0} {y} H{x0+4*step}" stroke="#15283b" stroke-width="2"/>')
for h in range(5):text(x0+h*step-23,151,f'{h:02}:00')
for lead,issue,lm,changed in sorted(example,reverse=True):
    x=x0+(issue.hour+issue.minute/60)*step; lines.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#006b94"/>');text(x-47,101,f'{lead}-min issue',15)
    assert lm==example[0][2]
x=x0+(example[0][2].hour+example[0][2].minute/60+example[0][2].second/3600)*step
lines.append(f'<path d="M{x} 115 v74" stroke="#b94e17" stroke-width="3"/>');text(24,211,f'00Z member LastModified: {example[0][2]:%H:%M:%S} UTC; orange marker',16)
text(24,255,'Phase (target minutes after a six-hour cycle): shifted / 96 cases per lead',17)
for i,l in enumerate((60,120)):
    yy=325+i*40;text(24,yy,f'{l} min');
    for j,p in enumerate((60,90,240,270)):
        xx=190+j*152
        if i==0:text(xx,287,f'+{p} min')
        text(xx,yy,f'{phase_counts[l,p,True]}/96')
lines.append('</g></svg>');(out/'phase_timeline.svg').write_text('\n'.join(lines)+'\n')
print('Rechecked A/B/C and all fixed choices;',len(rows),'comparison rows; all 960 decoded cases complete at each delay')
print(channels);print([r for r in pr if r['lead_min'] in (60,120)]);print(example)
