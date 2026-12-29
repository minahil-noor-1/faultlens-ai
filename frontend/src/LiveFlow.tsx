import React,{useEffect,useId,useMemo,useState} from 'react';
import {Activity,ArrowRight,BrainCircuit,CheckCircle2,Database,FastForward,FileSearch,GitBranch,Network,Pause,Play,RotateCcw,Search,ShieldCheck,SkipBack,SkipForward,Workflow} from 'lucide-react';

type Data=Record<string,any>;
const ACTIVE=['queued','running'];
const pretty=(s:any)=>String(s||'').replaceAll('_',' ');
const EMPTY:Data[]=[];
const NODES=[
 {id:'environment',name:'Evidence environment',role:'Records & events',x:360,y:50,color:'var(--agent-environment)',icon:Database},
 {id:'investigator',name:'Evidence investigator',role:'Collect evidence',x:132,y:153,color:'var(--agent-investigator)',icon:Search},
 {id:'analyst',name:'Root cause analyst',role:'Evaluate hypotheses',x:588,y:153,color:'var(--agent-analyst)',icon:BrainCircuit},
 {id:'orchestrator',name:'Shared state',role:'LangGraph orchestrator',x:360,y:224,color:'var(--agent-environment)',icon:Network},
 {id:'planner',name:'Resolution planner',role:'Propose mitigation',x:132,y:328,color:'var(--agent-planner)',icon:Workflow},
 {id:'critic',name:'Critical evaluator',role:'Review & reflect',x:588,y:328,color:'var(--agent-critic)',icon:ShieldCheck}
];
const NODE_BY_ID=Object.fromEntries(NODES.map(n=>[n.id,n]));
const nameOf=(id:string)=>NODE_BY_ID[id]?.name||(id==='all'?'All agents':pretty(id));
const KIND_COLORS:Record<string,string>={provider_retry:'var(--amber)',retrieval:'var(--agent-investigator)',method:'var(--purple)',react_step:'var(--amber)',working:'var(--blue)',decision:'var(--purple)',action:'var(--amber)',observation:'var(--agent-investigator)',adaptation:'var(--amber)',reflection:'var(--green)',revision:'var(--purple)',memory:'var(--green)',branch:'var(--purple)',reasoning:'var(--purple)',message:'var(--agent-investigator)',stop:'var(--green)'};
const labelOf=(event:Data)=>({provider_retry:'Provider recovery',retrieval:'Local retrieval',method:'Reasoning pass',react_step:'ReAct iteration',working:'Agent invocation',decision:'Agent decision',action:'Tool request',observation:'Evidence observed',adaptation:'New evidence broadcast',reflection:'Critic feedback',revision:'Revised decision',memory:'Memory operation',branch:'Hypothesis branch',reasoning:'Reasoning operation',message:'Agent message',stop:'Workflow stop'} as Record<string,string>)[event.kind]||pretty(event.kind);
export function usePlayback(job:Data|null) {
 const id=job?.id||'';
 const events:Data[]=job?.events?.length?job.events:job?.result?.trace||EMPTY;
 const running=!!job&&ACTIVE.includes(job.status);
 const [state,setState]=useState({id:'',cursor:0,playing:true,speed:1});
 const cursor=state.id===id?Math.min(state.cursor,events.length):0;
 const playing=state.id===id?state.playing:true;
 const speed=state.speed;
 useEffect(()=>{setState(s=>s.id===id?s:{...s,id,cursor:0,playing:true})},[id]);
 useEffect(()=>{
  if(!id||state.id!==id||!playing||cursor>=events.length)return;
  const delay=cursor===0?130:Math.round(680/speed);
  const timer=window.setTimeout(()=>setState(s=>s.id===id&&s.playing?{...s,cursor:Math.min(s.cursor+1,events.length)}:s),delay);
  return()=>window.clearTimeout(timer);
 },[id,state.id,playing,cursor,events.length,speed]);
 const visible=useMemo(()=>events.slice(0,cursor),[events,cursor]);
 const alter=(fields:Partial<typeof state>)=>setState(s=>({...s,id,...fields}));
 return {events,visible,cursor,playing,speed,running,caughtUp:cursor>=events.length,buffered:events.length-cursor,
   toggle:()=>alter({playing:!playing}),step:()=>alter({cursor:Math.min(cursor+1,events.length),playing:false}),
   back:()=>alter({cursor:Math.max(0,cursor-1),playing:false}),restart:()=>alter({cursor:0,playing:true}),
   latest:()=>alter({cursor:events.length,playing:true}),seek:(n:number)=>alter({cursor:Math.max(0,Math.min(n,events.length)),playing:false}),setSpeed:(speed:number)=>alter({speed})};
}
export type Playback=ReturnType<typeof usePlayback>;
export function visibleRecords(events:Data[],job:Data|null){
 const records=new Map<string,Data>();
 for(const e of events){
  const d=e.details||{};
  for(const r of d.records||[])if(r?.id)records.set(r.id,r);
  if(d.record?.id)records.set(d.record.id,d.record);
  // Saved v1.0 event logs only contain initial IDs. Use the saved record
  // payload when available, but only if that ID was explicitly observed.
  for(const id of d.record_ids||[]){
   if(e.kind==='observation'&&d.fixed_snapshot!==undefined&&!records.has(id)){
    const r=job?.result?.observed?.find((r:Data)=>r.id===id);
    if(r)records.set(id,r);
   }
  }
 }
 return [...records.values()];
}
function connection(from:string,to:string,offset=0){
 const a=NODE_BY_ID[from],b=NODE_BY_ID[to];
 if(!a||!b||from===to)return '';
 const dx=b.x-a.x,dy=b.y-a.y,dist=Math.hypot(dx,dy);
 const startScale=Math.min(103/(Math.abs(dx)||.001),35/(Math.abs(dy)||.001));
 const endScale=Math.min(107/(Math.abs(dx)||.001),38/(Math.abs(dy)||.001));
 const x1=a.x+dx*startScale,y1=a.y+dy*startScale,x2=b.x-dx*endScale,y2=b.y-dy*endScale;
 // Curvature distinguishes actual transfers and avoids putting long flows through the hub.
 let bend=offset||((Math.abs(dx)>350&&Math.abs(dy)<30)?42:Math.abs(dy)>170?24:13);
 const mx=(x1+x2)/2-dy/dist*bend,my=(y1+y2)/2+dx/dist*bend;
 return `M ${x1} ${y1} Q ${mx} ${my} ${x2} ${y2}`;
}
function EventDetails({event}:{event:Data}){
 const d=event.details||{},r=d.response||{};
 const rows:{label:string;value:string}[]=[];
 const put=(label:string,value:any)=>{if(value!==null&&value!==undefined&&String(value).trim())rows.push({label,value:String(value)})};
 if(event.kind==='working'){put('Task',d.task);put('Execution',d.provider==='demo'?'Offline rule engine':d.model||d.provider)}
 if(d.record){put('Record',d.record.id+' · '+d.record.department);put('Evidence',d.record.text)}
 if(d.records?.length)put('Initial records',d.records.map((x:Data)=>x.id+' · '+x.title).join(' | '))
 if(d.record_ids?.length&&!d.records?.length)put('Record references',d.record_ids.join(', '))
 if(r.record_id)put('Selected record',r.record_id)
 if(r.action)put('Selected action',pretty(r.action))
 if(r.hypothesis_id)put('Hypothesis',pretty(r.hypothesis_id))
 if(r.branch_ids?.length)put('Explored branches',r.branch_ids.map(pretty).join(', '))
 if(r.evidence_ids?.length)put('Citations',r.evidence_ids.join(', '))
 if(r.issues?.length&&event.kind!=='reflection')put('Issues',r.issues.join(' · '))
 if(r.approve!==undefined)put('Decision',r.approve?'Approved':'Revision requested')
 if(typeof r.summary==='string')put('Decision summary',r.summary)
 if(d.label)put('Hypothesis',d.label)
 if(d.score!==undefined)put('Observable score',d.score)
 if(d.action)put('Corrective action',pretty(d.action))
 if(d.approve!==undefined)put('Review',d.approve?'Approved':'Revision requested')
 if(d.issues?.length)put('Feedback',d.issues.join(' · '))
 if(d.before&&d.after){put('Previous',d.before.label);put('Revised',d.after.label)}
 if(d.episodes?.length)put('Memory retrieved',d.episodes.map((x:Data)=>x.title).join(', '))
 if(d.query)put('Retrieval query',d.query)
 if(d.hits?.length)put('Ranked matches',d.hits.map((x:Data)=>x.id+' · '+x.title).join(' | '))
 if(d.attempt)put('Provider attempt',d.attempt+' · '+d.status)
 if(d.reason)put('Recovery reason',d.reason)
 if(d.episode_id)put('Episode',d.episode_id)
 if(d.execution&&d.execution.provider!=='demo')put('Model',d.execution.actual_model||d.execution.requested_model)
 return <div className="flow-detail-grid">{rows.map((row,i)=><div key={i}><small>{row.label}</small><p>{row.value}</p></div>)}</div>
}
export function LiveFlow({job,playback}:{job:Data|null;playback:Playback}){
 const uid=useId().replaceAll(':',''),current=playback.visible.at(-1),color=KIND_COLORS[current?.kind]||'var(--cyan)';
 const sender=current?.sender||'',receiver=current?.receiver||'';
 const targets=current&&current.kind!=='working'?(receiver==='all'?['investigator','analyst','planner','critic'].filter(x=>x!==sender):[receiver].filter(x=>x!==sender)):[];
 const transfers=targets.map((to:string,i:number)=>({to,d:connection(sender,to,targets.length>1?10+i*8:0)})).filter((p:{d:string})=>p.d);
 const recordCount=visibleRecords(playback.visible,job).length;
 const decisionCount=playback.visible.filter(e=>e.kind==='decision').length;
 const reviews=playback.visible.filter(e=>e.kind==='reflection').length;
 const isPaused=!playback.playing;const reducedMotion=typeof window!=='undefined'&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 const playbackStatus=!job?'No run selected':isPaused?'Presentation paused':playback.buffered>0?(playback.running?'Receiving live events':'Playing captured events'):playback.running?'Waiting for the next actual event':'Playback complete';
 const completed=!!job&&!playback.running&&playback.caughtUp;
 return <section className="panel live-flow" aria-label="Live agent execution">
  <header className="panel-head flow-heading"><div><h3><Activity size={19}/> Agent execution studio</h3><p>{job?'Actual execution events, displayed in sequence.':'Start an investigation to follow each agent interaction.'}</p></div><span className={'flow-status '+(completed?'done':job?'on':'')}><i/>{playbackStatus}</span></header>
  <div className="flow-toolbar">
   <div className="flow-tools">
    <button className="icon-btn" title="Restart playback" aria-label="Restart playback" disabled={!job||!playback.events.length} onClick={playback.restart}><RotateCcw size={16}/></button>
    <button className="icon-btn" title="Previous event" aria-label="Previous event" disabled={!playback.cursor} onClick={playback.back}><SkipBack size={16}/></button>
    <button className="btn primary small flow-play" disabled={!job} onClick={playback.toggle}>{isPaused?<Play size={15}/>:<Pause size={15}/>} {isPaused?'Play':'Pause'}</button>
    <button className="icon-btn" title="Next event" aria-label="Next event" disabled={playback.caughtUp} onClick={playback.step}><SkipForward size={16}/></button>
    <button className="btn secondary small" disabled={!job||playback.caughtUp} onClick={playback.latest}><FastForward size={15}/> Latest</button>
   </div>
   <label className="flow-speed">Speed<select aria-label="Playback speed" value={playback.speed} onChange={e=>playback.setSpeed(+e.target.value)}><option value={.5}>0.5×</option><option value={1}>1×</option><option value={2}>2×</option><option value={4}>4×</option></select></label>
  </div>
  <div className="flow-progress"><input className="flow-scrubber" style={{'--seek-progress':(playback.events.length?100*playback.cursor/playback.events.length:0)+'%'} as React.CSSProperties} type="range" min="0" max={Math.max(playback.events.length,1)} value={playback.cursor} disabled={!playback.events.length} aria-label="Seek captured event" onChange={e=>playback.seek(+e.target.value)}/><small>{playback.cursor} / {playback.events.length} received events{playback.buffered>0?' · '+playback.buffered+' buffered':''}</small></div>
  <div className="flow-canvas" role="img" aria-label={current?`${nameOf(sender)} to ${nameOf(receiver)}: ${current.summary}`:'Agent communication topology'}>
   <svg className="flow-graph" viewBox="0 0 720 378" xmlns="http://www.w3.org/2000/svg">
    <defs>
     <pattern id={uid+'grid'} width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".8" fill="var(--graph-grid)" opacity=".45"/></pattern>
     <marker id={uid+'arrow'} viewBox="0 0 10 10" refX="9" refY="5" markerHeight="6" markerWidth="6" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill={color}/></marker>
     <filter id={uid+'glow'} x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="3" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    </defs>
    <rect width="720" height="378" rx="13" fill={'url(#'+uid+'grid)'}/>
    {NODES.filter(n=>n.id!=='orchestrator').map(n=><path key={n.id} d={connection('orchestrator',n.id,0)} stroke="var(--graph-edge)" opacity=".5" strokeDasharray="4 6" fill="none" strokeWidth="1.4"/>)}
    {transfers.map((p:{to:string;d:string})=><g key={current?.seq+'-'+p.to}><path d={p.d} fill="none" stroke={color} opacity=".16" strokeWidth="10"/><path d={p.d} fill="none" stroke={color} strokeWidth="2.5" markerEnd={'url(#'+uid+'arrow)'}/>{!isPaused&&!completed&&!reducedMotion&&<circle r="4.5" fill={color} filter={'url(#'+uid+'glow)'}><animateMotion path={p.d} dur={Math.max(.16,.58/playback.speed)+'s'} fill="freeze"/></circle>}</g>)}
    {NODES.map(n=>{const sending=sender===n.id,receiving=targets.includes(n.id),active=sending||receiving;const count=playback.visible.filter(e=>e.sender===n.id||e.receiver===n.id||e.receiver==='all'&&n.id!=='environment').length;
     const status=sending?(current?.kind==='working'?'Evaluating':current?.kind==='stop'?'Concluding':'Sending'):receiving?'Receiving':count?'Ready':'Waiting';
     return <g key={n.id} transform={`translate(${n.x-104} ${n.y-33})`} className={active?'flow-node active':'flow-node'}>
      <rect width="208" height="66" rx="11" fill={active?'var(--graph-active)':'var(--graph-node)'} stroke={active?n.color:'var(--stroke)'} strokeWidth={active?2.1:1.1}/>
      <rect x="0" y="11" width="3.5" height="44" rx="2" fill={n.color}/>
      <rect x="13" y="14" width="36" height="36" rx="9" fill={n.color} opacity=".13"/>
      <g transform="translate(21 22)" color={n.color}><n.icon size={20} strokeWidth={1.7}/></g>
      <text x="59" y="23" fill="var(--text)" fontWeight="700" fontSize="12.6">{n.name}</text>
      <text x="59" y="39" fill="var(--muted)" fontSize="10.3">{n.role}</text>
      <circle cx="62" cy="51" r="3" fill={active?n.color:count?'var(--green)':'var(--faint)'}/>
      <text x="70" y="54" fill={active?n.color:'var(--muted)'} fontSize="10" fontWeight={active?'650':'400'}>{status}</text>
      <text textAnchor="end" x="195" y="54" fill="var(--muted)" fontSize="9">{count}</text>
      {active&&!isPaused&&!completed&&!reducedMotion&&<rect className="active-halo" width="208" height="66" rx="11" fill="none" stroke={n.color} strokeWidth="2"/>}
     </g>})}
   </svg>
  </div>
  {current?<div className="flow-current" style={{'--event-color':color} as React.CSSProperties} aria-live="polite">
   <div className="flow-current-meta"><span className="flow-event-chip"><i/> {labelOf(current)}</span><span className="mono">#{String(current.seq).padStart(3,'0')}</span><span className="flow-route">{nameOf(sender)}<ArrowRight size={13}/>{nameOf(receiver)}</span></div>
   <h4>{current.summary}</h4><EventDetails event={current}/>
   </div>:<div className="flow-current waiting"><Network size={20}/><div><b>{job?'Waiting for the first captured event':'Agent communication will appear here'}</b><p>{job?'The backend will send the actual invocation and evidence messages as they occur.':'Choose any incident and begin an investigation or reasoning run.'}</p></div></div>}
  <div className="flow-stats"><span><FileSearch size={14}/><b>{recordCount}</b> observed records</span><span><GitBranch size={14}/><b>{decisionCount}</b> decisions</span><span><ShieldCheck size={14}/><b>{reviews}</b> reviews</span><span><CheckCircle2 size={14}/>{completed?'Caught up':'Presentation only'}</span></div>
 </section>
}
