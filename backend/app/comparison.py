"""Controlled paired investigations; the baseline and intervention differ in one flag."""
FACTORS = {
    "rag": ("rag", "Local retrieval disabled", "Local retrieval enabled"),
    "late_evidence": ("inject_event", "Late evidence withheld", "Late evidence released"),
    "reflection": ("reflect", "Revision disabled", "Revision enabled"),
}

def arms(request):
    flag, baseline, intervention = FACTORS[request["factor"]]
    common = {
        "case_id": request["case_id"], "mode": request["mode"],
        "provider": request["provider"], "model": request.get("model"),
        "execution": "investigation", "fixed": False, "memory": False,
        "inject_event": True, "reflect": True, "rag":request.get("rag",True),
        "seed": request.get("seed", 42), "budget": request.get("budget", 40)
    }
    return [("baseline", baseline, {**common, flag: False}),
            ("intervention", intervention, {**common, flag: True})]

def compare(rows):
    """Descriptive differences, never a claim of statistical causality."""
    completed = {r["arm"]: r["result"] for r in rows if r["status"] == "completed"}
    if not {"baseline", "intervention"} <= completed.keys():
        return None
    a, b = completed["baseline"], completed["intervention"]
    am, bm = a["metrics"], b["metrics"]
    keys = ("seconds", "reasoning_steps", "tool_calls", "llm_calls", "observed_count",
            "rag_retrievals", "grounding_precision", "prompt_tokens", "completion_tokens")
    delta = {k: round(bm[k] - am[k], 6) if am.get(k) is not None and bm.get(k) is not None else None for k in keys}
    aa = {r["id"] for r in a["observed"]}
    bb = {r["id"] for r in b["observed"]}
    return {"diagnosis_changed": a["diagnosis"]["hypothesis_id"] != b["diagnosis"]["hypothesis_id"],
            "correctness_delta": int(bm["correct"]) - int(am["correct"]),
            "validator_delta": int(bm["validator_pass"]) - int(am["validator_pass"]),
            "action_changed": a["action_status"] != b["action_status"],
            "delta": delta, "only_baseline": sorted(aa-bb), "only_intervention": sorted(bb-aa),
            "shared_records": sorted(aa&bb),
            "same_reported_models": am.get("actual_models", []) == bm.get("actual_models", []),
            "note": "One paired execution, not statistical evidence. Hosted responses may vary; seed controls the local rule engine only."}
