# Execution Plan — Module 3b

## Files that change
| File | What changes |
|------|-------------|
| `guard.py` | Fill `refusal_for()` — regex scan, compare, return dict or None |
| `agent.py` | Fill `answer()` — LangGraph StateGraph with model node, tool node, routing edge |

## Files that do NOT change
`handler.py`, `model_tools.py`, `mcp_runtime.py`, `tests/test_module3b.py`, and every other file.

## Order of work
1. Write `guard.refusal_for` and verify the guard tests pass in isolation.
2. Write `agent.answer` with the StateGraph and verify the agent tests pass.
3. Run `uv run ask.py` for all three success-criteria queries.
4. Run `uv run check.py`.

## Tests
- Use only the locked `tests/test_module3b.py`. No new test file is needed for this module.

## What we will not do
- No conversation memory.
- No questions back to the user.
- No YAML allow-list.
- No changes to any given file.
