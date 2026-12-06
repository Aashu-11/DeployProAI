# Code Generation Plan: Module 3a

## File: finnacle_mcp_server/server.py

### Step 1: Add CSV reading helper function
- [x] Import `csv` module at the top of the file
- [x] Add `read_expense_claims()` function above the tool declaration
  - Open `data/expense_claims.csv` relative to the file's location using `Path(__file__).parent`
  - Use `csv.DictReader` to parse the CSV
  - Convert `amount` field from string to int for each row
  - Return list of dictionaries
  - Use `logger.error()` to stderr if file fails to open

### Step 2: Add empty Pydantic input model
- [x] Add `GetMyExpenseClaimsInput` class below `SearchHandbookInput`
  - Inherit from `BaseModel`
  - Include docstring: "The checked input of get_my_expense_claims."
  - Define no fields (empty class body with just `pass`)

### Step 3: Add the tool function with decorator
- [x] Add `@mcp.tool()` decorator
- [x] Define function signature: `get_my_expense_claims(ctx: Context) -> str:`
- [x] Write comprehensive docstring for the AI model (what it returns, field formats, no input needed)
  - State: "Get the expense claims of the employee who is asking"
  - List output fields: claim_id, employee_id, expense_date (YYYY-MM-DD), vendor, category, amount (rupees as number), status, decided_by, submitted_on (YYYY-MM-DD)
  - State: "Takes no input. Returns only the authenticated user's claims."
  - State: "Returns: JSON array of claims, newest first (sorted by expense_date)"

### Step 4: Implement tool logic
- [x] Call `asker_id_from(ctx)` to get who is asking
- [x] Check if asker_id is None, raise `ValueError("Missing asker_id in request metadata")` if so
- [x] Log the call: `logger.info("get_my_expense_claims called by %s", asker_id)`
- [x] Call `read_expense_claims()` to get all claims
- [x] Filter claims: `[c for c in claims if c["employee_id"] == asker_id]`
- [x] Sort filtered claims by expense_date descending: `sorted(..., key=lambda c: c["expense_date"], reverse=True)`
- [x] Return `json.dumps(sorted_claims, ensure_ascii=False)`

### Step 5: Verify the code
- [x] Check imports are complete: `csv`, `json`, `logging`, `Path` from `pathlib`
- [x] Check that logger is used (not print statements)
- [x] Check the tool uses the existing `asker_id_from()` helper
- [x] Confirm Pydantic model is empty (no fields)
- [x] Confirm tool function signature includes `ctx: Context`
- [x] Confirm all CSV fields are preserved in output

### Step 6: Run all tests
- [x] Run `uv run pytest tests/test_module3a.py` and verify all 7 tests pass
- [x] Run `uv run tools_check.py --as E017` and verify it lists only EXP-0033
- [x] Run `uv run tools_check.py --as E012` and verify it lists EXP-0031, EXP-0027 in that order
- [x] Run `uv run check.py` and verify all checks pass
