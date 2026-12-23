"""Evaluate the proposed team before human approval on fictional, labeled intakes."""
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app

# Labels describe the two supported teams, not a real employer's assignment policy.
INTAKES = {
    "Network support": [
        "VPN disconnects during remote work",
        "The wireless connection drops in the meeting room",
        "My wired network connection stopped",
        "Our Wi-Fi keeps dropping on every laptop",
        "Remote access tunnel has stopped connecting",
        "No internet on this floor",
    ],
    "Service desk": [
        "Password recovery email is missing",
        "Monitor flickers on startup",
        "Outlook will not open",
        "Software catalog approval is pending",
        "Windows reports an update error",
        "Authenticator app asks for a code",
    ],
}


def main():
    cases = []
    with tempfile.TemporaryDirectory() as folder:
        env = {"DATABASE_URL": "sqlite:///" + (Path(folder) / "tickets").as_posix(),
               "SUPPORTIQ_KB_PATH": str(Path(folder) / "knowledge"),
               "SUPPORTIQ_PROVIDER": "offline", "SUPPORTIQ_RETRIEVAL": "lexical"}
        with patch.dict(os.environ, env), TestClient(app) as client:
            token = client.post("/sessions").raise_for_status().json()["token"]
            headers = {"Authorization": "Bearer " + token}
            for expected, subjects in INTAKES.items():
                for subject in subjects:
                    ticket = client.post("/tickets", headers=headers, json={
                        "subject": subject, "request_id": str(len(cases))}).raise_for_status().json()
                    proposal = client.post(f"/tickets/{ticket['id']}/escalation",
                                           headers=headers).raise_for_status().json()
                    cases.append({"subject": subject, "expected_team": expected, "actual_team": proposal["team"],
                                  "pending_approval": proposal["state"] == "pending"})
    report = {"fixture": "12 fictional subjects; balanced across the two supported teams. Not employee incidents.",
              "correct": sum(row["expected_team"] == row["actual_team"] for row in cases),
              "pending": sum(row["pending_approval"] for row in cases), "total": len(cases), "cases": cases}
    output = Path(__file__).resolve().parents[1] / "artifacts/routing.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{report['correct']}/{len(cases)} correct proposals; {report['pending']} pending approval")


if __name__ == "__main__":
    main()
