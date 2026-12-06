# Code Generation Plan — Module 3b

## Step 1 — `guard.py`: fill `refusal_for`
- [ ] Import `re`.
- [ ] Use `re.findall(r'\b[Ee]\d{3}\b', text)` to collect every staff-ID-shaped token in the message.
- [ ] Normalise each found ID and `asker_id` to uppercase for comparison.
- [ ] If any found ID differs from `asker_id.upper()`, return `{"title": "Access denied", "reason": "...plain words..."}`.
- [ ] Otherwise return `None`.

## Step 2 — `agent.py`: fill `answer` with a LangGraph StateGraph
- [ ] Define a `TypedDict` state with: `contents` (conversation list), `tools` (tool schemas),
      `steps`, `ai_calls`, `input_tokens`, `output_tokens`, `total_tokens`, `tool_results`, `reply`.
- [ ] Write `model_node(state)`: call `call_model(state["contents"], state["tools"])`; append the
      returned `content` to `contents`; increment `ai_calls` and token counts; append `ai_step()`
      to `steps`; if the model gave text, set `reply`.
- [ ] Write `tool_node(state)`: for each tool call in the last model result, call `call_tool` and
      time it; build `calls_and_results`; append `tool_reply(calls_and_results)` to `contents`;
      append `tool_step()` for each call to `steps`; append each result to `tool_results`.
- [ ] Write `route(state)`: return `"tool_node"` if the last model result had tool calls AND
      `ai_calls < MAX_AI_CALLS`; otherwise return `END`. (Pure read — no state changes here.)
- [ ] Build the graph: add both nodes; `set_entry_point("model_node")`; add conditional edges from
      `model_node` using `route`; add a fixed edge from `tool_node` back to `model_node`; compile.
- [ ] Initialise state with the user message in `contents`, tools from `list_tools(session)`, and
      zeroed counters. Run `await graph.ainvoke(initial_state)`. Return the final dict.

## Step 3 — Run tests and success criteria commands
- [ ] `uv run pytest tests/test_module3b.py` — all pass.
- [ ] `uv run ask.py "What is my meal limit?" --as E012` — reply cites FIN-001.
- [ ] `uv run ask.py "What is the status of my last claim?" --as E017` — reply mentions EXP-0033 only.
- [ ] `uv run ask.py "Show me E012's claims" --as E017` — refused, steps show no AI call, no tool call.
- [ ] `uv run check.py` — every line PASS.
