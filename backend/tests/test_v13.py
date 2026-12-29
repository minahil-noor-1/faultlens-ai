import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import httpx
from app.providers import Client, ProviderError, parse_object
from app.data import CASES
from app.engine import Context, reason
from app.retrieval import knowledge, rank
from app.service import Service
from app.store import Store
from app.comparison import arms,compare

class TestRecovery(unittest.TestCase):
    def test_parse_fenced_and_prose(self):
        self.assertEqual(parse_object('Here is the answer:\n```json\n{"status":"OK"}\n```'),{"status":"OK"})
        self.assertEqual(parse_object('<think>internal</think>{"status":"OK"}'),{"status":"OK"})
        for s in ('{"a":','{"a":{"b":1}', '{"a":1} {"b":2}', 'not JSON'):
            with self.assertRaises(ValueError):parse_object(s)
    def test_structured_mode_rejection_truncation_schema_retry(self):
        requests=[]
        def reply(req):
            b=json.loads(req.content);requests.append(b)
            i=len(requests)
            if i==1:return httpx.Response(400,json={"error":{"message":"mode unsupported"}})
            if i==2:content='{"hypothesis_id":"label_swap"';finish="length"
            elif i==3:content='{"hypothesis_id":"INVALID","evidence_ids":[],"summary":"bad ID"}';finish="stop"
            else:content='Result: ```json\n{"hypothesis_id":"label_swap","evidence_ids":["E105"],"summary":"Audit supports label conflict."}\n```';finish="stop"
            return httpx.Response(200,json={"model":"test-model","choices":[{"message":{"content":content},"finish_reason":finish}],"usage":{"prompt_tokens":5,"completion_tokens":3}})
        with patch.dict("os.environ",{"GROQ_API_KEY":"fixture"}):
            c=Context(CASES["F-001"],Client("groq","test-model",httpx.MockTransport(reply)),fixed=True)
            d=reason(c,"few_shot")
        self.assertEqual(d["hypothesis_id"],"label_swap")
        self.assertEqual(len(requests),4)
        self.assertIn("response_format",requests[0]);self.assertNotIn("response_format",requests[1])
        self.assertGreater(requests[2]["max_tokens"],requests[1]["max_tokens"])
        self.assertEqual(c.result_metrics()["llm_calls"],4)
        self.assertEqual(c.result_metrics()["provider_retries"],3)
        self.assertEqual(len([e for e in c.trace if e["kind"]=="provider_retry"]),3)
        self.assertIn("retrieved_procedures",json.loads(requests[-1]["messages"][1]["content"]))
    def test_bad_output_never_replaced(self):
        with patch.dict("os.environ",{"GROQ_API_KEY":"fixture"}):
            c=Context(CASES["F-001"],Client("groq","test-model",httpx.MockTransport(lambda r:httpx.Response(200,json={"choices":[{"message":{"content":"not JSON"}}]}))),fixed=True)
            with self.assertRaisesRegex(ProviderError,"Four bounded attempts"):reason(c,"direct")
            self.assertFalse(any(e["kind"]=="decision" for e in c.trace))
            self.assertEqual(len([e for e in c.trace if e["kind"]=="provider_retry"]),4)
    def test_transient_network_recovery(self):
        seen=[]
        def handler(req):
            seen.append(req)
            if len(seen)==1:raise httpx.ConnectError("network",request=req)
            if len(seen)==2:return httpx.Response(429,headers={"Retry-After":"0"},json={})
            return httpx.Response(200,json={"choices":[{"message":{"content":"{\"status\":\"OK\"}"}}]})
        with patch.dict("os.environ",{"GROQ_API_KEY":"fixture"}):
            out,meta=Client("groq","test-model",httpx.MockTransport(handler)).invoke("JSON status",{})
        self.assertEqual(out["status"],"OK");self.assertEqual(meta["request_count"],3)

class TestRetrievalFeedback(unittest.TestCase):
    def test_retrieval_gates_and_ground_truth(self):
        c=Context(CASES["F-001"],Client("demo"),rag=True)
        ranked=c.search("investigator","barcode receiving inspection")
        self.assertNotIn("E105",[r["id"] for r in ranked])
        c.release_event()
        self.assertIn("E105",c.observed)
        self.assertTrue(c.knowledge)
        self.assertFalse(any("ground_truth" in str(h) for h in knowledge("inventory")))
        self.assertTrue(rank("barcode",CASES["F-001"]["records"]))
        off=Context(CASES["F-001"],Client("demo"),rag=False);off.search("analyst")
        self.assertFalse(any(e["kind"]=="retrieval" for e in off.trace))
    def test_lab_adaptation_and_feedback(self):
        with tempfile.TemporaryDirectory() as d:
            s=Service(Store(Path(d)/"db"))
            r=s.execute({"case_id":"F-001","mode":"cot","execution":"lab","provider":"demo","fixed":False,"lab_adapt":True})
            self.assertTrue(r["event_released"]);self.assertTrue(r["metrics"]["improved"])
            self.assertEqual(r["action_status"],"not_applicable")
            self.assertEqual(len([e for e in r["trace"] if e["kind"]=="method" and e["message_type"]=="START"]),2)
            self.assertTrue(any(e["kind"]=="revision" and e["details"]["trigger"]=="New audit evidence" for e in r["trace"]))
            pairs=arms({"case_id":"F-001","mode":"react_reflection","factor":"rag","provider":"demo"})
            self.assertEqual({k for k in pairs[0][2] if pairs[0][2][k]!=pairs[1][2][k]},{"rag"})
            rows=[{"arm":a,"status":"completed","result":s.execute(req)} for a,_,req in pairs]
            self.assertEqual(rows[0]["result"]["metrics"]["rag_retrievals"],0)
            self.assertGreater(compare(rows)["delta"]["rag_retrievals"],0)
            s.executor.shutdown()
    def test_all_new_cases_neutral_ids(self):
        for cid,c in CASES.items():
            if int(cid[2:])>=17:
                self.assertTrue(all(h["id"].startswith("H") for h in c["hypotheses"]))
if __name__=="__main__":unittest.main()
