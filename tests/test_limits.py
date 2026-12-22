import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from security import RateWindow, RequestBoundary


class RequestLimits(unittest.TestCase):
    def test_quota_and_expiry(self):
        limits = RateWindow(2, seconds=10, capacity=1)
        self.assertTrue(limits.allow("a", 0))
        self.assertTrue(limits.allow("a", 2))
        self.assertFalse(limits.allow("a", 3))
        self.assertFalse(limits.allow("b", 4))
        self.assertTrue(limits.allow("b", 12))

    def test_body_limit_and_throttling(self):
        app = FastAPI()
        app.add_middleware(RequestBoundary, limit=2, max_bytes=30)
        @app.post("/")
        def echo(data: dict):
            return data
        with TestClient(app) as client:
            self.assertEqual(client.post("/", json={"a": 1}).json(), {"a": 1})
            self.assertEqual(client.post("/", content="a"*31).status_code, 413)
            self.assertEqual(client.post("/", json={}).status_code, 429)
