"""Rebuild v1 for paired comparison."""
from events import *
from sklearn.ensemble import HistGradientBoostingRegressor
from scipy.optimize import minimize, minimize_scalar
from scipy.special import softmax
races=[a for y in [2023,2024,2025,2026] for s in load('sessions',y) if not s.get("is_cancelled") and (a:=load_event(s))]
train=[r for r in races if r.y<2025];test=[r for r in races if r.y>=2025]
ncal=8 if len(train)>25 else max(2,len(train)//4)
fit,cal=train[:-ncal],train[-ncal:]
print('Races:',len(fit),len(cal),len(test))
def rows(rs,allrows=False):
 return [z for s in rs for c in s.cars.values() for z in c.values() if z.target or allrows]
X=lambda arr:np.asarray([a.x for a in arr])
Y=lambda arr:np.asarray([a.target-a.anchor for a in arr])
trainrows=[z for z in rows(fit) if z.target<300 and z.d<300];calrows=rows(cal);nextrows=rows(test,True)
models=[]
for q in [.5,.1,.9]:
 model=HistGradientBoostingRegressor(loss='quantile',quantile=q,max_iter=110,early_stopping=False,max_leaf_nodes=13,min_samples_leaf=125,l2_regularization=2,learning_rate=.081,random_state=17)
 model.fit(X(trainrows),np.clip(Y(trainrows),-30,30));models.append(model)
def preds(arr):
 x=X(arr);mid,lo,hi=[f.predict(x) for f in models]
 return mid,np.minimum(mid,lo),np.maximum(mid,hi)
mid,lo,hi=preds(calrows)
pad=np.quantile(np.maximum(lo-Y(calrows),Y(calrows)-hi),.8,method='higher')
for z,m,a,b in zip(nextrows,*preds(nextrows)):
 z.pred=do(z.anchor+m);z.low=do(min(z.pred,z.anchor+a-pad));z.high=do(max(z.pred,z.anchor+b+pad))
# Conditional logistic regression with a single winner per field, uniform weight per race.
def field(rs):
 data=[];weights=[]
 for race in rs:
  for ss in race.snaps:
   if any(ss.y):
    data.append(ss);weights.append(1/len(race.snaps))
 x=np.zeros((len(data),24,len(data[0].x[0]))); y=np.zeros((len(data),24));mask=np.full_like(y,-1e5)
 for j,a in enumerate(data):
  x[j,:len(a.ids)]=a.x;y[j,:len(a.ids)]=a.y;mask[j,:len(a.ids)]=0
 return x,y,mask,np.array(weights)
x,y,mask,w=field(fit)
def objective(coef):
 p=softmax(x@coef+mask,axis=1)
 return -np.sum((np.log(np.maximum(p,1e-100))*y)*w[:,None])+.35*coef@coef,np.einsum('nt,ntk,n->k',p-y,x,w)+.7*coef
coef=minimize(objective,np.zeros(x.shape[-1]),jac=True,method='L-BFGS-B').x
x,y,mask,w=field(cal)
def nll(temp):
 p=softmax(x@coef/temp+mask,axis=1)
 return -np.sum(np.log(np.maximum(p,1e-100))*y*w[:,None])
temp=minimize_scalar(nll,bounds=(.6,3),method='bounded').x
import strategy
for r in races:strategy.label(r)
params=strategy.learn(fit)
params['leader_prior']=sum(min(s.by_lap[s.top//2],key=lambda z:z.b).n==s.winner for s in fit)/len(fit)
out=[];halves=[]
official=json.load(open('official.json'))
for r in test:
 c=r.c;cars=[];result={a['driver_number']:a for a in r.results}
 for dr in load('drivers',r.k):
  n=dr['driver_number'];res=result.get(n,{})
  data=r.cars.get(n,{})
  if not data and not res:continue
  seq=[[z.l,z.a,z.d,z.cp,z.age,z.stop,z.out,*z.sec,z.speed,z.pred,z.low,z.high,z.kind] for l,z in sorted(data.items()) if l<=r.top]
  cars.append(dict(id=n,code=dr['name_acronym'],name=dr['first_name']+' '+dr['last_name'],team=dr['team_name'],color='#'+(dr['team_colour'] or 'AAAAAA'),pos=res.get('position'),status=next((a.upper() for a in ('dns','dsq','dnf') if res.get(a)),''),gap=res.get('gap_to_leader'),laps=seq))
 code,laps,tm=official[len(out)]
 assert code==next(t['code'] for t in cars if t['id']==r.winner) and laps==r.top,(r.k,code,laps,r.winner)
 assert all([z[0] for z in a['laps']]==list(range(1,len(a['laps'])+1)) for a in cars),r.k
 assert len(r.snaps)==r.top-1,r.k
 if r.y==2026:
  c=dict(c,round=len(out)-23)
  if c['location']=='Barcelona':c['event_name']='Barcelona Grand Prix'
  if c['location']=='Kuala Lumpur':c['event_name']='Bahrain GP in Malaysia'
 snaps=[]
 for a in r.snaps:
  p=softmax(np.array(a.x)@coef/temp)
  snaps.append([a.l,a.t,{n:round(float(f),7) for n,f in zip(a.ids,p)}])
 lhalf=r.top//2
 if snaps:
  sn=min(snaps,key=lambda k:abs(k[0]-lhalf));pr=sn[2]
  pick=max(pr,key=pr.get)
  halves.append([int(pick==r.winner),int(next(iter(pr))==r.winner),sum((float(n==r.winner)-v)**2 for n,v in pr.items())+int(r.winner not in pr)])
 else:continue
 a=rows([r])
 print(c['location'],r.top,len(a),sum(z.l==1 for z in a),len(cars),'winner:',r.winner,'mid:',pick,'MAE:',round(np.mean([abs(z.d-z.target) for z in a]),3),round(np.mean([abs(z.pred-z.target) for z in a]),3))
 keys=['location','event_name','country','country_code','round','circuit_name','official_length_m','lap_length_m','sector_boundaries_m','pit_loss_s','rotation_deg','corners','track']
 out.append(dict(**{key:c[key] for key in keys},zones=[z for z in c['aero_zones'] if z['season']==r.y and z['end_m']!=None and z['start_m']!=None],id=r.k,five=strategy.benchmark(r,params),year=r.y,total=r.top,cars=cars,winner=r.winner,first=r.first,snaps=snaps))
evals=rows(test)
err=np.array([abs(z.pred-z.target) for z in evals])
stats=dict(train=len(fit),cal=len(cal),test=len(test),ntrain=len(trainrows),ncal=len(calrows),n=len(err),temp=do(temp),mae=do(err.mean()),last=do(np.mean([abs(z.d-z.target) for z in evals])),median=do(np.median(err)),rolling=do(np.mean([abs(z.ref-z.target) for z in evals])),coverage=do(np.mean([z.low<=z.target<=z.high for z in evals])),within=do(np.mean(err<=1)),win=int(np.sum(np.array(halves)[:,0])),lead=int(np.sum(np.array(halves)[:,1])),brier=do(np.mean(np.array(halves)[:,2])))
print(stats)
Path('work/data.json').write_text(json.dumps(dict(stats=stats,races=out,params=params),separators=(',',':'),ensure_ascii=False,allow_nan=False))

