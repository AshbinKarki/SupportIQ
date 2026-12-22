"""Closed tool registry for the local employee role. Human consent is not a model tool."""
import re
from time import perf_counter
from typing import Literal
from uuid import UUID


from pydantic import BaseModel, ConfigDict, Field

from triage import category
from workflow import SERVICES


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Question(Schema):
    query: str = Field(min_length=1, max_length=2000)


class Subject(Schema):
    subject: str = Field(min_length=1, max_length=240)


class Create(Subject):
    request_id: str = Field(min_length=1, max_length=80)
    impact: Literal["single user", "team blocked", "company blocked"] = "single user"


class TicketRef(Schema):
    ticket_id: UUID


class ServiceRef(Schema):
    service: Literal["vpn", "email", "wireless"]


class ToolResult(Schema):
    tool: str
    summary: str
    records: list[dict] = Field(default_factory=list)


class Tools:
    def __init__(self, desk):
        self.desk = desk
        self.store = desk.tickets
        self.registry = {
            "search_knowledge_base": (Question, self.search),
            "classify_issue": (Subject, self.classify),
            "check_service_status": (ServiceRef, self.status),
            "check_user_account": (Schema, self.account),
            "run_network_diagnostics": (Schema, self.diagnostics),
            "detect_duplicate_ticket": (Subject, self.duplicates),
            "create_ticket": (Create, self.create),
            "update_ticket": (TicketRef, self.resolve),
            "get_ticket_status": (TicketRef, self.ticket),
            "request_human_approval": (TicketRef, self.request),
            "assign_support_team": (TicketRef, self.approved),
            "escalate_ticket": (TicketRef, self.approved),
        }

    def execute(self, token, name, arguments):
        owner = self.store.principal(token)
        start = perf_counter()
        outcome = "error"
        known = name in self.registry
        try:
            if not known:
                raise ValueError("Unknown tool")
            schema, handler = self.registry[name]
            summary, records = handler(token, schema.model_validate(arguments))
            result = ToolResult(tool=name, summary=summary, records=records)
            outcome = "ok"
            return result.model_dump()
        finally:
            self.store.record_tool(owner, name if known else "unknown", outcome, (perf_counter()-start)*1000)

    def search(self, token, arg):
        return "Current runbook evidence", self.desk.lookup(arg.query)

    def classify(self, token, arg):
        return "Category suggestion only", [{"category": category(arg.subject)}]

    def status(self, token, arg):
        return "Simulated service status", [{"service": arg.service, "status": SERVICES[arg.service]}]

    def account(self, token, arg):
        return "Simulated self-service account", [{"status": "active", "role": "requester"}]

    def diagnostics(self, token, arg):
        return "Simulated probes; no network commands executed", [
            {"probe": "wireless gateway", "status": SERVICES["wireless"]},
            {"probe": "VPN tunnel", "status": SERVICES["vpn"]}]

    def duplicates(self, token, arg):
        candidates = self.store.list(token)
        if self.desk.index and candidates:
            vectors = self.desk.index.embed(["search_document: " + arg.subject] +
                                            ["search_document: " + t["subject"] for t in candidates[:100]])
            scores = vectors[1:] @ vectors[0]
            method, threshold = "embedding cosine (first 100 own tickets)", 0.85
        else:
            def terms(text):
                return set(re.findall(r"\w+", text.casefold()))
            query = terms(arg.subject)
            scores = [len(query & terms(t["subject"])) / max(1, len(query | terms(t["subject"]))) for t in candidates]
            method, threshold = "offline word overlap", 0.65
        matches = [{"ticket_id": t["id"], "similarity": round(float(s), 4)}
                   for t, s in zip(candidates, scores) if s >= threshold]
        return method, sorted(matches, key=lambda m: -m["similarity"])[:5]

    def create(self, token, arg):
        return "Ticket recorded", [self.store.create(token, arg.request_id, arg.subject, arg.impact)]

    def resolve(self, token, arg):
        return "Ticket resolved", [self.store.resolve(token, str(arg.ticket_id))]

    def ticket(self, token, arg):
        return "Ticket status", [self.store.ticket(token, str(arg.ticket_id))]

    def request(self, token, arg):
        return "Escalation request status", [self.store.escalation(token, str(arg.ticket_id))]

    def approved(self, token, arg):
        # Assignment and escalation are committed together by the human decision endpoint.
        approval = self.store.approval_status(token, str(arg.ticket_id))
        ticket = self.store.ticket(token, str(arg.ticket_id))
        if not approval or approval["state"] != "approved" or ticket["status"] != "escalated":
            raise ValueError("Explicit requester approval on an open ticket is required")
        return "Approved assignment already applied", [{**ticket, "assigned_team": approval["team"]}]
