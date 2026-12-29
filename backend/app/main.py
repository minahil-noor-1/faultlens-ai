from pathlib import Path
import os
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .config import ROOT, MODES, DEFAULT_MODELS, DEFAULT_PROVIDER, KEYS
from .data import CASES, public_case
from .engine import AGENTS
from .retrieval import knowledge,KNOWLEDGE
from .providers import Client, ProviderError
from .service import Service
from .store import Store
from .public_demo import PUBLIC_DEMO, DemoMiddleware, current

app=FastAPI(title="FaultLens AI",version="1.3.2",description="Evidence-based multi-agent incident investigation simulator.")
app.add_middleware(DemoMiddleware)
service=Service() if not PUBLIC_DEMO else None
def get_service():
    if not PUBLIC_DEMO: return service
    workspace=current.get()
    if workspace is None: raise HTTPException(503,"No active browser demo workspace.")
    with workspace.lock:
        if "service" not in workspace.data:
            workspace.data["service"]=Service(Store(workspace.directory/"faultlens.sqlite3",retain=12),workspace=workspace)
        return workspace.data["service"]
Provider=Literal["demo","groq","openrouter"]
Mode=Literal["direct","cot","few_shot","self_consistency","tot","react","react_reflection"]
class RunRequest(BaseModel):
    case_id:str
    mode:Mode="react_reflection"
    provider:Provider="demo"
    model:str|None=Field(default=None,max_length=160)
    execution:Literal["investigation","lab"]="investigation"
    fixed:bool=True
    rag:bool=True
    lab_adapt:bool=False
    inject_event:bool=True
    reflect:bool=True
    memory:bool=True
    seed:int=Field(default=42,ge=0,le=999999)
    budget:int=Field(default=40,ge=10,le=60)
class BenchmarkRequest(BaseModel):
    case_ids:list[str]=Field(default_factory=lambda:[c["id"] for c in CASES.values() if c["benchmark"]],min_length=1,max_length=len(CASES))
    modes:list[Mode]=Field(default_factory=lambda:list(MODES),min_length=1,max_length=7)
    provider:Provider="demo"
    model:str|None=Field(default=None,max_length=160)
    rag:bool=True
    repeats:int=Field(default=1,ge=1,le=3)
    fixed:bool=True
    seed:int=Field(default=42,ge=0,le=999999)
class ComparisonRequest(BaseModel):
    case_id:str
    rag:bool=True
    factor:Literal["late_evidence","reflection","rag"]="late_evidence"
    mode:Mode="react_reflection"
    provider:Provider="demo"
    model:str|None=Field(default=None,max_length=160)
    seed:int=Field(default=42,ge=0,le=999999)
    budget:int=Field(default=40,ge=10,le=60)
class TestRequest(BaseModel):
    provider:Provider
    model:str|None=None
@app.get("/api/health")
def health():return {"status":"ok","version":"1.3.2","public_demo":PUBLIC_DEMO,"orchestrator":"LangGraph","case_count":len(CASES),"knowledge_documents":len(KNOWLEDGE)}
@app.get("/api/config")
def config():
    return {"public_demo":PUBLIC_DEMO,"benchmark_limit":120 if PUBLIC_DEMO else None,"agents":AGENTS,"modes":MODES,"default_provider":DEFAULT_PROVIDER if DEFAULT_PROVIDER in DEFAULT_MODELS else "demo",
            "providers":[{"id":"demo","label":"Offline rule-based simulator","configured":True,"model":DEFAULT_MODELS["demo"]},
                         *[{"id":p,"label":p.title(),"configured":bool(os.getenv(KEYS[p])),"model":DEFAULT_MODELS[p]} for p in KEYS if not PUBLIC_DEMO]]}
@app.get("/api/cases")
def cases():return [public_case(c,True) for c in CASES.values()]
@app.get("/api/knowledge")
def search_knowledge(q:str=""):
    return {"total":len(KNOWLEDGE),"algorithm":"BM25","hits":knowledge(q,limit=12) if q.strip() else KNOWLEDGE}
@app.post("/api/runs")
def run(req:RunRequest):
    if req.case_id not in CASES:raise HTTPException(404,"Case not found")
    try:Client(req.provider,req.model)
    except ProviderError as e:raise HTTPException(400,str(e))
    return get_service().start(req.model_dump())
@app.post("/api/benchmarks")
def benchmark(req:BenchmarkRequest):
    if PUBLIC_DEMO and len(req.case_ids)*len(req.modes)*req.repeats>120: raise HTTPException(422,"Public demo limit: 120 benchmark executions per batch. Select fewer cases, methods or repeats.")
    if any(cid not in CASES for cid in req.case_ids):raise HTTPException(400,"Unknown case identifier")
    if len(set(req.case_ids))!=len(req.case_ids) or len(set(req.modes))!=len(req.modes):raise HTTPException(400,"Duplicate case or method")
    try:Client(req.provider,req.model)
    except ProviderError as e:raise HTTPException(400,str(e))
    return get_service().start(req.model_dump(),"benchmark")
@app.post("/api/comparisons")
def start_comparison(req:ComparisonRequest):
    if req.case_id not in CASES:raise HTTPException(404,"Case not found")
    try:Client(req.provider,req.model)
    except ProviderError as e:raise HTTPException(400,str(e))
    return get_service().start(req.model_dump(),"comparison")
@app.get("/api/comparisons")
def comparison_history():
    return [{k:j[k] for k in ("id","created","status","request","progress","total")} for j in get_service().store.list("comparisons",50)]
@app.get("/api/jobs/{id}")
def get_job(id:str):
    j=get_service().get(id)
    if not j:raise HTTPException(404,"Job not found")
    return j
@app.post("/api/jobs/{id}/cancel")
def cancel(id:str):
    if not get_service().cancel(id):raise HTTPException(409,"Job is not active")
    return {"cancel_requested":True}
@app.get("/api/runs")
def history():
    return [{"id":j["id"],"created":j["created"],"status":j["status"],"request":j["request"],"diagnosis":j.get("result",{}).get("diagnosis"),"metrics":j.get("result",{}).get("metrics")} for j in get_service().store.list("runs")]
@app.get("/api/benchmarks")
def benchmark_history():
    return [{"id":j["id"],"created":j["created"],"status":j["status"],"request":j["request"],"progress":j["progress"],"total":j["total"],"aggregate":j.get("aggregate",[])} for j in get_service().store.list("benchmarks",30)]
@app.get("/api/memory")
def memory():return get_service().store.list("episodes",100)
@app.post("/api/provider/test")
def provider_test(req:TestRequest):
    try:
        cli=Client(req.provider,req.model)
        if req.provider=="demo":return {"status":"pass","mode":"demo","message":"Offline execution uses no LLM calls."}
        out,meta=cli.invoke('Return a JSON object with status equal to "OK".',{"test":"connection"},0.1)
        if out.get("status")!="OK":raise ProviderError("Unexpected test output.")
        return {"status":"pass","response":out,"metadata":meta}
    except ProviderError as e:raise HTTPException(400,str(e))

dist=ROOT/"frontend"/"dist"
if dist.exists():
    app.mount("/assets",StaticFiles(directory=dist/"assets"),name="assets")
    @app.get("/favicon.svg",include_in_schema=False)
    def favicon(): return FileResponse(dist/"favicon.svg")
    @app.get("/{path:path}",include_in_schema=False)
    def frontend(path:str):
        if path.startswith("api/"):raise HTTPException(404,"API route not found")
        return FileResponse(dist/"index.html")
else:
    @app.get("/",include_in_schema=False)
    def root():return {"status":"Frontend not built. Run setup_windows.bat.","api":"/docs"}
