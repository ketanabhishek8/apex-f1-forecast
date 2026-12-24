from pathlib import Path
from base64 import b64encode
import json
def read(name):return Path(name).read_text()
def encode(p):return b64encode(p.read_bytes()).decode()
assets=Path('assets')
css=''
for p in sorted(assets.glob('*.woff2')):
 family,weight=('Inter','400 900') if p.stem.startswith('Inter') else ('Barlow Condensed',p.stem[15:18])
 style='italic' if weight=='800' else 'normal'
 region='U+0100-024F,U+1E00-1EFF' if 'ext' in p.stem else 'U+0000-00FF,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD'
 css+=f"@font-face{{font-family:'{family}';font-style:{style};font-weight:{weight};font-display:swap;src:url(data:font/woff2;base64,{encode(p)}) format('woff2');unicode-range:{region}}}\n"
for p in assets.glob('*OFL.txt'):css+='/*'+p.read_text()+'*/\n'
css+=read('style.css')+read('extra.css')+read('theme.css')
art={p.stem:encode(p) for p in sorted(assets.glob('*.webp'))}
for race in json.loads(read('work/scored.json'))['races']:
 for c in race['cars']:
  key=str(race['year'])+'-'+c['team'].lower().replace(' ','')
  assert key in art and key+'-'+c['code'] in art
js='const ART='+json.dumps(art)+';\n'+'\n'.join(read(f+'.js') for f in ['app','graphics','terrain','viz','strategy','metrics','forecast'])+'\npickRace(11253)'
html=read('index.html').replace('/*css*/',css).replace('/*js*/',js).replace('/*data*/',read('work/scored.json').replace('</','<\\/'))
Path('outputs').mkdir(exist_ok=True)
Path('outputs/Apex.html').write_text(html)

# Keep the Pages entry point identical to the offline replay.
Path('docs').mkdir(exist_ok=True)
Path('docs/index.html').write_text(html)
