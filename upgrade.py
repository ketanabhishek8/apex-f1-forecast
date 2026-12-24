"""Build walk-forward replay from baseline metadata and freshly trained models."""
from field import *
import pickle
with open('work/pace.bin','rb') as f:rs,p=pickle.load(f)
source=Path('work/v1/scored.json')
v1=json.loads(source.read_bytes())
data=json.loads(source.read_bytes())
for r in rs:features(r,p)
for y in (2025,2026):
 season=[r for r in rs if r.y==y]
 for j in range(0,len(season),4):
  batch=season[j:j+4]
  history=[a for a in rs if a.date<batch[0].date]
  assert all(r.fit[1]==history[-1].k for r in batch)
  fitfield(history,batch)
  for r in batch:
   for s in r.snaps:simulate(r,s)
   m=r.snaps[r.top//2-1]
   print(r.k,r.c['location'],r.winner,'MC',max(m.out[2],key=m.out[2].get),'Logit',m.ids[np.argmax(m.logit)],'Rank',m.ids[np.argmax(m.rank)])
for item,r in zip(data['races'],rs[45:],strict=True):
 assert r.k==item['id']
 item['snaps']=[s.out for s in r.snaps]
 item['sim']=[s.sim for s in r.snaps]
 item['check']=[s.check for s in r.snaps]
 item['fit']=r.fit
 item['bayes']=five(r)
 for car in item['cars']:
  for row in car['laps']:
   z=r.cars[car['id']][row[0]]
   row[11:14]=z.pred,z.low,z.high
   row.append(round(z.wear,5))
data['trials']=TRIALS
data['original']={y:{k:e[k] for k in ('wins','n','mae','mid','within','log','brier','cover')} for y,e in v1['reports'].items()}
data['stats']={'train':37,'cal':8,'test':47}
Path('work/enhanced.json').write_text(json.dumps(data,separators=(',',':'),ensure_ascii=False,allow_nan=False,default=float))

