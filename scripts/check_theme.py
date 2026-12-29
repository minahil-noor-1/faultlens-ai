"""Validate representative foreground/background palette pairs (WCAG ratios)."""
import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'frontend/src/theme.css').read_text()
def lum(h):
    a=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    return sum(v*w for v,w in zip([v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in a],[.2126,.7152,.0722]))
def contrast(x,y):
    a,b=sorted((lum(x),lum(y)));return (b+.05)/(a+.05)
text_pairs=[('text','bg'),('text','side'),('text','top'),('text','panel'),('muted','panel2'),('faint','raised'),('cyan','cyan-soft'),('green','green-soft'),('amber','amber-soft'),('red','red-soft'),('purple','purple-soft'),('blue','panel'),('green-text','green-soft'),('red-text','red-soft'),('amber-text','amber-soft'),('primary-text','primary-start'),('primary-text','primary-end'),('primary-text','primary-hover'),('cyan','graph-active')]
component_pairs=[('switch-knob','switch-on'),('switch-knob','switch-off'),('stroke','panel2'),('stroke','panel'),('graph-edge','graph-node')]
result={}
blocks=re.findall(r'([^{}]+)\{([^{}]*)\}',source)
theme_blocks=[]
for selector,body in blocks:
    m=re.search(r'color-scheme:\s*(dark|light)',body)
    if not m: continue
    family=re.search(r'data-palette="([^"]+)"',selector)
    theme_blocks.append((family.group(1) if family else 'sage',m.group(1),body))
assert len(theme_blocks)==16
text_pairs += [('text','graph-active'),('muted','graph-active'),('faint','panel2'),('cyan','panel'),('cyan','top'),
               *[(k,'graph-active') for k in ('agent-investigator','agent-analyst','agent-planner','agent-critic','agent-environment')],
               *[(f'chart-{i}','panel') for i in range(1,7)]]
component_pairs += [('stroke','raised'),('graph-edge','graph-active')]
keys=None
for family,theme,body in theme_blocks:
    colors=dict(re.findall(r'--([\w-]+):(#[\da-fA-F]{6,8})(?=;)',body))
    if keys is None:keys=set(colors)
    else:assert set(colors)==keys,(family,theme,'token mismatch')
    key=family+'-'+theme;result[key]=[]
    for pairs,minimum in [(text_pairs,4.5),(component_pairs,3)]:
        for a,b in pairs:
            ratio=contrast(colors[a],colors[b])
            result[key].append({'foreground':a,'background':b,'ratio':round(ratio,2),'minimum':minimum,'passes':ratio>=minimum})
            assert ratio>=minimum,(family,theme,a,b,ratio)
out=ROOT/'reports'/'theme_contrast.json'
out.write_text(json.dumps(result,indent=2)+'\n')
print(f'{sum(map(len,result.values()))} representative contrast comparisons passed across {len(result)} combinations.')
