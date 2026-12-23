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

    def test_clarification_is_limited_to_service_replies(self):
        graph = build_workflow(lambda _: [])
        def reply(question, pending=True):
            return graph.invoke({"question": question, "awaiting_service": pending})

        self.assertIn("degraded", reply("The VPN service, please.")["answer"])
        self.assertEqual(reply("VPN or email")["tool"], "none")
        self.assertEqual(reply("Help me reinstall VPN")["tool"], "search_knowledge_base")
        self.assertEqual(reply("email", pending=False)["tool"], "search_knowledge_base")
