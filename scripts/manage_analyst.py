"""Grant/revoke the aggregate analyst view from the trusted local admin console."""
import argparse
import os
from getpass import getpass

from sqlalchemy.orm import Session

from tickets import AccountRole, TicketStore


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["grant", "revoke"])
    args = parser.parse_args()
    store = TicketStore(os.getenv("DATABASE_URL", "sqlite:///tickets.sqlite"))
    owner = store.principal(getpass("Local demo bearer token (hidden): ").strip())
    with Session(store.engine) as db, db.begin():
        role = db.get(AccountRole, (owner, "operations_analyst"))
        if args.action == "grant" and not role:
            db.add(AccountRole(owner=owner, role="operations_analyst"))
        elif args.action == "revoke" and role:
            db.delete(role)
    store.engine.dispose()
    print("Role configuration saved.")


if __name__ == "__main__":
    main()
