import sqlite3
import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine
from tickets import Account, Base, Ticket, TicketEvent, TicketStore


class Migrations(unittest.TestCase):
    def test_adopt_populated_original_schema(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "old.sqlite"
            url = "sqlite:///" + path.as_posix()
            engine = create_engine(url)
            Base.metadata.create_all(engine, tables=[Account.__table__, Ticket.__table__, TicketEvent.__table__])
            with engine.begin() as conn:
                conn.execute(Account.__table__.insert(), {"id": "u", "token_hash": TicketStore.digest("old")})
                conn.execute(Ticket.__table__.insert(), {"id": "t", "owner": "u", "request_id": "r",
                                                        "subject": "Old ticket", "status": "open"})
            engine.dispose()
            for _ in range(2):
                store = TicketStore(url)
                self.assertEqual(store.list("old")[0]["subject"], "Old ticket")
                with store.engine.connect() as conn:
                    self.assertEqual(conn.exec_driver_sql("PRAGMA foreign_keys").scalar_one(), 1)
                    self.assertEqual(conn.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one(),
                                     "0001_support")
                store.engine.dispose()
