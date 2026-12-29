"""Generate matched light/dark design tokens and the frontend palette catalog.
No dependencies beyond Python. Restrained operational-console palettes; status
and chart/agent identities are independent from the user's accent selection.
"""
import re,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
# Per-family curated backdrop, surface, ink and accent seeds.
# label | dark [bg, side, top, panel, panel2, raised, text, muted, faint, accent] | light [...]
FAMILIES=[
("sage","Mineral Sage",
 ["#202829","#242d2d","#252e2e","#2a3434","#263030","#34403e","#e4e9e3","#becac2","#a8b9b0","#a9cdc0"],
 ["#eff1ec","#f5f6f1","#f8f9f4","#fafbf7","#f3f5ef","#e7ece5","#263a33","#455b51","#51685e","#2d6858"]),
("ocean","Ocean Blue",
 ["#1e2834","#222e3b","#24313f","#293746","#253140","#344555","#e7eef5","#bccbdb","#a8bbd0","#a5c9ed"],
 ["#eff3f8","#f5f8fb","#f8fafc","#fbfcfe","#f2f6fa","#e3ebf4","#25374b","#425970","#4f647b","#2b628f"]),
("rose","Rosewood",
 ["#2a2429","#30282e","#322a30","#392e35","#332a30","#44363e","#f2e6eb","#d1bec7","#c1aab5","#d9adbf"],
 ["#f5eeee","#f9f4f4","#fcf8f8","#fdfafa","#f8f2f3","#f0e4e8","#482d39","#674957","#765565","#8d4962"]),
("gold","Honey Gold",
 ["#2a281f","#302d23","#332f25","#39342a","#342f26","#454034","#f0ecdf","#d1c7af","#c0b497","#dfc58b"],
 ["#f5f1e6","#f9f6ee","#fcfaf5","#fdfbf7","#f8f4eb","#eee7d7","#413522","#655538","#716044","#80601f"]),
("mocha","Mocha Brown",
 ["#2b2522","#312a26","#342c28","#3b322d","#352d29","#483d36","#f1e7df","#d0c0b4","#bfae9e","#d3b29b"],
 ["#f2ede7","#f7f2ed","#faf7f3","#fcfaf7","#f7f1eb","#ebe2d9","#44352b","#645246","#705d4f","#805b43"]),
("lavender","Lavender",
 ["#272433","#2c2839","#2f2a3b","#353043","#302b3d","#40394e","#eee9f5","#cbc2dc","#b9afcd","#c5b3e6"],
 ["#f2eff7","#f7f4fa","#faf8fc","#fcfafe","#f5f1fa","#ebe5f3","#382e49","#554966","#635571","#6a518f"]),
("graphite","Graphite",
 ["#222426","#27292c","#292c2f","#2f3235","#2a2d30","#3d4145","#e8ebed","#c2c7cb","#afb6bd","#c4cbd1"],
 ["#f0f1f2","#f5f6f7","#f9fafb","#fcfcfd","#f4f5f6","#e8ebee","#30373e","#4c5660","#59646e","#485762"]),
("moss","Olive Moss",
 ["#262b22","#2c3127","#2e3429","#343b2e","#30352a","#414938","#e9eee2","#c6ceba","#b3c0a1","#bccc9b"],
 ["#f0f2e8","#f5f7ef","#fafbf5","#fcfdf8","#f4f6ec","#e9eddf","#343d27","#4d5d3e","#5d6a50","#536b35"]),
]
def rgb(h):return tuple(int(h[i:i+2],16) for i in (1,3,5))
def mix(a,b,p):
    return '#'+''.join(f'{round(x+(y-x)*p):02x}' for x,y in zip(rgb(a),rgb(b)))
def lum(h):
    a=[v/255 for v in rgb(h)]
    return sum(v*w for v,w in zip([v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in a],[.2126,.7152,.0722]))
def contrast(x,y):
    a,b=sorted((lum(x),lum(y)));return (b+.05)/(a+.05)
def ensure(fg,bgs,minimum,direction):
    for i in range(101):
        c=mix(fg,direction,i/100)
        if all(contrast(c,b)>=minimum for b in bgs):return c
    raise ValueError((fg,bgs,minimum))
SEM={
 "dark":{"green":"#c0d3a5","red":"#eda8ac","amber":"#e2c18c","purple":"#c9b9df","blue":"#b0c7db",
  "purple-soft":"#42394d","purple-border":"#81738f","green-soft":"#394737","green-border":"#768966","green-text":"#d0dfbb",
  "amber-soft":"#493e30","amber-border":"#927a53","amber-text":"#e6cba0","red-soft":"#49383b","red-border":"#9b6c72","red-text":"#efbec3",
  "agent-investigator":"#a1d4d9","agent-analyst":"#c9b9df","agent-planner":"#e2c18c","agent-critic":"#c0d3a5","agent-environment":"#b0c7db"},
 "light":{"green":"#446731","red":"#9b3541","amber":"#80581d","purple":"#665084","blue":"#365b7b",
  "purple-soft":"#ede7f3","purple-border":"#c3b3d3","green-soft":"#e7efdc","green-border":"#a8bc92","green-text":"#3e5d2e",
  "amber-soft":"#f7edda","amber-border":"#c9b48a","amber-text":"#74501d","red-soft":"#f6e7e7","red-border":"#d4a4a9","red-text":"#8c3541",
  "agent-investigator":"#246674","agent-analyst":"#665084","agent-planner":"#80581d","agent-critic":"#446731","agent-environment":"#365b7b"}
}
def tokens(mode,values):
    v=dict(zip(("bg","side","top","panel","panel2","raised","text","muted","faint","cyan"),values))
    dark=mode=="dark"
    pan=v["panel"];p2=v["panel2"];acc=v["cyan"];ink=v["text"];direction="#ffffff" if dark else "#000000"
    v.update(SEM[mode])
    # Tinted surfaces use muted hues; never invert bright saturated colors wholesale.
    soft=mix(pan,acc,.14 if dark else .10)
    graph_active=mix(pan,acc,.16 if dark else .12)
    v.update({"cyan-soft":soft,"graph-active":graph_active,"graph-node":mix(pan,acc,.035 if dark else .015)})
    v["cyan"]=ensure(acc,[pan,p2,soft,graph_active,v["bg"],v["top"],v["side"]],4.5,direction)
    acc=v["cyan"]
    v["border"]=mix(pan,ink,.16 if dark else .18)
    v["stroke"]=ensure(mix(pan,ink,.43),[pan,p2,v["raised"]],3,direction)
    v["cyan-border"]=mix(soft,acc,.55 if dark else .40)
    v["text"]=ensure(ink,[v["bg"],v["side"],v["top"],pan,p2,v["raised"],soft,graph_active],7,direction)
    for k in ("muted","faint"):
        v[k]=ensure(v[k],[pan,p2,v["raised"],soft,graph_active,v["side"],v["top"]],4.5,direction)
    v["primary-text"]="#182822" if dark else "#fdfcf9"
    # Keep labels readable across both ends of the button gradient and hover.
    if dark:
        for k,p in (("primary-start",.045),("primary-end",.10)):
            v[k]=ensure(mix(acc,pan,p),[v["primary-text"]],4.5,"#ffffff")
        v["primary-hover"]=ensure(mix(acc,"#ffffff",.15),[v["primary-text"]],4.5,"#ffffff")
    else:
        v["primary-start"]=ensure(mix(acc,"#ffffff",.04),[v["primary-text"]],4.5,"#000000")
        v["primary-end"]=ensure(mix(acc,"#000000",.08),[v["primary-text"]],4.5,"#000000")
        v["primary-hover"]=ensure(mix(acc,"#000000",.18),[v["primary-text"]],4.5,"#000000")
    v.update({"hero-a":mix(pan,acc,.08),"hero-b":mix(pan,acc,.03),"hero-halo":acc+("2b" if dark else "22"),"hero-grid":acc+"16",
        "line-dash":mix(pan,acc,.50)+"aa","glow-cyan":acc+"16","glow-green":v["green"]+"20","shadow":"#101b192b" if dark else "#34443c15","mask":"#111b1ab3" if dark else "#26332988",
        "switch-on":v["primary-end"],"switch-knob":v["primary-text"],
        "graph-grid":mix(pan,acc,.22),"graph-edge":ensure(mix(pan,acc,.63),[v["graph-node"],v["graph-active"]],3,direction)})
    # Off switch uses a sufficiently contrasting track behind its knob.
    v["switch-off"]=ensure(mix(pan,ink,.42),[v["switch-knob"]],3,direction if dark else "#000000")
    # Role colors remain distinct on theme-dependent graph surfaces and chart panels.
    for k in ("agent-investigator","agent-analyst","agent-planner","agent-critic","agent-environment"):
        v[k]=ensure(v[k],[v["graph-active"],v["graph-node"],pan],4.5,direction)
    for index,k in enumerate(("agent-investigator","agent-analyst","agent-planner","agent-critic","agent-environment","red"),1):
        v[f"chart-{index}"]=v[k]
    return v
styles=["/* Generated by scripts/generate_themes.py. Historical --cyan token means the family primary accent. */"]
catalog=[]
for key,name,dark,light in FAMILIES:
    row={"id":key,"name":name}
    for mode,seed in (("dark",dark),("light",light)):
        v=tokens(mode,seed)
        row[mode]={k:v[k] for k in ("bg","panel","cyan","top","text")}
        selector=((':root, :root[data-theme="dark"]' if mode=="dark" else ':root[data-theme="light"]') if key=="sage" else f':root[data-theme="{mode}"][data-palette="{key}"]')
        styles.append(selector+" {\n color-scheme: "+mode+";\n"+"\n".join(f" --{k}:{value};" for k,value in v.items())+"\n}")
    catalog.append(row)
styles.append(':root {scrollbar-color:var(--stroke) var(--panel2)}\n::selection {background:var(--cyan);color:var(--primary-text)}')
(ROOT/'frontend/src/theme.css').write_text('\n'.join(styles)+'\n')
(ROOT/'frontend/src/paletteCatalog.ts').write_text('// Generated by scripts/generate_themes.py.\nexport const PALETTES = '+json.dumps(catalog,indent=2)+' as const;\nexport type PaletteId = typeof PALETTES[number]["id"];\nexport type ThemeMode = "light" | "dark";\n')
# Pre-paint root attributes apply saved palette before React mounts. Preserve old theme preference.
p=ROOT/'frontend/index.html'
s=p.read_text();ids=json.dumps([x["id"] for x in catalog],separators=(',',':'))
script='try{var r=document.documentElement,p=localStorage.getItem("faultlens-palette");r.dataset.theme=localStorage.getItem("faultlens-theme")==="light"?"light":"dark";r.dataset.palette='+ids+'.includes(p)?p:"sage"}catch(e){document.documentElement.dataset.theme="dark";document.documentElement.dataset.palette="sage"}'
s=re.sub(r'<script>try\{.*?</script>',lambda _: '<script>'+script+'</script>',s,count=1,flags=re.S)
p.write_text(s)
print(f'Generated {len(catalog)} families / {len(catalog)*2} combinations.')
