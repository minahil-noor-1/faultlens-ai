import json
from .config import DATA

def load(name): return json.loads((DATA/name).read_text(encoding="utf-8"))
CASES={c["id"]:c for c in load("cases.json")}
EXAMPLES=load("few_shot_examples.json")
# Ground truth is imported only by independent evaluation, not exposed by investigation tools.
def ground_truth(): return load("ground_truth.json")
def public_case(c, include_records=False):
    out={k:v for k,v in c.items() if k not in ("records","hypotheses")}
    out["hypotheses"]=[{"id":h["id"],"label":h["label"],"action":h["action"]} for h in c["hypotheses"]]
    out["records_count"]=len(c["records"])
    if include_records: out["record_catalog"]=[{k:r[k] for k in ("id","title","department","phase","initial")} for r in c["records"]]
    return out
