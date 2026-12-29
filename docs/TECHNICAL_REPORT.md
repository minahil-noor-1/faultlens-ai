# FaultLens AI v1.3.2 — Technical report

## Objective and architecture
FaultLens is a synthetic operational incident investigation simulator. Four role-specific decision-making agents (investigator, analyst, planner and independent critic) collaborate over bounded LangGraph state; an independent evaluator scores results against hidden synthetic labels. FastAPI serves the React/TypeScript frontend and SQLite stores verified episodes, runs, benchmarks and intervention comparisons. The workflow permits up to two revisions after review. Scheduled late audit evidence is gated until the event. Corrective actions are simulated only.

Version 1.3 adds local BM25 retrieval, 36 new scenarios, robust provider-output validation and bounded retries, method-specific output views, clear chronological communications, an explicit feedback-loop audit and an optional two-pass reasoning lab adaptation experiment. Version 1.3.1 introduces the Mineral Sage light/dark palette and a moderate data expansion. Version 1.3.2 adds eight selectable palette families, each paired with light and dark mode, separate persisted appearance settings and coordinated semantic color tokens. Developer attribution, datasets and all existing functionality are retained. Agent playback shows actual emitted events; its speed never changes the measured execution time.

## Data design
- 60 synthetic incidents: all 52 prior cases retained and eight new operational scenarios.
- 675 evidence records, 220 late-arriving records.
- Eight separate few-shot worked examples and 40 synthetic procedure documents.
- Original core benchmark F-001–F-005 is preserved; six cases are deliberately inconclusive.
- New hypothesis IDs are neutral and ordered independently of the answer. The expansion is reproducible via scripts/expand_dataset.py. No real company data or external corpus is claimed. New cases share a controlled evidence-release design and are not independent real-world samples.

## Retrieval and resilient execution
Local BM25 ranks only currently available, unobserved records of the selected incident. Agents retrieve specific records before citing them. Procedure text is retrieved from knowledge.json, not the evaluator-only ground truth. Hosted requests include retrieved guidance as context (retrieval-augmented generation); offline agents use lexical ranking plus deterministic rules (retrieval-augmented rule simulation, not language generation). Observed case records, retrieval hits, procedure citations and scores are identifiable. Disable retrieval via a control or use paired interventions.

The provider adapter validates task-specific JSON fields, supports complete fenced/prose-wrapped objects, requests JSON mode where supported, retries unsupported modes and transient failures, and increases token allowance for truncated responses. Four attempts are the maximum; no diagnosis is invented after exhaustion. The UI exposes recovery events and same-model retry or an explicitly new offline run. Calls record actual model ID and available usage; failed attempts without usage make totals unavailable rather than zero. Hard authentication failures and long quota delays are explicit. Groq GPT-OSS uses low reasoning effort where supported (Groq API documentation: https://console.groq.com/docs/api-reference). Actual live provider availability is not guaranteed.

## Experimental method
The original five held-out cases and the expanded 60-case set were executed with seven reasoning methods, three repetitions each, fixed identical evidence, memory disabled and the same local retrieval configuration. Correctness is exact synthetic root-cause match; citation validity measures observed IDs, while the rule validator checks semantic support, contradictions and alternatives. Consistency is the per-case modal prediction fraction. Execution time uses the monotonic clock. The offline simulator is not an LLM: CoT and few-shot use the same underlying explicit evidence checks, with different prompt inputs only in hosted mode. No private model chain-of-thought is displayed.

### Expanded offline results
| Method | Completed | Accuracy | Mean steps | Mean tools | Mean LLM requests |
|---|---:|---:|---:|---:|---:|
| Input–Output | 180/180 | 91.7% | 1 | 1 | 0 |
| Zero-shot CoT | 180/180 | 100.0% | 1 | 1 | 0 |
| Few-shot CoT | 180/180 | 100.0% | 1 | 1 | 0 |
| Self-Consistency | 180/180 | 100.0% | 3 | 1 | 0 |
| Tree of Thought | 180/180 | 100.0% | 6 | 6 | 0 |
| ReAct | 180/180 | 100.0% | 2 | 2 | 0 |
| ReAct + Reflection | 180/180 | 100.0% | 3 | 2 | 0 |

The 1260 executions include 105 original-core executions. The high scores reflect intentionally designed synthetic data and aligned rules, not real-world accuracy or LLM prompt performance. Full data and metrics are in reports/expanded_offline_benchmark.json and the CSV summaries. Timing varies across machines.

## Dynamic feedback and memory
All 60 full adaptive investigations matched synthetic labels and passed the independent validator. Fifty-four authorized a simulated corrective action and six withheld action pending additional evidence. F-001 initially attributes the wrong keyboard to picking; later audit evidence supports label misapplication. The independent critic requests revision; the revised diagnosis and plan are verified before simulated action. Replaying F-001 with episodic memory enabled retrieves a verified episode and changes the first query. Memory remains a lead rather than proof and is disabled in benchmarks and paired comparisons.

A separate lab adaptation mode runs a selected reasoning mechanism before and after releasing late evidence. The display distinguishes the environmental change (adaptation), independent critique (reflection), subsequent reasoning pass and outcome. Self-consistency is distinct: three independent attempts aggregate votes without learning from one another.

## Controlled interventions
| Factor | Pairs | Baseline correct | Intervention correct | Improved pairs |
|---|---:|---:|---:|---:|
| late_evidence | 60 | 12 | 60 | 48 |
| reflection | 60 | 12 | 60 | 48 |
| rag | 60 | 60 | 60 | 0 |

The 180 pairs (360 full investigations) change exactly one factor while holding the rest fixed. RAG did not improve correctness in these synthetic pairs; it changes retrieval operations and context. This is an honest null result, not evidence that RAG generally helps or hurts. Individual traces and paired results are available in reports/offline_interventions.csv and offline_intervention_examples.json. Hosted model sampling can differ even with identical settings.

## Verification and limitations
28/28 automated tests passed in Linux, including all methods on all cases, SQLite connection closure, feedback and adaptation, retrieval gating, paired comparisons, malformed JSON, missing/invalid schema fields, rate limiting and network recovery using HTTP fixtures. The TypeScript/Vite build passed. Headless Chromium checked all 16 palette/mode combinations, separate preference persistence, keyboard dismissal, the locker investigation, feedback panel, reasoning tree, existing-mode migration, invalid palette recovery, and 320px and 390px narrow layouts with no JavaScript page errors. The 672 representative contrast comparisons passed (42 pairings per combination); this does not constitute full accessibility compliance. See reports/validation_environment.json.

Actual Windows execution and live Groq/OpenRouter inference were not tested here. The dependency set is unchanged, and no new runtime dependency, paid service or model download is required. Use a fixed hosted model and real repeated experiments for prompt-quality conclusions. Cancellation is cooperative and a current network request may need to return or time out. The application is for localhost demonstrations, not production deployment.
