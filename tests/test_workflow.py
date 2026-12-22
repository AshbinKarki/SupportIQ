import unittest

from workflow import build_workflow


class WorkflowTests(unittest.TestCase):
    def test_diagnostics_and_follow_up(self):
        def no_retrieval(_):
            self.fail("Diagnostic requests must not invoke retrieval")

        graph = build_workflow(no_retrieval)
        first = graph.invoke({"question": "Is VPN down?"})
        self.assertEqual(first["tool"], "check_service_status")
        follow_up = graph.invoke({"previous_topic": first["topic"], "question": "Status now?"})
        self.assertIn("Simulated vpn service status: degraded", follow_up["answer"])
        ambiguous = graph.invoke({"question": "What is the status?"})
        self.assertEqual(ambiguous["tool"], "none")
