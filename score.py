from pathlib import Path
import json
import numpy as np
import sys
upgraded='--baseline' not in sys.argv
if not upgraded:Path('work/v1').mkdir(parents=True,exist_ok=True)
data=json.load(open('work/enhanced.json' if upgraded else 'work/data.json'))
if upgraded:baseline=json.load(open('work/v1/scored.json'))
def summary(a):
 x=np.array(a);e=x[:,0]
 return dict(n=len(e),mae=e.mean(),mid=np.median(e),rmse=np.sqrt(np.mean(e**2)),p90=np.quantile(e,.9),within=np.mean(e<=1),last=x[:,1].mean(),roll=x[:,2].mean(),cover=x[:,3].mean(),width=x[:,4].mean(),scaled=x[:,5].mean())
def half(r):
 l=r['total']//2;p=r['snaps'][l-1][2]
 w=str(r['winner']);pick=max(p,key=p.get)
 def arrival(c):
  if len(c['laps'])<l:return 1e9
  z=c['laps'][l-1];return z[1]+z[2]
 lead=min(r['cars'],key=arrival)['id']
 prior=data['params']['leader_prior']
 probs={str(v['id']):prior if v['id']==lead else (1-prior)/(len(r['cars'])-1) for v in r['cars']}
 return [int(pick)==int(w),lead==int(w),sum((v-int(k==w))**2 for k,v in p.items())+int(w not in p),-np.log(max(1e-12,p.get(w,0))),sum((v-int(k==w))**2 for k,v in probs.items())]
reports={}
for y in [2025,2026]:
 gp=[r for r in data['races'] if r['year']==y]
 rows=[];by={};paired=[];tests=[];stops=[]
 params=data['params']
 for r in gp:
  arr=[]
  for c in r['cars']:
   seq=c['laps']
   for i,z in enumerate(seq):
    if not z[6] or i<4 or z[14]!='Pit cycle' or seq[i-1][14]!='Pit cycle':continue
    b=[v[2] for v in seq[i-4:i-1] if v[14]=='Dry running']
    g=[v[2] for v in seq[i+1:i+4] if v[14]=='Dry running']
    if min(len(b),len(g))<2:continue
    cost=z[2]+seq[i-1][2]-np.median(b)-np.median(g)
    prior=params['pit'].get(r['location'],[params['fallback']])[0]
    stops.append((abs(prior-cost),abs(params['fallback']-cost)))
   for i,z in enumerate(seq[1:]):
    prev=seq[i];t=z[2];err=abs(prev[11]-t)
    vals=[err,abs(prev[2]-t),abs(np.median([a[2] for a in seq[max(i-2,0):i+1]])-t),prev[12]<=t<=prev[13],prev[13]-prev[12],err/r['official_length_m']*1000]
    by.setdefault(z[14],[]).append(vals);arr.append(vals)
  r['score']=summary(arr);rows+=arr
  tests.append(half(r))
  paired.append([len(arr),sum(x[1]-x[0] for x in arr),sum(x[2]-x[0] for x in arr)])
 boots=np.array(paired)[np.random.default_rng(17).integers(0,len(gp),(5000,len(gp)))].sum(axis=1)
 a=summary(rows);w=np.array(tests)
 a.update(ci=np.quantile(boots[:,1]/boots[:,0],[.025,.975]).tolist(),ciroll=np.quantile(boots[:,2]/boots[:,0],[.025,.975]).tolist(),wins=int(sum(w[:,0])),lead=int(sum(w[:,1])),brier=w[:,2].mean(),log=w[:,3].mean(),leadb=w[:,4].mean())
 five=np.sum([r['five'] for r in gp],axis=0)
 a.update(pit=[len(stops),*np.mean(stops,axis=0).tolist()],five=[int(five[0]),*(five[1:]/five[0]).tolist()],more=sum(r['score']['mae']<r['score']['last'] for r in gp))
 print(y,{k:round(float(v),5) if type(v)!=list else np.round(v,4).tolist() for k,v in a.items()})
 a['by']={k:summary(v) for k,v in by.items()}
 for k,v in a['by'].items():print(k,v['n'],round(v['mae'],3),round(v['last'],3),round(v['cover'],3))
 if upgraded:
  old=[r for r in baseline['races'] if r['year']==y]
  changes=[]
  for b,r in zip(old,gp,strict=True):
   assert b['id']==r['id'] and b['score']['n']==r['score']['n']
   n=r['score']['n']
   changes.append([n,n*(b['score']['mae']-r['score']['mae']),n*(r['score']['within']-b['score']['within']),int(half(r)[0])-int(half(b)[0])])
  boot=np.array(changes)[np.random.default_rng(71).integers(0,len(gp),(5000,len(gp)))].sum(axis=1)
  a['gainCI']=[np.quantile(boot[:,j]/(boot[:,0] if j<3 else len(gp)),[.025,.975]).tolist() for j in (1,2,3)]
  check=np.array([s for r in gp for s in r['check']])
  mid=np.array([r['check'][r['total']//2-1] for r in gp])
  a['order']=mid[:,6:9].mean(axis=0).tolist()
  a['risk']=[np.mean((check[:,1]-check[:,2])**2),check[:,5].sum()/check[:,3].sum(),int(check[:,1].sum()),int(check[:,4].sum()),int(check[:,3].sum()),len(check)]
  total=np.array([r['bayes'] for r in gp]).sum(axis=0)
  assert total[0]==a['five'][0]
  a['bayes']=total[1]/total[0]
  print('order',a['order'],'risk',a['risk'],'bayes',a['bayes'],'intervals',a['gainCI'])
 reports[y]=a
data['reports']=reports
if upgraded:
 data['stats'].update(n=sum(r['n'] for r in reports.values()),win=sum(r['wins'] for r in reports.values()))
Path('work/scored.json' if upgraded else 'work/v1/scored.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False,default=float))
