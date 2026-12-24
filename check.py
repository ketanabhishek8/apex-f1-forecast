from pathlib import Path
import base64,subprocess,time,json,urllib.request,websocket,os
wd=Path.cwd()
p=wd/'work'/'chrome'
args=['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','--headless','--no-first-run','--no-default-browser-check','--disable-component-update','--disable-sync','--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND','--user-data-dir='+str(p),'--remote-debugging-port=0','--mute-audio','about:blank']
process=subprocess.Popen(args,stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
try:
 for _ in range(80):
  try:
   port=(p/'DevToolsActivePort').read_text().splitlines()[0]
   pages=json.load(urllib.request.urlopen('http://127.0.0.1:'+port+'/json/list'))
   if pages:break
  except:pass
  time.sleep(.1)
 ws=websocket.create_connection(next(i['webSocketDebuggerUrl'] for i in pages if i['type']=='page'),suppress_origin=True,timeout=24)
 n=0
 def send(m,**kw):
  global n
  n+=1;ws.send(json.dumps(dict(id=n,method=m,params=kw)))
  while True:
   j=json.loads(ws.recv())
   if j.get('method')=='Runtime.exceptionThrown':raise RuntimeError(str(j)[:600])
   if j.get('id')==n:return j.get('result',j)
 def ev(s):
  info=send('Runtime.evaluate',expression=s,returnByValue=True)
  if 'exceptionDetails'in info:raise RuntimeError(str(info)[:400])
  return info['result'].get('value')
 def snap(name):
  time.sleep(.28);(wd/'work'/(name+'.png')).write_bytes(base64.b64decode(send('Page.captureScreenshot',format='png')['data']))
 def size(w,h):send('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=1,mobile=False)

 send('Runtime.enable');send('Page.enable');size(1366,800);send('Page.navigate',url=(wd/'outputs/Apex.html').as_uri());time.sleep(.9);ev("setTheme(false)");snap('start')
 assert ev("""$('#theme').click();document.documentElement.dataset.theme==='dark'&&localStorage.getItem('apex.theme')==='dark'""")
 snap('dark')
 assert ev("getComputedStyle($('.switch button[aria-pressed=true]')).color==='rgb(16, 21, 27)'")
 assert ev("""$('[data-graph=finish]').click();!$('#finish').hidden&&$('.distribution span')&&$('#fieldView')!=null""")
 snap('finish')
 assert ev("$('#fieldView').click();$('dialog').open&&$('dialog tbody').rows.length>10")
 snap('field')
 ev("$('dialog [data-car]').click();changeTab('strategy')");snap('nightplan')
 ev("changeTab('metrics')");snap('nightreport')
 ev("changeTab('race');pickRace(11253)");size(390,844);snap('nightphone')
 ev("$('[data-graph=pace]').click();$('#theme').click();pickRace(11253)");size(1366,800)
 assert ev("document.documentElement.dataset.theme==='light'")
 print(ev("[R.location,L,document.body.scrollWidth,document.body.scrollHeight,all.length, document.querySelector('#bars').clientHeight]"))
 assert ev("document.querySelector('#aero').click();showAero&&document.querySelector('#map').innerHTML.includes('Approx.')")
 ev("document.querySelector('#aero').click();changeTab('strategy')");snap('plan')
 assert ev("let old=document.querySelector('.result').innerText;opts.wear=2;strategy();old!==document.querySelector('.result').innerText")
 assert ev("pickRace(9979);jump(6);plans(focus,20,1,Infinity).every(v=>v.count+focus.z[5]>=2)")
 assert ev("pickRace(11428);jump(5);let possibilities=plans(focus,20,1,27);possibilities.length>0&&possibilities.every(v=>v.parts.every(p=>p[1]+p[2]<=27))")
 ev("pickRace(11253)")
 ev("changeTab('metrics')");snap('score')
 ev("changeTab('race')");size(390,844);snap('mobile')
 size(1512,945);snap('desktop')
 print(ev("races.map(r=>{pickRace(r.id);jump(1);jump(r.total-1);jump(r.total);return [r.id,L,document.querySelector('#markers').childElementCount,document.querySelector('#map').innerHTML.includes('NaN')]}).filter(x=>x[2]<1||x[3])"))
 print(ev("races.map(r=>{pickRace(r.id);changeTab('strategy');let flag=!!document.querySelector('.plan');changeTab('race');return flag}).filter(Boolean).length"))
 ev("pickRace(11369);document.querySelector('#play').click()");time.sleep(.45)
 print(ev("[playing,L,T,cut[L]]"))
 ev("pause();changeTab('metrics');accuracy(2025);document.querySelector('#metrics [data-race]').click()")
 print(ev("[R.id,R.year,tab]"))
 assert ev("pickRace(11253);document.querySelector('#gpbtn').click();document.querySelectorAll('#calendar [data-race]').length===23")
 assert ev("document.querySelector('[data-season=\\\"2025\\\"]').click();document.querySelectorAll('#calendar [data-race]').length===24")
 snap('calendar')
 assert ev("document.querySelector('#calendar [data-race]').click();R.year===2025&&!document.querySelector('dialog').open")
 assert ev("pickRace(11253);document.querySelector('#pickDriver').click();document.querySelector('dialog [data-car]').click();!document.querySelector('dialog').open")
 assert ev("document.querySelector('#sources').click();document.querySelector('#close').click();!document.querySelector('dialog').open")
 assert ev("document.querySelector('#expand').click();document.querySelector('#in').click();document.querySelector('#resetview').click();document.querySelector('#expand').click();zoom===1")
 assert ev("document.querySelector('#chart svg circle').dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:400}));L<16")
 assert ev("jump(16);changeTab('strategy');document.querySelector('.stopbars button[data-stop=\\\"35\\\"]').click();document.querySelector('#compare').value==='35'")
 assert ev("document.querySelector('#return').click();tab==='race'&&L===16")
 for width,height in [(320,680),(390,844),(768,1024),(980,760),(1024,768),(1280,720),(1440,900)]:
  size(width,height)
  changes=ev("""['race','strategy','metrics'].map(t=>{changeTab(t);return [t,document.documentElement.scrollWidth-innerWidth]}).filter(v=>v[1]>0)""")
  ev("changeTab('race');pickRace(11253)")
  print(width,'overflow',changes)
  assert not changes
  assert ev("setTheme(true);var themeFits=['race','strategy','metrics'].every(t=>{changeTab(t);return document.documentElement.scrollWidth<=innerWidth});changeTab('race');setTheme(false);themeFits")
  if width==390:
   ev("changeTab('strategy')");snap('phone-strategy')
   ev("changeTab('metrics')");snap('phone-metrics')
   ev("changeTab('race')")
  if width in [320,768,1024,1280]:snap('screen'+str(width))
 assert ev("races.every(r=>{pickRace(r.id);return !document.querySelector('#map').innerHTML.includes('NaN')})")
 assert ev("pickRace(11253);document.querySelector('[data-mode=\"sectors\"]').click();mode==='sectors'&&!document.querySelector('.legend').hidden")
 snap('sectors')
 assert ev("""document.querySelector('[data-turn]').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,clientX:300,clientY:260}));!tip.hidden&&tip.textContent.includes('Reference speed')&&tip.textContent.includes('Sector')""")
 ev("tip.hidden=true")
 assert ev("document.querySelector('[data-mode=\"model\"]').click();document.querySelector('[data-graph=\"prob\"]').click();document.querySelector('#bars').clientHeight>0")
 ev("choose(16);jump(24)")
 snap('ferrari')
 ev("document.querySelector('[data-graph=\"pace\"]').click();pickRace(9912);choose(1)")
 snap('monza')
 assert ev("document.querySelector('#chart').clientWidth>0&&document.querySelector('.portrait').naturalWidth>0")
 print('Checking all images')
 ev("var images=Object.keys(ART).map(k=>{let i=new Image();i.src=art(k);return i});void 0")
 time.sleep(.6)
 assert ev("images.every(i=>i.complete&&i.naturalWidth>0)")
 print('Checks for all driver names')
 for width in (320,390,960,1024,1366):
  size(width,800)
  issues=ev('''(()=>{let bad=[];for(let id of [11253,9693,11369,11334]){pickRace(id);if($('.place').getBoundingClientRect().right>$('.tools').getBoundingClientRect().left)bad.push(['overlap',R.location]);for(let c of R.cars){choose(c.id);for(let q of ['.identity','#pickDriver','.timing','.tags','.place','.chartbar']){let el=document.querySelector(q);if(el.scrollWidth>el.clientWidth+2||el.scrollHeight>el.clientHeight+3)bad.push([q,c.code,el.scrollWidth-el.clientWidth,el.scrollHeight-el.clientHeight])}}}return bad})()''')
  print(width, 'clipped', len(issues), issues[:4])
  assert not issues
 print('UI tests passed')
finally:
 process.terminate()
 try:process.wait(timeout=2)
 except:process.kill()
