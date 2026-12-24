"""Cache OpenF1 historical timing. Resumable and throttled."""
from pathlib import Path
import json,time,requests
p=Path('data')
p.mkdir(exist_ok=True)
session=requests.Session()
def fetch(kind,k):
 f=p/f'{kind}{k}.json'
 if f.exists():return json.loads(f.read_bytes())
 url='https://api.openf1.org/v1/'+kind+('?' + ('year='+str(k)+'&session_name=Race' if kind=='sessions' else 'session_key='+str(k)))
 for attempt in range(3):
  time.sleep(2.18)
  try:
   resp=session.get(url,timeout=22)
   if resp.ok and resp.json():
    print(kind,k,len(resp.json()),flush=True)
    f.write_bytes(resp.content)
    return resp.json()
   print('HTTP',resp.status_code,url,resp.text[:60],flush=True)
   if resp.status_code in (404,403,401):break
   time.sleep(35 if resp.status_code==429 else 3)
  except Exception as ex:print(str(ex)[:90],flush=True)
circuit_file=p/'circuits.json'
if not circuit_file.exists():
 response=session.get('https://raw.githubusercontent.com/martintxortiz/f1data/main/data/circuits.json',timeout=45)
 response.raise_for_status()
 assert len(response.json()['circuits'])>=26
 circuit_file.write_bytes(response.content)
races={y:fetch('sessions',y) for y in (2023,2024,2025)}
def run(y,n):
 for race in races[y]:
  if race['location']=='Imola' and y==2023:continue
  if n is not None and (race['location'] in ('Monza','Suzuka','Spielberg','Yas Island','Barcelona','Sakhir','Jeddah','Budapest'))!=n:continue
  for name in (['laps','stints','drivers','session_result'] if y==2025 else ['laps','stints']):
   fetch(name,race['session_key'])
for n in (True,False):
 for y in (2025,2024,2023):run(y,n)

