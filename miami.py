from pathlib import Path
import requests,time,json,datetime
def get(x):
 f=Path('data')/('miami'+str(x)+'.json')
 if not f.exists():
  time.sleep(2)
  r=requests.get('https://api.jolpi.ca/ergast/f1/2025/6/laps.json?limit=100&offset='+str(x),timeout=22)
  r.raise_for_status();f.write_bytes(r.content)
 return json.loads(f.read_bytes())['MRData']
names={x['last_name'].lower().replace(' ','_'):x['driver_number'] for x in json.load(open('data/drivers10033.json'))}
names.update(max_verstappen=1,nico_hulkenberg=27,hulkenberg=27,bearman=87,lawson=30,antonelli=12,bortoleto=5)
out=[];t={}
for offset in range(0,int(get(0)['total']),100):
 print(offset,flush=True)
 for v in get(offset)['RaceTable']['Races'][0]['Laps']:
  for row in v['Timings']:
   n=names[row['driverId']];a,b=row['time'].split(':');d=int(a)*60+float(b)
   start=t.get(n,datetime.datetime(2025,5,4,20,0,tzinfo=datetime.timezone.utc))
   out.append(dict(driver_number=n,lap_number=int(v['number']),date_start=start.isoformat(),lap_duration=round(d,3),st_speed=None,is_pit_out_lap=False,duration_sector_1=None,duration_sector_2=None,duration_sector_3=None))
   t[n]=start+datetime.timedelta(seconds=d)
assert len(out)==int(get(0)['total'])
Path('data/times10033.json').write_text(json.dumps(out))

