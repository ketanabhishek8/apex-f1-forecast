function setTheme(night){
 const button=$('#theme')
 document.documentElement.dataset.theme=night?'dark':'light'
 document.querySelector('meta[name="theme-color"]').content=night?'#11161c':'#ffffff'
 button.innerHTML=icon(night?'sun':'moon')
 button.title=night?'Switch to light mode':'Switch to dark mode'
 button.setAttribute('aria-pressed',night)
 if(R&&tab==='race'){makeMap();plot()}
}
let preference
try{preference=localStorage.getItem('apex.theme')}catch{}
const systemTheme=matchMedia('(prefers-color-scheme: dark)')
setTheme(preference?preference==='dark':systemTheme.matches)
systemTheme.addEventListener('change',e=>{if(!preference)setTheme(e.matches)})
$('#theme').onclick=()=>{
 preference=document.documentElement.dataset.theme==='dark'?'light':'dark'
 setTheme(preference==='dark')
 try{localStorage.setItem('apex.theme',preference)}catch{}
}
function finishView(c){
 const box=$('#finish'),sim=R.sim[L-1],row=sim?.[1][c.id]
 if(!row||done){
  box.innerHTML=`<p class="copy">${done?'Classified result · '+(c.pos?'P'+c.pos:c.status||'Unclassified'):'No active forecast for '+c.code+' at this snapshot.'}</p>`
  return
 }
 const [order,hazard,counts]=row, n=DATA.trials
 const podium=counts.slice(0,3).reduce((s,v)=>s+v,0)/n
 const high=Math.max(...counts)
 const title=i=>'P'+(i+1)+' · '+pc(counts[i]/n)
 box.style.setProperty('--team',c.color)
 box.innerHTML=`<div class="finishLine"><b>${c.code} · P${order}</b><span>Podium <strong>${pc(podium)}</strong></span><button id="fieldView">Full order ${icon('arrow')}</button></div>
 <div class="distribution" aria-label="Simulated finish counts for ${c.code}">${counts.map((v,i)=>`<span title="${title(i)}" aria-label="${title(i)}"><i style="height:${100*v/high}%"></i><small>${i===0||i===counts.length-1||(i+1)%5===0?'P'+(i+1):''}</small></span>`).join('')}</div>
 <div class="hazards" title="Estimated event risk before the next snapshot"><span>Next lap</span><span>SC / VSC <b>${pc(sim[0])}</b></span><span>Retirement <b>${pc(hazard)}</b></span></div>`
 $('#fieldView').onclick=()=>{
  const list=all.filter(a=>sim[1][a.id]).sort((a,b)=>sim[1][a.id][0]-sim[1][b.id][0])
  popup('Projected finish · Lap '+L,`<p class="copy">Ordered by mean finish in ${num(n)} simulations among the cars active at this snapshot. SC / VSC risk before the next snapshot is ${pc(sim[0])}. Retirement is also a one-step estimate. Select a driver to inspect their distribution.</p>
   <div class="scroll"><table><thead><tr><th>Driver</th><th>Finish</th><th>Win</th><th>Podium</th><th>Retirement</th></tr></thead><tbody>${list.map(a=>{
    const [place,h,freq]=sim[1][a.id]
    return `<tr><td><button class="name" data-car="${a.id}">${badge(a)}${a.code}</button></td><td>P${place}</td><td>${pc(a.w)}</td><td>${pc(freq.slice(0,3).reduce((s,v)=>s+v,0)/n)}</td><td>${pc(h)}</td></tr>`
   }).join('')}</tbody></table></div>`)
 }
}
