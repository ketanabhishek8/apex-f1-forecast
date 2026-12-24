"""Causal features and expanding-window ensemble for next-lap time."""
import sys, os
sys.path.insert(0,'work/ml')
os.environ.setdefault('MPLCONFIGDIR',str(__import__('pathlib').Path('work/mpl').resolve()))
from events import *
from collections import deque
from catboost import CatBoostRegressor
import lightgbm as gb
import xgboost as xgb
import strategy

starts={'VSC DEPLOYED','SAFETY CAR DEPLOYED','VIRTUAL SAFETY CAR DEPLOYED'}
def flag(r,t):
 st=0;since=-1e5
 for a,m in r.messages:
  if a>t:break
  if m in starts:st=1 if m=='SAFETY CAR DEPLOYED' else 2
  elif m in ('VSC ENDING','VIRTUAL SAFETY CAR ENDING','SAFETY CAR IN THIS LAP'):st=3
  elif m=='RED FLAG':st=4
  elif m in ('TRACK CLEAR','GREEN FLAG','SESSION RESUMED'):st=0
  else:continue
  since=a
 return (0 if st==3 and t-since>100 else st), min(600,t-since)

def prepare(r,p):
 r.messages=sorted((stamp(m['date'])-r.origin,m['message']) for m in load('race_control',r.k) if m['date'])
 # Two-state Gaussian filter. Reinitialise on compound or stint change.
 for ds in r.cars.values():
  prev=None; clean=[]; sec=[[],[],[]]
  for i,z in sorted(ds.items()):
   z.flag,elapsed=flag(r,z.b)
   base=p['trend']+p['fade'].get(z.cp,0.05)
   if not prev or prev.stop!=z.stop or prev.cp!=z.cp:
    level=z.best if z.out else z.d
    clean=[];slope=base; a,b,c=2.,0.,.00055
   else:
    level+=slope;a,b,c=a+2*b+c+.038,b+c,c+.000012
   if i>1 and not z.out and not z.flag and z.d<z.best*1.08:
    clean.append(z.d)
    # A standing start / field restart is not representative of green pace.
    if len(clean)==1 or level-z.d>2 or abs(level-median(clean[-3:]))>1.6:
     level=median(clean[-3:]) if len(clean)>=3 and level-z.d<=2 else z.d
     slope=base;a,b,c=2.,0.,.00055
    innovation=z.d-level
    noise=.21+max(0,abs(innovation)-1)**2
    k,h=a/(a+noise),b/(a+noise)
    level+=k*innovation;slope=base+.88*(slope-base)+h*innovation
    a,b,c=(1-k)*a,(1-k)*b,c-h*b
   elif level>z.best*1.09:level=z.best
   z.level,z.slope=level,max(-.13,min(.18,slope))
   z.wear=max(.001,min(.15,z.slope-p['trend']))
   features=[]
   for hist,x in zip(sec,z.sec):
    if x and x>0:hist.append(x)
    features.extend([x-min(hist),x-median(hist[-5:])] if x and x>0 else [0,0])
   z.extra=[level-z.anchor,z.slope,z.d-level,a,elapsed,z.flag,*[int(z.flag==k) for k in range(1,5)],i/r.sched,z.best,*features]
   prev=z
 # Only peers that have already crossed may contribute.
 recent=deque()
 for z in sorted((v for d in r.cars.values() for v in d.values()),key=lambda a:a.b):
  while recent and recent[0].b<z.b-120:recent.popleft()
  peers=[q for q in recent if q.n!=z.n]
  near=peers[-5:]
  def mid(key,seq=near):return median([key(q) for q in seq] or [0.])
  z.features=z.x+z.extra+[mid(lambda q:q.d-q.best),mid(lambda q:q.d-q.anchor),mid(lambda q:q.d-z.anchor),mid(lambda q:q.pace-z.anchor,peers),sum(q.out for q in peers),min(60,z.b-near[-1].b) if near else 60,len(peers),r.y>=2026]
  recent.append(z)
 r.samples=[z for ds in r.cars.values() for z in ds.values()]
 r.X=np.asarray([z.features for z in r.samples],dtype=np.float32)
 r.Y=np.array([(z.target-z.anchor if z.target else np.nan) for z in r.samples])
 r.keep=np.array([bool(z.target and z.d<300 and z.target<300) for z in r.samples])

def pace(train,batch):
 # Calibration block strictly precedes every race being forecast.
 fit,cal=train[:-8],train[-8:]
 X=np.vstack([s.X[s.keep] for s in fit])
 y=np.clip(np.concatenate([s.Y[s.keep] for s in fit]),-60,60)
 xx=np.vstack([r.X for r in cal+batch])
 models=[CatBoostRegressor(loss_function='MAE',iterations=160,depth=6,learning_rate=.085,random_seed=41,thread_count=3,allow_writing_files=False,verbose=False),
 gb.LGBMRegressor(objective='regression_l1',num_leaves=19,n_estimators=130,min_child_samples=65,learning_rate=.071,random_state=41,n_jobs=3,verbosity=-1),
 xgb.XGBRegressor(objective='reg:absoluteerror',tree_method='hist',max_depth=5,learning_rate=.081,n_estimators=130,min_child_weight=42,random_state=41,n_jobs=3)]
 def estimate(m):
  m.fit(X,y)
  return m.booster_.predict(xx,num_threads=3) if hasattr(m,'booster_') else m.predict(xx)
 mid=np.mean([estimate(m) for m in models],axis=0)
 lo,hi=[estimate(gb.LGBMRegressor(objective='quantile',alpha=q,num_leaves=15,n_estimators=115,learning_rate=.075,min_child_samples=90,n_jobs=3,verbosity=-1,random_state=41)) for q in [.1,.9]]
 lo,hi=np.minimum(mid,lo),np.maximum(mid,hi)
 cy=np.concatenate([s.Y for s in cal]);i=len(cy)
 pad=np.nanquantile(np.maximum(lo[:i]-cy,cy-hi[:i]),.80,method='higher')
 for r in batch:
  r.fit=[fit[-1].k,cal[-1].k,len(fit)]
  for z in r.samples:
   z.pred=do(z.anchor+mid[i]);z.low=do(min(z.pred,z.anchor+lo[i]-pad));z.high=do(max(z.pred,z.anchor+hi[i]+pad));i+=1

def five(r):
 err=[]
 for ds in r.cars.values():
  for l,z in ds.items():
   if all(j in ds and ds[j].kind=='Dry running' and ds[j].stop==z.stop for j in range(l-2,l+6)):
    err.append(abs(5*z.level+15*z.slope-sum(ds[j].d for j in range(l+1,l+6))))
 return [len(err),sum(err)]

def sessions():
 rs=[r for year in range(2023,2027) for s in load('sessions',year) if not s.get('is_cancelled') and (r:=load_event(s))]
 assert all(a.date<b.date for a,b in zip(rs,rs[1:]))
 for r in rs:strategy.label(r)
 p=strategy.learn(rs[:37])
 for r in rs:prepare(r,p)
 return rs,p

if __name__=='__main__':
 import pickle
 rs,p=sessions()
 first=sum(r.y<2025 for r in rs)
 assert first==45
 # Refit every four rounds, restarting the schedule each January.
 for y in [2025,2026]:
  season=[r for r in rs if r.y==y]
  for j in range(0,len(season),4):
   batch=season[j:j+4]
   pace(rs[:first],batch)
   first+=len(batch)
   print('through',batch[-1].date,'MAE',np.mean([abs(z.pred-z.target) for r in batch for z in r.samples if z.target]))
 with open('work/pace.bin','wb') as f:pickle.dump((rs,p),f)

