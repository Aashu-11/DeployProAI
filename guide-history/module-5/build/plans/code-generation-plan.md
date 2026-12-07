# Code generation plan: Module 5

## Implementation steps

### Step 1: Import required modules
- [x] Add `import hmac` at the top of links.py
- [x] Add `import hashlib` at the top of links.py

### Step 2: Implement sign() function
- [x] Use `hmac.new(key, payload.encode('utf-8'), hashlib.sha256)` to create the HMAC
- [x] Call `.hexdigest()` to get the signature as lowercase hexadecimal string
- [x] Return the signature (64 hex characters)

### Step 3: Implement make_token() function
- [x] Build the payload string: `f"{claim_id}.{decision}.{expires_at}"`
- [x] Call `sign(payload, key)` to get the signature
- [x] Return the complete token: `f"{payload}.{signature}"`

### Step 4: Implement check_token() - structure validation
- [x] Split the token on "." to get parts
- [x] Check that there are exactly 4 parts; if not, return `("invalid", "", "")`
- [x] Extract claim_id, decision, expiry_str, signature from parts
- [x] Validate claim_id matches pattern `EXP-\d+` using a regex or startswith/isdigit check
- [x] Validate decision is exactly "approve" or "reject"
- [x] Validate expiry_str contains only digits and convert to int
- [x] Validate signature is exactly 64 characters and all are hex digits (0-9, a-f)
- [x] If any validation fails, return `("invalid", "", "")`

### Step 5: Implement check_token() - signature verification
- [x] Build the expected payload: `f"{claim_id}.{decision}.{expires_at}"`
- [x] Call `sign(payload, key)` to compute the expected signature
- [x] Use `hmac.compare_digest(signature, expected_signature)` to compare (NOT ==)
- [x] If signatures don't match, return `("invalid", "", "")`

### Step 6: Implement check_token() - expiry check
- [x] Check if `now >= expires_at` (expired at or after the expiry time)
- [x] If expired, return `("expired", claim_id, decision)`
- [x] Otherwise, return `("ok", claim_id, decision)`

### Step 7: Implement record_decision() function
- [x] Execute the UPDATE query: `UPDATE claims SET status = ?, decided_by = 'manager' WHERE claim_id = ? AND status = 'manager_review'`
- [x] Pass parameters: `(new_status, claim_id)`
- [x] Get the cursor returned by execute()
- [x] Check `cursor.rowcount`
- [x] Return `True` if rowcount == 1 (first click, row was updated)
- [x] Return `False` if rowcount == 0 (not first, or not waiting)
- [x] Do NOT call commit() - the caller manages the transaction

### Step 8: Run module 5 tests
- [x] Run `uv run pytest tests/test_module5.py` and verify all 11 tests pass

### Step 9: Run regression tests
- [x] Run `uv run pytest` and verify all earlier modules' tests still pass

### Step 10: Run code quality check
- [x] Run `uv run check.py` and verify every line passes

### Step 11: Manual end-to-end testing
- [x] Run `uv run approvals.py list` to see a waiting claim with links
- [x] Copy one Approve link from the output
- [x] Run `uv run approvals.py decide "<link>"` and verify it prints "Decision recorded: approved"
- [x] Run the same command again and verify it prints "Decision already recorded"

## Key implementation notes

**Timing attack prevention:** In step 5, I must use `hmac.compare_digest()` for signature comparison, never `==`. The compare_digest function takes constant time regardless of how many characters match, preventing timing attacks where an attacker measures how long comparison takes to learn about the correct signature.

**Atomic first-click-wins:** In step 7, the WHERE clause includes `status = 'manager_review'`, which makes the update atomic. If two requests arrive simultaneously, only the first one finds the status still set to 'manager_review' and updates it. The second finds the status already changed and updates zero rows.

**No commit in record_decision:** Step 7 explicitly notes not to commit. The calling code in approvals.py manages the transaction with BEGIN IMMEDIATE, and either commits or rolls back based on the result.
