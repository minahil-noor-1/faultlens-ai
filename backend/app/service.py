from __future__ import annotations
import copy, threading, uuid
from concurrent.futures import ThreadPoolExecutor
from .config import MODES
from fastapi import HTTPException
from .public_demo import PUBLIC_DEMO, current
from .comparison import arms, compare
from .data import CASES, EXAMPLES
from .engine import Context, investigation, reason
from .evaluation import score, aggregate
from .providers import Client, ProviderError, Cancelled
from .store import Store, now

_public_executor=ThreadPoolExecutor(max_workers=1,thread_name_prefix="faultlens-demo") if PUBLIC_DEMO else None
_public_slots=threading.BoundedSemaphore(3)

class Service:
    def __init__(self,store=None,workspace=None):
        self.store=store or Store(); self.jobs={}; self.lock=threading.RLock()
        self.workspace=workspace
        self.executor=_public_executor if workspace else ThreadPoolExecutor(max_workers=2,thread_name_prefix="faultlens")
    def start(self,request,kind="run"):
        id=uuid.uuid4().hex[:12]
        job={"id":id,"kind":kind,"status":"queued","created":now(),"request":request,"events":[],"rows":[],"progress":0,"total":1,"cancel_requested":False}
        with self.lock:
            if self.workspace:
                if any(j["status"] in ("queued","running") for j in self.jobs.values()):
                    raise HTTPException(429,"Finish or cancel the active demo job before starting another.")
                if not _public_slots.acquire(blocking=False):
                    raise HTTPException(429,"The public demo is busy. Try again shortly.")
                with self.workspace.lock: self.workspace.data["background"]=self.workspace.data.get("background",0)+1
            self.jobs[id]=job
        try: self.executor.submit(self._public_work if self.workspace else self.work,id)
        except Exception:
            with self.lock: self.jobs.pop(id,None)
            if self.workspace:
                with self.workspace.lock: self.workspace.data["background"]-=1
                _public_slots.release()
            raise

        return {"id":id,"kind":kind,"status":"queued"}
    def _public_work(self,id):
        try: self.work(id)
        finally:
            with self.lock:
                # Terminal snapshots are already safely stored in the session SQLite file.
                self.jobs.pop(id,None)
            with self.workspace.lock: self.workspace.data["background"]-=1
            _public_slots.release()
    def update(self,id,**fields):
        with self.lock:
            j=self.jobs[id]
            # Save a terminal snapshot before exposing completion to polling clients.
            # This keeps run history/export available as soon as completion is shown.
            if fields.get("status") in ("completed","partial","cancelled","failed"):
                final={**j,**fields}
                self.store.save({"run":"runs","benchmark":"benchmarks","comparison":"comparisons"}[j["kind"]],final)
            j.update(fields)
    def event(self,id,event):
        with self.lock:self.jobs[id]["events"].append(copy.deepcopy(event))
    def cancelled(self,id):
        with self.lock:return self.jobs[id]["cancel_requested"]
    def get(self,id):
        with self.lock:
            if id in self.jobs:return copy.deepcopy(self.jobs[id])
        return self.store.get("runs",id) or self.store.get("benchmarks",id) or self.store.get("comparisons",id)
    def cancel(self,id):
        with self.lock:
            j=self.jobs.get(id)
            if not j or j["status"] not in ("queued","running"):return False
            j["cancel_requested"]=True
            return True
    def execute(self,request,notify=None,cancel=None,client=None):
        case=CASES[request["case_id"]]
        client=client or Client(request["provider"],request.get("model"))
        memory=self.store.relevant(case) if request.get("memory",False) and request["execution"]=="investigation" else []
        fixed=request["execution"]=="lab" and request.get("fixed",True)
        ctx=Context(case,client,seed=request.get("seed",42),fixed=fixed,memories=memory,notify=notify,cancel=cancel,budget=request.get("budget",40),rag=request.get("rag",True))
        if request["execution"]=="investigation":
            result=investigation(ctx,request["mode"],request.get("inject_event",True),request.get("reflect",True))
            d=result["diagnosis"]; initial=result["initial_diagnosis"]; plan=result["plan"]
        else:
            d=reason(ctx,request["mode"])
            initial=ctx.reflections[0]["diagnosis"] if ctx.reflections else d;plan=None
            released=False
            if not fixed and request.get("lab_adapt",False):
                previous=d; released=ctx.release_event()
                if released:
                    ctx.checked.clear()
                    d=reason(ctx,request["mode"],["New audit evidence has arrived. Re-evaluate the provisional diagnosis."])
                    ctx.log("revision","analyst","orchestrator","PROPOSE","Re-ran selected reasoning method after evidence release.",{"before":previous,"after":d,"trigger":"New audit evidence","new_records":[r["id"] for r in ctx.observed.values() if r["phase"]=="late"]})
            result={"diagnosis":d,"initial_diagnosis":initial,"action_status":"not_applicable","rounds":ctx.reasoning_pass,"event_released":released}
        metrics=score(ctx,d,initial,plan)
        result.update({"case_id":case["id"],"title":case["title"],"mode":request["mode"],"provider":client.provider,"model":client.model,"execution":request["execution"],
                       "metrics":metrics,"trace":ctx.trace,"observed":list(ctx.observed.values()),"branches":ctx.branches,"votes":ctx.votes,"reflections":ctx.reflections,"memory_used":memory,
                       "scores":ctx.scores(),"model_calls":ctx.calls,"rag_enabled":ctx.rag,"retrieved_procedures":ctx.knowledge,"examples":EXAMPLES if request["mode"]=="few_shot" else []})
        if request.get("memory") and request["execution"]=="investigation" and metrics["correct"] and metrics["validator_pass"] and result["action_status"]=="simulated_applied":
            ids=set(d["evidence_ids"]);records=[r for r in ctx.observed.values() if r["id"] in ids]
            episode={"id":uuid.uuid4().hex[:12],"created":now(),"case_id":case["id"],"title":case["title"],"category":case["category"],"hypothesis":d["hypothesis_id"],"label":d["label"],
                     "departments":sorted({r["department"] for r in records}),"preferred_department":records[-1]["department"] if records else "Quality",
                     "action":plan["action"],"evidence_ids":d["evidence_ids"],"lesson":d["summary"],"source_provider":client.provider,"verified_in_synthetic_evaluation":True}
            self.store.save("episodes",episode);result["episode_saved"]=episode
            ctx.log("memory","orchestrator","all","INFORM","Verified synthetic episode saved in SQLite.",{"episode_id":episode["id"]})
        return result
    def work(self,id):
        job=self.get(id); request=job["request"]
        self.update(id,status="running")
        try:
            if self.cancelled(id): raise Cancelled("Cancelled before execution.")
            client=Client(request["provider"],request.get("model"))
            if job["kind"]=="run":
                result=self.execute(request,lambda e:self.event(id,e),lambda:self.cancelled(id),client)
                self.update(id,status="completed",progress=1,result=result)
            elif job["kind"]=="comparison":
                self.update(id,total=2)
                for arm,label,req in arms(request):
                    if self.cancelled(id):raise Cancelled("Comparison cancelled; completed arm retained.")
                    self.update(id,current_arm=arm)
                    try:
                        result=self.execute(req,notify=lambda e:self.event(id,{**e,"arm":arm}),
                                            cancel=lambda:self.cancelled(id),client=client)
                        row={"arm":arm,"label":label,"request":req,"status":"completed","result":result}
                    except Cancelled:raise
                    except Exception as e:
                        row={"arm":arm,"label":label,"request":req,"status":"failed","error":str(e)}
                    with self.lock:
                        j=self.jobs[id];j["rows"].append(row);j["progress"]=len(j["rows"])
                        j["comparison"]=compare(j["rows"])
                    if row["status"]=="failed":
                        self.update(id,status="partial",error="An arm failed; no complete paired comparison is available.")
                        return
                self.update(id,status="completed",current_arm=None)
            else:
                cases=request["case_ids"]; modes=request["modes"]; reps=request["repeats"]
                self.update(id,total=len(cases)*len(modes)*reps)
                for rep in range(reps):
                    for case_id in cases:
                        for mode in modes:
                            if self.cancelled(id):raise Cancelled("Benchmark cancelled; completed runs retained.")
                            req={"case_id":case_id,"mode":mode,"provider":client.provider,"model":client.model,"execution":"lab","fixed":request["fixed"],"memory":False,"seed":request["seed"]+rep,"budget":40,"rag":request.get("rag",True)}
                            try:
                                result=self.execute(req,cancel=lambda:self.cancelled(id),client=client)
                                row={"case_id":case_id,"mode":mode,"repeat":rep+1,"status":"completed","metrics":result["metrics"],"diagnosis":result["diagnosis"],"trace":result["trace"]}
                            except Cancelled:raise
                            except Exception as e:
                                row={"case_id":case_id,"mode":mode,"repeat":rep+1,"status":"failed","error":str(e)}
                            with self.lock:
                                j=self.jobs[id];j["rows"].append(row);j["progress"]=len(j["rows"]);j["aggregate"]=aggregate(j["rows"])
                            if row["status"]=="failed" and any(x in row["error"].lower() for x in ["rate limit","rejected the api key","provider http 402","provider http 404"]):
                                self.update(id,status="partial",error="Provider availability or quota interrupted the batch; completed executions retained.")
                                return
                status="completed" if all(r["status"]=="completed" for r in self.get(id)["rows"]) else "partial"
                self.update(id,status=status)
        except Cancelled as e:self.update(id,status="cancelled",error=str(e))
        except Exception as e:self.update(id,status="failed",error=str(e))

