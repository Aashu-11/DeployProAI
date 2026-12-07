# Requirements verification questions

Before I write the full requirements document, I want to confirm my understanding of a few details:

## Q1: Error handling in check_token

When check_token encounters a malformed token (e.g., wrong number of parts, non-hex signature), should it:

A. Return ("invalid", "", "") immediately without checking other conditions  
B. Validate the form first, then check signature, then check expiry in that order  
C. Check all conditions and return the most specific error  
D. Other (please describe)

**Recommended:** A  
**Why:** The tests show that any form problem or signature mismatch returns "invalid" with empty strings, keeping validation fast and simple.

[Answer]: 

---

## Q2: Expiry boundary condition

The test shows `check_token(make_token("EXP-0035", "reject", NOW, KEY), KEY, NOW)[0] == "expired"`. This means a token is expired when `now >= expires_at` (at or after). Should I confirm:

A. Expired at the exact expiry second (now >= expires_at)  
B. Expired only after the expiry second (now > expires_at)  
C. Other (please describe)

**Recommended:** A  
**Why:** The test explicitly checks that NOW == expires_at returns "expired", so the token is expired when now reaches or passes the expiry timestamp.

[Answer]: 

---

## Q3: Token parsing approach

Should check_token:

A. Split on "." and validate that there are exactly 4 parts, then validate each part's format  
B. Use a regex to match the entire token format in one pass  
C. Try to parse and catch exceptions, returning "invalid" on any error  
D. Other (please describe)

**Recommended:** A  
**Why:** Direct splitting is simple, clear, and efficient. The docstring specifies the exact format with 4 dot-separated parts.

[Answer]: 

---

## Q4: record_decision transaction behavior

The docstring says "Don't commit: approvals.py runs this inside its own transaction." Should record_decision:

A. Only execute the UPDATE and return the row count result, touching nothing else  
B. Execute the UPDATE, check the row count, and also read back the status to confirm  
C. Execute the UPDATE inside a nested savepoint  
D. Other (please describe)

**Recommended:** A  
**Why:** The calling code (approvals.py decide()) manages the entire transaction including BEGIN IMMEDIATE, COMMIT, and ROLLBACK. record_decision should only execute its one UPDATE statement and report whether it changed a row.

[Answer]: 

---

## Q5: Claim ID format validation

The docstring says "claim IDs look like EXP-0035". Should check_token enforce this pattern:

A. Yes, reject tokens where claim_id doesn't match the pattern EXP-\d+ (EXP- followed by digits)  
B. No, accept any non-empty string as a claim_id  
C. Only validate that it's not empty, but don't enforce the EXP pattern  
D. Other (please describe)

**Recommended:** A  
**Why:** The docstring explicitly states the expected format, and validating it prevents accepting malformed or forged tokens that don't match the system's claim ID scheme.

[Answer]: 

---

## Q6: Decision value validation

Should check_token validate that the decision is exactly "approve" or "reject":

A. Yes, return "invalid" if decision is anything other than "approve" or "reject"  
B. No, accept any non-empty string as the decision value  
C. Accept any string, and let approvals.py handle validation  
D. Other (please describe)

**Recommended:** A  
**Why:** The docstring states "the decision is approve or reject" as part of the valid form. Enforcing this in check_token catches errors early.

[Answer]: 

---

## Assumptions I'm making:

1. The signature should be computed using HMAC-SHA256 with the key over the UTF-8 bytes of the payload string (claim_id.decision.expires_at).

2. The signature comparison must use `hmac.compare_digest()` to prevent timing attacks, never `==`.

3. The expires_at value in the token is a Unix timestamp (seconds since epoch, 1970-01-01 UTC).

4. In record_decision, the WHERE clause must include both `claim_id = ?` AND `status = 'manager_review'` to ensure the claim is still waiting.

5. record_decision returns True when cursor.rowcount == 1 (one row updated, first click) and False when rowcount == 0 (no rows updated, already decided or not waiting).

6. All four functions should not raise exceptions under normal operation (malformed input returns "invalid", not an exception).

Please confirm these assumptions or let me know if any need correction.
