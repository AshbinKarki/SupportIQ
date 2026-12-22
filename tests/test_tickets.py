import tempfile
import unittest
from pathlib import Path

from tickets import TicketStore


class TicketTests(unittest.TestCase):
    def test_persistence_isolation_and_retries(self):
        with tempfile.TemporaryDirectory() as directory:
            url = "sqlite:///" + (Path(directory) / "tickets.db").as_posix()
            store = TicketStore(url)
            user, other = store.new_session(), store.new_session()
            created = store.create(user, "request-1", "Display is blank")
            self.assertEqual(store.create(user, "request-1", created["subject"]), created)
            with self.assertRaises(ValueError):
                store.create(user, "request-1", "Different")
            with self.assertRaises(LookupError):
                store.resolve(other, created["id"])
            self.assertEqual(store.list(other), [])
            with self.assertRaises(PermissionError):
                store.list("unknown")
            store.engine.dispose()
            store = TicketStore(url)
            try:
                for _ in range(2):
                    self.assertEqual(store.resolve(user, created["id"])["status"], "resolved")
                self.assertEqual(store.history(user, created["id"]), ["Created", "Resolved by requester"])
            finally:
                store.engine.dispose()

    def test_concurrent_replays_return_one_ticket(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        with tempfile.TemporaryDirectory() as directory:
            store = TicketStore("sqlite:///" + (Path(directory) / "tickets.db").as_posix())
            try:
                owner = store.new_session()
                barrier = Barrier(4)
                def replay(_):
                    barrier.wait(timeout=10)
                    return store.create(owner, "one-request", "Synthetic network ticket")["id"]
                with ThreadPoolExecutor(max_workers=4) as pool:
                    ids = list(pool.map(replay, range(4)))
                self.assertEqual(len(set(ids)), 1)
                self.assertEqual(store.history(owner, ids[0]), ["Created"])
            finally:
                store.engine.dispose()
