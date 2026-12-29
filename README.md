> **Phase 5 public hosting:** See [DEPLOY_RENDER.md](DEPLOY_RENDER.md) for the free Render Docker demo, temporary visitor workspaces and offline capabilities. For the original local Windows workflow, follow the instructions below.

# FaultLens AI — v1.3.2
**An Adaptive and Self-Reflective Multi-Agent Framework for Evidence-Based Incident Investigation and Root Cause Analysis**

FaultLens is a local-first assignment project for AIDE3313. It simulates operational investigations across e-commerce, inventory, order processing, warehouse and logistics departments. It has four role-specific decision-making agents, a bounded LangGraph workflow, 60 synthetic cases with 675 evidence records (including 220 late-arriving records), seven genuinely separate reasoning algorithms, SQLite session/episodic memory, tool execution, dynamic evidence events, independent criticism, and an interactive React/TypeScript dashboard.

## Updating an existing installation

Stop FaultLens with Ctrl+C. Extract the contents of this archive into your existing `faultlens-ai` folder and allow replacement of the application files. The ZIP contains no `.env`, virtual environment, node_modules or runtime database, so your configured API keys and existing investigation history are left intact. You can use your existing installed dependencies. In the VS Code PowerShell terminal:

```powershell
.\verify_windows.bat
.\run_windows.bat
```

The production frontend build is included. Run setup_windows.bat only if your existing environment is missing or dependencies need to be reinstalled. Verification now explicitly closes SQLite connections after each transaction (including exceptions), so temporary databases can be deleted on Windows.

## What's new in v1.3.2

- Eight coordinated color families, each with a light and dark variant: Mineral Sage (eucalyptus), Ocean Blue (slate blue), Rosewood (muted rose-red), Honey Gold (gold/ochre), Mocha Brown (warm taupe), Lavender (violet), Graphite (neutral grey), and Olive Moss (earthy green). All 16 combinations recolor the application surfaces, controls and interactive outputs; agent role and success/warning/error colors retain their distinct meanings.
- Open the **palette icon** in the top bar, choose a color family using the side-by-side light/dark previews, and select either mode. Selection is immediate. Done or Escape closes the selector; the regular sun/moon button switches mode without changing the selected family.
- Palette and mode are stored separately in browser localStorage. Existing light/dark preferences are retained, and Mineral Sage is the default family. No database migration, account or additional runtime dependency is required.
- All 672 representative foreground/background contrast checks pass across 16 combinations. Reproduce with `python scripts/check_theme.py`. These are targeted checks, not a complete accessibility certification.
- All v1.3.1 data and agent features are retained without modification.

## What's new in v1.3.1 (previous release)

- Mineral Sage theme: subdued eucalyptus accents, warm off-white surfaces in light mode, and slate-green surfaces in dark mode. Semantic agent, evidence, chart and status colors are coordinated across modes. The saved preference is unchanged.
- Eight additional synthetic incidents (F-053–F-060), 104 additional evidence records, 32 additional late records, 16 additional procedure documents and two additional worked examples. All previous 52 case objects and labels are unchanged. Retrieval ranking may legitimately change with more documents.
- The original Mineral Sage palette passed its targeted contrast validation. v1.3.2 expands that validation to all eight palette families.

### Retained v1.3 capabilities

- Four evenly spaced sidebar destinations: Overview, Investigation workspace, Experiment lab, Memory & history. The incident search is embedded in the investigation and reasoning configurations. Settings is available in the top bar. All seven reasoning techniques and all four agents remain supported.
- Theme controls in the top bar: selected color family and dark/light mode apply to live SVG nodes and connections, charts, tables, inputs, cards, statuses, notices and the entire interface. Both preferences are stored in this browser's localStorage and restored on reload. Default is dark.
- Experiment lab combines single-method reasoning, expanded benchmarks and controlled paired interventions.
- Hypothesis score history, evidence-to-hypothesis matrix with clickable records, observed/cited/late evidence filtering, searchable agent trace, event scrubber, and Markdown case brief.
- Memory & history includes the saved-run archive and replay. Paired comparisons persist in their own SQLite table; the migration is automatic and does not reset previous databases.

- Dedicated reasoning outputs: a genuine two-level branch tree, three independently sampled answers and vote tally, input/decision flow, separate few-shot examples, ReAct action–observation sequence, and explicit feedback/revision events. Raw event data is collapsible.
- Local BM25 retrieval ranks available case evidence and 40 independently authored synthetic procedure documents. Retrieved procedure text is supplied to hosted models as context; the offline rule engine uses ranked evidence. No embedding model, server, external corpus or API is needed. Retrieved procedural guidance is not evidence and the ground truth never enters the retrieval index. Toggle Local retrieval to compare both configurations.
- The reasoning lab optionally supports a two-pass adaptation experiment: turn off fixed evidence and enable Test adaptation. The same method reruns after a scheduled late-evidence release. Benchmarks stay fixed by default.
- Hosted LLM recovery supports JSON mode, fenced/prose-wrapped complete JSON, exact output schema validation, up to four attempts with bounded backoff and increased token allowance on truncation. Unsupported JSON mode is retried without it. Authentication and long quota resets fail explicitly. Retry the same model or explicitly start a new offline run. The provider is never silently changed. Attempt logs are visible, and successful calls include request counts and available usage.
- Added 36 distinct synthetic incidents, including four inconclusive cases. New hypothesis IDs and order are neutralized. Original five benchmark cases are unchanged.

## Windows quick start
Designed for Python **3.13.5**, Node **24.x**, npm **12.x**, Windows PowerShell / VS Code. Git is optional. No local model server is needed.

1. Extract the archive **directly into your existing `faultlens-ai` folder**, so `setup_windows.bat`, `backend`, `frontend` are at its root.
2. Open that folder in VS Code and open a PowerShell terminal.
3. Execute:
   ```powershell
   .\setup_windows.bat
   .\run_windows.bat
   ```
4. The app opens at **http://127.0.0.1:8010**. Keep the terminal running.
5. In another terminal, optionally run `.\verify_windows.bat`. It executes tests and writes reproducible offline reports to `reports/`.

Setup creates `.venv`, installs backend packages, uses `npm ci` with the lockfile and builds the React app. The frontend dist is also included. Dependencies are unchanged from v1.1. No system execution-policy changes are required. First setup requires Internet access for package downloads; no model weights are downloaded. Existing `.env` is never overwritten.

If port 8010 is occupied, close the previous FaultLens server before launching. The app serves both API and built frontend on port 8010. For development only, run the backend and separately `cd frontend; npm.cmd run dev` (Vite port 5174 proxies API requests).

## Running a real LLM (required for actual prompt effectiveness experiments)

The app defaults to the **offline rule-based simulator**: immediately usable for testing the software workflow, but it is **not an LLM**. It makes no network requests and reports zero model calls and unavailable token counts. Rule-based comparisons are not evidence of prompting quality.

To use a genuine hosted model:

1. Obtain an API key from [Groq](https://console.groq.com/keys) or [OpenRouter](https://openrouter.ai/settings/keys).
2. Open the project root `.env` (created by setup). Set the key privately:
   - `GROQ_API_KEY` and `GROQ_MODEL`
   - or `OPENROUTER_API_KEY` and `OPENROUTER_MODEL`.
3. Use a model that is currently available to your account. OpenRouter accepts only free IDs ending in `:free` or the `openrouter/free` router in this application. Free quotas and eligible models change. Groq limits and pricing depend on account/model.
4. Stop the application (Ctrl+C) and run `.\run_windows.bat` again.
5. Go to Settings, choose your provider/model, and press Test connection. After success, run investigations or benchmark subsets.

A fixed, accessible model ID is preferable for fair evaluation; a free router can change actual model IDs between requests. The app logs reported actual model IDs and token counts. Provider failures are reported rather than silently swapping to rules. Never publish .env, keys or local database. Only synthetic records are sent externally.

## Demonstration
- Investigation workspace: select **F-001**, **ReAct + Reflection**, enable Dynamic evidence event, Reflection and revision, and Episodic memory. Run in offline mode or a configured LLM. In the offline execution, the initial picking-error hypothesis is overturned by the late receiving inspection, the critic requests correction, and the agents simulate barcode relabeling/quarantine. Follow the live Agent execution studio and Communication, Evidence, Evidence matrix, Local retrieval and Adaptation & feedback loops. Actual hosted-model findings may differ.
- Run F-001 again with memory enabled. The first investigation saves a verified episode; the second retrieves its Quality department preference and checks the receiving lot manifest ahead of the carrier record. Memory is a lead, not proof.
- Experiment lab → Reasoning: choose a method and fixed evidence snapshot, then run. Tree of Thought shows depth-1 and depth-2 branches; self-consistency shows independent votes; ReAct shows actual tool requests and observations.
- Experiment lab → Benchmark: choose five held-out cases and all seven methods. Use Core 5 for the original benchmark or All cases for 60 incidents (420 executions per repetition; 1,260 over three repetitions). Start with one repetition and expand as provider quota permits. Memory is disabled for evaluation. Export JSON/CSV and retain failed rows. A provider quota/authentication error stops the batch instead of wasting requests.
- Embedded incident search: filter 60 cases across diverse operations, with 675 synthetic records and 220 late-arriving observations. F-008, F-016 and F-049–F-052 demonstrate inconclusive evidence.
- Investigation workspace: agent responsibilities, live collaboration topology, searchable communication trace and evidence audit are in the same workspace.
- Memory & history: verified episodes and recent saved runs persist across restarts; search and reopen runs to replay their captured events.
- Settings (top bar): configure provider and test the connection. Keys never reach the frontend.

## Execution studio and playback

Start an investigation or reasoning run. The backend emits real agent invocations, decisions, messages, tool observations, evidence broadcasts and critique/revision events. The browser receives these as they become available and displays them in sequence, highlighting the sender and receiver, animating transfers, and revealing observed evidence and hypothesis scores. Pause, scrub directly to a captured event, step backward or forward, restart, change speed (0.5×–4×), or select Latest. Timeline and evidence filters work on revealed events only. The final outcome is revealed when playback reaches the captured result. The controls affect presentation only; they do not delay or pause backend computations or hosted API requests. Benchmark execution time excludes animation. Offline mode is a genuine deterministic rule execution, not a hosted-model response.

## Controlled interventions

In Experiment lab → Interventions, choose a case, reasoning technique and factor:

- **Late-arriving evidence:** baseline withholds the later records; intervention releases them; revision remains enabled in both.
- **Critic-driven revision:** both arms receive late evidence and undergo critic review; only the permission to revise changes.
- **Local retrieval (RAG):** same investigation with local retrieval off versus on; episodic memory disabled.

Both arms are independent full four-agent investigations with episodic memory disabled (no carryover), the same case, reasoning technique, provider, requested model, seed and decision budget. The application measures the two outcomes, actual observed records, tool and model calls, runtime, reasoning steps, synthetic label correctness and validator status. Expand either arm to replay its captured trace. Export the complete pair as JSON, or reopen a saved comparison. The seed controls local random choices, not hosted-model sampling. One paired run is a descriptive controlled comparison, not statistically conclusive evidence about generalization.

Try F-001 in offline mode. Late evidence changes the wrong picking diagnosis to a receiving label-swap diagnosis. For the revision factor, the no-revision arm withholds corrective action, and the revision-enabled arm reaches the correct synthetic diagnosis. The actual output may differ with a hosted model.

## Important interpretation
The application uses synthetic records and hypotheses with known cause labels held separately for scoring. The rule engine uses observable support/contradiction tags, not the answer key. Structured prompts use concise decision summaries, not hidden model reasoning. Branch scores and evidence IDs are inspectable. Citation grounding measures citation validity; semantic support is separately checked by the rule validator. Correctness is exact root-cause match to synthetic labels. The simulated corrective action is not a real transaction or official business recommendation.

All reported offline results are generated from actual deterministic executions. See reports/verification_summary.json for current counts and reports/*_comparison.csv for measurements. Hosted model contracts and fault recovery are tested using scripted HTTP fixtures, not live inference. New cases are synthetic controlled variations rather than real data; rule-based correctness is not evidence of real-world performance. The Windows dependency set is unchanged; actual Windows execution must be confirmed on your computer. No production authentication is included; bind to localhost only.


## Files
- `backend/app/`: orchestration, providers, methods, tools, validation, evaluation, storage and API
- `frontend/`: React/TypeScript source and production build
- `datasets/`: 60 scenarios, eight distinct few-shot examples, 40 procedure documents, evaluator-only labels
- `backend/tests/`: actual unit and integration tests
- `docs/`: architecture, requirements mapping, technical report, demonstration steps
- `reports/`: actual offline execution evidence and comparison data, never claimed as hosted LLM output

API documentation: http://127.0.0.1:8010/docs
