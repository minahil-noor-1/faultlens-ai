"""Run deterministic integration tests; generate actual offline evidence reports."""
import json, pathlib, tempfile, sys, csv, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend"))
from app.service import Service
from app.store import Store
from app.config import MODES
from app.data import CASES
from app.evaluation import aggregate
from app.comparison import arms, compare

def main():
    tests=unittest.defaultTestLoader.discover(str(ROOT/"backend"/"tests"))
    result=unittest.TextTestRunner(verbosity=2).run(tests)
    if not result.wasSuccessful(): return 1
    out=ROOT/"reports";out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        service=Service(Store(pathlib.Path(temp)/"verification.sqlite3"))
        base={"case_id":"F-001","mode":"react_reflection","provider":"demo","execution":"investigation","memory":True,"reflect":True,"inject_event":True,"fixed":False}
        demo=service.execute(base);memory_demo=service.execute(base)
        dynamic=[]
        for cid in CASES:
            item=service.execute({**base,"case_id":cid,"memory":False})
            dynamic.append({"case_id":cid,"title":item["title"],"initial":item["initial_diagnosis"]["label"],"final":item["diagnosis"]["label"],
                            "correct":item["metrics"]["correct"],"validator_pass":item["metrics"]["validator_pass"],"action_status":item["action_status"],
                            "records_observed":item["metrics"]["observed_count"],"events":len(item["trace"]),"rounds":item["rounds"],"tool_calls":item["metrics"]["tool_calls"]})
        with (out/"dynamic_offline_summary.csv").open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=list(dynamic[0]));writer.writeheader();writer.writerows(dynamic)
        paired=[]; examples=[]
        for cid in CASES:
            for factor in ("late_evidence","reflection","rag"):
                req={"case_id":cid,"factor":factor,"mode":"react_reflection","provider":"demo","seed":42}
                pair_rows=[]
                for arm,label,arm_req in arms(req):
                    pair_rows.append({"arm":arm,"label":label,"request":arm_req,"status":"completed","result":service.execute(arm_req)})
                diff=compare(pair_rows)
                a,b=(r["result"] for r in pair_rows)
                paired.append({"case_id":cid,"factor":factor,"baseline_diagnosis":a["diagnosis"]["label"],"intervention_diagnosis":b["diagnosis"]["label"],"baseline_correct":a["metrics"]["correct"],"intervention_correct":b["metrics"]["correct"],"correctness_delta":diff["correctness_delta"],"baseline_action":a["action_status"],"intervention_action":b["action_status"],"observed_delta":diff["delta"]["observed_count"],"steps_delta":diff["delta"]["reasoning_steps"],"tools_delta":diff["delta"]["tool_calls"],"retrieval_delta":diff["delta"]["rag_retrievals"]})
                if cid=="F-001":examples.append({"request":req,"rows":pair_rows,"comparison":diff})
        with (out/"offline_interventions.csv").open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=list(paired[0]));writer.writeheader();writer.writerows(paired)
        (out/"offline_intervention_examples.json").write_text(json.dumps(examples,indent=2,ensure_ascii=False),encoding="utf-8")
        rows=[]
        for rep in range(3):
            for cid in CASES:
                for mode in MODES:
                    item=service.execute({"case_id":cid,"mode":mode,"provider":"demo","execution":"lab","fixed":True,"memory":False,"seed":42+rep})
                    rows.append({"case_id":cid,"mode":mode,"repeat":rep+1,"status":"completed","metrics":item["metrics"],"diagnosis":item["diagnosis"]})
        core=[r for r in rows if CASES[r["case_id"]]["benchmark"]]
        agg=aggregate(core)
        expanded=aggregate(rows)
        files={"offline_investigation.json":demo,"offline_memory_replay.json":memory_demo,"offline_benchmark.json":{"provider":"demo","note":"Rule-based offline simulator only; not LLM prompting evaluation.","rows":core,"aggregate":agg},"expanded_offline_benchmark.json":{"provider":"demo","note":"All cases; rule-based offline simulation, not LLM prompting evaluation.","rows":rows,"aggregate":expanded}}
        for name,data in files.items():(out/name).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8")
        with (out/"offline_comparison.csv").open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=list(agg[0]));writer.writeheader();writer.writerows(agg)
        with (out/"expanded_offline_comparison.csv").open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=list(expanded[0]));writer.writeheader();writer.writerows(expanded)
        summary={"cases":len(CASES),"knowledge_documents":len(__import__("app.retrieval",fromlist=["KNOWLEDGE"]).KNOWLEDGE),"evidence_records":sum(len(c["records"]) for c in CASES.values()),"late_records":sum(r["phase"]=="late" for c in CASES.values() for r in c["records"]),"core_offline_executions":len(core),"full_dynamic_investigations":len(dynamic),"dynamic_correct":sum(r["correct"] for r in dynamic),"dynamic_validator_pass":sum(r["validator_pass"] for r in dynamic),"tests_run":result.testsRun,"passed":result.testsRun-len(result.failures)-len(result.errors),"failures":len(result.failures),"errors":len(result.errors),"offline_executions":len(rows),"paired_comparisons":len(paired),"paired_full_investigations":2*len(paired),"adaptation_improved":demo["metrics"]["improved"],"memory_episodes_retrieved":len(memory_demo["memory_used"]),"live_hosted_llm_test":"not executed without user credentials"}
        (out/"verification_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
        print(json.dumps(summary,indent=2));service.executor.shutdown(wait=True)
    return 0
if __name__=="__main__":raise SystemExit(main())
