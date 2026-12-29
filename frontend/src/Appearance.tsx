import React,{useRef,useState} from 'react';
import {Check,Moon,Palette,Sun,X} from 'lucide-react';
import {PALETTES,PaletteId,ThemeMode} from './paletteCatalog';
import './appearance.css';

const THEMES_KEY='faultlens-theme';
const PALETTE_KEY='faultlens-palette';
export function initialMode():ThemeMode{
 try{return localStorage.getItem(THEMES_KEY)==='light'?'light':'dark'}catch{return 'dark'}
}
export function initialPalette():PaletteId {
 try{return PALETTES.find(p=>p.id===localStorage.getItem(PALETTE_KEY))?.id||'sage'}catch{return 'sage'}
}
export function applyAppearance(mode:ThemeMode,palette:PaletteId) {
 const root=document.documentElement;
 root.dataset.theme=mode;
 root.dataset.palette=palette;
 const top=getComputedStyle(root).getPropertyValue('--top').trim();
 document.querySelector('meta[name="theme-color"]')?.setAttribute('content',top||PALETTES.find(p=>p.id===palette)![mode].top);
 // Preserve existing saved mode key and persist the independent palette choice.
 try{localStorage.setItem(THEMES_KEY,mode);localStorage.setItem(PALETTE_KEY,palette)}catch{}
}
type Colors=typeof PALETTES[number]['light']|typeof PALETTES[number]['dark'];
function Preview({colors,mode}:{colors:Colors;mode:ThemeMode}){
 return <span className="appearance-preview-part" aria-hidden="true">
  <span className="appearance-preview" style={{background:colors.bg,borderColor:colors.cyan}}>
   <span className="preview-nav" style={{background:colors.top}}><i style={{background:colors.cyan}}/><i style={{background:colors.cyan}}/><i style={{background:colors.cyan}}/></span>
   <span className="preview-main"><span className="preview-line" style={{background:colors.text}}/><span className="preview-panel" style={{background:colors.panel}}><i style={{background:colors.cyan}}/><i style={{background:colors.cyan}}/><i style={{background:colors.cyan}}/></span><span className="preview-pill" style={{background:colors.cyan}}/></span>
  </span>
  <span className="preview-label">{mode==='light'?'Light':'Dark'}</span>
 </span>
}
export function AppearancePicker({mode,onMode,palette,onPalette}:{mode:ThemeMode;onMode:(v:ThemeMode)=>void;palette:PaletteId;onPalette:(v:PaletteId)=>void}){
 const dialog=useRef<HTMLDialogElement>(null);
 const trigger=useRef<HTMLButtonElement>(null);
 const [expanded,setExpanded]=useState(false);
 const chosen=PALETTES.find(p=>p.id===palette)||PALETTES[0];
 function open(){dialog.current?.showModal();setExpanded(true)}
 function close(){dialog.current?.close()}
 return <>
  <button ref={trigger} type="button" className="theme-toggle palette-trigger" aria-label="Choose color palette" title={'Choose color palette · '+chosen.name} aria-haspopup="dialog" aria-expanded={expanded} onClick={open}>
   <Palette size={17}/><span className="palette-trigger-name">{chosen.name}</span><span className="palette-swatch" style={{background:chosen[mode].cyan}} aria-hidden="true"/>
  </button>
  <dialog ref={dialog} className="appearance-dialog" aria-labelledby="appearance-title" onClose={()=>{setExpanded(false);trigger.current?.focus()}} onClick={e=>{if(e.target===e.currentTarget)close()}}>
   <div className="appearance-inner">
    <header className="appearance-header"><div><h2 id="appearance-title">Appearance</h2><p>Choose a palette and mode.</p></div><button type="button" className="icon-btn" aria-label="Close appearance" title="Close" onClick={close}><X size={20}/></button></header>
    <div className="appearance-mode-row"><span className="appearance-label">Mode</span><div className="appearance-segment" role="group" aria-label="Theme mode">
     <button type="button" className={mode==='light'?'active':''} aria-pressed={mode==='light'} onClick={()=>onMode('light')}><Sun size={16}/> Light</button>
     <button type="button" className={mode==='dark'?'active':''} aria-pressed={mode==='dark'} onClick={()=>onMode('dark')}><Moon size={16}/> Dark</button>
    </div></div>
    <div className="appearance-grid" role="group" aria-label="Color palettes">
     {PALETTES.map(p=><button key={p.id} type="button" className={'palette-card '+(palette===p.id?'selected':'')} aria-pressed={palette===p.id} aria-label={p.name} onClick={()=>onPalette(p.id)}>
      <span className="palette-card-heading"><b>{p.name}</b><span className="palette-selected-mark" aria-hidden="true">{palette===p.id?<Check size={16}/>:null}</span></span>
      <span className="appearance-previews"><Preview colors={p.light} mode="light"/><Preview colors={p.dark} mode="dark"/></span>
     </button>)}
    </div>
    <footer className="appearance-footer"><small>Saved on this device</small><button type="button" className="btn primary small" onClick={close}>Done <Check size={15}/></button></footer>
   </div>
  </dialog>
 </>
}
