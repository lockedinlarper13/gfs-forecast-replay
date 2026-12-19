import csv, math, runpy, statistics as st
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import eccodes as ec

p=Path(__file__).resolve().parent; a=runpy.run_path(str(p/'analyze.py')); point=a['point']; grid=a['grid']; coords=a['coords']
# Check the decoding through explicit regular-grid array indexing, not nearest lookup.
for r in a['range_rows']:
 path=p/'ranges'/(r['key'].replace('/','_')+'.grb')
 g=ec.codes_new_from_message(path.read_bytes())
 try:
  assert ec.codes_get(g,'scanningMode')==0 and ec.codes_get(g,'latitudeOfFirstGridPointInDegrees')==90 and ec.codes_get(g,'longitudeOfFirstGridPointInDegrees')==0
  v=ec.codes_get_values(g)
  for y,x in coords:
   assert math.isclose(v[(90-y)*4*1440+(x%360)*4], grid[r['key'],y,x],abs_tol=1e-10)
 finally:ec.codes_release(g)
print('Independent array-index readback matched all nodes in 288 added ranges')
spec={(r['target_utc'],r['lead_min'],r['delay_min']):r['decoded'] for r in csv.DictReader((p.parent/'AUR-042/comparisons.csv').open())}
counts=defaultdict(Counter); detail=[]
for r in a['rows']:
 t=datetime.fromisoformat(r['target_utc']); lo=t.replace(minute=0); times=[lo,lo+timedelta(hours=1)] if t.minute else [lo]; f,b=map(datetime.fromisoformat,(r['fixed'],r['policy_b'])); lag=int(r['delay_min']); lead=int(r['lead_min']); half='original' if spec[r['target_utc'],str(lead),str(lag)]=='1' else 'added'; large=r['case_mae_pp']>=10
 utcblock=(t.hour//6)*6
 for typ,k in [('all','all'),('lead',lead),('date',t.date().isoformat()),('UTC block',utcblock),('phase',60*(t.hour%6)+t.minute)]:
  c=counts[lag,half,typ,k]; c['n']+=1;c['changed']+=r['changed'];c['ge10']+=large
 for y,x in coords:
  v=st.mean(abs(point(f,h,y,x)-point(b,h,y,x)) for h in times)
  if large:detail.append(dict(delay=lag,half=half,date=t.date().isoformat(),target=t.isoformat(),lead=lead,block=utcblock,lat=y,lon=x,node_abs_difference_pp=v,case_mae_pp=r['case_mae_pp']))
  c=counts[lag,half,'node',f'{y},{x}'];c['n']+=1;c['changed']+=r['changed'];c['ge10']+=v>=10;c['node_ge10_in_case_ge10']+=large and v>=10

def write(name,rows):
 with (p/name).open('w',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
write('large_difference_strata.csv',[dict(delay=k[0],half=k[1],group=k[2],stratum=k[3],n=c['n'],changed=c['changed'],ge10=c['ge10'],node_ge10_in_case_ge10=c['node_ge10_in_case_ge10']) for k,c in sorted(counts.items())]);write('large_difference_node_trace.csv',detail)
for lag in (180,210,240):
 for half in ('original','added'):
  c=counts[lag,half,'all','all']; assert c['n']==960 and c['ge10']=={180:(20,44),210:(10,22),240:(0,0)}[lag][half=='added'];print(lag,half,dict(c))
  for typ in ('lead','UTC block','date','node'):
   print(typ,[(k[3],v['ge10']) for k,v in sorted(counts.items()) if k[:3]==(lag,half,typ) and v['ge10']])
