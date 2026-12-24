from statistics import median
from pathlib import Path
import json
import numpy as np
from sklearn.linear_model import HuberRegressor
dry=['SOFT','MEDIUM','HARD']
def label(r):
 path=Path(f'data/race_control{r.k}.json')
 msgs=json.loads(path.read_bytes()) if path.exists() else []
 marked=set();start=None
 for x in msgs:
  l=x['lap_number'] or 0;m=x['message']
  if not l:continue
  if m in ('VSC DEPLOYED','SAFETY CAR DEPLOYED','VIRTUAL SAFETY CAR DEPLOYED'):start=l if start is None else min(start,l)
  if m in ('VSC ENDING','VIRTUAL SAFETY CAR ENDING','SAFETY CAR IN THIS LAP','RED FLAG','TRACK CLEAR') and (start or m=='RED FLAG'):
   marked.update(range(start or l,l+2));start=None
 if start:marked.update(range(start,r.top+1))
 for ds in r.cars.values():
  for i,z in ds.items():
   pit=z.out or (i+1 in ds and (ds[i+1].out or ds[i+1].stop!=z.stop))
   z.kind='Long delay' if z.d>300 else 'SC / VSC / red' if i in marked else 'Pit cycle' if pit else 'Wet tyres' if z.cp in ('WET','INTERMEDIATE') else 'Dry running' if z.cp in dry else 'Unknown'
def vector(z):
 return [z.l,int(z.cp=='SOFT'),int(z.cp=='HARD')]+[z.age*int(z.cp==cp) for cp in dry]
def learn(rs):
 X=[];Y=[];pit={}
 for r in rs:
  for ds in r.cars.values():
   clean={i:z for i,z in ds.items() if z.kind=='Dry running' and i>1}
   if len(clean)<10:continue
   a=[z for z in clean.values() if z.d<min(v.d for v in clean.values())*1.07]
   if len(a)<8:continue
   x=np.array([vector(z) for z in a]);y=np.array([z.d for z in a])
   X.extend(x-x.mean(0));Y.extend(y-y.mean())
   for i,z in ds.items():
    if not z.out or z.kind!='Pit cycle' or i-1 not in ds or ds[i-1].kind!='Pit cycle':continue
    b=[clean[j].d for j in range(i-4,i-1) if j in clean]
    c=[clean[j].d for j in range(i+1,i+4) if j in clean]
    if len(b)>=2 and len(c)>=2:
     cost=z.d+ds[i-1].d-median(b)-median(c)
     if 12<cost<40:pit.setdefault(r.c['location'],[]).append(cost)
 m=HuberRegressor(alpha=25,fit_intercept=False,max_iter=500).fit(X,Y)
 co=m.coef_.round(5).tolist()
 print('Fitted pace model',len(X),co)
 return dict(n=len(X),trend=co[0],offset=dict(zip(dry,[co[1],0,co[2]])),fade=dict(zip(dry,co[3:])),pit={k:[round(median(v),2),len(v)] for k,v in pit.items()},fallback=round(median(sum(pit.values(),[])),2))
def benchmark(r,p):
 # Five-lap horizon. Score only uninterrupted dry windows, retrospectively identified.
 result=[]
 for ds in r.cars.values():
  for l in ds:
   if not all(j in ds and ds[j].kind=='Dry running' and ds[j].stop==ds[l].stop for j in range(l-2,l+6)):continue
   pace=median(ds[j].d for j in range(l-2,l+1))
   trend=p['trend']+p['fade'][ds[l].cp]
   actual=sum(ds[j].d for j in range(l+1,l+6))
   result.append([abs(5*pace+20*trend-actual),abs(5*pace-actual)])
 return [len(result)]+np.sum(result,axis=0).round(3).tolist() if result else [0,0,0]
