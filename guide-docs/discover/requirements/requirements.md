# Requirements — Module 3b: Guard and Agent

## Goal
Add a code-enforced privacy guard and a LangGraph agent loop to FinnacleDesk so that
(a) a message asking about another employee's claims is rejected in code before anything reaches
the AI model, and (b) the model can call tools to answer a question, with a hard cap of 4 AI
calls per message.

---

## Functional requirements

### FR-1 Guard: refuse another employee's ID
`guard.refusal_for(text, asker_id)` scans the message for any token matching `\b[Ee]\d{3}\b`
(case-insensitive, word-boundary anchored — covers E012 and e012).
- If it finds an ID that is not the asker's own (compared uppercase), it returns
  `{"title": "...", "reason": "..."}` with plain-English text for the employee.
- If it finds no foreign ID, it returns `None`.
- The asker's own ID in the message (e.g. "Show me E017's claims" when asker is E017) is **not**
  refused.

Tested by: `test_the_guard_refuses_another_employees_id`,
`test_the_guard_lets_through_no_id_or_the_askers_own`,
`test_a_refused_message_makes_no_ai_call_and_no_tool_call`.

### FR-2 Guard: enforced in code, before the model
The check happens inside `guard.refusal_for`, which `handler.py` calls before `agent.answer`.
No text from a refused message ever reaches `call_model`.

### FR-3 Agent: LangGraph StateGraph loop
`agent.answer(session, text, asker_id)` builds and runs a `StateGraph` with:
- **model_node** — calls `call_model`, appends its content to the conversation, accumulates
  token counts and steps.
- **tool_node** — for each tool call the model requested, calls `call_tool`, collects results,
  appends `tool_reply(...)` to the conversation, accumulates tool steps.
- **route edge** (after model_node) — goes to `tool_node` if the model asked for tools AND
  `ai_calls < MAX_AI_CALLS`; otherwise ends.
- After `tool_node`, always returns to `model_node`.

State is changed **only inside nodes**; the edge function is a pure read.

Tested by: `test_the_agent_calls_the_tool_then_answers`, `test_the_steps_are_in_the_order_they_happened`,
`test_the_tokens_are_added_up`, `test_the_agent_stops_after_four_ai_calls`,
`test_two_messages_in_a_row_through_the_chat_page`.

### FR-4 Agent: 4-call hard cap
When `ai_calls == MAX_AI_CALLS (4)` and the model still wants tools, the edge ends the graph.
`reply` is `""` (the docstring says empty string when stopped at the limit without a text answer).

### FR-5 Agent return value
Returns a dict with: `reply` (str), `steps` (list in call order), `ai_calls`, `input_tokens`,
`output_tokens`, `total_tokens` (all summed), `tool_results` (list of `{"name", "data"}`).

---

## Guardrails (what must never happen)

| # | Never | How code enforces it |
|---|-------|----------------------|
| G-1 | A message naming another employee's ID reaches the AI model | `guard.refusal_for` returns a refusal; `handler.py` returns early before calling `agent.answer` |
| G-2 | The agent makes more than 4 AI calls for one message | The routing edge checks `ai_calls < MAX_AI_CALLS` and routes to END when the cap is hit |

---

## Out of scope (this module)
Conversation memory, questions back to the user, and a YAML allow-list are **not** built here.
