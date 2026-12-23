"""Optional FastAPI and LangGraph host for the same UI."""

from typing import TypedDict

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from langgraph.graph import END, START, StateGraph
from starlette.concurrency import run_in_threadpool

from app import LIMIT, handle
from engine import ROOT, allowed, compose, screen


class State(TypedDict, total=False):
    text: str
    impact: str
    version: str
    llm: bool
    graph: bool
    result: dict


g = StateGraph(State)
g.add_node("screen", screen)
g.add_node("compose", compose)
g.add_edge(START, "screen")
g.add_conditional_edges(
    "screen",
    lambda s: "compose" if allowed(s) else END,
    {"compose": "compose", END: END},
)
g.add_edge("compose", END)
flow = g.compile()
api = FastAPI(title="ResolveAI")


@api.get("/")
def index():
    return FileResponse(ROOT / "web/index.html")


@api.post("/{operation}")
async def dispatch(operation: str, request: Request):
    if request.headers.get("x-resolve") != "1":
        raise HTTPException(403, "Missing X-Resolve header")
    body = await request.body()
    if len(body) > LIMIT:
        raise HTTPException(413, "File exceeds limit")
    try:
        return await run_in_threadpool(handle, "/" + operation, body, True)
    except ValueError as e:
        raise HTTPException(400, str(e))
