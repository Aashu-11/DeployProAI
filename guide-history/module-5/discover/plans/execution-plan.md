# Execution plan: Module 5

## Files to change

### links.py (modify)
Fill in the four empty functions:
1. `sign(payload, key)` - Use `hmac.new()` with SHA256 to create the signature, return as hex
2. `make_token(claim_id, decision, expires_at, key)` - Build the payload string, call sign(), return the complete token
3. `check_token(token, key, now)` - Parse and validate the token, check signature with `hmac.compare_digest()`, check expiry, return appropriate tuple
4. `record_decision(conn, claim_id, new_status)` - Execute the guarded UPDATE, return True if rowcount is 1, False if 0

This is the only file that changes.

## Tests to run

### Module 5 tests (must all pass)
- `uv run pytest tests/test_module5.py` - All 11 tests for the four functions

### Regression tests (must all still pass)
- `uv run pytest` - Every test from earlier modules

### Manual verification
- `uv run approvals.py list` - Shows a waiting claim with Approve and Reject links
- `uv run approvals.py decide "<approve link>"` - First run prints "Decision recorded: approved"
- Same command again - Second run prints "Decision already recorded"

### Code quality
- `uv run check.py` - All checks must pass

## Work order

1. **Implement sign()** - Import hmac and hashlib, create HMAC-SHA256 signature, return as lowercase hex
2. **Implement make_token()** - Build payload string from three parts, call sign(), concatenate all four parts with dots
3. **Implement check_token()** - Split token on dots, validate each part's format (claim ID pattern, decision in allowed list, expiry is digits, signature is 64 hex chars), verify signature matches using `hmac.compare_digest()`, check expiry, return appropriate tuple
4. **Implement record_decision()** - Execute UPDATE with WHERE clause on claim_id and status='manager_review', check cursor.rowcount, return boolean
5. **Run all tests** - Verify module 5 tests pass and regression tests still pass
6. **Manual testing** - Run the approvals.py commands to verify end-to-end behavior
7. **Code quality check** - Run check.py

## What I will NOT do

- Change any file other than `links.py`
- Modify the locked test file `tests/test_module5.py`
- Add logging, printing, or any code that would expose the secret key
- Commit the secret key file `data/approval.key`
- Add extra features beyond the four required functions
- Create a new test file (the existing tests are sufficient)
