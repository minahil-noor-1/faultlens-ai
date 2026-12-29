# Seven reasoning implementations

| Method | Mechanism | Stop condition |
|---|---|---|
| Input–Output | Single direct diagnosis, permitted hypothesis ID and evidence citations | One decision |
| Zero-shot CoT | Explicit evidence comparison with a concise structured decision summary | One decision |
| Few-shot CoT | Same task, separate worked examples supplied to LLM | One decision |
| CoT + Self-Consistency | Three independent attempts at higher temperature, aggregate normalized IDs; tie uses evidence score, remaining tie abstains | Three attempts |
| Tree of Thought | Generate up to three distinct branches, score each +2/-3 from observed tags; expand best two with evidence checks and optional new record; select unique supported branch | Depth 2, width 3 |
| ReAct | Iteratively request record/check hypothesis/finish; tool feedback changes observations; invalid repetitive actions rejected | Six actions, then bounded final diagnosis |
| ReAct + Reflection | ReAct, independent critic with validation, revise from feedback | Two revisions and final review |

Full MAS executes investigator, analyst, planner, environment-event and critic via LangGraph; critic may trigger two revision rounds. The lab isolates methods. Full MAS uses critic feedback only when reflection is enabled; the ReAct + Reflection lab has its own bounded critic/revision loop. Hosted provider outputs must have valid JSON structure and allowlisted IDs; failure terminates rather than fabricating results. Rules operate directly on observed tags and explain evidence. In offline mode, few-shot is equivalent to CoT (examples alter prompts only, not rules). Offline stochastic votes use seeded jitter and are algorithm demonstrations, not independent model samples.

## Observable method-specific output (v1.3)
The lab displays structured public diagnostic summaries, evidence citations, generated branch scores, actual independent responses and votes, and action–observation pairs. This is not hidden chain-of-thought. The optional adaptive lab reruns a method after late evidence is released; fixed benchmark conditions do not release extra records mid-run. Local retrieval can be toggled and does not introduce any ground-truth labels. Provider recovery can add network attempts; request count includes retries for accepted decisions.
