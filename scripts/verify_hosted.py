"""Run from any directory: python scripts/verify_hosted.py, with dependencies installed."""
import os,sys,time
from pathlib import Path
os.environ["PUBLIC_DEMO"]="1"
os.environ["PUBLIC_DEMO_COOKIE_SECURE"]="1"
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from fastapi.testclient import TestClient
from app.main import app
def ok(r):
    assert r.is_success,(r.status_code,r.text[:350])
    return r.json()
with TestClient(app,base_url="https://testserver") as a, TestClient(app,base_url="https://testserver") as b:
    assert a.get("/api/health").json()["case_count"]==60
    assert a.get("/").status_code==200
    assert b.get("/").status_code==200
    assert a.cookies.get("academic_demo_session")!=b.cookies.get("academic_demo_session")
    print("PASS: served app root, health, independent browser cookies")
    config=ok(a.get("/api/config"));assert config["public_demo"] and len(config["providers"])==1
    assert a.post("/api/provider/test",json={"provider":"groq"}).status_code==400
    assert a.post("/api/runs",json={"case_id":"F-001","provider":"demo"},headers={"Origin":"https://other.example"}).status_code==403
    assert a.post("/api/runs",content=b"x"*(512*1024+1),headers={"content-type":"application/json"}).status_code==413
    print("PASS: cloud calls, cross-origin writes and oversized body blocked")
    assert len(ok(a.get("/api/cases")))==60 and ok(a.get("/api/knowledge"))["total"]==40
    job=ok(a.post("/api/runs",json={"case_id":"F-001","mode":"react_reflection","provider":"demo","memory":True}))
    assert b.get("/api/jobs/"+job["id"]).status_code==404
    assert b.post("/api/jobs/"+job["id"]+"/cancel").status_code==409
    for _ in range(200):
        r=ok(a.get("/api/jobs/"+job["id"]))
        if r["status"] not in ("queued","running"):break
        time.sleep(.1)
    assert r["status"]=="completed",r.get("error")
    assert r["result"]["metrics"]["correct"]
    assert ok(a.get("/api/runs")) and not ok(b.get("/api/runs"))
    assert ok(a.get("/api/memory")) and not ok(b.get("/api/memory"))
    print("PASS: real offline LangGraph investigation, memory, history and job isolation")
    assert a.post("/api/benchmarks",json={"case_ids":[f"F-{i:03d}" for i in range(1,61)],"repeats":3}).status_code==422
    job=ok(a.post("/api/benchmarks",json={"case_ids":["F-001"],"modes":["direct","react_reflection"]}))
    for _ in range(200):
        r=ok(a.get("/api/jobs/"+job["id"]))
        if r["status"] not in ("queued","running"):break
        time.sleep(.1)
    assert r["status"]=="completed" and r["progress"]==2
    assert not ok(b.get("/api/benchmarks"))
    print("PASS: real small benchmark and batch limit")
print("Hosted FaultLens checks passed")
