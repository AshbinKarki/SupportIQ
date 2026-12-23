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
            ui.chat_input[0].set_value("/diagnostics").run()
            ui.radio[0].set_value("Evaluation").run()
            self.assertIn("1/1 registered calls succeeded", " ".join(item.value for item in ui.caption))
            self.assertEqual(ui.dataframe[-1].value.iloc[-1]["Tool outcome"], "ok")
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
            self.assertIn("mfa.md@v1", [e.label for e in ui.expander])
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

    def test_service_clarification_survives_restart(self):
        path = "/conversation/turns"
        with TestClient(app) as client:
            auth = {"Authorization": "Bearer " + client.post("/sessions").json()["token"]}
            ask = client.post(path, headers=auth, json={"request_id": "1", "question": "Is it down?"})
            self.assertEqual(ask.json()["tool"], "none")
        with TestClient(app) as client:
            data = {"request_id": "2", "question": "VPN"}
            result = client.post(path, headers=auth, json=data).json()
            self.assertEqual(result["tool"], "check_service_status")
            self.assertIn("degraded", result["answer"])
            self.assertEqual(client.post(path, headers=auth, json=data).json(), result)
            other = {"Authorization": "Bearer " + client.post("/sessions").json()["token"]}
            self.assertEqual(client.post(path, headers=other, json=data).json()["tool"], "search_knowledge_base")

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

    def test_registry_and_safe_chat_commands(self):
        with TestClient(app) as client:
            auth = {"Authorization": "Bearer " + client.post("/sessions").json()["token"]}
            def call(tool, args):
                return client.post("/tools/" + tool, headers=auth, json=args)
            for tool, args in [
                ("search_knowledge_base", {"query": "MFA"}), ("classify_issue", {"subject": "Outlook"}),
                ("check_service_status", {"service": "vpn"}), ("check_user_account", {}),
                ("run_network_diagnostics", {})]:
                with self.subTest(tool=tool):
                    self.assertEqual(call(tool, args).status_code, 200)
            ticket = call("create_ticket", {"subject": "VPN offline", "request_id": "1"}).json()["records"][0]
            ref = {"ticket_id": ticket["id"]}
            self.assertEqual(call("get_ticket_status", ref).json()["records"][0]["status"], "open")
            self.assertEqual(call("detect_duplicate_ticket", {"subject": "VPN offline"}).json()["records"][0],
                             {"ticket_id": ticket["id"], "similarity": 1.0})
            self.assertEqual(call("request_human_approval", ref).json()["records"][0]["state"], "pending")
            self.assertEqual(call("assign_support_team", ref).status_code, 400)
            self.assertEqual(call("escalate_ticket", ref).status_code, 400)
            self.assertEqual(call("approve", ref).status_code, 400)
            self.assertEqual(call("check_user_account", {"owner": "another"}).status_code, 400)
            client.post("/tickets/" + ref["ticket_id"] + "/escalation/decision", headers=auth,
                        json={"decision": "approve"}).raise_for_status()
            for name in ("escalate_ticket", "assign_support_team"):
                self.assertEqual(call(name, ref).json()["records"][0]["assigned_team"], "Network support")
            self.assertEqual(call("update_ticket", ref).json()["records"][0]["status"], "resolved")
            runs = client.get("/tool-runs", headers=auth).json()
            self.assertEqual(sum(run["outcome"] == "error" for run in runs), 4)
            self.assertTrue(all("subject" not in run for run in runs))
            payload = {"question": "/create New chat ticket", "request_id": "chat-test"}
            for _ in range(2):
                result = client.post("/conversation/turns", headers=auth, json=payload).json()
                self.assertEqual(result["tool"], "create_ticket")
            self.assertEqual(len(client.get("/tickets", headers=auth).json()), 2)

    def test_analyst_role_and_redaction(self):
        from sqlalchemy.orm import Session

        from tickets import AccountRole

        with TestClient(app) as client:
            token = client.post("/sessions").json()["token"]
            auth = {"Authorization": "Bearer " + token}
            summary = "/operations/summary"
            self.assertEqual(client.get(summary, headers=auth).status_code, 403)
            store = app.state.support.tickets
            owner = store.principal(token)
            with Session(store.engine) as db, db.begin():
                db.add(AccountRole(owner=owner, role="operations_analyst"))
            client.post("/tickets", headers=auth, json={"subject": "Email: fictional@example.invalid",
                                                        "request_id": "scrub"}).raise_for_status()
            self.assertEqual(client.get(summary, headers=auth).json(), {"tickets_by_status": {"open": 1}})
            self.assertNotIn("example.invalid", client.get("/tickets", headers=auth).text)

    def test_document_filter_and_archived_citation(self):
        import sqlite3
        from contextlib import closing

        from knowledge import ingest

        with TestClient(app) as client, tempfile.TemporaryDirectory() as folder:
            source = Path(folder)
            for name in ("a.txt", "b.txt"):
                (source / name).write_text("Printer queue instructions")
            with closing(sqlite3.connect(app.state.support.kb_path)) as db:
                ingest(db, source)
                unfiltered = client.post("/knowledge/search", json={"question": "Printer"}).json()["evidence"]
                self.assertEqual(len(unfiltered), 1)
                result = client.post("/knowledge/search", json={"question": "Printer", "document": "b.txt"})
                self.assertEqual(result.json()["evidence"][0]["citation"], "b.txt@v1")
                (source / "b.txt").write_text("Changed policy")
                ingest(db, source)
            archived = client.get("/knowledge/citation", params={"reference": "b.txt@v1#chunk-1"}).json()
            self.assertFalse(archived["current"])
            self.assertEqual(archived["excerpt"], "Printer queue instructions")
            self.assertEqual(client.get("/knowledge/citation", params={"reference": "b.txt@v2#chunk-2"}).status_code, 404)
