from pathlib import Path
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='2'
import json, datetime, statistics, math
import numpy as np
from types import SimpleNamespace as NS
from statistics import median
D=Path('data')
Path('work').mkdir(exist_ok=True)
def load(k,id=''):
 return json.loads((D/f'{k}{id}.json').read_text())
def stamp(s):return datetime.datetime.fromisoformat(s).timestamp()
def do(x):return round(float(x),3)
venue=load('circuits')['circuits'][:24]
events=load('sessions',2025)
maps={e['circuit_key']:v for e,v in zip(events,venue)}
maps.update(dict(zip([153,12],load("circuits")["circuits"][24:])))
def load_event(s):
 k,y=s['session_key'],s['year']
 if not (D/f'stints{k}.json').exists() or not (D/f'laps{k}.json').exists():return
 if y>=2025 and not (D/f'session_result{k}.json').exists():return
 c=maps[s['circuit_key']]
 laps=load('times' if k in (10033,11420,11428,11353) else 'laps',k);tyres={}
 for t in load('stints',k):
  if not t['lap_start'] or not t['lap_end']:continue
  for l in range(t['lap_start'],t['lap_end']+1):
   tyres[t['driver_number'],l]=(t['compound'] or 'UNKNOWN',l-t['lap_start']+(t['tyre_age_at_start'] or 0)+1,t['stint_number'])
 valid=[r for r in laps if r['date_start'] and r['lap_duration'] and r['lap_duration']>10]
 if not valid:return
 # Skip race files with an incomplete timing feed. Do not interpolate missing laps for model fitting.
 if len(valid)<0.72*c['race_laps']*20:
  print('Excluded sparse session:',y,c['location'],len(valid));return
 origin=min(stamp(r['date_start']) for r in valid)
 cars={};by_lap={}
 for r in valid:
  n,l,d=r['driver_number'],r['lap_number'],r['lap_duration']
  if k==11326 and n==55 and l>51:continue
  a=do(stamp(r['date_start'])-origin)
  cp,age,stint=tyres.get((n,l),('UNKNOWN',0,1))
  z=NS(n=n,l=l,d=d,a=a,b=do(a+d),cp=cp,age=age,stop=stint-1,out=int(bool(r['is_pit_out_lap'])),sec=[r['duration_sector_'+str(j)] for j in (1,2,3)],speed=r['st_speed'])
  cars.setdefault(n,{})[l]=z
  by_lap.setdefault(l,[]).append(z)
 if max(by_lap)<20 or 1 not in by_lap:return
 for n,ds in cars.items():
  if k in (10033,11420,11428,11353):
   for l,z in ds.items():z.out=int(l>1 and l-1 in ds and ds[l-1].stop!=z.stop)
 for l,rows in by_lap.items():
  for i,z in enumerate(sorted(rows,key=lambda v:v.b)):z.pos=i+1
 # Forecast after each driver's own timing line. No next-lap pit flags or end-of-stint inputs.
 
 for n,data in cars.items():
  history=[]
  for l,z in sorted(data.items()):
   history.append(z.d)
   tail=history[-7:]
   z.ref=median(tail[-3:]);z.pace=median(tail[-5:]);z.anchor=median([min(v, min(history)*1.45) for v in tail[-3:]])
   z.best=min(history)
   lastfield=median([v.d for v in by_lap.get(l-1,[]) if v.b<=z.b] or [z.d])
   z.x=[min(10,l),z.d-z.anchor,tail[max(0,len(tail)-2)]-z.anchor,z.pace-z.anchor,z.best-z.anchor,min(tail)-z.anchor,max(tail)-z.anchor,
    z.age,z.stop,z.out,z.pos,*[int(z.cp==cc) for cc in ('SOFT','MEDIUM','HARD','INTERMEDIATE','WET')],lastfield-z.anchor,z.d/z.best,z.pace/z.best,median(history)-z.anchor]
   z.target=data[l+1].d if l+1 in data else None
 top=max(by_lap);winner=min(by_lap[top],key=lambda v:v.b).n
 results=load('session_result',k) if y>=2025 else []
 if results:
  winner=next(r['driver_number'] for r in results if r['position']==1)
  top=next(r['number_of_laps'] for r in results if r['position']==1)
 # Use scheduled distance, not the shortened race result, as a feature.
 sched={'Melbourne':58,'Spielberg':71,'Spa-Francorchamps':44,'Baku':51}.get(c['location'],c['race_laps'])
 order={n:sorted(d.values(),key=lambda z:z.b) for n,d in cars.items()}
 first={l:min(r.b for r in rows) for l,rows in by_lap.items() if l<=top}
 snapshots=[]
 for l,t in sorted(first.items()):
  if l==top:continue
  # End-of-lap standings after a fixed 22 second buffer for following cars.
  at=t+22
  rows=[]
  for n,seq in order.items():
   z=next((q for q in reversed(seq) if q.b<=at),None)
   if z and at-z.b<max(170,2.1*z.pace):rows.append(z)
  if len(rows)<2:continue
  base=median(r.pace for r in rows)
  # Compare elapsed time at a common lap, advancing lapped cars with the field median.
  projected=lambda r:r.b+(l-r.l)*base
  rows.sort(key=projected)
  gap0=projected(rows[0]);frac=min(1,l/sched)
  vec=[]
  for i,r in enumerate(rows):
   init=cars[r.n].get(1,r).pos
   gap=max(0,projected(r)-gap0)
   v=[math.log1p(i),int(i==0),math.log1p(gap),min(4,gap/10),math.log1p(init),np.clip(r.pace-base,-4,4),np.clip(r.best-base,-5,5),min(2,r.stop),min(3,r.age/15),float(r.cp=='HARD'),float(r.cp=='SOFT'),min(3,(at-r.b)/base)]
   vec.append(v+[v[j]*frac for j in (0,1,2,3,4,7,8)])
  snapshots.append(NS(l=l,t=do(at),ids=[r.n for r in rows],x=vec,y=[r.n==winner for r in rows]))
 return NS(origin=origin,sched=sched,date=s['date_start'],k=k,y=y,c=c,by_lap=by_lap,first=first,cars=cars,top=top,winner=winner,results=results,snaps=snapshots)
