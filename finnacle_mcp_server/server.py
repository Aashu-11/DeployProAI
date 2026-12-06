"""FinnacleDesk's MCP server, built with FastMCP.

Each @mcp.tool() function becomes a tool the AI model can ask for. The model sees
the tool's name, its description (the docstring) and its inputs (the parameters),
so write the description for the model: what the tool returns, and in what format.
"""

import csv
import json
import logging
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from mcp.server.fastmcp import Context, FastMCP
from pydantic import BaseModel, Field

import handbook_search

load_dotenv()  # this server runs in its own process, so it loads .env itself
logger = logging.getLogger(__name__)

mcp = FastMCP("finnacle")


def asker_id_from(ctx: Context) -> str | None:
    """Who is asking. The desk puts it in the request's _meta; the model never sees it.

    _meta is an object, not a dictionary, so read it with getattr().
    """
    return getattr(ctx.request_context.meta, "asker_id", None)


class SearchHandbookInput(BaseModel):
    """The checked input of search_handbook."""
    question: str = Field(min_length=1, max_length=500)


class GetMyExpenseClaimsInput(BaseModel):
    """The checked input of get_my_expense_claims."""
    pass


def read_expense_claims() -> list[dict]:
    """Read all expense claims from the CSV file.
    
    Returns a list of dictionaries, one per claim, with amount converted to int.
    """
    csv_path = Path(__file__).parent.parent / "data" / "expense_claims.csv"
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            claims = []
            for row in reader:
                # Convert amount to int for calculations
                row["amount"] = int(row["amount"])
                claims.append(row)
            return claims
    except Exception as e:
        logger.error("Failed to read expense claims: %s", e)
        raise


@mcp.tool()
def search_handbook(
    question: Annotated[str, Field(min_length=1, max_length=500,
                                   description="The Finance policy question, as plain text of 1 to 500 characters.")],
    ctx: Context,
) -> str:
    """Search the FinWorks Finance Policy handbook.

    Input: question, plain text of 1 to 500 characters, for example "What is the meal limit for Grade 3?".
    Returns: a JSON list of up to 5 passages, best match first. Each passage has rule_id
    (for example FIN-001), title, text, source, and score (0 to 1). Cite rule IDs only from these passages.
    """
    logger.info("search_handbook called by %s", asker_id_from(ctx))
    checked = SearchHandbookInput(question=question)
    return json.dumps(handbook_search.search(checked.question), ensure_ascii=False)


# Module 3a: add the get_my_expense_claims tool below this line.


@mcp.tool()
def get_my_expense_claims(ctx: Context) -> str:
    """Get the expense claims of the employee who is asking.
    
    Takes no input. Returns only the authenticated user's own expense claims.
    
    Returns: JSON array of claim objects, newest first (sorted by expense_date descending).
    
    Each claim has these fields:
    - claim_id: the claim's unique identifier (string, e.g., "EXP-0033")
    - employee_id: who filed the claim (string, e.g., "E017")
    - expense_date: when the expense occurred (string, YYYY-MM-DD format, e.g., "2026-12-07")
    - vendor: where the money was spent (string, e.g., "The Bay Leaf")
    - category: expense type (string, e.g., "meal", "local_conveyance", "client_entertainment")
    - amount: expense amount in rupees (number, e.g., 4200)
    - status: claim status (string, e.g., "pending", "approved")
    - decided_by: who approved/rejected, if decided (string, e.g., "AUTO-001", or empty)
    - submitted_on: when the claim was filed (string, YYYY-MM-DD format, e.g., "2026-12-08")
    """
    asker_id = asker_id_from(ctx)
    if asker_id is None:
        raise ValueError("Missing asker_id in request metadata")
    
    logger.info("get_my_expense_claims called by %s", asker_id)
    
    # Read all claims and filter to this employee's claims only
    all_claims = read_expense_claims()
    my_claims = [c for c in all_claims if c["employee_id"] == asker_id]
    
    # Sort newest first by expense_date
    my_claims_sorted = sorted(my_claims, key=lambda c: c["expense_date"], reverse=True)
    
    return json.dumps(my_claims_sorted, ensure_ascii=False)

