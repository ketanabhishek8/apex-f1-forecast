import json,requests,time,datetime
from pathlib import Path
for k,rnd,l,drivers in [(11353,12,4,{41:'lindblad'}),(11420,21,1,{30:'lawson'}),(11428,22,22,{44:'hamilton',16:'leclerc',6:'hadjar',30:'lawson',5:'bortoleto',87:'bearman',27:'hulkenberg',43:'colapinto'})]:
 path=Path(f'data/fix{k}.json')
 if not path.exists():
  time.sleep(2.5)
  r=requests.get(f'https://api.jolpi.ca/ergast/f1/2026/{rnd}/laps/{l}.json',timeout=15);r.raise_for_status();path.write_bytes(r.content)
 times=json.loads(path.read_bytes())['MRData']['RaceTable']['Races'][0]['Laps'][0]['Timings']
 a=json.load(open(f'data/laps{k}.json'))
 if l>1:
  prev=Path(f'data/fixprev{k}.json')
  if not prev.exists():
   time.sleep(2.5)
   r=requests.get(f'https://api.jolpi.ca/ergast/f1/2026/{rnd}/laps/{l-1}.json',timeout=15);r.raise_for_status();prev.write_bytes(r.content)
  earlier=json.loads(prev.read_bytes())['MRData']['RaceTable']['Races'][0]['Laps'][0]['Timings']
 for n,name in drivers.items():
  t=next(x['time'] for x in times if x['driverId'].endswith(name))
  m,s=t.split(':');d=round(int(m)*60+float(s),3)
  near={x['lap_number']:x for x in a if x['driver_number']==n}
  nxt=datetime.datetime.fromisoformat(near[l+1]['date_start'])
  print(k,n,d,near.get(l-1,{}).get('lap_duration'),near[l+1]['lap_duration'],nxt)
  if l>1:
   pm,ps=next(x['time'] for x in earlier if x['driverId'].endswith(name)).split(':')
   near[l-1]['lap_duration']=round(60*int(pm)+float(ps),3)
   for i in (1,2,3):near[l-1]['duration_sector_'+str(i)]=None
  if l in near:a.remove(near[l])
  a.append(dict(driver_number=n,lap_number=l,date_start=(nxt-datetime.timedelta(seconds=d)).isoformat(),lap_duration=d,st_speed=None,is_pit_out_lap=False,duration_sector_1=None,duration_sector_2=None,duration_sector_3=None))
 Path(f'data/times{k}.json').write_text(json.dumps(a))
