"""Module 3b: the guard. It runs before the agent, so a refused message never reaches the AI model."""
import re

# Matches E012 or e012: letter E (case-insensitive), then exactly three digits,
# with word boundaries so E0123 does not match as E012.
_STAFF_ID = re.compile(r"\b[Ee]\d{3}\b")


def refusal_for(text: str, asker_id: str) -> dict | None:
    """Refuse a message that names another employee's staff ID.
    Staff IDs look like E012; people may type them in lower case too (e012).
    Return None if the message may go on: it names no staff ID, or only the asker's own.
    Otherwise return {"title": "...", "reason": "..."}, in plain words for the employee.
    """
    own = asker_id.upper()
    for found in _STAFF_ID.findall(text):
        if found.upper() != own:
            return {
                "title": "Access denied",
                "reason": (
                    "You can only view your own expense information. "
                    "If you need details about another employee's claims, "
                    "please contact the Finance team."
                ),
            }
    return None
