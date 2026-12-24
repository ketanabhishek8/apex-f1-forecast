// Schematic scale model. Only the centreline and distance references are measured.
function renderGround(w,h,points,point,total,race,scale,zoom,mode){
 const night=document.documentElement.dataset.theme==='dark'
 const layer=$('#land'),d=Math.min(2.25,window.devicePixelRatio+0.55)
 layer.width=w*d;layer.height=h*d
 const ctx=layer.getContext('2d')
 ctx.scale(d,d)
 ctx.lineJoin='round';ctx.lineCap='round'
 let seed=race.id%991+61567*race.round
 const rand=()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}
 const route=new Path2D(line(points)+'Z'),size=w<600?.72:w<800?.84:1
 const unit=size*Math.pow(zoom,.62),width=13*unit
 function stroke(p,col,thick,dash=[]){
  ctx.strokeStyle=col;ctx.lineWidth=thick;ctx.setLineDash(dash);ctx.stroke(p);ctx.setLineDash([])
 }
 function shadow(blur,x,y,color){ctx.shadowColor=color;ctx.shadowBlur=d*blur;ctx.shadowOffsetX=x*d;ctx.shadowOffsetY=y*d}
 function clean(){ctx.shadowColor='transparent';ctx.shadowBlur=0;ctx.shadowOffsetY=0;ctx.shadowOffsetX=0}
 function rect(x,y,a,b,c){ctx.fillStyle=c;ctx.fillRect(x,y,a,b)}
 // Pale stacked contours, shaded from the north-west. They provide depth and never encode elevation.
 const paper=ctx.createLinearGradient(0,0,w*.2,h)
 paper.addColorStop(0,(night?'#131a22':'#e9eae7'));paper.addColorStop(.66,(night?'#19222d':'#f1f2ef'));paper.addColorStop(1,(night?'#10161d':'#e2e4e1'))
 rect(0,0,w,h,paper)
 if(mode==='sectors')return
 const cx=w*.5+pan[0],cy=h*.5+pan[1]
 for(let k=0;k<6;k++){
  let angle=k*Math.PI/3+.25, ax=cx+Math.cos(angle)*w*.78*zoom,ay=cy+Math.sin(angle)*h*zoom
  ctx.save();ctx.translate(ax,ay);ctx.rotate(angle-.5)
  const ph=rand()*6,z=zoom*Math.max(w/1150,h/650)
  for(let i=0;i<19;i++){
   let path=new Path2D()
   for(let j=0;j<=180;j++){
    let a=j*Math.PI/90,r=(432-i*19)*(1+.11*Math.sin(3*a+ph)+.05*Math.cos(6*a+ph+i*.054)+.025*Math.sin(10*a-.12*i))
    path.lineTo(r*Math.cos(a)*z*.86,r*Math.sin(a)*z*1.12)
   }
   path.closePath()
   if(i%5===0){
    shadow(5,1,3,(night?'#02030588':'#70746530'));ctx.fillStyle=(night?'#161f29':'#e9ebe7');ctx.fill(path);clean()
    stroke(path,(night?'#364552aa':'#ffffffa0'),1.2)
   }else stroke(path,(night?'#52647544':'#a7ada438'),.85)
  }
  ctx.restore()
 }
 // Cut a broad, low relief ribbon. Draw offset strips instead of scaling the line width with the venue.
 shadow(16*unit,3*unit,8*unit,(night?'#000308c0':'#242f3340'));stroke(route,(night?'#24323d':'#ced1ca'),width*3.35);clean()
 stroke(route,(night?'#465764':'#c3c7bf'),width*3.36)
 stroke(route,(night?'#566774':'#fcfcf9'),width*3.23)
 stroke(route,(night?'#1c2833':'#d7dbd2'),width*3)
 stroke(route,(night?'#293843':'#eef0ea'),width*2.67)
 const at=v=>point((v+total)%total)
 const local=(v,offset=0)=>{
  const [x,y]=at(v),[a,b]=at(v+9),[c,e]=at(v-9),ang=Math.atan2(b-e,a-c)
  return [x-Math.sin(ang)*offset,y+Math.cos(ang)*offset,ang]
 }
 function seg(a,b,offset=0){
  const p=new Path2D(),count=Math.max(4,Math.ceil(Math.abs(b-a)/5))
  for(let i=0;i<=count;i++){const [x,y]=local(a+(b-a)*i/count,offset);p.lineTo(x,y)}
  return p
 }
 const sharp=race.corners.map(c=>{
  const v=c.distance_m,b=local(v+42)[2],a=local(v-42)[2]
  const delta=Math.atan2(Math.sin(b-a),Math.cos(b-a))
  return [v,Math.sign(delta)||1,Math.abs(delta)]
 })
 // Run-off and kerb geometry is derived from corner directions.
 for(const [v,sg,rad] of sharp){
  let length=Math.min(110,57+rad*42)
  stroke(seg(v-length,v+length),rad>.8?(night?'#534f47':'#cfcbba'):(night?'#34493f':'#bfcab8'),width*2.32)
  stroke(seg(v-length*.86,v+length*.86),(night?'#31424b':'#f4f3ef'),width*2.04)
 }
 stroke(route,(night?'#172028':'#929b8e'),width*1.94)
 stroke(route,(night?'#475b56':'#b2beaa'),width*1.82)
 // Architectural buildings along the start straight, set on the less crowded side.
 const [fx,fy,theta]=local(0)
 const offcost=side=>{
  const [bx,by]=local(0,side*width*2.4)
  return points.reduce((v,p)=>v+1/Math.max(1,Math.hypot(p[0]-bx,p[1]-by))**2,0)
 }
 let side=offcost(1)>offcost(-1)?-1:1
 ctx.save();ctx.translate(fx,fy);ctx.rotate(theta);ctx.scale(unit,unit*side)
 let plen=clamp(335*scale/unit,45,110)
 function stand(x,y,ww,hh){
  rect(x,y+2,ww,hh,(night?'#202931':'#858b89'));rect(x-1,y-1,ww,hh,(night?'#929fa8':'#fbfbf8'))
  rect(x,y,ww-2,hh-2,(night?'#546471':'#c8ccc9'))
  for(let j=2;j<ww-3;j+=4){rect(x+j,y,1,hh-2,(night?'#9caab4':'#edf0ef'))}
  rect(x,y+hh-2,ww,1,(night?'#485a67':'#a5a8a6'))
 }
 rect(-plen*.54,9,plen*1.1,14,(night?'#394752':'#a4aaa8'))
 rect(-plen*.52,11,plen*1.05,1,'#fff')
 for(let i=0;i<14;i++)rect(-plen*.5+i*plen/14,15,1,6,(night?'#84929d':'#eceeea'))
 shadow(4,2,3,'#182c3050');stand(-plen*.52,21,plen,11);clean()
 stand(-plen*.40,-25,plen*.65,9)
 rect(-plen*.40,-17,plen*.65,2,(night?'#677680':'#adb4b2'))
 ctx.restore()
 // Place model trees in small, irregular groves outside the measured line.
 let keep=points.filter((_,i)=>i%2===0)
 const clear=(x,y,r)=>!keep.some(p=>Math.abs(p[0]-x)<r&&Math.abs(p[1]-y)<r&&Math.hypot(p[0]-x,p[1]-y)<r)
 let trees=[]
 for(let a=0;a<27;a++){
  const u=rand()*total
  if(u<235||total-u<235)continue
  let [x,y,ang]=local(u,(rand()>.5?1:-1)*(34+rand()*34)*unit)
  const n=5+rand()*24
  for(let t=0;t<n;t++){
   const dx=(rand()-.5)*80*unit,dy=(rand()-.5)*27*unit
   const tx=x+dx*Math.cos(ang)-dy*Math.sin(ang),ty=y+dx*Math.sin(ang)+dy*Math.cos(ang)
   const r=(1.5+rand()*3.6)*unit,tone=rand()
   if(tx<0||ty<0||tx>w||ty>h||ty<91&&tx<450||ty<72&&tx>w-250||ty>h-40||!clear(tx,ty,23*unit+r))continue
   trees.push([tx,ty,r,tone])
  }
 }
 trees.sort((a,b)=>a[1]-b[1])
 for(const [x,y,r,t] of trees){
  ctx.beginPath();ctx.ellipse(x+r*.65,y+r*.8,1.25*r,.87*r,.75,0,Math.PI*2);ctx.fillStyle='#36422b29';ctx.fill()
 }
 for(const [x,y,r,t] of trees){
  let g=ctx.createRadialGradient(x-r*.45,y-r*.46,0,x,y,r)
  g.addColorStop(0,t>.6?(night?'#50675e':'#e0e5d7'):(night?'#49665c':'#c9d5bd'));g.addColorStop(.76,t>.6?(night?'#293f3d':'#a6b29e'):(night?'#253936':'#82957e'));g.addColorStop(1,(night?'#152828':'#788778'))
  ctx.fillStyle=g;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill()
 }
 function asphalt(p){
  stroke(p,(night?'#aebec5':'#fefffa'),width*1.24)
  stroke(p,(night?'#1a2028':'#393e41'),width*1.09)
  stroke(p,(night?'#333e48':'#585d5f'),width*.89)
  stroke(p,(night?'#27313c':'#474c4e'),width*.68)
  stroke(p,(night?'#313a42':'#53585b'),width*.51)
  stroke(p,(night?'#27313c':'#474c4e'),width*.35)
 }
 asphalt(route)
 ctx.lineCap='butt'
 for(const [v,sg,rad] of sharp){
  const l=Math.min(79,34+rad*35)
  for(let i of [-1,1]){
   let p=seg(v-l+i*18,v+l+i*18,sg*i*width*.598)
   stroke(p,'#fffef7',width*.194)
   stroke(p,'#e84638',width*.194,[4.1*unit,3.4*unit])
  }
 }
 for(let i=0;i<10;i++){
  const [x,y,a]=local(-12-i*7*unit/scale,(i%2?1:-1)*width*.235)
  ctx.save();ctx.translate(x,y);ctx.rotate(a);ctx.scale(unit,unit);ctx.strokeStyle='#ffffffc0';ctx.lineWidth=.65
  ctx.strokeRect(-1,-1.3,3,2.6);ctx.restore()
 }
 if(race.location==='Suzuka'){
  // Redraw the later crossing over the first in the figure of eight.
  let best=Infinity,crossing=0
  let ds=race.track.distance_m
  for(let j=0;j<points.length;j++)for(let k=j+1;k<points.length;k++){
   if(ds[k]-ds[j]<total*.24||ds[k]-ds[j]>total*.76)continue
   const dist=Math.hypot(points[j][0]-points[k][0],points[j][1]-points[k][1])
   if(dist<best){best=dist;crossing=ds[k]}
  }
  const p=seg(crossing-35*unit/scale,crossing+35*unit/scale)
  shadow(5,2,4,'#0f2327a6');stroke(p,'#84898a',width*1.43);clean();asphalt(p)
 }
}
