"""Check invariance of forecast features to withholding future observations."""
from field import features,prepare,load,load_event,strategy,np
import pace
import copy,json
from pathlib import Path

p=json.loads(Path('work/scored.json').read_bytes())['params']
tested=0
for year in [2025,2026]:
 for event in load('sessions',year):
  if event.get('is_cancelled'):continue
  r=load_event(event)
  strategy.label(r)
  prepare(r,p);features(r,p)
  for frac in (.25,.5,.75):
   index=int(r.top*frac)-1
   cutoff=r.snaps[index].t
   # Rebuild from an incomplete feed including no classified results.
   subset=copy.copy(r)
   subset.snaps=[copy.copy(s) for s in r.snaps[:index+1]]
   subset.cars={}
   subset.by_lap={}
   subset.results=[]
   subset.winner=None
   for n,d in r.cars.items():
    for i,z in d.items():
     if z.b<=cutoff:
      row=copy.copy(z)
      row.target=None;row.kind='withheld'
      subset.cars.setdefault(n,{})[i]=row
      subset.by_lap.setdefault(i,[]).append(row)
   original_load=pace.load
   def limited(key,k):
    assert key=='race_control'
    return [m for m in original_load(key,k) if m['date'] and pace.stamp(m['date'])-r.origin<=cutoff]
   try:
    pace.load=limited
    prepare(subset,p);features(subset,p)
   finally:
    pace.load=original_load
   for z in subset.samples:
    assert z.features==r.cars[z.n][z.l].features
   for s,t in zip(r.snaps,subset.snaps):
    for key in ('hx','fx','wx','common'):
     assert np.array_equal(getattr(s,key),getattr(t,key)),(r.k,s.l,key)
   tested+=1
assert tested==141
print(tested,'checks on new features passed')

