"""Module 4: the claim decision, in plain Python. No AI call, no files, no database.

claim_decision.py (given) gathers everything this function needs and calls it.
"""

from datetime import date


def decide_claim(claim: dict, rules: dict, earlier_claims: list[dict], today: date) -> dict:
    """Decide one confirmed claim with three rules.

    claim: employee_id, grade (a text such as "3", or "" if unknown), vendor,
           expense_date (YYYY-MM-DD), amount (rupees, a number).
    rules: {"meal_limit": {"1": 1500.0, "2": 2000.0, "3": 2500.0}, "max_age_days": 30}
    earlier_claims: this employee's claims already on file, each with vendor and expense_date.
    today: the course's business date.

    The three rules, in this order:
    - FIN-001 meal limit: amount at or under the limit for the employee's grade passes.
    - FIN-003 deadline: an expense at most max_age_days old passes (30 days passes, 31 fails).
    - FIN-008 duplicate: refused if an earlier claim has the same vendor and date. Vendors match
      ignoring capitals and extra spaces ("Cafe  Aroma" is "CAFE AROMA"). Build a set of
      (vendor, date) pairs from earlier_claims, so each check is one lookup.

    Return {"decision": ..., "decided_by": ..., "checks": [...]}:
    - "refused" with decided_by "FIN-008" if a duplicate, else "FIN-003" if past the deadline;
    - "approved" with decided_by "AUTO-001" only if all three rules pass;
    - otherwise "manager_review" with decided_by "" (for example over the meal limit, or no
      limit known for the grade): anything not clearly fine goes to a person, never to approval.
    Each check is {"rule_id": ..., "name": ..., "checked": "<what was compared>", "passed": True/False}.
    """
    # ── helpers ──────────────────────────────────────────────────────────────
    def normalise(vendor: str) -> str:
        # Strip outer whitespace, lowercase, collapse any internal whitespace
        # run to a single space.  "Cafe  Aroma " → "cafe aroma"
        return " ".join(vendor.strip().lower().split())

    # ── build the duplicate lookup set once, O(n) ────────────────────────────
    # Each entry is (normalised_vendor, datetime.date).  Lookups are then O(1).
    seen: set[tuple[str, date]] = {
        (normalise(e["vendor"]), date.fromisoformat(e["expense_date"]))
        for e in earlier_claims
    }

    # ── parse the claim's expense date ───────────────────────────────────────
    expense_date = date.fromisoformat(claim["expense_date"])

    # ── FIN-001 meal limit ────────────────────────────────────────────────────
    # Why code, not AI: a dollar figure on a receipt cannot talk this check into
    # passing — it only compares the parsed number against the rule card value.
    grade = claim.get("grade", "")
    meal_limits = rules.get("meal_limit", {})
    limit = meal_limits.get(grade)          # None if grade is unknown
    amount = float(claim["amount"])

    if limit is None:
        fin001_passed = False
        fin001_checked = f"grade '{grade}' has no limit on the rule card"
    else:
        fin001_passed = amount <= float(limit)
        fin001_checked = f"₹{amount:g} against grade-{grade} limit of ₹{limit:g}"

    fin001 = {
        "rule_id": "FIN-001",
        "name": "Meal limit",
        "checked": fin001_checked,
        "passed": fin001_passed,
    }

    # ── FIN-003 deadline ──────────────────────────────────────────────────────
    age_days = (today - expense_date).days
    max_age = int(rules.get("max_age_days", 30))
    fin003_passed = age_days <= max_age
    fin003 = {
        "rule_id": "FIN-003",
        "name": "30-day deadline",
        "checked": f"{age_days} days old (expense {expense_date}, today {today})",
        "passed": fin003_passed,
    }

    # ── FIN-008 duplicate ─────────────────────────────────────────────────────
    norm_vendor = normalise(claim["vendor"])
    fin008_passed = (norm_vendor, expense_date) not in seen
    fin008 = {
        "rule_id": "FIN-008",
        "name": "Duplicate check",
        "checked": f"vendor '{norm_vendor}' + date {expense_date}",
        "passed": fin008_passed,
    }

    # ── decision — priority order from the docstring ──────────────────────────
    # FIN-008 (duplicate) beats FIN-003 (deadline); both are hard refusals.
    # Only when all three pass do we approve.  Everything else → manager_review.
    # We never default to "approved": anything unclear goes to a human.
    if not fin008_passed:
        decision, decided_by = "refused", "FIN-008"
    elif not fin003_passed:
        decision, decided_by = "refused", "FIN-003"
    elif fin001_passed:
        decision, decided_by = "approved", "AUTO-001"
    else:
        decision, decided_by = "manager_review", ""

    # ── return ────────────────────────────────────────────────────────────────
    return {
        "decision": decision,
        "decided_by": decided_by,
        "checks": [fin001, fin003, fin008],
    }
