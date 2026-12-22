"""Contract matrix for the real offline API. Run with python -m evaluation.contracts."""
import json
import os
import tempfile
from itertools import product
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app
from security import RateWindow

STATES = ("open", "pending", "declined", "escalated", "resolved", "cancelled")
ACTORS = ("owner", "other", "unknown", "anonymous")
ACTIONS = ("history", "request", "approve", "decline", "resolve", "list", "transcript")
ROOT = Path(__file__).resolve().parents[1]


def expected_status(state, actor, action):
    if actor in {"unknown", "anonymous"}:
        return 401
    if action in {"list", "transcript"}:
        return 200
    if actor == "other":
        return 404
    if action == "request" and state == "resolved":
        return 400
    if action in {"approve", "decline"}:
        allowed = {"pending", "escalated" if action == "approve" else "declined"}
        return 200 if state in allowed else 400
    return 200


def fixture(client, auth, state, case_id):
    created = client.post("/tickets", headers=auth, json={"subject": "VPN fixture", "request_id": case_id})
    created.raise_for_status()
    path = "/tickets/" + created.json()["id"]
    if state in {"pending", "declined", "escalated", "cancelled"}:
        client.post(path + "/escalation", headers=auth).raise_for_status()
    if state in {"declined", "escalated"}:
        choice = "approve" if state == "escalated" else "decline"
        client.post(path + "/escalation/decision", headers=auth, json={"decision": choice}).raise_for_status()
    if state in {"cancelled", "resolved"}:
        client.post(path + "/resolve", headers=auth).raise_for_status()
    return path


def exercise(client, action, path, headers):
    if action in {"list", "transcript", "history"}:
        url = {"list": "/tickets", "transcript": "/conversation/turns", "history": path + "/history"}[action]
        return client.get(url, headers=headers)
    if action in {"approve", "decline"}:
        return client.post(path + "/escalation/decision", headers=headers, json={"decision": action})
    return client.post(path + ("/resolve" if action == "resolve" else "/escalation"), headers=headers)


def main():
    cases = []
    with tempfile.TemporaryDirectory() as folder:
        env = {"DATABASE_URL": "sqlite:///" + (Path(folder) / "tickets").as_posix(),
               "SUPPORTIQ_KB_PATH": str(Path(folder) / "kb"), "SUPPORTIQ_PROVIDER": "offline",
               "SUPPORTIQ_RETRIEVAL": "lexical"}
        with patch.dict(os.environ, env), patch.object(RateWindow, "allow", return_value=True), TestClient(app) as client:
            for state, actor, action in product(STATES, ACTORS, ACTIONS):
                case_id = f"{state}/{actor}/{action}"
                def login():
                    return {"Authorization": "Bearer " + client.post("/sessions").json()["token"]}
                owner = login()
                headers = {"owner": owner, "other": login(), "anonymous": {},
                           "unknown": {"Authorization": "Bearer invalid-test-fixture"}}[actor]
                path = fixture(client, owner, state, case_id)
                before = client.get(path + "/history", headers=owner).json()
                start = perf_counter()
                response = exercise(client, action, path, headers)
                elapsed_ms = (perf_counter() - start) * 1000
                expected = expected_status(state, actor, action)
                passed = response.status_code == expected
                if expected >= 400:
                    passed &= client.get(path + "/history", headers=owner).json() == before
                elif action == "list":
                    passed &= len(response.json()) == int(actor == "owner")
                elif action == "transcript":
                    passed &= response.json() == []
                elif action == "resolve":
                    passed &= response.json().get("status") == "resolved"
                elif action in {"approve", "decline"}:
                    passed &= response.json().get("state") == ("approved" if action == "approve" else "declined")
                cases.append({"id": case_id, "split": "development" if state == "open" else "evaluation",
                              "expected": expected, "actual": response.status_code, "passed": passed,
                              "latency_ms": round(elapsed_ms, 2)})
    report = {"description": "State/actor/action contracts. Transport rate limit tested separately; bypassed for fixture setup.",
              "passed": sum(c["passed"] for c in cases), "total": len(cases), "cases": cases}
    (ROOT / "artifacts/contracts.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{report['passed']}/{report['total']} passed")
    if report["passed"] != report["total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
