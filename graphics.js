const localImages=new Map()
function art(name){
 if(!localImages.has(name)){
  const data=ART[name]
  if(!data)return ''
  const bytes=Uint8Array.from(atob(data),ch=>ch.charCodeAt(0))
  localImages.set(name,URL.createObjectURL(new Blob([bytes],{type:'image/webp'})))
 }
 return localImages.get(name)
}
function assetKey(c,year=R.year){return year+'-'+c.team.toLowerCase().replaceAll(' ','')}
function badge(c,year=R.year){
 return `<img class="badge" src="${art(assetKey(c,year))}" alt="${c.team}" title="${c.team}">`
}
function portrait(c){
 return `<img class="portrait" src="${art(assetKey(c)+'-'+c.code)}" alt="${c.name}" />`
}
function trackIcon(r){
 let x=r.track.x,y=r.track.y
 let pts=x.map((a,i)=>[a,-y[i]])
 let view=[Math.min(...x),-Math.max(...y),Math.max(...x)-Math.min(...x),Math.max(...y)-Math.min(...y)]
 return `<svg viewBox="${view.join(' ')}" aria-hidden="true"><path d="${line(pts)}Z" fill="none" stroke="currentColor" stroke-linejoin="round" vector-effect="non-scaling-stroke" stroke-width="1.7"/></svg>`
}
