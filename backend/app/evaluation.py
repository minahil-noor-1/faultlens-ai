"""Independent ground-truth scoring. No answer keys are available to agents."""
from collections import Counter
from statistics import mean
from .data import ground_truth
from .engine import deterministic_review

TRUTH=ground_truth()

def score(ctx,diagnosis,initial=None,plan=None):
    expected=TRUTH[ctx.case["id"]]
    actual=diagnosis["hypothesis_id"]
    invalid=len(diagnosis["invalid_evidence_ids"]); valid=len(diagnosis["evidence_ids"]); total=invalid+valid
    initial=initial or diagnosis
    issues=deterministic_review(ctx,diagnosis,plan)
    return {"expected_hypothesis":expected,"predicted_hypothesis":actual,"correct":actual==expected,
            "initial_correct":initial["hypothesis_id"]==expected,"improved":initial["hypothesis_id"]!=expected and actual==expected,
            "grounding_precision":round(valid/total,3) if total else None,"invalid_citations":invalid,
            "validator_pass":not issues,"validator_issues":issues,**ctx.result_metrics()}

def aggregate(rows):
    result=[]
    for mode in dict.fromkeys(r["mode"] for r in rows):
        group=[r for r in rows if r["mode"]==mode]
        ok=[r for r in group if r["status"]=="completed"]
        metrics=[r["metrics"] for r in ok]
        agreements=[]
        for cid in dict.fromkeys(r["case_id"] for r in ok):
            predictions=[r["metrics"]["predicted_hypothesis"] for r in ok if r["case_id"]==cid]
            if len(predictions)>1:agreements.append(max(Counter(predictions).values())/len(predictions))
        def avg(k): return round(mean([m[k] for m in metrics if m[k] is not None]),6 if k=="seconds" else 3) if any(m.get(k) is not None for m in metrics) else None
        result.append({"mode":mode,"attempted":len(group),"completed":len(ok),"failed":len(group)-len(ok),
                       "accuracy":avg("correct"),"agreement":round(mean(agreements),3) if agreements else None,
                       "seconds":avg("seconds"),"steps":avg("reasoning_steps"),"tools":avg("tool_calls"),"calls":avg("llm_calls"),"decisions":avg("decision_calls"),
                       "prompt_tokens":avg("prompt_tokens"),"completion_tokens":avg("completion_tokens"),
                       "validator_pass":avg("validator_pass"),"grounding":avg("grounding_precision"),"improvement_rate":avg("improved"),"actual_models":sorted({model for m in metrics for model in m.get("actual_models",[])})})
    return result
