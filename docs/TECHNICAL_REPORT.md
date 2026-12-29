# FaultLens AI — Technical report

## Problem and objective
Operational incidents often have ambiguous, distributed evidence. A direct explanation may be convincing but unsupported. FaultLens is a synthetic e-commerce investigation simulator that separates evidence collection, root-cause analysis, resolution selection and independent validation. Its objectives are to operationalize seven reasoning mechanisms, demonstrate agent interaction and adaptation, preserve verified experience, and evaluate correctness against controlled case labels.

## Architecture and implementation
The React/TypeScript interface invokes a local FastAPI backend. Version 1.2 extends the paced visual execution studio that observes actual backend events and displays current agent activity, message transfers, evidence, decisions and review feedback. Playback controls act only on presentation and do not alter computation or evaluation timing. A LangGraph workflow executes four independent role-specific decisions with a shared state, typed direct messages and broadcast events. Agents select accessible evidence records and hypothesis IDs from an allowlist. The simulator releases late evidence after a provisional plan, and the critic can reject decisions and request two revisions. Tools execute against synthetic data. The evaluator-only ground truth is separate from agent prompts and tool results. SQLite stores execution traces and verified episodes. A hosted-model adapter supports Groq and OpenRouter through their chat APIs; the offline rule engine is explicitly separate.

See architecture.png and ARCHITECTURE.md for the system diagram; REQUIREMENTS_MAPPING.md for detailed assessment coverage; REASONING_METHODS.md for method-specific mechanisms and stopping conditions.

## Experimental setup
The original five core cases F-001–F-005 and an expanded set of all 16 synthetic incidents (131 records including 48 late records), seven methods, three repetitions each, identical fixed evidence packets, no episodic memory. Few-shot examples are distinct from the evaluation cases. Exact root-cause ID matching measures correctness. Citation validity tests whether cited IDs were observed; validator checks whether citations support a diagnosis and whether contradictions or better alternatives exist. Consistency is the mean per-case modal prediction fraction over repeated runs. Steps include decision and ToT traversal increments; tool and LLM calls are reported separately. Timing is measured using the monotonic performance counter. Offline tests use explicit rules, not prompts, so results below are functional algorithm validation **not LLM performance**.

## Actual local offline results

### Original core benchmark (105 runs)

| Method | Completed | Accuracy | Agreement | Mean seconds | Mean steps | Mean tool calls | LLM calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| Input–Output | 15/15 | 80.0% | 100% | 0.000065 | 1 | 0 | 0 |
| Zero-shot CoT | 15/15 | 100.0% | 100% | 0.000055 | 1 | 0 | 0 |
| Few-shot CoT | 15/15 | 100.0% | 100% | 0.000072 | 1 | 0 | 0 |
| CoT + Self-Consistency | 15/15 | 100.0% | 100% | 0.000142 | 3 | 0 | 0 |
| Tree of Thought | 15/15 | 100.0% | 100% | 0.000180 | 6 | 5 | 0 |
| ReAct | 15/15 | 100.0% | 100% | 0.000114 | 2 | 1 | 0 |
| ReAct + Reflection | 15/15 | 100.0% | 100% | 0.000139 | 3 | 1 | 0 |

### Expanded benchmark (336 runs, inclusive of core)

| Method | Completed | Accuracy | Agreement | Mean seconds | Mean steps | Mean tool calls | LLM calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| Input–Output | 48/48 | 93.8% | 100% | 0.000059 | 1 | 0 | 0 |
| Zero-shot CoT | 48/48 | 100.0% | 100% | 0.000054 | 1 | 0 | 0 |
| Few-shot CoT | 48/48 | 100.0% | 100% | 0.000065 | 1 | 0 | 0 |
| CoT + Self-Consistency | 48/48 | 100.0% | 100% | 0.000144 | 3 | 0 | 0 |
| Tree of Thought | 48/48 | 100.0% | 100% | 0.000193 | 6 | 5 | 0 |
| ReAct | 48/48 | 100.0% | 100% | 0.000113 | 2 | 1 | 0 |
| ReAct + Reflection | 48/48 | 100.0% | 100% | 0.000129 | 3 | 1 | 0 |

All 336 offline executions completed. A separate set of 16 full adaptive ReAct + Reflection investigations all completed and matched their synthetic labels; 14 simulated an approved corrective action and 2 correctly withheld action pending additional evidence (see dynamic_offline_summary.csv). The direct rule ignores contradiction penalties and misdiagnoses the intentionally conflicting barcode case. The structured modes use support and contradiction checks. Few-shot and zero-shot are equivalent in offline rules; their prompt effectiveness can only be compared with a hosted model. ToT and ReAct incurred more tool/step cost; this synthetic dataset is small and strongly aligned with the provided rules, so 100% is not evidence that any reasoning approach generalizes to real-world incidents.

## Dynamic feedback and memory demonstration
Case F-001:
- Initial diagnosis: **Incorrect item picked** (incorrect).
- Final diagnosis: **Receiving barcode labels swapped** (matches synthetic ground truth).
- Corrective action: quarantine_and_relabel (simulated_applied).
- Rounds: 2; decision steps: 13; tools: 11.
- The new receiving audit contradicted picking error and supported label misapplication. Independent review returned actionable feedback; the analyst revised the finding. This distinguishes adaptation (new observation), reflection (critique and revision), and self-consistency (independent voting).
- The verified outcome was stored. A subsequent run retrieved 1 episode(s); it selected a Quality-department record before the carrier evidence, demonstrating retrieval influence rather than memorized proof.
- F-008 and F-016 illustrate abstention when evidence is insufficient and no simulated action is authorized.

## Controlled intervention comparisons

A new paired experiment runner tests two isolated workflow factors. For each factor and each of the 16 synthetic incidents, the baseline and intervention use identical case, ReAct + Reflection method, requested provider/model, seed and budget; memory is disabled. The late evidence factor alters only record availability, while the reflection factor alters only the permission to revise after critic review.

| Factor | Pairs | Baseline correct | Intervention correct | Improved pairs | Unchanged correctness | Worse pairs |
|---|---:|---:|---:|---:|---:|---:|
| Late evidence release | 16 | 12/16 | 16/16 | 4 | 12 | 0 |
| Critic-driven revision | 16 | 12/16 | 16/16 | 4 | 12 | 0 |

These are actual offline rule-based results from 32 pairs (64 full investigations); they are descriptive results on designed synthetic scenarios, not evidence of LLM prompt quality or generalized causality. The report `offline_interventions.csv` contains all pair outcomes and `offline_intervention_examples.json` contains two full F-001 pairs with both traces. In F-001, the evidence-release intervention changes the diagnosis from incorrect picking to receiving barcode swap. In the revision pair, both arms receive the evidence, but only the enabled revision arm corrects the diagnosis and proceeds with the simulated corrective action. No model calls are used in this offline test.

## Verification and limitations
19/19 automated tests passed, including regression checks for closing SQLite handles and deleting temporary database files after both successful and failed transactions. A headless Chromium browser exercised dashboard, searchable scenarios and evidence, event replay and scrubbing, score history and evidence matrix, Markdown and JSON exports, archive and paired-comparison persistence, all-case benchmark, theme switching and reload persistence, and responsive sidebar at desktop and narrow widths without JavaScript errors. The unchanged dependency set previously resolved Windows CPython 3.13 x64 wheels successfully and the frontend built with Node 24. The actual tests ran in a Linux development environment rather than the user's Windows computer. The hosted API protocol was tested using explicitly scripted HTTP fixtures; no live API inference was performed because no credentials were supplied. To complete actual LLM-based comparative findings, configure a supported provider, run the fixed-evidence benchmark with a stable model and repeat within applicable free limits; export the real results from Evaluation Lab. Do not treat rule-mode metrics as results of LLM prompting.

The environment is deliberately synthetic, records are read-only, and corrective actions change only simulated state. No production authentication, external enterprise integration, or claim of real-world accuracy is provided. Cancellation is cooperative; a current hosted HTTP request may run until it times out. Failed calls are visible; aggregate accuracy covers completed runs and reports completion counts. Free router variants may change models, so fixed model IDs are preferable.
