"""Transactional ticket service shared by API and interactive clients."""
import hashlib
import re
import secrets
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    event,
    func,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Session
from sqlalchemy.pool import NullPool

from database import upgrade
from providers import redact
from triage import IMPACT_PRIORITY, category


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"
    id = Column(String(36), primary_key=True)
    token_hash = Column(String(64), nullable=False, unique=True)


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (UniqueConstraint("owner", "request_id"),)
    id = Column(String(36), primary_key=True)
    owner = Column(ForeignKey("accounts.id"), nullable=False, index=True)
    request_id = Column(String(80), nullable=False)
    subject = Column(String(240), nullable=False)
    status = Column(String(20), nullable=False, default="open")


class TicketTriage(Base):
    __tablename__ = "ticket_triage"
    ticket_id = Column(ForeignKey("tickets.id"), primary_key=True)
    impact = Column(String(32), nullable=False)
    priority = Column(String(16), nullable=False)
    category = Column(String(64), nullable=False)


class TicketEvent(Base):
    __tablename__ = "ticket_events"
    id = Column(Integer, primary_key=True)
    ticket_id = Column(ForeignKey("tickets.id"), nullable=False, index=True)
    description = Column(Text, nullable=False)
    created = Column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class ChatTurn(Base):
    """One durable conversation per anonymous principal in the local demo."""
    __tablename__ = "chat_turns"
    __table_args__ = (UniqueConstraint("owner", "request_id"),)
    id = Column(Integer, primary_key=True)
    owner = Column(ForeignKey("accounts.id"), nullable=False, index=True)
    request_id = Column(String(80), nullable=False)
    result = Column(JSON, nullable=False)


class Escalation(Base):
    __tablename__ = "escalations"
    ticket_id = Column(ForeignKey("tickets.id"), primary_key=True)
    team = Column(String(64), nullable=False)
    state = Column(String(16), nullable=False, default="pending")


class AccountRole(Base):
    __tablename__ = "account_roles"
    owner = Column(ForeignKey("accounts.id"), primary_key=True)
    role = Column(String(32), primary_key=True)


class ToolRun(Base):
    __tablename__ = "tool_runs"
    id = Column(Integer, primary_key=True)
    owner = Column(ForeignKey("accounts.id"), nullable=False, index=True)
    tool = Column(String(40), nullable=False)
    outcome = Column(String(24), nullable=False)
    elapsed_ms = Column(Float, nullable=False)
    created = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class TicketStore:
    def __init__(self, url):
        connect_args = {"autocommit": False} if url.startswith("sqlite:") else {}
        self.engine = create_engine(url, connect_args=connect_args, poolclass=NullPool)
        if self.engine.dialect.name == "sqlite":
            @event.listens_for(self.engine, "connect")
            def enable_foreign_keys(connection, _):
                previous = connection.autocommit
                connection.autocommit = True
                try:
                    connection.execute("PRAGMA foreign_keys=ON")
                finally:
                    connection.autocommit = previous
        upgrade(self.engine)

    def new_session(self):
        token = secrets.token_urlsafe(32)
        with Session(self.engine) as db, db.begin():
            db.add(Account(id=str(uuid4()), token_hash=self.digest(token)))
        return token

    @staticmethod
    def digest(token):
        return hashlib.sha256(token.encode()).hexdigest()

    def _owner(self, db, token):
        user = db.scalar(select(Account.id).where(Account.token_hash == self.digest(token)))
        if user is None:
            raise PermissionError("Unknown session")
        return user

    @staticmethod
    def snapshot(ticket):
        return {"id": ticket.id, "subject": ticket.subject, "status": ticket.status}

    def create(self, token, request_id, subject, impact="single user"):
        if impact not in IMPACT_PRIORITY:
            raise ValueError("Invalid reported impact")
        subject = redact(subject.strip())
        if not 1 <= len(subject) <= 240 or not 1 <= len(request_id) <= 80:
            raise ValueError("Invalid subject or request ID")
        with Session(self.engine) as db, db.begin():
            owner = self._locked_owner(db, token)
            ticket = Ticket(id=str(uuid4()), owner=owner, request_id=request_id, subject=subject)
            try:
                with db.begin_nested():
                    db.add(ticket)
                    db.flush()
            except IntegrityError:
                existing = db.scalar(select(Ticket).where(Ticket.owner == owner,
                                                          Ticket.request_id == request_id))
                if existing is None:
                    raise
                details = db.get(TicketTriage, existing.id)
                if existing.subject != subject or (details and details.impact != impact):
                    raise ValueError("Request ID was used for another ticket")
                return self.snapshot(existing)
            db.add(TicketTriage(ticket_id=ticket.id, impact=impact, priority=IMPACT_PRIORITY[impact],
                               category=category(subject)))
            db.add(TicketEvent(ticket_id=ticket.id, description="Created"))
            return self.snapshot(ticket)

    def list(self, token):
        with Session(self.engine) as db:
            owner = self._owner(db, token)
            rows = db.execute(select(Ticket, TicketTriage, Escalation).outerjoin(TicketTriage)
                              .outerjoin(Escalation, Escalation.ticket_id == Ticket.id).where(Ticket.owner == owner))
            return [{**self.snapshot(t), "priority": detail.priority if detail else "Not recorded",
                     "category": detail.category if detail else "Unclassified",
                     "team": esc.team if esc and esc.state == "approved" else "Unassigned"}
                    for t, detail, esc in rows]

    def _ticket(self, db, token, ticket_id):
        owner = self._owner(db, token)
        ticket = db.scalar(select(Ticket).where(Ticket.id == ticket_id, Ticket.owner == owner))
        if ticket is None:
            raise LookupError("Ticket not found")
        return ticket

    def history(self, token, ticket_id):
        with Session(self.engine) as db:
            self._ticket(db, token, ticket_id)
            return list(db.scalars(select(TicketEvent.description).where(
                TicketEvent.ticket_id == ticket_id).order_by(TicketEvent.id)))

    def resolve(self, token, ticket_id):
        with Session(self.engine) as db, db.begin():
            self._locked_owner(db, token)
            ticket = self._ticket(db, token, ticket_id)
            changed = db.execute(update(Ticket).where(Ticket.id == ticket.id,
                                Ticket.status.in_(("open", "escalated"))).values(status="resolved"))
            if changed.rowcount:
                db.execute(update(Escalation).where(Escalation.ticket_id == ticket_id,
                           Escalation.state == "pending").values(state="cancelled"))
                db.add(TicketEvent(ticket_id=ticket.id, description="Resolved by requester"))
            return self.snapshot(ticket)

    def _locked_owner(self, db, token):
        # Acquire the write lock before reading state (SQLite and PostgreSQL).
        owner = db.scalar(update(Account).where(Account.token_hash == self.digest(token))
                          .values(token_hash=Account.token_hash).returning(Account.id))
        if owner is None:
            raise PermissionError("Unknown session")
        return owner

    def chat(self, token, request_id, question, run):
        question = redact(question.strip())
        if not 1 <= len(question) <= 2000 or not 1 <= len(request_id.strip()) <= 80:
            raise ValueError("Invalid question or request ID")
        def read_state(db, owner):
            turns = select(ChatTurn).where(ChatTurn.owner == owner)
            existing = db.scalar(turns.where(ChatTurn.request_id == request_id))
            if existing is not None and existing.result["question"] != question:
                raise ValueError("Request ID was used for another message")
            latest = db.scalar(turns.order_by(ChatTurn.id.desc()).limit(1))
            return existing, latest

        with Session(self.engine) as db:
            owner = self._owner(db, token)
            existing, latest = read_state(db, owner)
            if existing:
                return existing.result
            previous_id = latest.id if latest else None
            topic = latest.result["topic"] if latest else ""
            awaiting_service = bool(latest and latest.result.get("route") == "diagnose"
                                    and latest.result.get("tool") == "none")
        # Never hold a ticket database writer lock while a model or retriever runs.
        result = run({"question": question, "previous_topic": topic, "awaiting_service": awaiting_service})
        with Session(self.engine) as db, db.begin():
            owner = self._locked_owner(db, token)
            existing, latest = read_state(db, owner)
            if existing:
                return existing.result
            if (latest.id if latest else None) != previous_id:
                raise ValueError("Conversation changed; retry this turn using the same request ID")
            db.add(ChatTurn(owner=owner, request_id=request_id, result=result))
            return result

    def transcript(self, token):
        with Session(self.engine) as db:
            owner = self._owner(db, token)
            return list(db.scalars(select(ChatTurn.result).where(ChatTurn.owner == owner)
                                   .order_by(ChatTurn.id)))

    def escalation(self, token, ticket_id, decision=None):
        # Only the authenticated requester can confirm routing of their own ticket.
        # No workflow/model tool calls this decision path.
        if decision not in {None, "approve", "decline"}:
            raise ValueError("Unknown approval decision")
        with Session(self.engine) as db, db.begin():
            self._locked_owner(db, token)
            ticket = self._ticket(db, token, ticket_id)
            entry = db.get(Escalation, ticket_id)
            if entry is None:
                if decision or ticket.status != "open":
                    raise ValueError("An open ticket with a pending request is required")
                network_terms = {"vpn", "network", "wireless", "wifi"}
                team = "Network support" if network_terms.intersection(
                    re.findall(r"[a-z]+", ticket.subject.casefold())) else "Service desk"
                entry = Escalation(ticket_id=ticket_id, team=team, state="pending")
                db.add(entry)
                db.add(TicketEvent(ticket_id=ticket_id, description=f"Approval requested: {team}"))
            elif decision:
                desired = "approved" if decision == "approve" else "declined"
                if entry.state != desired:
                    if entry.state != "pending" or ticket.status != "open":
                        raise ValueError("Approval is no longer pending on an open ticket")
                    entry.state = desired
                    if desired == "approved":
                        ticket.status = "escalated"
                    db.add(TicketEvent(ticket_id=ticket_id,
                                       description=f"Escalation {desired}: {entry.team}"))
            return {"ticket_id": ticket_id, "state": entry.state, "team": entry.team}

    def approval_status(self, token, ticket_id):
        with Session(self.engine) as db:
            self._ticket(db, token, ticket_id)
            entry = db.get(Escalation, ticket_id)
            return {"state": entry.state, "team": entry.team} if entry else None

    def timeline(self, token):
        with Session(self.engine) as db:
            owner = self._owner(db, token)
            events = db.execute(select(TicketEvent.ticket_id, TicketEvent.description, TicketEvent.created)
                                .join(Ticket).where(Ticket.owner == owner).order_by(TicketEvent.id))
            return [dict(event._mapping) for event in events]

    def principal(self, token):
        with Session(self.engine) as db:
            return self._owner(db, token)

    def ticket(self, token, ticket_id):
        with Session(self.engine) as db:
            return self.snapshot(self._ticket(db, token, ticket_id))

    def record_tool(self, owner, tool, outcome, elapsed):
        with Session(self.engine) as db, db.begin():
            db.add(ToolRun(owner=owner, tool=tool, outcome=outcome, elapsed_ms=elapsed))

    def tool_runs(self, token):
        with Session(self.engine) as db:
            owner = self._owner(db, token)
            rows = db.execute(select(ToolRun.tool, ToolRun.outcome, ToolRun.elapsed_ms, ToolRun.created)
                              .where(ToolRun.owner == owner).order_by(ToolRun.id.desc()).limit(100))
            return [dict(r._mapping) for r in rows]

    def operations_summary(self, token):
        with Session(self.engine) as db:
            owner = self._owner(db, token)
            if db.get(AccountRole, (owner, "operations_analyst")) is None:
                from security import Forbidden
                raise Forbidden("Operations analyst role required")
            rows = db.execute(select(Ticket.status, func.count(Ticket.id)).group_by(Ticket.status))
            return {"tickets_by_status": dict(rows.all())}
