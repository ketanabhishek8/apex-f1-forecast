const P=DATA.params,compounds=Object.keys(P.fade)
const num=x=>x.toLocaleString('en-US')
function plans(car,loss,wear,cap){
 const z=car.z,now=car.nm,left=R.total-now,used=new Set(car.laps.slice(0,car.j).map(a=>a[3]))
 const mixed=used.has('WET')||used.has('INTERMEDIATE')
 const minSets=R.location==='Monaco'&&R.year===2025?3:1
 const candidates=[]
 function add(parts){
  const sequence=[...used,...parts.map(a=>a[0])]
  if(!mixed&&(new Set(sequence.filter(x=>compounds.includes(x))).size<2||!sequence.some(a=>a==='HARD'||a==='MEDIUM')))return
  if(z[5]+parts.length<minSets)return
  let cost=0,fade=[0,0,0]
  for(const [index,[cp,n,age]] of parts.entries()){
   if(age+n>cap)return
   cost+=n*P.offset[cp];fade[compounds.indexOf(cp)]+=(index===0?z[15]:P.fade[cp])*(n*age+n*(n+1)/2)
  }
  const count=parts.length-1
  candidates.push({parts,count,cost,fade,total:cost+count*loss+wear*fade.reduce((a,b)=>a+b,0),lap:count?now+parts[0][1]:null})
 }
 add([[z[3],left,z[4]]])
 for(let i=1;i<left&&i+z[4]<=cap;i++){
  const current=[z[3],i,z[4]]
  for(let a of compounds){
   add([current,[a,left-i,0]])
   for(let j=1;j<left-i&&j<=cap;j++)for(let b of compounds)add([current,[a,j,0],[b,left-i-j,0]])
  }
 }
 return candidates.sort((a,b)=>a.total-b.total)
}
function compare(a,b,loss,wear){
 // Both plans face the same random conditions. These are stress tests, not fitted distributions.
 let seed=74391
 function draw(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}
 let out=[]
 for(let i=0;i<1500;i++){
  let delta=b.cost-a.cost+(b.count-a.count)*(loss+4*draw()-2)
  for(let j=0;j<3;j++)delta+=(b.fade[j]-a.fade[j])*wear*(.7+.6*draw())
  out.push(delta)
 }
 out.sort((x,y)=>x-y)
 return [out[150],out[1349],out.filter(v=>v>0).length/out.length]
}
function stopChart(byLap,top,compare){
 const choices=[...byLap.values()].filter(p=>p.lap).sort((a,b)=>a.lap-b.lap)
 if(choices.length<3)return ''
 const height=Math.max(...choices.map(p=>p.total-top.total),.01)
 const label=p=>'Lap '+p.lap+' · '+signed(p.total-top.total)+' s'
 return `<div class="pitcurve"><div class="ph"><h3>Time lost by pit lap</h3><output id="readstop">${label(compare?.lap?compare:choices[0])}</output></div>
 <div class="stopbars" aria-label="Select an alternative first stop">${choices.map(p=>`<button class="${p===top?'fastest':p===compare?'comparing':''}" data-stop="${p.lap}" aria-label="${label(p)}" aria-pressed="${p===compare}" title="${label(p)}" style="--bar:${100*(p.total-top.total)/height}%"><i></i></button>`).join('')}</div>
 <div class="axis"><span>L${choices[0].lap}</span><span>Choose a bar to compare</span><span>L${choices.at(-1).lap}</span></div></div>`
}
function strategy(){
 const lastInput=document.activeElement?.id
 let c=focus,z=c.z,now=c.nm,left=R.total-now,prior=P.pit[R.location],loss=opts.loss??prior?.[0]??P.fallback,wear=opts.wear??1
 let cap=R.location==='Lusail'?(R.year===2025?25:27):Infinity
 let blocked=done||!z||c.stopped||left<1?'Choose a running driver before the finish.':!compounds.includes(z[3])?'The lab needs a known dry tyre. Move to a dry stint or choose another driver.':''
 const options=all.map(v=>`<option value="${v.id}" ${v.id===c.id?'selected':''}>${v.name}</option>`).join('')
 let choices=blocked?[]:plans(c,loss,wear,cap)
 const top=choices[0],lab=$('#strategy')
 let input=`<div class="panel sim"><div class="ph"><h2>Strategy inputs</h2><button id="defaults">Reset</button></div>
 <div class="sDriver" style="--team:${c.color}"><div class="sPhoto">${portrait(c)}</div><div><label for="driverpick">Select driver</label><select id="driverpick">${options}</select><div class="constructor">${badge(c)}${c.team}</div></div></div>
 <div class="split">Current stint<b>${z?tyre(z[3])+' &nbsp; '+z[4]+(z[4]===1?' lap':' laps'):'—'}</b></div>
 <div class="split">Distance to go<b>${left} laps</b></div>
 <label>Pit loss per stop (seconds)<input id="loss" type="number" min="5" max="60" step=".01" value="${loss}"></label>
 <p>${prior?'Circuit median from '+prior[1]+' historical stops.':'No training sample here. Using the pooled median.'}</p>
 <label>Tyre degradation<select id="wear">${[.5,.75,1,1.25,1.5,2,3].map(v=>`<option value="${v}" ${wear===v?'selected':''}>${v}× ${v===1?' · Historical estimate':''}</option>`).join('')}</select></label>
 <div class="fades">${compounds.map(v=>tyre(v)+' '+(P.fade[v]*wear).toFixed(3)).join(' &nbsp; ')}</div><p>Fresh-set wear per lap. ${z&&compounds.includes(z[3])?'Current stint estimate '+(wear*z[15]).toFixed(3)+' s per lap.':''}</p>
 <p>${cap<100?'Qatar set limit · '+cap+' laps. ':''}${R.location==='Monaco'&&R.year===2025?'Monaco 2025 · three sets. ':''}Two dry compounds unless wet tyres have been used. Assumes fresh sets are available.</p></div>`
 let view=`<h2>Strategy unavailable</h2><p class="copy">${blocked||'No plan satisfies these rules with up to two more stops. Try an earlier lap.'}</p>`
 if(top){
  let byLap=new Map()
  for(const p of choices)if(!byLap.has(p.lap))byLap.set(p.lap,p)
  let challenger=byLap.get(opts.lap)
  if(!challenger||challenger===top)challenger=[...byLap.values()].find(v=>v.count!==top.count)||choices.find(v=>v.lap!==top.lap)||choices[1]
  let alt=challenger&&compare(top,challenger,loss,wear)
  let pick=top.lap?'Box on lap '+top.lap:'Stay out to the finish'
  let close=choices.filter(v=>v.total-top.total<=1&&v.lap&&v.count===top.count).map(v=>v.lap)
  function plan(p,label){
   let start=now
   return `<div class="plan"><div class="ph"><h3>${label} · ${p.count} stop${p.count===1?'':'s'}</h3><b>${p===top?'Reference':signed(p.total-top.total)+' s'}</b></div><div class="stints">${p.parts.map(([cp,n])=>`<div class="${cp}" style="flex:${n}" title="${cp} · ${n} laps">${cp[0]} ${n}</div>`).join('')}</div>
   <div class="planline">${p.parts.map(([cp,n],i)=>{let at=start;start+=n;return (i?'Box L'+at+' → ':'')+cp.toLowerCase()+' · '+n+' laps'}).join(' &nbsp; / &nbsp; ')}</div></div>`
  }
  let ordered=[...byLap.keys()].filter(v=>byLap.get(v)!==top).sort((a,b)=>(a??100)-(b??100))
  let worse=choices.filter(v=>v.lap!==top.lap&&v.total-top.total<=1).length>0
  let rejoin=1+active.filter(v=>v!==c&&v.elapsed<c.elapsed+loss).length
  view=`<div class="ph"><h2 class="big">${pick}</h2><span class="mini">${c.code} · L${now} · ${num(choices.length)} plans</span></div><p class="copy">${worse?'Several timings are within 1 s. ':''}${close.length>1?'First stops within 1 s span L'+Math.min(...close)+'–'+Math.max(...close)+' for this stop count. ':''}If you pitted at current gaps, you’d rejoin around P${rejoin}.</p>
  ${stopChart(byLap,top,challenger)}
  ${plan(top,'Lowest model time')}
  ${challenger?`<div class="ph"><h2>Compare with</h2>${ordered.length?`<select id="compare" aria-label="Alternative first stop">${ordered.map(v=>`<option value="${v??0}" ${v===challenger.lap?'selected':''}>${v?'Box on lap '+v:'Stay out'}</option>`).join('')}</select>`:''}</div>${plan(challenger,'Alternative')}
  <div class="readout"><b>${pc(alt[2])} of 1,500 trials favour the reference.</b> The middle 80% of time savings span ${signed(alt[0])} to ${signed(alt[1])} s. ${alt[0]<=0&&alt[1]>=0?'Either plan could be quicker.':''}</div>`:''}
  <details><summary>Simulation assumptions</summary><p class="copy">Dry, clear track to the flag. The comparison varies wear by ±30% per compound and pit loss by ±2 s. These are sensitivity tests. Traffic, warm-up, energy tactics and safety cars can change the result.</p></details>
  <button class="textbtn" data-tab="metrics">Check the five-lap benchmark ${icon('arrow')}</button>`
 }
 lab.innerHTML=input+'<div class="panel sim result">'+view+'</div>'
 if(lastInput)document.getElementById(lastInput)?.focus({preventScroll:true})
 const read=$('#readstop'),initial=read?.textContent
 for(const b of $$('.stopbars button')){
  b.onfocus=b.onpointerenter=()=>read.textContent=b.title
  b.onblur=b.onpointerleave=()=>read.textContent=initial
  if(b.classList.contains('fastest')){b.title+=' · Reference';b.setAttribute('aria-disabled','true');continue}
  b.onclick=()=>{opts.lap=+b.dataset.stop;strategy();$('.stopbars [data-stop="'+b.dataset.stop+'"]')?.focus({preventScroll:true})}
 }
 $('#driverpick').onchange=e=>choose(+e.target.value)
 $('#defaults').onclick=()=>{opts={};strategy()}
 $('#wear').onchange=e=>{opts.wear=+e.target.value;strategy()}
 $('#loss').onchange=e=>{
  let f=e.target
  if(!f.value||!f.checkValidity()){f.required=true;f.reportValidity();return}
  opts.loss=+f.value;strategy()
 }
 $('#loss').onkeydown=e=>{if(e.key==='Enter')e.target.blur()}
 if($('#compare'))$('#compare').onchange=e=>{opts.lap=+e.target.value||null;strategy()}
}
