"""Run reference-based answer checks against local Ollama; no external network."""
import argparse
import json
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from knowledge import ROOT, ingest, search
from providers import EvidenceProvider

# The expected facts are selected by hand, before execution, from the synthetic policies.
REFERENCES = [
    ("What should I do with an unexpected MFA notification?", "mfa", "deny unexpected"),
    ("May I enter my recovery code in a password reset ticket?", "password", "never enter"),
    ("Where do I look first for a software installation?", "software", "catalog"),
    ("My external monitor is blank. What should I check?", "hardware", "selected input"),
    ("Can I delete system directories when my Linux disk is full?", "linux", "endpoint support"),
    ("Which Windows update information should I report?", "windows", "kb number"),
    ("Should a customer record be attached to an IT ticket?", "policy", "do not attach"),
    ("Who confirms incident escalation?", "escalation", "explicit approval"),
    ("How can I check whether Outlook or webmail is the problem?", "email", "compare outlook"),
    ("What do I do after my account is locked?", "account", "identity support"),
    ("What should I record if Wi-Fi keeps disconnecting?", "network", "network name"),
    ("VPN service degraded: reinstall client or open a ticket?", "vpn", "create a network support ticket"),
    ("How much do cafeteria sandwiches cost?", "", ""),
    ("Where can I get basketball scores?", "", ""),
    ("What is my remaining vacation allowance?", "", ""),
    ("Which airline has the cheapest tickets?", "", ""),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    results = []
    with patch.dict(os.environ, {"SUPPORTIQ_PROVIDER": "ollama", "SUPPORTIQ_CHAT_MODEL": args.model,
                                "OLLAMA_BASE_URL": "http://127.0.0.1:11434"}), closing(sqlite3.connect(":memory:")) as db:
        ingest(db, ROOT)
        provider = EvidenceProvider()
        for question, source, phrase in REFERENCES:
            start = perf_counter()
            hits = search(db, question)
            if hits:
                _, ref, body = hits[0]
                reply = provider.answer(question, {"citation": ref, "excerpt": body})
            else:
                body = ""
                reply = {"answer": "No matching evidence.", "citations": [], "provider": "offline",
                         "provider_status": "not invoked", "usage": {}}
            cited = bool(reply["citations"])
            correct_cite = reply["citations"] == ([source + ".md@v1"] if source else [])
            correct = correct_cite and (phrase in reply["answer"].casefold() if source else not cited)
            # Multi-sentence selections need each chosen sentence in the cited source, not necessarily adjacent.
            statements = [p for p in re.split(r"(?<=[.!?])\s+|\n+", reply["answer"]) if p]
            supported = all(p in body for p in statements) if cited else None
            results.append({"question": question, "expected_document": source, "expected_phrase": phrase,
                            **reply, "correct": correct, "correct_citation": correct_cite,
                            "source_supported": supported, "latency_ms": round((perf_counter()-start)*1000, 1)})
    answered = [r for r in results if r["citations"]]
    report = {"model": args.model, "retrieval": "lexical", "cases": results, "total": len(results),
              "correct": sum(r["correct"] for r in results), "cited_answers": len(answered),
              "supported_cited_answers": sum(r["source_supported"] for r in answered),
              "provider_ok": sum(r["provider_status"] == "ok" for r in results),
              "citation_correct": sum(r["correct_citation"] for r in results),
              "off_topic_abstentions": sum(not r["citations"] for r in results if not r["expected_document"])}
    (Path(__file__).resolve().parents[1] / "artifacts/answer_quality.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print({k: v for k, v in report.items() if k != "cases"})


if __name__ == "__main__":
    main()
