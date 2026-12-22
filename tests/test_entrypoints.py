import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from api import app


class EntryPoints(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        environment = patch.dict(os.environ, {"DATABASE_URL": "sqlite:///" + (root / "db").as_posix(),
                                               "SUPPORTIQ_KB_PATH": str(root / "kb")})
        environment.start()
        self.addCleanup(environment.stop)

    def test_api(self):
        with TestClient(app) as client:
            token = client.post("/sessions").json()["token"]
            headers = {"Authorization": "Bearer " + token}
            evidence = client.post("/knowledge/search", json={"question": "VPN"}).json()
            self.assertEqual(evidence["evidence"][0]["citation"], "vpn.md@v1")
            created = client.post("/tickets", headers=headers,
                                  json={"subject": "VPN disconnected", "request_id": "1"}).json()
            path = "/tickets/" + created["id"]
            self.assertEqual(client.post(path + "/resolve", headers=headers).json()["status"], "resolved")
            self.assertEqual(len(client.get(path + "/history", headers=headers).json()), 2)
            self.assertIn(client.get("/tickets").status_code, {401, 403})

    def test_streamlit(self):
        from streamlit import cache_resource

        ui = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "Home.py")).run(timeout=30)
        try:
            ui.chat_input[0].set_value("MFA prompts").run()
            self.assertIn("mfa.md@v1", ui.chat_message[-1].text[0].value)
            ui.radio[0].set_value("My tickets").run()
            ui.text_input[0].set_value("Laptop screen")
            ui.button[0].click().run()
            self.assertIn("Laptop screen", ui.expander[0].label)
            ui.button[1].click().run()
            self.assertIn("resolved", ui.expander[0].label)
            self.assertFalse(ui.exception)
            for page in ("Overview", "Knowledge base", "Support analytics", "Model performance", "Evaluation", "Architecture"):
                with self.subTest(page=page):
                    ui.radio[0].set_value(page).run()
                    self.assertFalse(ui.exception)
            ui.radio[0].set_value("Knowledge base").run()
            ui.text_input[0].set_value("MFA prompts").run()
            self.assertIn("mfa.md@v1", ui.expander[0].label)
        finally:
            cache_resource.clear()
            import gc
            gc.collect()

    def test_durable_turns(self):
        path = "/conversation/turns"
        with TestClient(app) as client:
            auth = {"Authorization": "Bearer " + client.post("/sessions").json()["token"]}
            other = {"Authorization": "Bearer " + client.post("/sessions").json()["token"]}
            data = {"question": "Is VPN down?", "request_id": "1"}
            first = client.post(path, headers=auth, json=data)
            self.assertEqual(first.json()["topic"], "vpn")
            self.assertEqual(client.post(path, headers=auth, json=data).json(), first.json())
            self.assertEqual(client.get(path, headers=other).json(), [])
        with TestClient(app) as client:
            data = {"question": "Status now?", "request_id": "2"}
            self.assertIn("degraded", client.post(path, headers=auth, json=data).json()["answer"])
            self.assertEqual(len(client.get(path, headers=auth).json()), 2)
            data["question"] = "Different input"
            self.assertEqual(client.post(path, headers=auth, json=data).status_code, 400)

    def test_escalation_decision(self):
        with TestClient(app) as client:
            auth = {"Authorization": "Bearer " + client.post("/sessions").json()["token"]}
            other = {"Authorization": "Bearer " + client.post("/sessions").json()["token"]}
            ticket = client.post("/tickets", headers=auth,
                                 json={"subject": "VPN disconnected", "request_id": "1"}).json()
            path = "/tickets/" + ticket["id"] + "/escalation"
            decision = {"decision": "approve"}
            self.assertEqual(client.post(path + "/decision", headers=auth, json=decision).status_code, 400)
            self.assertEqual(client.post(path, headers=auth).json()["state"], "pending")
            self.assertEqual(client.get("/tickets", headers=auth).json()[0]["status"], "open")
            self.assertEqual(client.post(path + "/decision", headers=other, json=decision).status_code, 404)
            for _ in range(2):
                self.assertEqual(client.post(path + "/decision", headers=auth, json=decision).json()["team"],
                                 "Network support")
            self.assertEqual(client.get("/tickets", headers=auth).json()[0]["status"], "escalated")
            self.assertEqual(len(client.get("/tickets/" + ticket["id"] + "/history", headers=auth).json()), 3)

    def test_triage_uses_reported_impact_not_model_confidence(self):
        with TestClient(app) as client:
            auth = {"Authorization": "Bearer " + client.post("/sessions").json()["token"]}
            data = {"subject": "Printer stopped", "request_id": "1", "impact": "team blocked"}
            self.assertEqual(client.post("/tickets", headers=auth, json=data).status_code, 200)
            self.assertEqual(client.get("/tickets", headers=auth).json()[0]["priority"], "High")
            data["impact"] = "company blocked"
            self.assertEqual(client.post("/tickets", headers=auth, json=data).status_code, 400)
