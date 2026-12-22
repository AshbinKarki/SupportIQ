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
        finally:
            cache_resource.clear()
            import gc
            gc.collect()
