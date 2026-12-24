"""Snapshot hazards, final-order ranker and forward race simulations."""
from pace import *
from scipy.optimize import minimize, minimize_scalar
from scipy.special import softmax
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
TRIALS=2048

def features(r,p):
 # Results are used only to label completed training and evaluation races.
 end={n:max(ds) for n,ds in r.cars.items()}
 order=sorted(end,key=lambda n:(-end[n],r.cars[n][end[n]].b))
 official={a['driver_number']:a for a in r.results}
 r.truth={n:official.get(n,{}).get('position') or len(order)+order.index(n)+1 for n in order} if official else {n:i+1 for i,n in enumerate(order)}
 retired={n:official[n]['dnf'] if n in official else end[n]<r.top-2 for n in end}
 last={n:s.l for s in r.snaps for n in s.ids}
 for j,s in enumerate(r.snaps):
  seq=[max((z for z in r.cars[n].values() if z.b<=s.t),key=lambda z:z.b) for n in s.ids]
  assert all(z.b<=s.t for z in seq)
  wet=sum(z.cp in ('WET','INTERMEDIATE') for z in seq)/len(seq)
  state,dt=flag(r,s.t);frac=min(1,s.l/r.sched)
  s.rem=max(1,r.sched-s.l)
  s.common=[frac,1/s.l,wet,state in (1,2),dt/600,len(seq)/22,r.c['official_length_m']/5000,len(r.c['corners'])/20]
  stop=r.snaps[j+1].t if j+1<len(r.snaps) else r.first[r.top]
  s.sc=int(any(s.t<a<=stop and m in starts for a,m in r.messages))
  s.dnf=[int(retired[n] and last[n]==s.l) for n in s.ids]
  s.hx=[];s.fx=[];s.wx=[]
  base=median(z.pace for z in seq)
  pace=median(z.level for z in seq)
  pit=p['pit'].get(r.c['location'],[p['fallback']])[0]
  gap=np.array([z.b+(s.l-z.l)*base for z in seq]);gap-=gap.min()
  cost=np.array([pit*(.55 if state==1 else .75 if state==2 else 1) if z.stop==0 and wet<.1 and z.cp in strategy.dry else 0 for z in seq])
  adj=gap+cost
  s.rel=adj-adj.min()
  for i,(v,z) in enumerate(zip(s.x,seq)):
   speed=max(-3,min(3,z.level-pace))
   age=z.age/20
   net=s.rel[i]
   init=r.cars[z.n].get(1,z).pos
   extra=[math.log1p(net),sum(adj<adj[i])/5,min(4,net/10),speed,min(2,age),z.slope*10,z.out,frac,z.stop==0,wet,state in (1,2),min(3,max(0,z.d/z.best-1)),(init-i-1)/10]
   s.hx.append(s.common+[i/20,z.out,min(2,age),min(3,z.d/z.best),z.stop/3,min(2,(s.t-z.b)/base)])
   s.fx.append(v+extra)
   s.wx.append(v+extra[:4]+[extra[0]*frac,extra[1]*frac,max(-2,min(2,(z.level-z.best)))*.5])
  s.target=np.argsort(np.argsort([r.truth[n] for n in s.ids]))
  s.label=(len(seq)-1-s.target).tolist()

def winner(train,cal):
 def matrix(rs):
  ss=[s for r in rs for s in r.snaps if any(s.y)]
  X=np.zeros((len(ss),24,len(ss[0].wx[0])));Y=np.zeros(X.shape[:2]);mask=np.full_like(Y,-1e5)
  for i,s in enumerate(ss):
   X[i,:len(s.ids)]=s.wx;Y[i,:len(s.ids)]=s.y;mask[i,:len(s.ids)]=0
  return X,Y,mask
 x,y,mask=matrix(train)
 def obj(co):
  p=softmax(x@co+mask,axis=1)
  return -np.sum(y*np.log(p+1e-100))+26*co@co,np.einsum('ij,ijk->k',p-y,x)+52*co
 coef=minimize(obj,np.zeros(x.shape[2]),jac=True,method='L-BFGS-B').x
 x,y,mask=matrix(cal)
 scores=x@coef
 temp=minimize_scalar(lambda t:-np.sum(y*np.log(softmax(scores/t+mask,axis=1)+1e-100)),bounds=(.65,2),method='bounded').x
 return coef/temp

def fitfield(history,batch):
 past=[s for r in history for s in r.snaps]
 future=[s for r in batch for s in r.snaps]
 def hazard(x,y,xx):
  m=make_pipeline(StandardScaler(),LogisticRegression(C=.08,max_iter=350))
  return m.fit(x,y).predict_proba(xx)[:,1]
 sc=hazard([s.common for s in past],[s.sc for s in past],[s.common for s in future])
 flatten=lambda ss,k:[v for s in ss for v in getattr(s,k)]
 h=hazard(flatten(past,'hx'),flatten(past,'dnf'),flatten(future,'hx'))
 rank=gb.LGBMRanker(objective='lambdarank',n_estimators=85,num_leaves=11,learning_rate=.06,min_child_samples=110,random_state=42,n_jobs=3,verbosity=-1,label_gain=[i**1.7 for i in range(25)],lambdarank_truncation_level=22)
 # Thin nearby snapshots to limit repeated observations per event.
 sub=[s for r in history for s in r.snaps[::3]]
 rank.fit(np.array(flatten(sub,'fx')),np.array(flatten(sub,'label')),group=[len(s.ids) for s in sub])
 rs=rank.booster_.predict(np.array(flatten(future,'fx')),num_threads=3)
 co=winner(history[:-8],history[-8:])
 i=0
 for s,q in zip(future,sc):
  j=i+len(s.ids)
  s.h=h[i:j];s.scprob=q
  s.rank=rs[i:j];s.logit=np.asarray(s.wx)@co
  i=j

def simulate(r,s):
 rng=np.random.default_rng(731*r.k+s.l)
 n=len(s.ids);left=s.rem
 # Discrete time-to-event sampling, with hazard held at the last observation.
 death=rng.geometric(s.h,(TRIALS,n))
 caution=rng.geometric(s.scprob,(TRIALS,1))
 neutral=np.maximum(0,1-(caution-1)/left)
 # Late neutralisations compress the accumulated gap. Pace shocks scale with remaining distance.
 skill=(s.rank-np.mean(s.rank))/max(.3,np.std(s.rank))
 rankterm=skill*1.8
 win=s.logit-s.logit.max()
 strength=.70*win+.30*(rankterm-rankterm.max())
 # At the back the win logit saturates. Let the ranker determine order there.
 strength=np.maximum(strength,-5.0)+np.minimum(0,rankterm-rankterm.max())*.46
 strength-=strength.max()
 runs=strength*(1-.48*neutral)+rng.gumbel(size=(TRIALS,n))*(.7+.3*min(1,math.sqrt(left/25)))
 runs=np.where(death<=left,-1000+death+rng.random(runs.shape)*.1,runs)
 pos=np.argsort(np.argsort(-runs,axis=1),axis=1)+1
 prob=(np.sum(pos==1,axis=0)+.05)/(TRIALS+.05*n)
 places=np.argsort(np.argsort(pos.mean(axis=0)))+1
 assert np.all(np.sort(pos,axis=1)==np.arange(1,n+1))
 # Store marginal finish distributions for every active car. Counts sum to TRIALS.
 counts=[np.bincount(row,minlength=n+1)[1:].tolist() for row in pos.T]
 s.out=[s.l,s.t,{a:round(float(b),7) for a,b in zip(s.ids,prob)}]
 s.sim=[round(float(s.scprob),6),{a:[int(places[i]),round(float(s.h[i]),6),counts[i]] for i,a in enumerate(s.ids)}]
 s.check=[s.l,int(s.sc),float(s.scprob),len(s.ids),sum(s.dnf),float(np.sum((s.h-s.dnf)**2)),float(np.mean(abs(places-s.target-1))),float(np.mean(abs(np.arange(n)-s.target))),float(np.mean(abs(np.argsort(np.argsort(-s.rank))-s.target)))]

