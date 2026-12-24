from pathlib import Path
import json,math,hashlib
from statistics import mean
doc=Path('outputs/Apex.html').read_text()
data=json.JSONDecoder().raw_decode(doc.split('<script>const DATA=',1)[1])[0]
assert data==json.load(open('work/scored.json'))
official=json.load(open('official.json'))
assert len(official)==len(data['races'])==47
n=0
for r,(winner,laps,tm) in zip(data['races'],official):
 assert laps==r['total'] and len(r['snaps'])==laps-1
 assert [s[0] for s in r['snaps']]==list(range(1,laps))
 assert all(s[1]==round(r['first'][str(s[0])]+22,3) for s in r['snaps'])
 assert next(v['code'] for v in r['cars'] if v['id']==r['winner'])==winner
 for l,t,p in r['snaps']:
  assert all(0<=v<=1 for v in p.values()) and abs(sum(p.values())-1)<.00001
  n+=1
 errors=[]
 for c in r['cars']:
  for i,z in enumerate(c['laps']):
   assert z[0]==i+1 and z[12]<=z[11]<=z[13] and z[2]>0
   if i>0:
    prev=c['laps'][i-1]
    assert z[1]+z[2]>prev[1]+prev[2],(r['id'],c['id'],i)
    errors.append(abs(z[2]-prev[11]))
 assert len(errors)==r['score']['n'] and math.isclose(mean(errors),r['score']['mae'])
 tr=r['track']
 assert len(set(len(tr[k]) for k in ['x','y','speed_kph','distance_m']))==1
 assert len(r['sector_boundaries_m'])==2
for y,d in data['reports'].items():
 group=[r for r in data['races'] if r['year']==int(y)]
 assert d['n']==sum(q['score']['n'] for q in group)==sum(q['n'] for q in d['by'].values())
 assert math.isclose(d['mae'],sum(q['score']['n']*q['score']['mae'] for q in group)/d['n'])
 print(y,len(group),d['n'],'forecasts passed')
print(n,'winner distributions passed')
if Path('inputs.sha256').exists():
 diff=[]
 for line in Path('inputs.sha256').read_text().splitlines():
  h,name=line.split('  ',1)
  if not Path(name).exists() or hashlib.sha256(Path(name).read_bytes()).hexdigest()!=h:diff.append(name)
 print('Changed inputs',len(diff),diff[:5])
