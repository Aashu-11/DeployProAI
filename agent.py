"""Module 3b: the agent. The AI model decides which tool to call; the desk calls it; the model answers.
Use the helpers in model_tools.py: list_tools(), call_model(), call_tool(), tool_reply(),
ai_step() and tool_step().
"""
import time
from typing import TypedDict

from google.genai import types
from langgraph.graph import StateGraph, END
from mcp import ClientSession

from model_tools import list_tools, call_model, call_tool, tool_reply, ai_step, tool_step

MAX_AI_CALLS = 4  # a confused model must not loop and spend money


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------
# TypedDict tells LangGraph what fields our state has. Every node receives the
# full state dict and returns a dict of only the fields it changed; LangGraph
# merges those changes back into state automatically.

class AgentState(TypedDict):
    contents: list          # the conversation (user msg, model replies, tool results)
    tools: list             # MCP tool schemas, fetched once and reused
    asker_id: str           # passed to call_tool so the MCP server can filter
    last_model_result: dict # raw result from the most recent call_model call
    reply: str              # the model's last text answer
    steps: list             # "What I did" lines in order
    ai_calls: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    tool_results: list      # {"name": ..., "data": ...} for every tool call


# ---------------------------------------------------------------------------
# Module-level session holder
# ---------------------------------------------------------------------------
# The MCP session can't go in state (it isn't serialisable), so we store a
# thin wrapper here. Each call to answer() replaces it. This is safe because
# mcp_runtime runs each message in its own thread with its own event loop.
_session_ref: list = [None]


# ---------------------------------------------------------------------------
# Nodes  — state changes happen here, never in edges
# ---------------------------------------------------------------------------

async def model_node(state: AgentState) -> dict:
    """Make one AI call and record what happened."""
    call_number = state["ai_calls"] + 1
    result = await call_model(state["contents"], state["tools"])

    # Append Gemini's own Content object so the conversation is kept intact.
    # (Gemini 3 needs its own reply passed back unchanged on the next call.)
    new_contents = state["contents"] + [result["content"]]

    usage = result["usage_metadata"]
    return {
        "contents": new_contents,
        "last_model_result": result,
        "reply": result["text"],   # "" when the model only requested tools
        "steps": state["steps"] + [ai_step(call_number, result)],
        "ai_calls": call_number,
        "input_tokens":  state["input_tokens"]  + usage["input_tokens"],
        "output_tokens": state["output_tokens"] + usage["output_tokens"],
        "total_tokens":  state["total_tokens"]  + usage["total_tokens"],
    }


async def tool_node(state: AgentState) -> dict:
    """Call every tool the model requested and feed results back into the conversation."""
    session = _session_ref[0]
    tool_calls = state["last_model_result"]["tool_calls"]
    asker_id = state["asker_id"]

    calls_and_results = []
    new_steps = list(state["steps"])
    new_tool_results = list(state["tool_results"])

    for tc in tool_calls:
        start = time.time()
        try:
            data = await call_tool(session, tc.name, dict(tc.args or {}), asker_id)
            elapsed = round(time.time() - start, 2)
            calls_and_results.append((tc, data))
            new_steps.append(tool_step(tc.name, data, elapsed))
            new_tool_results.append({"name": tc.name, "data": data})
        except Exception as exc:
            elapsed = round(time.time() - start, 2)
            calls_and_results.append((tc, exc))
            new_steps.append(tool_step(tc.name, exc, elapsed))

    # Give Gemini all the results as one "user" message.
    new_contents = state["contents"] + [tool_reply(calls_and_results)]

    return {
        "contents": new_contents,
        "steps": new_steps,
        "tool_results": new_tool_results,
    }


# ---------------------------------------------------------------------------
# Routing edge — pure read, no state changes
# ---------------------------------------------------------------------------

def route(state: AgentState) -> str:
    """After a model call: go to tool_node if tools were requested and cap not hit; else end."""
    if state["last_model_result"]["tool_calls"] and state["ai_calls"] < MAX_AI_CALLS:
        return "tool_node"
    return END


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

async def answer(session: ClientSession, text: str, asker_id: str) -> dict:
    """Answer one message with a LangGraph StateGraph: a model step, a tool step, and a routing edge.
    Start the conversation with the employee's message:
        [types.Content(role="user", parts=[types.Part(text=text)])]
    After the model step, the edge goes to the tool step if the model asked for tools (and fewer
    than MAX_AI_CALLS calls have been made), otherwise it ends. After the tool step, go back to the
    model. Change state only inside the steps; LangGraph ignores state changed in an edge.
    Return a dict with:
    - reply: the model's final text ("" if it stopped at the limit without one);
    - steps: the "What I did" lines in the order they happened (use ai_step() and tool_step());
    - ai_calls, input_tokens, output_tokens, total_tokens: summed over the AI calls;
    - tool_results: a list of {"name": tool name, "data": what the tool returned}.
    """
    # Store the session so tool_node can reach it.
    _session_ref[0] = session

    # ----- Build the graph -----
    graph = StateGraph(AgentState)
    graph.add_node("model_node", model_node)
    graph.add_node("tool_node", tool_node)
    graph.set_entry_point("model_node")
    graph.add_conditional_edges("model_node", route)   # route() decides: tool_node or END
    graph.add_edge("tool_node", "model_node")           # after tools, always back to model
    app = graph.compile()

    # ----- Initial state -----
    tools = await list_tools(session)
    initial: AgentState = {
        "contents": [types.Content(role="user", parts=[types.Part(text=text)])],
        "tools": tools,
        "asker_id": asker_id,
        "last_model_result": {
            "tool_calls": [],
            "text": "",
            "content": None,
            "usage_metadata": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
            "seconds": 0.0,
        },
        "reply": "",
        "steps": [],
        "ai_calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "tool_results": [],
    }

    final = await app.ainvoke(initial)

    return {
        "reply": final["reply"],
        "steps": final["steps"],
        "ai_calls": final["ai_calls"],
        "input_tokens": final["input_tokens"],
        "output_tokens": final["output_tokens"],
        "total_tokens": final["total_tokens"],
        "tool_results": final["tool_results"],
    }
