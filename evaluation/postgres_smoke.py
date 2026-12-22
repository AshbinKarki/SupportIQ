"""Exercise migrations and the ticket/chat contracts against a disposable PostgreSQL DB."""
import os
from uuid import uuid4

from tickets import TicketStore


def main():
    store = TicketStore(os.environ["SUPPORTIQ_TEST_DATABASE_URL"])
    try:
        token = store.new_session()
        key = str(uuid4())
        ticket = store.create(token, key, "VPN test")
        assert store.create(token, key, "VPN test") == ticket
        assert store.escalation(token, ticket["id"])["state"] == "pending"
        assert store.escalation(token, ticket["id"], "approve")["state"] == "approved"
        assert store.resolve(token, ticket["id"])["status"] == "resolved"
        assert len(store.history(token, ticket["id"])) == 4
        try:
            store.history(store.new_session(), ticket["id"])
        except LookupError:
            pass
        else:
            raise AssertionError("owner isolation failed")
        print("PostgreSQL migration, ticket replay, approval, resolution, and isolation passed")
    finally:
        store.engine.dispose()


if __name__ == "__main__":
    main()
