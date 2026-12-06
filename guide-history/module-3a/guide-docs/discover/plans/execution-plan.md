# Execution Plan: Module 3a

## Files to Change

### 1. `finnacle_mcp_server/server.py` (modify)
Add the `get_my_expense_claims` tool after the `search_handbook` tool. This is the only application file that changes in this module.

**Changes:**
- Add an empty Pydantic model `GetMyExpenseClaimsInput` for input validation (no fields)
- Add a helper function `read_expense_claims()` that reads and parses data/expense_claims.csv
- Add the `@mcp.tool()` decorated function `get_my_expense_claims(ctx: Context)` that:
  - Reads the asker_id from meta using the existing `asker_id_from(ctx)` helper
  - Raises an error if asker_id is None
  - Calls `read_expense_claims()` to get all claims
  - Filters claims by employee_id matching asker_id
  - Sorts by expense_date descending
  - Returns JSON array of claims

**Why this file:** It's the MCP server where all tools are defined. The `search_handbook` tool above it shows the exact pattern to follow.

## Work Order

1. **Add CSV reading helper** - Create `read_expense_claims()` function that uses Python's csv.DictReader to parse data/expense_claims.csv and convert amount to int
2. **Add empty input model** - Create `GetMyExpenseClaimsInput(BaseModel)` class with no fields
3. **Add the tool function** - Create `get_my_expense_claims(ctx)` with the @mcp.tool() decorator, following the same pattern as search_handbook
4. **Write tool tests** - Run pytest to verify all 7 tests pass
5. **Manual verification** - Run tools_check.py for E017 and E012 to verify correct claim isolation

## Tests to Write
No new test files needed. The module provides `tests/test_module3a.py` (locked, 7 tests) and `tools_check.py` (manual verification script). These are sufficient.

## What We Will Not Do
- Change any other files (mcp_runtime.py, handler.py, tests, data files are given and locked)
- Add database or caching layers (CSV reading per call is sufficient)
- Add validation for CSV data quality (we assume clean synthetic data)
- Add the AI agent that decides when to call this tool (that's module 3b)
- Add employee.csv reading (not needed; we filter claims by employee_id directly)
- Add authentication logic (the runtime already passes asker_id in meta)

## Success Criteria
All work is done when:
1. `uv run pytest tests/test_module3a.py` - all 7 tests pass
2. `uv run tools_check.py --as E017` - shows only EXP-0033
3. `uv run tools_check.py --as E012` - shows EXP-0031 and EXP-0027 in that order
4. `uv run check.py` - all checks pass
