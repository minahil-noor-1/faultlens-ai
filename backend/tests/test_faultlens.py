import json, tempfile, time, unittest, sqlite3
from pathlib import Path
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from app.config import MODES
from app.data import CASES, public_case
from app.engine import Context, reason, normalize, deterministic_review
from app.providers import Client, ProviderError, Cancelled
from app.service import Service
from app.store import Store
from app.evaluation import aggregate

def request(case="F-001",mode="react_reflection",execution="investigation",**kw):
    return {"case_id":case,"mode":mode,"provider":"demo","execution":execution,"fixed":True,"memory":True,"reflect":True,"inject_event":True,**kw}
class TestFaultLens(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"test.db"
        self.store=Store(self.path);self.service=Service(self.store)
    def tearDown(self):
        self.service.executor.shutdown(wait=True);self.tmp.cleanup()
    def test_adaptation_reflection(self):
        r=self.service.execute(request())
        self.assertFalse(r["metrics"]["initial_correct"])
        self.assertTrue(r["metrics"]["correct"])
        self.assertTrue(r["metrics"]["improved"])
        self.assertTrue(r["event_released"])
        self.assertEqual(r["action_status"],"simulated_applied")
        self.assertTrue(any(t["kind"]=="adaptation" for t in r["trace"]))
        self.assertTrue(any(t["kind"]=="reflection" and t["message_type"]=="FEEDBACK" for t in r["trace"]))
        self.assertTrue(any(t["kind"]=="revision" for t in r["trace"]))
        self.assertTrue(any(t["details"].get("short_term_memory") for t in r["trace"]))
        senders={t["sender"] for t in r["trace"]}
        self.assertTrue({"investigator","analyst","planner","critic"}.issubset(senders))
        self.assertGreater(r["metrics"]["tool_calls"],0)
    def test_memory_persistence_and_changes_query(self):
        one=self.service.execute(request())
        self.assertTrue(one["episode_saved"]["verified_in_synthetic_evaluation"])
        reopened=Store(self.path)
        self.assertEqual(len(reopened.list("episodes")),1)
        two=self.service.execute(request())
        self.assertTrue(two["memory_used"])
        a=next(t for t in one["trace"] if t["kind"]=="action" and t["sender"]=="investigator")
        b=next(t for t in two["trace"] if t["kind"]=="action" and t["sender"]=="investigator")
        self.assertNotEqual(a["summary"],b["summary"])
    def test_all_modes_five_cases(self):
        rows=[]
        for cid in list(CASES)[:5]:
            for mode in MODES:
                r=self.service.execute(request(cid,mode,"lab",memory=False))
                self.assertIn(r["diagnosis"]["hypothesis_id"],[h["id"] for h in CASES[cid]["hypotheses"]]+["unknown"])
                self.assertEqual(r["metrics"]["llm_calls"],0)
                self.assertGreaterEqual(r["metrics"]["reasoning_steps"],1)
                rows.append({"mode":mode,"case_id":cid,"status":"completed","metrics":r["metrics"]})
        self.assertEqual(len(rows),35)
        self.assertEqual(len(aggregate(rows)),7)
        self.assertEqual(self.store.list("episodes"),[])
    def test_independent_mechanisms(self):
        c=CASES["F-001"]
        outputs={}
        for mode in MODES:
            ctx=Context(c,Client("demo"),fixed=True)
            d=reason(ctx,mode);outputs[mode]=(ctx,d)
        self.assertEqual(outputs["direct"][0].decision_count,1)
        self.assertEqual(sum(v["votes"] for v in outputs["self_consistency"][0].votes),3)
        branches=outputs["tot"][0].branches
        self.assertEqual({b["depth"] for b in branches},{1,2})
        self.assertEqual(len({b["id"] for b in branches}),len(branches))
        self.assertGreater(outputs["react"][0].tools,0)
        self.assertTrue(outputs["react_reflection"][0].reflections)
        self.assertNotEqual(outputs["direct"][1]["hypothesis_id"],outputs["cot"][1]["hypothesis_id"])
    def test_inconclusive_case(self):
        r=self.service.execute(request("F-008"))
        self.assertEqual(r["diagnosis"]["hypothesis_id"],"unknown")
        self.assertEqual(r["action_status"],"pending_evidence")
    def test_evidence_gating(self):
        c=Context(CASES["F-001"],Client("demo"))
        self.assertIsNone(c.retrieve("E105","investigator"))
        self.assertNotIn("E105",c.observed)
        c.release_event();self.assertIn("E105",c.observed)
    def test_invalid_citation(self):
        ctx=Context(CASES["F-001"],Client("demo"))
        d=normalize(ctx,{"hypothesis_id":"label_swap","evidence_ids":["E105","fake"],"summary":"Unsupported claim"})
        self.assertEqual(len(d["invalid_evidence_ids"]),2)
        self.assertTrue(deterministic_review(ctx,d))
        self.assertNotIn("ground_truth",str(public_case(CASES["F-001"],True)))
    def test_cancelled(self):
        with self.assertRaises(Cancelled):self.service.execute(request(),cancel=lambda:True)
    def test_async_benchmark(self):
        j=self.service.start({"case_ids":["F-001"],"modes":list(MODES),"provider":"demo","model":"rule-engine-v1","fixed":True,"repeats":2,"seed":42},"benchmark")
        for _ in range(200):
            r=self.service.get(j["id"])
            if r["status"] not in ("queued","running"): break
            time.sleep(.02)
        self.assertEqual(r["status"],"completed")
        self.assertEqual(r["progress"],14)
        self.assertEqual(len(r["aggregate"]),7)
        self.assertTrue(all(a["agreement"] is not None for a in r["aggregate"]))
    def test_real_provider_http_contract_mock(self):
        calls=[]
        def handler(req):
            calls.append(json.loads(req.content))
            self.assertEqual(req.url.host,"api.groq.com")
            self.assertEqual(req.headers["authorization"],"Bearer test-key")
            return httpx.Response(200,json={"choices":[{"message":{"content":json.dumps({"hypothesis_id":"label_swap","evidence_ids":["E105"],"summary":"Batch inspection confirms label conflict."})}}],"model":"mock-model","usage":{"prompt_tokens":10,"completion_tokens":5}})
        with patch.dict("os.environ",{"GROQ_API_KEY":"test-key"}):
            cli=Client("groq","test-model",httpx.MockTransport(handler))
            ctx=Context(CASES["F-001"],cli,fixed=True)
            d=reason(ctx,"direct")
            self.assertEqual(d["hypothesis_id"],"label_swap")
            self.assertEqual(ctx.result_metrics()["llm_calls"],1)
            self.assertEqual(ctx.result_metrics()["prompt_tokens"],10)
            self.assertIn("hypotheses",json.loads(calls[0]["messages"][1]["content"]))
    def test_provider_error_never_fabricates(self):
        with patch.dict("os.environ",{"GROQ_API_KEY":"test-key"}):
            cli=Client("groq","test-model",httpx.MockTransport(lambda req:httpx.Response(429,json={})))
            with self.assertRaises(ProviderError):reason(Context(CASES["F-001"],cli,fixed=True),"direct")
    def test_all_hosted_method_contracts_mock(self):
        # A scripted HTTP fixture checks orchestration/schema transport, not model quality.
        def handler(req):
            body=json.loads(req.content);task=body["messages"][0]["content"];payload=json.loads(body["messages"][1]["content"])
            hypotheses=payload["hypotheses"]
            obs=payload["observations"]
            tags={t for r in obs for t in r["tags"]}
            ranked=sorted(hypotheses,key=lambda h:-(2*len(tags & set(h["support"]))-3*len(tags & set(h["contradict"]))))
            h=ranked[0];ids=[r["id"] for r in obs if set(r["tags"]) & set(h["support"])]
            diagnosis={"hypothesis_id":h["id"] if ids else "unknown","evidence_ids":ids,"summary":"Scripted transport-contract fixture"}
            if "branch_ids" in task:out={"branch_ids":[x["id"] for x in ranked]}
            elif "Select one ReAct action" in task:
                unseen=[r for r in payload["available_record_catalog"] if not r["observed"]]
                if unseen:out={"action":"inspect","record_id":unseen[0]["id"]}
                elif h["id"] not in payload["checked_hypotheses"]:out={"action":"check","hypothesis_id":h["id"]}
                else:out={"action":"finish",**diagnosis}
            elif "Return approve" in task:out={"approve":not payload["validator_issues"],"issues":payload["validator_issues"]}
            elif "Return action and summary" in task:
                chosen=payload["diagnosis"]["hypothesis_id"];action=next((x["action"] for x in hypotheses if x["id"]==chosen),"request_more_evidence");out={"action":action,"summary":"Fixture action"}
            elif "Return record_id" in task:out={"record_id":next(r["id"] for r in payload["available_record_catalog"] if not r["observed"])}
            else:out=diagnosis
            return httpx.Response(200,json={"choices":[{"message":{"content":json.dumps(out)}}],"model":"mock-contract-model","usage":{"prompt_tokens":12,"completion_tokens":8}})
        with patch.dict("os.environ",{"OPENROUTER_API_KEY":"fixture"}):
            client=Client("openrouter","openrouter/free",httpx.MockTransport(handler))
            for mode in MODES:
                r=self.service.execute(request(mode=mode,execution="lab",memory=False,provider="openrouter"),client=client)
                self.assertGreater(r["metrics"]["llm_calls"],0)
            r=self.service.execute(request(memory=False,provider="openrouter"),client=client)
            self.assertTrue(r["metrics"]["correct"])
            self.assertGreater(r["metrics"]["llm_calls"],3)
            with self.assertRaises(ProviderError):Client("openrouter","paid/model")
    def test_connection_closes_and_removes_file(self):
        # Regression for Windows [WinError 32]: a sqlite3 transaction context
        # alone never closes the connection. Check explicit disposal as well as
        # actual filesystem removal after commit and exceptional rollback.
        path=Path(self.tmp.name)/"closure.db"
        store=Store(path)
        with store.connect() as db:
            db.execute("INSERT INTO runs VALUES (?,?,?)",("test","now","{}"))
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")
        with self.assertRaises(RuntimeError):
            with store.connect() as failed:
                failed.execute("INSERT INTO runs VALUES (?,?,?)",("rollback","now","{}"))
                raise RuntimeError("rollback")
        with self.assertRaises(sqlite3.ProgrammingError):
            failed.execute("SELECT 1")
        self.assertIsNone(store.get("runs","rollback"))
        self.assertEqual(store.get("runs","test"),{})
        path.unlink()
        self.assertFalse(path.exists())
    def test_expanded_data_and_every_method(self):
        from app.evaluation import TRUTH
        self.assertEqual(len(CASES),60)
        self.assertEqual(sum(len(c["records"]) for c in CASES.values()),675)
        ids=[r["id"] for c in CASES.values() for r in c["records"]]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(set(CASES),set(TRUTH))
        for cid,c in CASES.items():
            self.assertIn(TRUTH[cid],{h["id"] for h in c["hypotheses"]}|{"unknown"})
            self.assertTrue(any(r["phase"]=="late" for r in c["records"]))
            for mode in MODES:
                row=self.service.execute(request(cid,mode,"lab",memory=False,fixed=True))
                self.assertIn(row["diagnosis"]["hypothesis_id"],{h["id"] for h in c["hypotheses"]}|{"unknown"})
            # Exercise every incident through the full adaptive four-agent workflow.
            run=self.service.execute(request(cid,"react_reflection","investigation",memory=False,inject_event=True,reflect=True))
            self.assertTrue(run["metrics"]["correct"],cid)
            self.assertTrue(run["metrics"]["validator_pass"],cid)
            self.assertEqual(run["action_status"],"pending_evidence" if TRUTH[cid]=="unknown" else "simulated_applied")
    def test_actual_invocations_event_order(self):
        r=self.service.execute(request(memory=False))
        events=r["trace"]
        self.assertEqual([e["seq"] for e in events],list(range(1,len(events)+1)))
        starts=[e for e in events if e["kind"]=="working"]
        decisions=[e for e in events if e["kind"]=="decision"]
        self.assertEqual(len(starts),len(decisions))
        self.assertTrue(all(a["seq"]<b["seq"] and a["sender"]==b["sender"] for a,b in zip(starts,decisions)))
        self.assertTrue(events[0]["details"]["records"])
        self.assertTrue(events[0]["details"]["scores"])
        self.assertTrue(any(e["kind"]=="adaptation" for e in events))
        self.assertTrue(any(e["kind"]=="revision" for e in events))
    def test_paired_interventions_and_persistence(self):
        from app.comparison import arms
        for factor,flag in (("late_evidence","inject_event"),("reflection","reflect")):
            req={"case_id":"F-001","factor":factor,"mode":"react_reflection","provider":"demo","seed":73}
            a,b=arms(req)
            changed={k for k in a[2] if a[2][k]!=b[2][k]}
            self.assertEqual(changed,{flag})
            self.assertFalse(a[2]["memory"]);self.assertFalse(b[2]["memory"])
            started=self.service.start(req,"comparison")
            for _ in range(200):
                job=self.service.get(started["id"])
                if job["status"] not in ("queued","running"):break
                time.sleep(.01)
            self.assertEqual(job["status"],"completed")
            self.assertEqual(job["progress"],2)
            self.assertEqual(job["comparison"]["correctness_delta"],1)
            self.assertTrue(job["comparison"]["diagnosis_changed"])
            self.assertEqual({e["arm"] for e in job["events"]},{"baseline","intervention"})
            self.assertEqual(Store(self.path).get("comparisons",job["id"])["comparison"],job["comparison"])
            if factor=="reflection":
                self.assertTrue(job["comparison"]["action_changed"])
            else:
                self.assertEqual(len(job["comparison"]["only_intervention"]),3)
        self.assertEqual(self.store.list("episodes"),[])
    def test_all_paired_cases(self):
        from app.comparison import arms,compare
        for cid in CASES:
            for factor in ("late_evidence","reflection"):
                rows=[]
                for arm,label,req in arms({"case_id":cid,"factor":factor,"mode":"react_reflection","provider":"demo"}):
                    r=self.service.execute(req)
                    rows.append({"arm":arm,"status":"completed","result":r})
                d=compare(rows)
                self.assertIsNotNone(d)
                self.assertIn(d["correctness_delta"],[-1,0,1])
                self.assertEqual(d["delta"]["llm_calls"],0)
        self.assertEqual(self.store.list("episodes"),[])
    def test_comparison_partial_no_fabricated_delta(self):
        original=self.service.execute
        def execute(req,*args,**kwargs):
            if req["inject_event"]:raise ProviderError("fixture second arm fails")
            return original(req,*args,**kwargs)
        with patch.object(self.service,"execute",side_effect=execute):
            started=self.service.start({"case_id":"F-001","factor":"late_evidence","mode":"react_reflection","provider":"demo"},"comparison")
            for _ in range(200):
                job=self.service.get(started["id"])
                if job["status"] not in ("queued","running"):break
                time.sleep(.01)
        self.assertEqual(job["status"],"partial")
        self.assertEqual([r["status"] for r in job["rows"]],["completed","failed"])
        self.assertIsNone(job["comparison"])
        self.assertEqual(self.store.get("comparisons",job["id"])["status"],"partial")
    def test_api(self):
        from app.main import app
        with TestClient(app) as client:
            self.assertEqual(client.get("/api/health").json()["status"],"ok")
            self.assertEqual(client.post("/api/comparisons",json={"case_id":"missing"}).status_code,404)
            self.assertEqual(client.post("/api/comparisons",json={"case_id":"F-001","factor":"wrong"}).status_code,422)
            self.assertIsInstance(client.get("/api/comparisons").json(),list)
            self.assertEqual(len(client.get("/api/cases").json()),60)
            self.assertEqual(client.post("/api/runs",json={"case_id":"missing"}).status_code,404)
            self.assertEqual(client.post("/api/provider/test",json={"provider":"demo"}).json()["status"],"pass")
if __name__=="__main__":unittest.main()
