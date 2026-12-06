# Requirement Verification Questions — Module 3b

Before I write the requirements, I have two questions where your answer changes what I build.
My recommended option is marked ★.

---

## Q1 — What counts as "naming a staff ID" in `guard.refusal_for`?

The guard must refuse any message that names another employee's ID. The pattern described is
`E` (or `e`) followed by digits, e.g. `E012` or `e012`.

**A.** Only the exact format `E` + exactly three digits (E012, e012). ★  
**B.** `E` + one or more digits of any length (E12, E0012, etc.).  
**C.** Any word that looks like a staff ID, including other prefixes (e.g. `EMP-012`).  
**D.** Other (please describe).

**Why A:** The examples in the prompt and the test cases (`E012`, `e012`, `E013`, `E017`) all use
exactly one letter followed by three digits. Option A matches the test data precisely and avoids
refusing unrelated text.

[Answer]:A

---

## Q2 — When the agent hits the 4-AI-call limit mid-loop (the model just asked for a tool but we've hit 4 calls), what should the reply be?

The model asked for another tool call but we've already made 4 AI calls. We can't make a 5th.

**A.** Return `reply: ""` (empty string), because the model never gave a text answer. ★  
**B.** Return a fixed fallback message like `"I couldn't complete this in time. Please try again."`.  
**C.** Run the tool anyway, then stop without a final AI call.  
**D.** Other (please describe).

**Why A:** The test `test_the_agent_stops_after_four_ai_calls` checks `model.calls <= MAX_AI_CALLS == 4`
and `result["ai_calls"] <= 4`, but doesn't assert a specific reply text. An empty string is the
simplest correct value and matches the docstring ("" if it stopped at the limit without one).

[Answer]:A

---

## Assumptions I am already making

These don't need answers — I'm listing them so you can correct me if any are wrong.

1. **Staff-ID pattern is case-insensitive `E` + exactly 3 digits.** I'll use `re.findall(r'\b[Ee]\d{3}\b', text)` to find all IDs in the message, then refuse if any of them differs from the asker's own ID (case-insensitively normalised to uppercase).

2. **The asker's own ID is always uppercase** (e.g. `E017`), so when comparing I'll uppercase both sides.

3. **The agent uses `ainvoke` on the compiled graph** to run it, since `answer()` is `async` and LangGraph 1.2.16's compiled graph has `ainvoke`.

4. **State is changed only in nodes, never in edge functions.** The routing edge is a pure function that reads state and returns the next node name.

5. **I import `call_model` and `call_tool` from `model_tools`** (which re-exports `call_tool` from `mcp_runtime`), as the agent module's docstring says.

6. **`tool_results` accumulates every tool call's result** so `handler.py`'s `_add_citations` can find `search_handbook` results.
