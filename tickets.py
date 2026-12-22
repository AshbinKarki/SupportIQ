"""Transactional ticket service shared by API and interactive clients."""
import hashlib
import secrets
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import NullPool
from sqlalchemy.orm import DeclarativeBase, Session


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


class TicketEvent(Base):
    __tablename__ = "ticket_events"
    id = Column(Integer, primary_key=True)
    ticket_id = Column(ForeignKey("tickets.id"), nullable=False, index=True)
    description = Column(Text, nullable=False)
    created = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class TicketStore:
    def __init__(self, url):
        connect_args = {"autocommit": False} if url.startswith("sqlite:") else {}
        self.engine = create_engine(url, connect_args=connect_args, poolclass=NullPool)
        if self.engine.dialect.name == "sqlite":
            @event.listens_for(self.engine, "connect")
            def enable_foreign_keys(connection, _):
                connection.execute("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(self.engine)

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

    def create(self, token, request_id, subject):
        subject = subject.strip()
        if not 1 <= len(subject) <= 240 or not 1 <= len(request_id) <= 80:
            raise ValueError("Invalid subject or request ID")
        with Session(self.engine) as db, db.begin():
            owner = self._owner(db, token)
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
                if existing.subject != subject:
                    raise ValueError("Request ID was used for another ticket")
                return self.snapshot(existing)
            db.add(TicketEvent(ticket_id=ticket.id, description="Created"))
            return self.snapshot(ticket)

    def list(self, token):
        with Session(self.engine) as db:
            owner = self._owner(db, token)
            return [self.snapshot(t) for t in db.scalars(select(Ticket).where(Ticket.owner == owner))]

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
        from sqlalchemy import update

        with Session(self.engine) as db, db.begin():
            ticket = self._ticket(db, token, ticket_id)
            changed = db.execute(update(Ticket).where(Ticket.id == ticket.id,
                                Ticket.status == "open").values(status="resolved"))
            if changed.rowcount:
                db.add(TicketEvent(ticket_id=ticket.id, description="Resolved by requester"))
            return self.snapshot(ticket)
