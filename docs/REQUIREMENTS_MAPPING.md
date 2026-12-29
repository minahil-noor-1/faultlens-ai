# Assignment 3 compliance mapping
| Required component | Implementation and demonstration |
|---|---|
| 3+ distinct agents | Four agents: evidence investigator, root cause analyst, resolution planner, critical evaluator |
| Communication | Direct request/response and inter-agent proposals/feedback; shared observations; environment broadcast |
| Observation | Initial records, actual get_evidence and compare_records actions; inaccessible records rejected |
| Adaptation | Scheduled late audit after provisional plan; agents revise after observation; optional two-pass lab adaptation |
| Iterative loops | LangGraph bounded three rounds; ReAct six iterations; ToT depth 2; two reflection revisions and explicit termination |
| Direct I/O | reason(direct) |
| CoT | reason(cot) structured evidence comparison |
| Few-shot CoT | reason(few_shot) separate few_shot_examples.json |
| Self-consistency | consistency: 3 independent generation attempts and voting |
| ToT | tree: branch generation, scored evaluation, expansion, selection |
| ReAct | react: inspect/check/finish → observation loop |
| Short-term memory | Context observations, shared state, checked hypotheses, trace and feedback |
| Episodic memory | SQLite verified episodes and relevant retrieval; memory replay report demonstrates a changed first query |
| Reflection | Independent critic, rule validator and revision; before/after visible |
| Evaluation | Core five or all sixty fixed common cases, seven modes, 1–3 repeats, correctness, agreement, timing, steps, calls, tokens where available |
| Practical evidence | Actual offline investigation/benchmark/memory JSON and CSV; UI export; tests |
| Technical report and architecture | Technical report, diagram, method notes, and demo guide |

| Additional controlled experiments | Late-evidence, critic-revision and local retrieval paired interventions, identical remaining configuration, memory disabled, actual metrics and traces persisted |
| Explainable evidence audit | Observable score history, support/contradiction matrix, cited evidence filter and source text, case brief |
| User interface | Unified Experiment lab, integrated agent execution studio, searchable history, eight persistent palette families with light/dark modes, distinct method-specific outputs |

| Local RAG | BM25 on available case records and separate procedural guidance; no answer-key access; ranked evidence feeds offline rules, retrieved documents augment hosted prompts |
| Failure handling | Bounded schema/JSON retries, transient network and rate-limit recovery, explicit failure and separately requested offline rerun |
