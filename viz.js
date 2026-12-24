const map=$('#map'),tip=$('#tip')
const line=pts=>pts.map((p,i)=>(i?'L':'M')+p.map(v=>v.toFixed(2)).join(',')).join(' ')
function lerp(a,b,t){return a+(b-a)*t}
function interp(A,B,x){
 let i=1,j=A.length-1
 while(i<j){const h=(i+j)>>1;if(A[h]<x)i=h+1;else j=h}
 return lerp(B[i-1],B[i],clamp((x-A[i-1])/Math.max(.000001,A[i]-A[i-1]),0,1))
}
let mode='model'
$$('[data-mode]').forEach(b=>b.onclick=()=>{
 mode=b.dataset.mode
 $$('.legend').forEach(n=>n.hidden=mode!=='sectors')
 $('#mapcaption').textContent=mode==='model'?'Illustrative terrain · Interpolated cars':'Interpolated cars'
 $$('[data-mode]').forEach(a=>a.setAttribute('aria-pressed',a===b))
 makeMap()
})
function makeMap(){
 const w=map.clientWidth,h=map.clientHeight
 if(!w||!h||tab!=='race')return
 const phone=w<=660,margin=phone?46:69,top=phone?106:97,btm=phone?79:72
 const available=h-top-btm
 if(available<72)return
 const t=R.track,dist=t.distance_m,X=t.x,Y=t.y,N=X.length
 let best=0,proj
 // Fit with one uniform scale. Preserve handedness and choose a rotation to fill the viewport.
 for(let a=-89;a<=90;a+=2){
  const q=a*Math.PI/180,cos=Math.cos(q),sin=Math.sin(q)
  let xx=X.map((v,i)=>v*cos-Y[i]*sin), yy=Y.map((v,i)=>-v*cos-X[i]*sin)
  const dx=Math.max(...xx)-Math.min(...xx),dy=Math.max(...yy)-Math.min(...yy)
  let scale=Math.min((w-margin*2-(phone?12:42))/dx,available/dy)
  if(scale>best){best=scale;proj={xx,yy,scale}}
 }
 if(!proj)return
 const {xx,yy}=proj,S=proj.scale*zoom
 const normalize=(a,dim,d,offset=0)=>{const mid=(Math.max(...a)+Math.min(...a))/2;return a.map(v=>(v-mid)*S+dim/2+d+offset)}
 const xs=normalize(xx,w,pan[0],phone?-6:-14),ys=normalize(yy,h,pan[1],(top-btm)*.5)
 let pts=xs.map((x,i)=>[x,ys[i]]),total=R.lap_length_m,secs=[0,...R.sector_boundaries_m,total]
 const point=d=>[interp(dist,xs,d),interp(dist,ys,d)]
 const u=[0];for(let i=1;i<N;i++)u.push(u[i-1]+Math.max(0,dist[i]-dist[i-1])/Math.max(12,(t.speed_kph[i]+t.speed_kph[i-1])/7.2))
 const offsets=secs.map(s=>interp(dist,u,s))
 renderGround(w,h,pts,point,total,R,S*10,zoom,mode)
 const route=line(pts)+'Z'
 let content=`<defs><filter id="halo"><feGaussianBlur stdDeviation="5"/></filter><pattern id="checks" patternUnits="userSpaceOnUse" width="8" height="8"><rect width="8" height="8" fill="#fff"/><path d="M0 0H4V4H0ZM4 4H8V8H4Z" fill="#050709"/></pattern></defs>`
 if(mode==='sectors'){content+=`<path d="${route}" stroke="#020409" stroke-width="18" stroke-linejoin="round"/><path d="${route}" stroke="#43444a" stroke-width="15" stroke-linejoin="round"/><path d="${route}" stroke="#1c1b20" stroke-width="13" stroke-linejoin="round"/>`
 for(let j=0;j<3;j++){
  const s=[point(secs[j]),...pts.filter((a,k)=>dist[k]>secs[j]&&dist[k]<secs[j+1]),point(secs[j+1])]
  if(j===2)s.push(pts[0])
  const color=['#fa4941','#21a7f5','#ab68ec'][j]
  content+=`<path d="${line(s)}" stroke="${color}" stroke-width="10" filter="url(#halo)" opacity=".12"/><path d="${line(s)}" stroke="${color}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"/>`
 }
 }
 if(showAero)for(let z of R.zones){
  let start=z.start_m,end=z.end_m
  for(let [a,b] of (end<start?[[start,total],[0,end]]:[[start,end]])){
   const strip=[point(a),...pts.filter((p,i)=>dist[i]>a&&dist[i]<b),point(b)]
   content+=`<path d="${line(strip)}" stroke="#cbff42" stroke-width="5" stroke-dasharray="5 3"><title>${z.name} · Approx. ${a}–${b} m</title></path>`
  }
 }
 let [sx,sy]=pts[0], [bx,by]=point(100)
 content+=`<rect x="-6" y="-11" width="12" height="22" fill="url(#checks)" transform="translate(${sx} ${sy}) rotate(${Math.atan2(by-sy,bx-sx)*180/Math.PI})" stroke="#070911"><title>Start / finish</title></rect>`
 for(let k of [.05,.365,.735]){
  const [x,y]=point(total*k),[x2,y2]=point(total*k+20)
  content+=`<path d="M-3 -3L2 0L-3 3" transform="translate(${x} ${y}) rotate(${Math.atan2(y2-y,x2-x)*180/Math.PI})" stroke="#fff" stroke-width="1.8"/>`
 }
 const labels=[]
 function bestSpot(x,y,r,dim,avoid,placed=[]){
  let c=Infinity,bp
  for(let n=0;n<(dim>25?48:16);n++){
   const d=n%16,rad=r+Math.floor(n/16)*18
   let ax=x+Math.cos(d*Math.PI/8)*rad,ay=y+Math.sin(d*Math.PI/8)*rad
   let score=avoid.reduce((v,p)=>v+(Math.abs(p[0]-ax)<dim+2&&Math.abs(p[1]-ay)<21?100:0),0)+((ax<26||ax>w-26||ay<60||ay>h-44||(ax<235&&ay<100)||(ax>w-62&&Math.abs(ay-h/2)<84))?130:0)
   for(let j=0;j<N;j+=3){let dx=xs[j]-ax,dy=ys[j]-ay;score+=33/(dx*dx+dy*dy+1)}
   score+=Math.floor(n/16)*6
   if(placed.some(([px,py])=>Math.abs(px-ax)<67&&Math.abs(py-ay)<33))continue
   if(dim>25&&(ax<35||ax>w-37||ay<52||ay>h-46||(ax>w-75&&Math.abs(ay-h/2)<90)))continue
   if(score<c){c=score;bp=[ax,ay]}
  }
  return bp
 }
 if(turns)for(let [idx,c] of R.corners.entries()){
  const [x,y]=point(c.distance_m),p=bestSpot(x,y,phone?19:28,17,labels)
  labels.push(p)
  content+=`<g data-turn="${idx}" class="turnMark"><circle cx="${p[0]}" cy="${p[1]}" r="10" fill="transparent"/><text x="${p[0]}" y="${p[1]+4}" fill="#3c4247" stroke="#f0f1ee" stroke-width="3" paint-order="stroke" font-size="11" font-weight="650" text-anchor="middle">${c.number}${c.letter||''}</text></g>`
 }
 map.innerHTML=`<svg viewBox="0 0 ${w} ${h}" fill="none" font-family="Inter,sans-serif" aria-label="${R.circuit_name}, scaled circuit with three timing sectors">${content}<g id="markers"></g></svg>`
 geometry={w,h,dist,point,u,offsets,bestSpot,labels,route,S}
 let scale=[1000,500,250,100,50,25].find(m=>m*S*10<88)||25
 map.style.touchAction=zoom>1?'none':'pan-y';map.style.cursor=zoom>1?'grab':'default';$('#scale').textContent=scale+' m';$('#scale').style.width=(scale*S*10)+'px'
 $('#aero').setAttribute('aria-pressed',showAero);$('#turns').setAttribute('aria-pressed',turns);$('#expand').setAttribute('aria-label',$('.circuit').classList.contains('full')?'Close enlarged map':'Enlarge map');$('#resetview').textContent=Number(zoom.toFixed(1))+'×';$('#turns').classList.toggle('on',turns);moveCars()
}
function carPosition(c){
 const {point,u,offsets,dist}=geometry
 const a=c.next;if(!a)return [...point(R.lap_length_m),0]
 const elapsed=clamp(T-a[1],0,a[2])
 let z=elapsed/a[2]*u.at(-1)
 if(a[7]&&a[8]&&a[9]&&Math.abs(a[7]+a[8]+a[9]-a[2])<.2)z=interp([0,a[7],a[7]+a[8],a[2]],offsets,elapsed)
 let v=interp(u,dist,z),[x,y]=point(v),[xx,yy]=point(Math.min(v+12,R.lap_length_m))
 return [x,y,Math.atan2(yy-y,xx-x)*180/Math.PI]
}
function moveCars(){
 const g=$('#markers');if(!geometry||!g)return
 let circles='',tags='',placed=[],avoid=geometry.labels.slice(),positions=all.filter(c=>c.next||done&&c.id===R.winner).map(c=>[c,...carPosition(c)])
 avoid.push(...positions.map(([,x,y])=>[x,y]))
 positions.sort(([a],[b])=>Number(b.id===sel)-Number(a.id===sel)||a.rank-b.rank)
 for(let [i,[c,x,y,theta]] of positions.entries()){
  const chosen=c.id===sel,color=c.color,mini=geometry.w<630
  if(i<(mini?1:3)){
   let [a,b]=geometry.bestSpot(x,y,chosen?54:42,40,avoid,placed)||[-200,-200]
   if(a>0){
    placed.push([a,b])
    const width=chosen?68:46,height=chosen?26:22
    tags=`<g data-id="${c.id}" style="cursor:pointer"><path d="M${x} ${y} L${a} ${b}" stroke="#16191d" stroke-width="1.2"/>
    <g transform="translate(${a-width/2} ${b-height/2})"><rect y="2" width="${width}" height="${height}" rx="5" fill="#13181c22"/>
    <rect width="${width}" height="${height}" rx="5" fill="${chosen?'#15181d':'#fff'}"/>
    ${chosen?`<rect x="3" y="3" width="22" height="20" rx="3" fill="${color}"/><text x="14" y="17" text-anchor="middle" font-size="12" font-weight="800" fill="${['McLaren','Mercedes','Kick Sauber'].includes(c.team)?'#15181d':'white'}">${c.rank||'–'}</text>`:`<circle cx="8" cy="11" r="3.5" fill="${color}"/>`}
    <text x="${chosen?45:27}" y="${height/2+4.4}" text-anchor="middle" font-size="${chosen?13:11}" font-weight="760" fill="${chosen?'#fff':'#11151b'}">${c.code}</text></g></g>`+tags
   }
  }
  const sz=(mini?.68:.89)*(chosen?1.15:1)*Math.pow(zoom,.45)
  circles=`<g data-id="${c.id}" transform="translate(${x} ${y})" style="cursor:pointer"><title>${c.name} · ${c.team}</title>
  <circle r="13" fill="transparent"/>
  ${chosen?`<circle r="${16*sz}" fill="${color}" fill-opacity=".23" stroke="#fff" stroke-width="3"/><circle r="${16*sz}" stroke="${color}" stroke-width="2"/>`:''}
  <g transform="rotate(${theta}) scale(${sz})">
   <path d="M-10 -5H-5V-3H3V-5H8V-2L11 -2V2H8V5H3V3H-5V5H-10Z" stroke="#0a0e12" stroke-width="1" fill="#111519"/>
   <path d="M-9 -1L-5 -1 -2 -3.5 2 -3.5 4 -1 9 -1V1H4L2 3.5H-2L-5 1H-9Z" fill="${color}" stroke="#ffffffcc" stroke-width=".65"/>
   <path d="M-10 -4V4M10 -4V4" stroke="${color}" stroke-width="2.5"/><circle r="1.7" fill="#16171b" stroke="#ddd" stroke-width=".4"/>
  </g></g>`+circles
 }
 g.innerHTML=tags+circles
}
function setZoom(x){zoom=clamp(x,1,4);if(zoom===1)pan=[0,0];makeMap()}
$('#aero').onclick=()=>{showAero=!showAero;$('#aero').classList.toggle('on',showAero);makeMap()}
$('#turns').onclick=()=>{turns=!turns;makeMap()}
$('#expand').onclick=()=>{let open=$('.circuit').classList.toggle('full');$('#expand').innerHTML=icon(open?'close':'expand');$('#expand').title=open?'Close enlarged map':'Enlarge map';pan=[0,0];makeMap()}
$('#in').onclick=()=>setZoom(zoom+.5);$('#out').onclick=()=>setZoom(zoom-.5);$('#resetview').onclick=()=>setZoom(1)
let drag
function inspectCorner(e){
 const turn=e.target.closest('[data-turn]')
 if(!turn)return false
 const corner=R.corners[Number(turn.dataset.turn)]
 const distance=corner.distance_m, speed=interp(R.track.distance_m,R.track.speed_kph,distance)
 const section=1+R.sector_boundaries_m.filter(d=>d<=distance).length
 tooltip(e,`Turn ${corner.number}${corner.letter||''}   /   Sector ${section}\n${num(Math.round(distance/R.lap_length_m*R.official_length_m))} m from start\nReference speed  ${Math.round(speed)} km/h`)
 return true
}
map.onpointerleave=()=>tip.hidden=true
map.onpointerdown=e=>{
 tip.hidden=true
 if(inspectCorner(e))return
 let n=e.target.closest('[data-id]');if(n){choose(+n.dataset.id);return}
 if(zoom>1){drag=[e.clientX,e.clientY,...pan];map.setPointerCapture(e.pointerId)}
}
map.onpointermove=e=>{if(!drag&&e.pointerType!=='touch')tip.hidden=!inspectCorner(e);if(drag){pan=[clamp(e.clientX-drag[0]+drag[2],-map.clientWidth*zoom/2,map.clientWidth*zoom/2),clamp(e.clientY-drag[1]+drag[3],-map.clientHeight*zoom/2,map.clientHeight*zoom/2)];makeMap()}}
map.onlostpointercapture=()=>drag=null
function tooltip(e,t){
 tip.textContent=t;tip.hidden=false;tip.style.left=clamp(e.clientX+12,6,innerWidth-tip.offsetWidth-9)+'px';tip.style.top=clamp(e.clientY-tip.offsetHeight-10,6,innerHeight-tip.offsetHeight-9)+'px'
}
function plot(){
 const box=$('#chart'),inset=parseFloat(getComputedStyle(box).paddingLeft),w=box.clientWidth-inset*2,h=box.clientHeight-10
 if(w<120||h<50)return
 $('#charttitle').innerHTML=[7,8,9].map((k,i)=>`<span>S${i+1} <b>${focus.z?.[k]?.toFixed(3)||'—'}</b></span>`).join('')
 const z=focus.laps.slice(0,focus.j),pts=z.slice(-Number($('#window').value)).map((a,i)=>[a[0],a[2],z[z.indexOf(a)-1]?.[11]])
 if(!done&&!focus.stopped&&z.length)pts.push([focus.nm+1,null,focus.z[11]])
 box.onpointermove=null;box.onclick=null
 if(!pts.length){box.innerHTML='<p class="copy">No completed laps.</p>';return}
 const vals=pts.flatMap(p=>p.slice(1)).filter(Boolean)
 let mn=Math.min(...vals)-.22,mx=Math.max(...vals)+.22
 const x=i=>51+(w-63)*i/Math.max(1,pts.length-1),y=v=>9+(mx-v)/(mx-mn)*(h-34)
 let s=''
 for(let i=0;i<=3;i++){
  const a=(mx-mn)*i/3+mn
  s+=`<path stroke="var(--line)" stroke-dasharray="3 4" d="M50 ${y(a)}H${w-6}"/><text x="1" y="${y(a)+4}">${a.toFixed(mx>999?0:2)}s</text>`
 }
 for(let k of [1,2]){
  const path=pts.map((p,i)=>p[k]?[x(i),y(p[k])]:null).filter(Boolean)
  const color=k===1?'var(--ink)':'var(--red)'
  if(k===1&&path.length>1)s+=`<defs><linearGradient id="area" x2="0" y2="1"><stop stop-color="#768493" stop-opacity=".105"/><stop offset="1" stop-color="#768493" stop-opacity=".007"/></linearGradient></defs><path d="${line(path)}L${path.at(-1)[0]} ${h-23}H${path[0][0]}Z" fill="url(#area)"/>`
  s+=`<path d="${line(path)}" fill="none" stroke="${color}" stroke-width="2" stroke-dasharray="${k===2?'5 4':'none'}"/>`+path.map(([x,y],i)=>`<circle cx="${x}" cy="${y}" r="${i===path.length-1?3.7:pts.length>30?0:2}" fill="${color}"/>`).join('')
 }
 pts.forEach((p,i)=>{if(i%Math.ceil(pts.length/(w>400?7:5))===0)s+=`<text x="${x(i)}" y="${h-4}" text-anchor="middle">L${p[0]}</text>`})
 box.innerHTML=`<svg viewBox="0 0 ${w} ${h}" font-family="Inter,sans-serif" font-size="10" fill="var(--muted)">${s}<line id="guide" y1="3" y2="${h-21}" stroke="#7c7e86" stroke-dasharray="3 3" opacity="0"/></svg>`
 box.onpointermove=e=>{
  const a=pts[clamp(Math.round((e.clientX-box.getBoundingClientRect().left-inset-51)/(w-63)*(pts.length-1)),0,pts.length-1)]
  $('#guide').setAttribute('x1',x(pts.indexOf(a)));$('#guide').setAttribute('x2',x(pts.indexOf(a)));$('#guide').setAttribute('opacity',1)
  tooltip(e,`${focus.code}  /  L${a[0]}\nActual    ${pace(a[1])}\nForecast  ${pace(a[2])}${a[1]&&a[2]?'\nError     '+signed(a[2]-a[1])+' s':''}`)
 }
 box.onclick=e=>{
  const p=pts[clamp(Math.round((e.clientX-box.getBoundingClientRect().left-inset-51)/(w-63)*(pts.length-1)),0,pts.length-1)]
  if(!p[1])return
  pause();tip.hidden=true;const t=end(z.find(v=>v[0]===p[0]));T=Math.max(cut[p[0]],t);paint(true)
 }
 box.onpointerleave=()=>{tip.hidden=true;$('#guide')?.setAttribute('opacity',0)}
}
new ResizeObserver(()=>{if(R&&tab==='race'){makeMap();plot()}}).observe(map)
new ResizeObserver(()=>{if(R&&tab==='race')plot()}).observe($('#chart'))


$('#window').onchange=plot
