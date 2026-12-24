"""Fetch only the approved artwork and self-hosted fonts. Keep originals unmodified."""
from pathlib import Path
import requests,re,json,concurrent.futures,time
from PIL import Image
d=Path('assets')
d.mkdir(exist_ok=True)
files={}
def get(item):
 k,url=item
 p=d/k
 if not p.exists():
  for i in range(3):
   try:
    r=requests.get(url,timeout=18)
    if r.status_code==404:break
    r.raise_for_status()
    if k.endswith('.webp'):assert r.headers.get('Content-Type','').startswith('image/')
    p.write_bytes(r.content);break
   except Exception as ex:print(k,str(ex)[:105],flush=True);time.sleep(1)
 if not p.exists():print('Missing',k,flush=True);return
 if k.endswith('webp'):
  im=Image.open(p)
  if im.width<30 or im.height<16:print('Check',k,im.size)
 files[k]=url

if __name__=='__main__':
 tab=json.loads(Path('work/scored.json').read_text())['races']
 codes='COL fracol01 DOO jacdoo01 GAS piegas01 ALO feralo01 STR lanstr01 HAM lewham01 LEC chalec01 BEA olibea01 OCO estoco01 BOR gabbor01 HUL nichul01 NOR lannor01 PIA oscpia01 ANT andant01 RUS georus01 HAD isahad01 LAW lialaw01 TSU yuktsu01 VER maxver01 ALB alealb01 SAI carsai01 BOT valbot01 PER serper01 CAM rafcam01 HIR ryohir01 LIN arvlin01'.split()
 ids=dict(zip(codes[::2],codes[1::2]))
 items={}
 for race in tab:
  y=race['year']
  for c in race['cars']:
   team=c['team'].lower().replace(' ','')
   cd=c['code']
   pre=f'https://media.formula1.com/image/upload/c_fit,w_'
   base=f'/q_auto/v1740000001/common/f1/{y}/{team}/'
   items[f'{y}-{team}.webp']=pre+'192'+base+f'{y}{team}logo.webp'
   items[f'{y}-{team}-{cd}.webp']=pre+'520'+base+f'{ids[cd]}/{y}{team}{ids[cd]}right.webp'
 css=requests.get('https://fonts.googleapis.com/css2?family=Barlow+Condensed:ital,wght@0,600;0,700;1,800&family=Inter:wght@400..900&display=swap',headers={'User-Agent':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'},timeout=20).text
 for group in re.findall(r'/\* latin(?:-ext)? \*/\s*@font-face [^}]+',css):
  key=re.search(r"font-family: '([^']+)'",group)[1].replace(' ','')
  weight=re.search(r'font-weight: (\d+)',group)[1]
  sub='ext' if 'latin-ext' in group else 'latin'
  items[f'{key}{weight}{sub}.woff2']=re.search(r'url\(([^)]+)\)',group)[1]
 for n in ['barlowcondensed','inter']:items[n+'-OFL.txt']=f'https://raw.githubusercontent.com/google/fonts/main/ofl/{n}/OFL.txt'
 with concurrent.futures.ThreadPoolExecutor(4) as pool:
  list(pool.map(get,items.items()))
 (d/'sources.json').write_text(json.dumps(files,sort_keys=True,indent=2))
 print(len(files),'assets')
