'use strict'
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)]
const {stats,races}=DATA
const icons={moon:'M20.5 14A9 9 0 0 1 10 3.5 9 9 0 1 0 20.5 14Z',sun:'M16 12A4 4 0 1 1 8 12A4 4 0 1 1 16 12M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.6 1.6m10.8 10.8L19 19M5 19l1.6-1.6M17.4 6.6 19 5',replay:'M3 12a9 9 0 1 0 3-6.7L3 8m0-5v5h5M10 8l6 4-6 4Z',strategy:'M4 5h16M4 12h16M4 19h16M8 3v4M16 10v4M10 17v4',chart:'M3 4v16h18M7 14l4-5 4 3 6-7',plus:'M4 12H20M12 4V20',minus:'M4 12H20',timer:'M9 2h6M12 2v3M18 7l2-2M20 13a8 8 0 1 1-16 0 8 8 0 1 1 16 0M12 9v5l3 1',close:'M5 5l14 14m0-14L5 19',download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',play:'M6 3L21 12L6 21Z',pause:'M5 4H10V20H5ZM14 4H19V20H14Z',prev:'M5 4H7V20H5ZM19 4L8 12L19 20Z',next:'M19 4H17V20H19ZM5 4L16 12L5 20Z',expand:'M3 9V3H9M15 3H21V9M21 15V21H15M9 21H3V15',chev:'M5 9L12 16L19 9',info:'M12 11V17M12 7V7.4M22 12A10 10 0 1 0 2 12A10 10 0 1 0 22 12',arrow:'M4 12H20M14 6L20 12L14 18'}
function icon(id){return `<i class="ic" aria-hidden="true"><svg viewBox="0 0 24 24" fill="${['play','pause','prev','next'].includes(id)?'currentColor':'none'}" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[id]}"/></svg></i>`}
$$('[data-icon]').forEach(el=>el.innerHTML=icon(el.dataset.icon))
const clamp=(x,a,b)=>Math.max(a,Math.min(x,b)),pad=x=>String(x).padStart(2,'0')
const clock=x=>[Math.floor(x/3600),Math.floor(x/60)%60,Math.floor(x)%60].map(pad).join(':')
const pace=x=>x==null||!Number.isFinite(x)?'—':Math.floor(Math.round(x*1000)/60000)+':'+(Math.round(x*1000)%60000/1000).toFixed(3).padStart(6,'0')
const pc=x=>x==null?'—':x>0&&x<.0005?'<0.1%':(100*x).toFixed(1)+'%'
const signed=v=>(v<0?'−':'+')+Math.abs(v).toFixed(3)
const med=a=>{a=[...a].sort((a,b)=>a-b);return (a[Math.floor(a.length/2)]+a[Math.floor((a.length-1)/2)])/2}
const avg=a=>a.reduce((s,v)=>s+v,0)/a.length
const tyre=t=>t?`<span class="tyre ${t}" title="${t}">${t[0]}</span>`:'—'
let showAero=false
let R,T,L,cut,finish,done,snap,all,active,sel,focus,tab='race',playing=false,speed=15,lastTick=0,lastPaint='',zoom=1,pan=[0,0],turns=true,geometry,opts={}
const end=z=>z[1]+z[2]
function pickRace(id){
 pause();R=races.find(r=>r.id===id)||races[0];sel=R.cars.filter(c=>c.laps.length).sort((a,b)=>end(a.laps[0])-end(b.laps[0]))[0].id
 finish=Math.max(...R.cars.flatMap(c=>c.laps.map(end)))
 cut=[0,...R.snaps.map(s=>s[1]),finish]
 $('#event').textContent=R.event_name;tip.hidden=true
 $('#flag').innerHTML=trackIcon(R)
 $('#eventyear').textContent=R.year
 $('#drivers').scrollTop=0
 $('#drivers').style.setProperty('--count',R.cars.length)
 $('#location').textContent=R.location
 $('#location').title=R.location+' · '+R.circuit_name
 $('#location').classList.toggle('long',R.location.length>12)
 $('#details').innerHTML=['Round '+pad(R.round),(R.official_length_m/1000).toFixed(3)+' km',R.corners.length+' turns'].join('<span> / </span>')
 $('#scrub').max=$('#jump').max=R.total
 $('#total').textContent='/ '+R.total
 $('#ticks').innerHTML=[1,...Array.from({length:Math.floor((R.total-5)/10)},(_,i)=>10*(i+1)),R.total].map(i=>`<span style="left:${100*(i-1)/(R.total-1)}%">${i}</span>`).join('')
 zoom=1;pan=[0,0];opts={};showAero=false
 $('#aero').hidden=!R.zones.length
 $('#aero').textContent=R.year===2026?'Straight Mode':'DRS'
 $('#aero').classList.remove('on')
 jump(Math.floor(R.total*.31)); if(tab==='race')makeMap();if(tab==='metrics')accuracy(R.year)
}
function jump(l){
 let n=clamp(Number(l)||1,1,R.total),i=Math.floor(n)
 T=cut[i]+(i<R.total?(n-i)*(cut[i+1]-cut[i]):0);paint(true)
}
function read(c){
 let j=c.laps.findIndex(z=>end(z)>T+.00001);if(j<0)j=c.laps.length
 const z=c.laps[j-1],next=c.laps[j]
 const nm=z?z[0]:0
 const stopped=done?!!c.status:T>(z?end(z):0)+Math.max(170,2.1*(med(c.laps.slice(Math.max(0,j-5),j).map(x=>x[2]))||90))
 return {...c,j,z,next,nm,stopped}
}
function sample(){
 L=1;while(L<R.total&&T>=cut[L+1])L++
 done=L===R.total;snap=done?null:R.snaps[L-1]
 all=R.cars.map(read)
 active=all.filter(c=>c.z&&!c.stopped)
 let typical=med(active.map(c=>c.z[2]))||90
 for(let c of all)c.elapsed=c.z?end(c.z)+(L-c.nm)*typical:1e8
 all.sort((a,b)=>done?(a.pos||99)-(b.pos||99)||b.nm-a.nm:Number(a.stopped)-Number(b.stopped)||a.elapsed-b.elapsed)
 all.forEach((c,i)=>{c.rank=done?c.pos:i+1;c.w=done?+(c.id===R.winner):snap[2][c.id]||0})
 active=all.filter(c=>c.z&&!c.stopped);focus=all.find(c=>c.id===sel)||all[0]
}
function gap(c,ref){
 if(done&&c.status)return c.status
 if(!c.z)return c.status==='DNS'?'DNS':'—'
 if(c.stopped)return 'OUT'
 if(!ref||ref===c)return 'Leader'
 if(done&&ref===all[0])return typeof c.gap==='number'?'+'+c.gap.toFixed(3):c.gap||'—'
 const common=Math.min(ref.nm,c.nm)
 const a=c.laps[common-1],b=ref.laps[common-1]
 if(!a||!b)return '—'
 if(ref.nm-c.nm>=2)return '+'+(ref.nm-c.nm-1)+'L'
 return signed(end(a)-end(b))
}
function tower(){
 const column=$('#column')
 const id=document.activeElement?.closest('.drow')?.dataset.car
 $('#colname').textContent=column.value
 $('#drivers').innerHTML=all.map((c,i)=>{
 let m=[gap(c,all[0]),gap(c,all[i-1]),pace(c.z?.[2]),!done&&!c.stopped?pace(c.z?.[11]):'—',pc(c.w),done?(c.pos?'P'+c.pos:c.status||'—'):R.sim[L-1][1][c.id]?'P'+R.sim[L-1][1][c.id][0]:'—'][column.selectedIndex]
 return `<button data-car="${c.id}" aria-pressed="${sel===c.id}" class="grid drow ${sel===c.id?'selected':''}" style="--team:${c.color}" title="${c.name} · ${c.team}"><span class="rank">${c.stopped||!c.z?'–':c.rank||'–'}</span><span class="name">${badge(c)}${c.code}</span><span class="compound">${tyre(c.z?.[3])}<small>${c.z?c.z[4]:'–'}</small></span><span class="val">${m}</span></button>`
 }).join('')
 if(id)$('#drivers [data-car="'+id+'"]')?.focus({preventScroll:true})
}
function detail(){
 const c=focus,z=c.z,prev=c.laps[c.j-2],next=z&&!done&&!c.stopped&&c.nm<R.total
 const out=done?c.status||('P'+c.pos):c.stopped?'OUT':z?'P'+c.rank:'No time'
 const hero=$('#driver'),key=document.activeElement?.id,activeWin=document.activeElement?.closest('.wrow')?.dataset.car,cta=document.activeElement?.matches('.cta')
 hero.style.setProperty('--team',c.color)
 const name=c.name.split(' '),first=name.shift(),last=name.join(' ')
 
 hero.innerHTML=`<div class="identity">
 <div class="photo"><span aria-hidden="true">${c.id}</span>${portrait(c)}</div>
 <div class="profile"><button id="pickDriver" aria-label="Change driver, ${c.name}" title="Change driver">
 <span><span class="first">${first}</span><strong class="${last.length>=10?'long':''}">${last}</strong></span>${icon('chev')}</button>
 <div class="constructor">${badge(c)}<span>${c.team}</span><b class="carno">${c.id}</b></div>
 <div class="tags"><b>${out}</b>${tyre(z?.[3])}<span>${z?z[4]+' lap'+(z[4]===1?'':'s'):'—'}</span><span>${z?z[5]+' stop'+(z[5]===1?'':'s'):'—'}</span></div>
 <button class="cta" data-tab="strategy">Simulate strategy ${icon('arrow')}</button></div></div>
 <div class="timing">
 <div class="forecastlabel">${next?'Lap '+(c.nm+1)+' forecast':done?'Final classification':'Timing status'}</div>
 <strong>${next?pace(z[11]):out}</strong>
 <div class="range">${next?'80% range &nbsp; '+pace(z[12])+' – '+pace(z[13]):done?'Official result':'No active lap forecast'}</div>
 <div class="split">Last lap ${z?'· L'+z[0]:''}<b>${pace(z?.[2])}</b></div>
 <div class="split" title="Prediction minus actual time">Forecast error<b>${prev&&z?signed(prev[11]-z[2])+' s':'—'}</b></div>
 <div class="split"><button class="winlink" data-graph="prob">Win probability ${icon('arrow')}</button><b>${pc(c.w)}</b></div>
 </div>`
 $('#pickDriver').onclick=()=>popup('Choose driver','<div class="rounds">'+all.map(d=>`<button data-car="${d.id}" class="${sel===d.id?'on':''}" style="--team:${d.color}"><span class="name">${badge(d)}${d.code}</span>${d.name}</button>`).join('')+'</div>')
 const list=(done?all:[...all].sort((a,b)=>b.w-a.w)).slice(0,5)
 $('#prob').innerHTML=`<div class="ph"><h2>${done?'Race result':'Win probability'}</h2><span class="mini">${done?'Final':'Lap '+L}</span></div><div id="bars">${list.map((a,i)=>`<button class="wrow" data-car="${a.id}" style="--team:${a.color}">${badge(a)}<b>${a.code}</b><i><u style="transform:scaleX(${done?1:a.w})"></u></i><span>${done?'P'+a.pos:pc(a.w)}</span></button>`).join('')}</div>`
 finishView(c);if(key==='pickDriver')$('#pickDriver').focus({preventScroll:true})
 if(cta)$('.cta').focus({preventScroll:true})
 if(activeWin)$('#bars [data-car="'+activeWin+'"]')?.focus({preventScroll:true})
}
function paint(force=false){
 sample()
 $('#time').textContent=clock(T)
 $('[data-step="-1"]').disabled=L===1
 $('[data-step="1"]').disabled=done
 if(document.activeElement!==$('#jump'))$('#jump').value=L
 $('#scrub').value=done?L:L+(T-cut[L])/(cut[L+1]-cut[L])
 $('#seek').style.setProperty('--pos',100*($('#scrub').value-1)/(R.total-1)+'%')
 $('#scrub').setAttribute('aria-valuetext','Lap '+L+' of '+R.total)
 const signature=[R.id,L,sel,...all.map(c=>c.id+':'+c.j+':'+c.stopped)].join('|')
 if(force||lastPaint!==signature){
  lastPaint=signature
  if(tab==='race'){tower();detail();plot()}
  if(tab==='strategy')strategy()
 }
 if(tab==='race')moveCars()
}
function pause(){playing=false;$('#play').innerHTML=icon('play');$('#play').setAttribute('aria-label','Play replay')}
function toggle(){
 if(tab!=='race')return
 if(playing)return pause()
 if(done)jump(1)
 playing=true;$('#play').innerHTML=icon('pause');$('#play').setAttribute('aria-label','Pause replay')
 lastTick=performance.now();requestAnimationFrame(frame)
}
function frame(now){
 if(!playing)return
 T=Math.min(finish,T+Math.min(.1,(now-lastTick)/1000)*speed);lastTick=now
 paint();if(done)pause();else requestAnimationFrame(frame)
}
function choose(id){
 sel=id;opts={};paint(true)
 const n=$('.drow.selected'),d=$('#drivers')
 if(tab==='race'&&n&&(n.offsetTop-d.scrollTop<0||n.getBoundingClientRect().bottom>d.getBoundingClientRect().bottom||n.getBoundingClientRect().top<d.getBoundingClientRect().top))d.scrollTop+=n.getBoundingClientRect().top-d.getBoundingClientRect().top-d.clientHeight/2
}
function changeTab(t){
 pause();tab=t
 if(t==='race')$('.circuit').append($('#transport'))
 else $('#shell').append($('#transport'))
 document.body.dataset.view=t;window.scrollTo(0,0);$('.circuit').classList.remove('full');$('#expand').innerHTML=icon('expand');$('#tip').hidden=true
 $$('.page').forEach(p=>p.hidden=p.id!==tab);$$('nav button').forEach(b=>{let on=b.dataset.tab===t;b.classList.toggle('on',on);if(on)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')})
 $('#meeting').hidden=t==='metrics';$('#transport').hidden=t==='metrics';$('#play').disabled=t!=='race';$('#speed').disabled=t!=='race'
 if(t==='metrics')accuracy(R.year);else {paint(true);if(t==='race')makeMap()}
}
function popup(title,inner){
 pause();const box=$('dialog')
 box.innerHTML=`<div class="rtitle"><h2 id="modalTitle">${title}</h2><button class="boxbtn" id="close" aria-label="Close">${icon('close')}</button></div>${inner}`
 box.showModal();box.scrollTop=0;box.onclick=e=>{if(e.target===box){const r=box.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)box.close()}};$('#close').onclick=()=>box.close()
}
function calendar(y=R.year){
 const box=$('dialog')
 const items=[y].map(y=>'<div class="rounds">'+races.filter(r=>r.year===y).map(r=>`<button data-race="${r.id}" class="${r===R?'on':''}"><small>${pad(r.round)}</small><span class="trackIcon">${trackIcon(r)}</span>${r.event_name.replace(' Grand Prix','')}</button>`).join('')+'</div>').join('')
 const picker=`<div class="seasons">${[2026,2025].map(n=>`<button aria-pressed="${y===n}" data-season="${n}">${n}</button>`).join('')}</div>`+items
 if(box.open)$('#calendar').innerHTML=picker
 else popup('Select a Grand Prix','<div id="calendar">'+picker+'</div>')
 box.scrollTop=0
}
$('#gpbtn').onclick=()=>calendar()
document.addEventListener('click',e=>{
 let b=e.target.closest('button');if(!b)return
 const a=b.dataset
 if(a.graph){
  const isPace=a.graph==='pace'
  $('#pace').hidden=!isPace;$('#prob').hidden=a.graph!=='prob';$('#finish').hidden=a.graph!=='finish';$('#window').hidden=!isPace
  $$('.chartbar button').forEach(v=>v.setAttribute('aria-pressed',v.dataset.graph===a.graph))
  if(isPace)plot()
  if(b.classList.contains('winlink')&&innerWidth<800)$('.analysis').scrollIntoView({block:'center'})
 }
 if(a.season){calendar(+a.season);$('.seasons [aria-pressed="true"]').focus()}
 if(a.tab)changeTab(a.tab)
 if(a.step){pause();jump(L+Number(a.step))}
 if(a.car){
  const fromDialog=$('dialog').open, fromTower=b.classList.contains('drow')
  if(fromDialog)$('dialog').close()
  choose(+a.car)
  if(fromDialog)$('#pickDriver').focus({preventScroll:true})
  if(fromTower&&innerWidth<=940)$('#desk').scrollIntoView({block:'start'})
 }
 if(a.race){window.scrollTo(0,0);$('dialog').close();if(tab==='metrics'&&b.closest('#metrics'))changeTab('race');pickRace(+a.race)}
})
$('#column').onchange=tower
$('#play').onclick=toggle
$('#speed').onchange=e=>speed=parseInt(e.target.value)
$('#scrub').onkeydown=e=>{
 const changes={ArrowLeft:-1,ArrowRight:1,ArrowUp:1,ArrowDown:-1,PageUp:5,PageDown:-5}
 if(changes[e.key]){e.preventDefault();pause();jump(L+changes[e.key])}
}
$('#jump').onkeydown=e=>{if(e.key==='Enter')e.target.blur()}
$('#scrub').oninput=e=>{pause();jump(+e.target.value)}
$('#jump').onchange=e=>{pause();jump(+e.target.value);e.target.value=L;e.target.blur()}
document.addEventListener('keydown',e=>{
 if($('dialog').open)return
 if(e.key==='Escape')tip.hidden=true
 if(e.key==='Escape'&&$('.circuit').classList.contains('full'))$('#expand').click()
 if(tab==='metrics'||e.target.matches('input,select')||e.ctrlKey||e.metaKey||e.altKey)return
 if(e.code==='Space'&&tab==='race'&&!e.target.matches('button')){e.preventDefault();toggle()}
 if(['ArrowRight','ArrowLeft'].includes(e.key)){e.preventDefault();pause();jump(L+(e.key==='ArrowRight'?1:-1))}
})

