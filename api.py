"""SupportIQ local HTTP API. Use loopback for the offline portfolio demo."""
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from starlette.responses import JSONResponse

from security import Forbidden, RequestBoundary
from support import Support


@asynccontextmanager
async def lifespan(app):
    app.state.support = Support()
    yield
    app.state.support.tickets.engine.dispose()


app = FastAPI(title="SupportIQ", lifespan=lifespan)
app.add_middleware(RequestBoundary)


@app.exception_handler(PermissionError)
async def unauthorized(request, exc):
    return JSONResponse({"detail": "Invalid session"}, status_code=401)


@app.exception_handler(LookupError)
async def missing(request, exc):
    return JSONResponse({"detail": "Ticket not found"}, status_code=404)


@app.exception_handler(ValueError)
async def invalid(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=400)


class TicketInput(BaseModel):
    impact: Literal["single user", "team blocked", "company blocked"] = "single user"
    subject: str = Field(min_length=1, max_length=240)
    request_id: str = Field(min_length=1, max_length=80)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


def token(credentials: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())]):
    return credentials.credentials


Principal = Annotated[str, Depends(token)]


@app.post("/sessions", status_code=201)
def session():
    return {"token": app.state.support.tickets.new_session()}


class KnowledgeQuery(Question):
    document: str | None = Field(default=None, min_length=1, max_length=255)


@app.get("/knowledge/citation")
def citation(reference: str):
    return app.state.support.citation(reference)


@app.post("/knowledge/search")
def lookup(data: KnowledgeQuery):
    return {"mode": "offline-keyword" if app.state.support.mode == "lexical" else app.state.support.mode, "evidence": app.state.support.lookup(data.question, data.document)}


@app.post("/tickets")
def create(data: TicketInput, principal: Principal):
    return app.state.support.tickets.create(principal, data.request_id, data.subject, data.impact)


@app.get("/tickets")
def tickets(principal: Principal):
    return app.state.support.tickets.list(principal)


@app.get("/tickets/{ticket_id}/history")
def history(ticket_id: str, principal: Principal):
    return app.state.support.tickets.history(principal, ticket_id)


@app.post("/tickets/{ticket_id}/resolve")
def resolve(ticket_id: str, principal: Principal):
    return app.state.support.tickets.resolve(principal, ticket_id)

@app.post("/support/turn")
def chat(data: Question):
    return app.state.support.workflow.invoke({"question": data.question})


class ApprovalDecision(BaseModel):
    decision: Literal["approve", "decline"]


class ChatInput(Question):
    request_id: str = Field(min_length=1, max_length=80)


@app.post("/conversation/turns")
def conversation_turn(data: ChatInput, principal: Principal):
    return app.state.support.chat(principal, data.request_id, data.question)


@app.get("/conversation/turns")
def conversation_history(principal: Principal):
    return app.state.support.tickets.transcript(principal)


@app.post("/tickets/{ticket_id}/escalation")
def request_escalation(ticket_id: str, principal: Principal):
    return app.state.support.tickets.escalation(principal, ticket_id)


@app.post("/tickets/{ticket_id}/escalation/decision")
def decide_escalation(ticket_id: str, data: ApprovalDecision, principal: Principal):
    return app.state.support.tickets.escalation(principal, ticket_id, data.decision)

@app.post("/tools/{name}")
def execute_tool(name: str, arguments: dict, principal: Principal):
    return app.state.support.tools.execute(principal, name, arguments)


@app.get("/tool-runs")
def tool_runs(principal: Principal):
    return app.state.support.tickets.tool_runs(principal)


@app.exception_handler(Forbidden)
async def forbidden(request, exc):
    return JSONResponse({"detail": "Insufficient permission"}, status_code=403)


@app.get("/operations/summary")
def operations_summary(principal: Principal):
    return app.state.support.tickets.operations_summary(principal)
