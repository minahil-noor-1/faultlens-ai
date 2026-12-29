# Live demonstration
1. Run setup_windows.bat once and run_windows.bat. Open Settings using the top-bar icon. Select offline for reliable software demonstration; connect a hosted provider to show genuine LLM prompting.
2. Investigation workspace, F-001, ReAct + Reflection, event on, reflection on, episodic memory on. Start. During the run, initial customer and pick records suggest picking error, an audit is released, and the critic identifies contradictory evidence. Watch the execution studio highlight the current sender/receiver, animate actual messages, and expose the evidence or decision payload. Pause, scrub, or step through individual events, change speed, or choose Latest; then inspect Timeline, Evidence, Hypotheses, Reflection.
3. After completion, inspect the initial and revised conclusions, action validity, observed metrics. Download investigation JSON or the Markdown case brief. In Hypotheses, inspect the score evolution and click a source record in the evidence matrix. In Evidence, filter cited and late records. The offline reference test moved from a wrong pick diagnosis to matching barcode label swap. A live LLM can disagree; show the recorded result, do not invent success.
4. Run F-001 a second time with memory enabled. Inspect memory events and compare first tool query: Quality manifest is preferred after a verified episode. Open Memory & history after a restart to verify persistence. Use memory-disabled mode in a separate run to see the difference.
5. Experiment lab → Reasoning: fixed evidence F-001, self-consistency then ToT, observe actual vote and branch details. ReAct timeline displays tool requests and observations. Show Input–Output, CoT, Few-shot CoT and ReAct+Reflection individually if needed.
6. Experiment lab → Benchmark: all seven modes, Core 5 or All cases (60 incidents), fixed evidence, one repetition to start; choose two or three to measure agreement. Benchmark memory is disabled. Compare reported correct/failed, consistency, time, reasoning steps, tool/model calls, token usage in CSV, then discuss quality vs cost. Use hosted model for prompting comparisons; the default offline reports establish functional verification only.
7. Run F-008, F-016 or F-049–F-052 to show uncertainty and withheld action; toggle event off/on to demonstrate adaptation.
8. Explain architecture (ARCHITECTURE.md), role-specific prompt dispatch (engine.py), model adapter (providers.py), record gating and evaluator separation (data.py/evaluation.py). All loops bounded.

9. Experiment lab → Interventions: choose F-001, ReAct + Reflection, late-arriving evidence. Run the pair and inspect both captured execution traces and observed differences. Repeat with critic-driven revision. Explain why the no-revision arm can detect a problem but withhold the action. Compare the offline results with actual hosted responses only if a provider is configured. Export the paired JSON.
10. Switch light/dark in the top bar, reload to demonstrate persistence. Open Memory & history and search for the saved case; reopen its execution trace.

## v1.3 demonstration
- In Experiment lab → Reasoning, select each of the seven method cards. Select Latest to reveal captured results if playback is still behind. Tree of Thought shows parent/child branches, self-consistency shows sampled answers and vote aggregation, ReAct shows tool actions and observations, and Few-shot shows separately supplied examples.
- Disable Fixed evidence snapshot and enable Test adaptation. Run F-001 with Zero-shot CoT; trace the initial answer, audit release, second pass and changed answer.
- In Investigation workspace, use F-001 with all switches on. Adaptation & feedback loops shows the late audit, independent review and revision, and whether an action was approved.
- In Experiment lab → Interventions select Local retrieval (RAG) to compare actual retrieval/tool counts with the same case and memory disabled. Search procedures in Memory & history.
- If the provider returns malformed JSON, the execution trace shows bounded retry attempts. Exhausted runs offer Retry same model or New offline run; neither changes the previous run history. Never equate offline results with LLM prompt results.

## v1.3.1 theme and data update
Switch the top-bar theme and reload to verify persistence. Search F-053–F-060 in the investigation picker for eight additional synthetic incidents. Search "locker compartment assignment access code" in Memory & history to retrieve a new procedure document.

## v1.3.2 appearance selector
Open the palette icon in the top bar. Select any of the eight families and either light or dark mode, using the paired previews. Close with Done or Escape. Switch mode using the top-bar sun/moon button and reload to confirm that both settings persist independently. Switch palette on a completed investigation or reasoning tree to demonstrate that visual customization does not alter the results.
