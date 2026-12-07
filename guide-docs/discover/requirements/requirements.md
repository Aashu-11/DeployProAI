# Requirements: Module 5 - Signed approval links and "first click wins"

## Goal

Enable managers to approve or reject expense claims through signed links that cannot be forged, and ensure that only the first click on any link (Approve or Reject) records a decision, even if multiple clicks arrive simultaneously.

## Functional requirements

### FR1: Cryptographic signature generation
`sign(payload, key)` creates an HMAC-SHA256 signature of the payload string using the secret key, returning it as 64 lowercase hexadecimal characters. This signature proves that the token was created by the system and has not been altered.

**Test:** The test `test_the_signature_is_hmac_sha256_in_hex()` verifies that sign() produces the correct hex output, that different inputs produce different signatures, and that all characters are valid hex digits.

### FR2: Token creation
`make_token(claim_id, decision, expires_at, key)` creates a signed token in the format `claim_id.decision.expires_at.signature`, where the signature covers the first three parts joined by dots. This token becomes the query parameter in Approve and Reject links.

**Test:** The test `test_a_good_link_works()` verifies the token format has exactly 4 dot-separated parts starting with the claim_id and decision.

### FR3: Token validation - form and signature
`check_token(token, key, now)` validates the token's structure and signature. It returns `("invalid", "", "")` if:
- The token doesn't have exactly 4 dot-separated parts
- The claim_id doesn't match the pattern `EXP-\d+` (EXP- followed by digits)
- The decision is not exactly "approve" or "reject"
- The expires_at is not a valid integer timestamp
- The signature is not exactly 64 hexadecimal characters
- The signature doesn't match what sign() would produce for that payload

The signature comparison uses `hmac.compare_digest()` to prevent timing attacks that could reveal partial signature matches.

**Test:** The tests `test_a_changed_letter_is_refused()`, `test_a_link_signed_with_another_key_is_refused()`, and `test_a_badly_formed_token_is_refused()` verify that any form error or signature mismatch returns "invalid".

### FR4: Token validation - expiry
If the token's form and signature are valid, `check_token()` checks the expiry. It returns `("expired", claim_id, decision)` if `now >= expires_at` (the current time is at or after the expiry timestamp). Otherwise it returns `("ok", claim_id, decision)`.

**Test:** The test `test_an_expired_link_is_refused()` verifies that a token is expired when now equals or exceeds expires_at.

### FR5: First click wins
`record_decision(conn, claim_id, new_status)` records the manager's decision only if the claim is still waiting for review. It executes one UPDATE statement:

```sql
UPDATE claims 
SET status = new_status, decided_by = 'manager' 
WHERE claim_id = ? AND status = 'manager_review'
```

The WHERE clause ensures that only claims still in "manager_review" status are updated. The function returns `True` if the UPDATE changed exactly 1 row (this click was first), or `False` if it changed 0 rows (the claim was already decided or not waiting).

This approach prevents race conditions: if two clicks arrive at the same moment, only one UPDATE will find `status = 'manager_review'` true and change the row. The other will find the status already changed and do nothing.

The function does not commit; `approvals.py` runs it inside a transaction that it manages (BEGIN IMMEDIATE, COMMIT, or ROLLBACK).

**Test:** The tests `test_the_first_click_records_the_decision()`, `test_a_second_click_changes_nothing()`, and `test_a_claim_that_is_not_waiting_is_never_changed()` verify the first-click-wins behavior.

## Guardrails

### G1: Tamper-proof links
The HMAC-SHA256 signature makes links tamper-proof. Changing even one character in the claim_id, decision, or expiry breaks the signature, and `check_token()` rejects the token as invalid. An attacker cannot forge a valid signature without the secret key.

**Enforced by:** `sign()` using HMAC-SHA256, and `check_token()` using `hmac.compare_digest()` to compare signatures.

### G2: Timing attack resistance
The signature comparison uses `hmac.compare_digest()` instead of `==`. This function takes constant time regardless of how many characters match, preventing an attacker from learning anything about the correct signature by measuring how long the comparison takes.

**Enforced by:** `check_token()` using `hmac.compare_digest()` for signature comparison, never `==`.

### G3: Atomic decision recording
Only the first click on Approve or Reject for a claim records a decision. Even if two clicks happen at the exact same moment, only one changes the database. This is enforced by the WHERE clause (`status = 'manager_review'`) in a single UPDATE statement, which is atomic at the database level.

**Enforced by:** `record_decision()` using one guarded UPDATE with `WHERE status = 'manager_review'`, never reading status separately before writing.

### G4: No duplicate decisions
Once a claim's status changes from "manager_review" to "approved" or "rejected", no subsequent link can change it. The WHERE clause in the UPDATE ensures this: if status is not "manager_review", the UPDATE changes zero rows.

**Enforced by:** The WHERE clause in `record_decision()`.

## How each requirement will be tested

- **FR1 (signature):** Run `uv run pytest tests/test_module5.py::test_the_signature_is_hmac_sha256_in_hex` and verify it passes.
- **FR2 (token creation):** Run `uv run pytest tests/test_module5.py::test_a_good_link_works` and verify it passes.
- **FR3 (validation - form/signature):** Run the tests for changed letters, wrong key, and bad form; verify all pass.
- **FR4 (validation - expiry):** Run `uv run pytest tests/test_module5.py::test_an_expired_link_is_refused` and verify it passes.
- **FR5 (first click wins):** Run the three record_decision tests and verify all pass.
- **All requirements:** Run `uv run pytest tests/test_module5.py` and verify all 11 tests pass.
- **Regression:** Run `uv run pytest` and verify all earlier modules' tests still pass.
- **End-to-end:** Run `uv run approvals.py list` to see a waiting claim with links, then `uv run approvals.py decide "<approve link>"` to verify "Decision recorded: approved", then run it again to verify "Decision already recorded".
- **Code quality:** Run `uv run check.py` and verify every line passes.
