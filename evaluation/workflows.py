"""Deterministic workflow probes, separate from retrieval tuning queries."""
import json
import tempfile
import os
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from support import Support

# Explicit references are independent of the route implementation and model output.
SERVICE_CASES = {
    "vpn": ("degraded", ["VPN status?", "Is the vpn operational?", "VPN outage reported", "Is VPN still down?"]),
    "email": ("operational", ["email outage?", "Current status of email", "Is email down now?", "Email operational?"]),
    "wireless": ("operational", ["Wireless status please", "Is wireless operational?", "Wireless outage", "Wireless down?"]),
}
SOURCE_CASES = {
    "account": "My account is locked after repeated sign-in attempts",
    "email": "Outlook mail appears only in webmail",
    "escalation": "What should an incident escalation record contain?",
    "hardware": "External monitor blank with power light on",
    "linux": "Low disk space on Linux desktop",
    "mfa": "Should I deny unrequested MFA prompts?",
    "network": "Wi-Fi disconnects but wired access works",
    "password": "I forgot my password; where is recovery?",
    "policy": "Can I attach customer records to a ticket?",
    "software": "New application missing from the software catalog",
    "vpn": "VPN client error when connecting",
    "windows": "Windows update fails with a KB number",
}


def main():
    cases = []
    with tempfile.TemporaryDirectory() as folder:
        env = {"DATABASE_URL": "sqlite:///" + (Path(folder) / "tickets").as_posix(),
               "SUPPORTIQ_KB_PATH": str(Path(folder) / "kb"), "SUPPORTIQ_PROVIDER": "offline",
               "SUPPORTIQ_RETRIEVAL": "lexical"}
        with patch.dict(os.environ, env):
            service = Support()
            def run(query, token, expected_tool, topic="", answer="", source=""):
                start = perf_counter()
                turn = service.chat(token, str(len(cases)), query)
                latency = (perf_counter() - start) * 1000
                ok = turn["tool"] == expected_tool and (not topic or turn["topic"] == topic)
                if source:
                    doc = next(d for d in service.catalog() if d["document"] == source + ".md")
                    ok &= turn["citations"] == [f"{doc['document']}@v{doc['version']}"] and turn["answer"] in doc["body"]
                elif answer:
                    ok &= answer in turn["answer"] and not turn["citations"]
                cases.append({"question": query, "expected_tool": expected_tool, "expected_topic": topic,
                              "expected_source": source, "expected_answer_contains": answer,
                              "actual_tool": turn["tool"], "actual_citations": turn["citations"],
                              "passed": ok, "ms": round(latency, 2)})
            for topic, (status, queries) in SERVICE_CASES.items():
                for query in queries:
                    token = service.tickets.new_session()
                    run(query, token, "check_service_status", topic, status)
                    run("What is its status now?", token, "check_service_status", topic, status)
            for doc, query in SOURCE_CASES.items():
                run(query, service.tickets.new_session(), "search_knowledge_base", source=doc)
            service.tickets.engine.dispose()
    summary = {"split": "evaluation", "mode": "offline lexical", "cases": cases,
               "passed": sum(c["passed"] for c in cases), "total": len(cases)}
    output = Path(__file__).resolve().parents[1] / "artifacts/workflow.json"
    output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"{summary['passed']}/{summary['total']} passed")


if __name__ == "__main__":
    main()
