import os
import unittest
from unittest.mock import patch

import httpx
from providers import EvidenceProvider


class ProviderTests(unittest.TestCase):
    def test_adapters_and_fallback(self):
        evidence = {"citation": "guide@v1", "excerpt": "# Guide\n\nFirst. Second."}
        for kind in ("ollama", "groq"):
            with self.subTest(kind=kind), patch.dict(os.environ, {"SUPPORTIQ_PROVIDER": kind,
                    "SUPPORTIQ_CHAT_MODEL": "fixture", "GROQ_API_KEY": "fixture"}):
                def reply(request):
                    message = {"content": '{"sentences":[1]}'}
                    return httpx.Response(200, json={"message": message, "choices": [{"message": message}]})
                provider = EvidenceProvider(httpx.MockTransport(reply))
                self.assertEqual(provider.answer("Question?", evidence)["answer"], "Second.")
                provider.transport = httpx.MockTransport(lambda r: httpx.Response(200, json={}))
                failed = provider.answer("Question?", evidence)
                self.assertEqual(failed["provider"], "offline")
                self.assertIn("invalid", failed["provider_status"])
