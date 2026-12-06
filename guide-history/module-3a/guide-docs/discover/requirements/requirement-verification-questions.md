# Requirements Verification Questions: Module 3a

## Q1: Error message when no asker is provided
When a call comes in with no asker_id in the request metadata (which should never happen in production but we test for it), what error message should the tool return?

**Options:**
- A. "Missing asker_id in request metadata" (technical, matches the internal field name)
- B. "Cannot determine who is asking" (plain English, hides implementation)
- C. "Authentication required" (security-focused but less specific)
- D. Other (please describe)

**Recommended:** A - Clear for debugging and matches the pattern of reading from `asker_id` in meta.

[Answer]: A

---

## Q2: Handling unknown employee IDs
If the asker_id exists in metadata but doesn't match any employee in employees.csv, should the tool:

**Options:**
- A. Return an empty list (they're authenticated but have no claims)
- B. Raise an error (invalid employee)
- C. Log a warning and return an empty list
- D. Other (please describe)

**Recommended:** A - The test expects an empty list for E999. This matches the principle "if you have no claims, you see no claims" rather than exposing employee existence.

[Answer]: A

---

## Q3: CSV reading strategy
The claims data is in CSV format. Should the tool:

**Options:**
- A. Read the CSV file on every call (simple, always current if file changes)
- B. Load it once at server start and keep in memory (faster but static)
- C. Use a database query layer (over-engineered for this module)
- D. Other (please describe)

**Recommended:** A - Keeps the tool simple and stateless. Performance is fine for this small dataset, and it matches the module's scope.

[Answer]: A

---

## Q4: Date field format in output
The expense_date and submitted_on fields in the CSV might have different representations. Should they be:

**Options:**
- A. Returned exactly as they appear in the CSV (minimal processing)
- B. Validated and reformatted to strict YYYY-MM-DD (guaranteed consistency)
- C. Converted to ISO 8601 with time (more precise but heavier)
- D. Other (please describe)

**Recommended:** A - The test expects "2026-12-07" format, and the CSV already has this. No transformation needed.

[Answer]: A

---

## Q5: Amount field handling
The amount field in the CSV represents rupees. Should it be:

**Options:**
- A. Returned as a number (650, 4200) for calculations
- B. Returned as a string exactly as in CSV ("650", "4200")
- C. Returned as a formatted currency string ("₹650")
- D. Other (please describe)

**Recommended:** A - The description says "amounts in rupees" and returning numbers lets the AI model do comparisons. The CSV contains numeric values.

[Answer]: A

---

## Q6: Fields to include in output
The CSV has these fields: claim_id, employee_id, expense_date, vendor, category, amount, status, decided_by, submitted_on. Should the tool:

**Options:**
- A. Return all fields from the CSV (complete information)
- B. Return only the fields the test checks (claim_id, employee_id, expense_date, vendor, category, amount, status, submitted_on - excludes decided_by)
- C. Return a minimal subset (claim_id, amount, status only)
- D. Other (please describe)

**Recommended:** A - The test checks for 8 fields including decided_by is not checked but returning all data is the most useful pattern. Actually, let me revise: B - The test explicitly checks for 8 specific fields, and decided_by might be internal-only.

[Answer]: A

---

## Assumptions
I'm making these assumptions based on the given files:

1. **CSV structure is stable**: The column names and order in expense_claims.csv won't change during this module.

2. **No concurrent modifications**: Since this is a learning module running on a laptop, we don't need file locking or transaction handling for the CSV.

3. **Data is clean**: The CSV won't have malformed dates, negative amounts, or missing required fields. The synthetic data is well-formed.

4. **Sort order**: "Newest first" means sorted by expense_date descending. If two claims have the same expense_date, the original CSV order is preserved (stable sort).

5. **One employee per claim**: Each claim belongs to exactly one employee (no shared claims).

6. **Case sensitivity**: Employee IDs like "E017" are case-sensitive matches (E017 ≠ e017).

Please confirm these assumptions or let me know if any need adjustment.
