# Requirements: Module 3a - Employee Expense Claims Tool

## Goal
Add a secure MCP tool `get_my_expense_claims` that returns an employee's own expense claims from the CSV data file. The tool enforces data privacy: an employee can only see their own claims, never another person's, regardless of how the AI model phrases the request.

## Functional Requirements

### FR1: Tool Declaration and Interface
The tool is registered with FastMCP using the `@mcp.tool()` decorator and named `get_my_expense_claims`. It accepts zero inputs (enforced by an empty Pydantic model) so the AI model has no way to specify an employee ID in the arguments.

**Test:** The test `test_the_tool_takes_no_inputs` verifies the tool's input schema has no properties.

### FR2: Authentication and Authorization
The tool reads who is asking from `ctx.request_context.meta.asker_id` using `getattr()` (the meta is an object, not a dict). If the asker_id is missing, the tool raises an error with the message "Missing asker_id in request metadata". If the asker_id is present but unknown (not in employees.csv), the tool returns an empty list.

**Test:** The test `test_a_call_with_no_asker_is_refused` checks that a call without meta fails with an error mentioning "asker". The test `test_an_unknown_employee_gets_no_claims` checks that E999 gets an empty list.

### FR3: Data Retrieval
The tool reads `data/expense_claims.csv` on every call. It filters claims where the `employee_id` column matches the asker_id exactly (case-sensitive). Claims are sorted by `expense_date` descending (newest first), with stable sort for ties.

**Test:** The test `test_claims_come_newest_first` verifies E012's claims come in order EXP-0031, EXP-0027 (dates 2026-12-02, 2026-11-20).

### FR4: Data Isolation
Each employee sees only their own claims. The tool returns only rows where `employee_id` equals the asker_id.

**Test:** The test `test_an_employee_sees_only_their_own_claims` checks E017 gets only EXP-0033. The test `test_claims_come_newest_first` checks all of E012's claims have employee_id "E012".

### FR5: Output Format
The tool returns a JSON array of claim objects. Each claim includes all fields from the CSV: `claim_id`, `employee_id`, `expense_date`, `vendor`, `category`, `amount`, `status`, `decided_by`, and `submitted_on`. Dates remain as YYYY-MM-DD strings from the CSV. Amounts are returned as numbers (integers or floats) for the AI model to calculate with.

**Test:** The test `test_each_claim_has_the_described_fields` checks for 8 fields (all except decided_by) and verifies expense_date format "2026-12-07".

### FR6: Tool Description for AI Model
The tool's docstring describes what it returns, lists each output field with its format (dates as YYYY-MM-DD, amounts as numbers in rupees), and explicitly states it takes no input. This docstring is what the AI model sees when deciding whether to call the tool.

**Test:** Manual verification during code review; the AI model uses this in module 3b.

### FR7: Logging
The tool logs to standard error only (using the logger configured for the module). No output goes to stdout, which would break the MCP protocol's JSON-RPC communication.

**Test:** The MCP server starts and communicates successfully with the runtime (verified by all tests passing).

## Guardrails

### G1: No User-Controlled Employee Selection
The tool accepts no inputs at all. The Pydantic input model is an empty class with no fields. This makes it impossible for the AI model to specify whose claims to retrieve—the asker_id always comes from the system's authentication layer in `_meta`.

**Enforcement:** Pydantic validation rejects any arguments. The test `test_the_tool_takes_no_inputs` verifies the schema.

### G2: Mandatory Authentication
If `asker_id` is missing from the request metadata, the tool raises an error immediately and returns nothing. The error message identifies the problem for debugging.

**Enforcement:** The first line of the tool's logic checks for asker_id and raises if None. The test `test_a_call_with_no_asker_is_refused` verifies this.

### G3: Data Access Boundary
The tool filters claims by exact match on employee_id. There is no "view all" mode, no wildcard, no parameterization. Even if an employee ID doesn't exist, the tool returns an empty list rather than exposing whether that ID is valid.

**Enforcement:** The filter logic is a simple equality check. The test `test_an_employee_sees_only_their_own_claims` and `test_claims_come_newest_first` verify isolation.

## Testing Summary
All requirements are verified by `tests/test_module3a.py` (7 tests), `tools_check.py` (manual runs for E017 and E012), and `check.py` (code quality). Success means: pytest passes, tools_check shows the correct claims for each employee, and check.py reports all PASS.
