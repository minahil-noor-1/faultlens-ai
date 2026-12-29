# FaultLens architecture
```mermaid
flowchart TD
  UI[React investigation console] --> API[FastAPI local API]
  API --> JOB[Bounded background execution]
  JOB --> PAIR[Optional paired intervention: two independent workflows]
  PAIR --> I
  JOB --> I[Evidence Investigator]
  I --> A[Root Cause Analyst]
  A --> P[Resolution Planner]
  P --> E[Scheduled late evidence event]
  E --> C[Critical Evaluator]
  C --> R{Approved or revision budget exhausted?}
  R -->|Feedback, within budget| A
  R -->|Approved or stopped| S[Simulate allowlisted action or withhold]
  S --> Q[Independent scoring]
  I <-->|Record requests and observations| ENV[Simulated case environment]
  A <-->|ReAct and ToT tools| ENV
  I <--> M[(SQLite episodes)]
  I <--> L[Hosted LLM or explicit rule engine]
  A <--> L
  P <--> L
  C <--> L
  Q --> DB[(SQLite runs, benchmarks, and comparisons)]
  API --> DB
```
The LangGraph state contains the context, diagnostic proposal, plan, critique, round counter, event state and outcome. Each agent selects decisions via a role-specific prompt or explicit rules. Communication events use typed sender/receiver and REQUEST, INFORM, PROPOSE, ACCEPT, REJECT, FEEDBACK and BROADCAST. Shared observations are short-term state; verified episodes are separate persistent memory. Tools enforce record availability (late evidence unavailable until event), allowlisted action IDs and loop/call budgets. The evaluator alone reads ground_truth.json. Background job polling streams observed execution events; cancelling takes effect between decisions/tool actions. No actual warehouse operations are performed.

Version 1.2 adds a comparison job that calls the same full investigation workflow twice. The request fixes case, provider/model, method, decision budget and seed, changes exactly one intervention flag and disables episodic memory. Each arm retains its actual trace and result; the comparison delta is calculated from completed results only. If an arm fails, no complete comparison is reported. The UI uses the same theme token palette for controls, SVG nodes, chart marks, and status feedback.
