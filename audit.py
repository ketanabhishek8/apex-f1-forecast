"""Pair forecasts against v1, checking dates, recorded observations and simulation accounting."""
from pathlib import Path
import csv,json,statistics as st,math
original=json.loads(Path('work/v1/scored.json').read_bytes())
new=json.loads(Path('work/scored.json').read_bytes())
assert new['trials']==2048
entries=[]
def pick(r):
 p=r['snaps'][r['total']//2-1][2]
 return int(max(p,key=p.get))
for b,r in zip(original['races'],new['races'],strict=True):
 assert (r['id'],r['winner'],r['total'])==(b['id'],b['winner'],b['total'])
 fit,cut,k=r['fit']
 # Refits at the start of each 4-round block. Check ID order using archived dates.
 index=new['races'].index(r)
 assert k==37+index-(r['round']-1)%4
 if k>37:assert new['races'][k-38]['id']==cut
 if k>45:assert new['races'][k-46]['id']==fit
 for old,c in zip(b['cars'],r['cars'],strict=True):
  assert c['id']==old['id']
  for x,y in zip(old['laps'],c['laps'],strict=True):
   assert x[:11]==y[:11] and x[14]==y[14]
   assert .001<=y[15]<=.15
 for (l,t,pr),(la,ta,prev),(q,sim),check in zip(r['snaps'],b['snaps'],r['sim'],r['check'],strict=True):
  assert (l,t)==(la,ta) and set(prev)==set(sim)==set(pr)
  assert 0<=q<=1 and math.isclose(q,check[2],abs_tol=1e-6)
  assert sorted(a[0] for a in sim.values())==list(range(1,len(sim)+1))
  for n,(pos,h,counts) in sim.items():
   assert 0<=h<=1 and min(counts)>=0 and len(counts)==len(sim) and sum(counts)==new['trials']
   assert abs((counts[0]+.05)/(new['trials']+.05*len(sim))-pr[n])<1e-7
  assert all(sum(col)==new['trials'] for col in zip(*(a[2] for a in sim.values())))
 codes={c['id']:c['code'] for c in r['cars']}
 entries.append([r['year'],r['round'],r['location'],fit,cut,r['total']//2,codes[r['winner']],codes[pick(b)],codes[pick(r)],r['score']['n'],b['score']['mae'],r['score']['mae'],b['score']['within'],r['score']['within']])
with open('outputs/Comparison.csv','w',newline='') as f:
 w=csv.writer(f)
 w.writerow('season round circuit pace_fit_through_session latest_training_session halfway_lap winner original_pick upgraded_pick laps old_mae_s new_mae_s original_within_1s_fraction new_within_1s_fraction'.split())
 w.writerows(entries)
for year in (2025,2026):
 rs=[r for r in new['races'] if r['year']==year]
 rep=new['reports'][str(year)]
 errors=[abs(a[11]-b[2]) for r in rs for c in r['cars'] for a,b in zip(c['laps'],c['laps'][1:])]
 assert math.isclose(st.mean(errors),rep['mae']) and math.isclose(st.mean(e<=1 for e in errors),rep['within'])
 assert sum(pick(r)==r['winner'] for r in rs)==rep['wins']
 print(year,'changed picks',[(e[2],e[6:9]) for e in entries if e[0]==year and e[7]!=e[8]])
 print('MAE without >300s targets',st.mean(abs(a[11]-b[2]) for r in rs for c in r['cars'] for a,b in zip(c['laps'],c['laps'][1:]) if b[2]<=300))
print('All paired checks passed')

