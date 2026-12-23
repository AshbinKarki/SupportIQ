"""Verify a fresh local Compose project; remove only this run's containers and volumes."""
import argparse
import json
import math
import os
import secrets
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def stack():
    project = "supportiq-check-" + uuid4().hex[:10]
    env = {**os.environ, "SUPPORTIQ_UI_PORT": "0", "SUPPORTIQ_API_PORT": "0",
           "SUPPORTIQ_DB_PASSWORD": secrets.token_hex(24)}
    def compose(*args, capture=False):
        return subprocess.run(["docker", "compose", "-p", project, *args], cwd=ROOT, env=env,
                              capture_output=capture, text=True, check=True).stdout
    try:
        compose("build", "api")
        compose("run", "--rm", "--no-deps", "api", "python", "-m", "unittest", "discover", "-s", "tests", "-v")
        compose("up", "-d", "--no-build", "--wait", "--wait-timeout", "120")
        def address(service, port):
            return "http://" + compose("port", service, port, capture=True).strip()
        yield address("ui", "8501"), address("api", "8000")
    finally:
        compose("down", "-v", "--remove-orphans")


def ready(url):
    for _ in range(60):
        try:
            if httpx.get(url, timeout=3).is_success:
                return
        except httpx.TransportError:
            pass
        time.sleep(1)
    raise RuntimeError(f"Service did not become ready: {url}")


def capture_ui(url, browser_channel):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=browser_channel)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 960}, device_scale_factor=1)
            page.goto(url)
            box = page.get_by_placeholder("Ask about your IT issue")
            box.fill("What should I do about unexpected MFA prompts?")
            box.press("Enter")
            page.get_by_text("Source: mfa.md@v1", exact=False).wait_for(timeout=90000)
            page.screenshot(path=ROOT / "docs/images/support-chat.png")
            page.get_by_text("Model performance", exact=True).first.click()
            page.get_by_text("Confusion matrix", exact=True).wait_for()
            page.screenshot(path=ROOT / "docs/images/model-performance.png")
        finally:
            browser.close()


def verify(api):
    with httpx.Client(base_url=api, timeout=30) as client:
        owner = {"Authorization": "Bearer " + client.post("/sessions").raise_for_status().json()["token"]}
        ticket = client.post("/tickets", headers=owner, json={"subject": "VPN offline",
                             "request_id": "compose-check"}).raise_for_status().json()
        base = "/tickets/" + ticket["id"]
        pending = client.post(base + "/escalation", headers=owner).raise_for_status().json()
        assert pending["state"] == "pending"
        client.post(base + "/escalation/decision", headers=owner, json={"decision": "approve"}).raise_for_status()
        assert client.post(base + "/resolve", headers=owner).raise_for_status().json()["status"] == "resolved"
        def query(i):
            start = time.perf_counter()
            response = client.post("/knowledge/search", json={"question": "MFA prompts"})
            response.raise_for_status()
            assert response.json()["evidence"][0]["citation"] == "mfa.md@v1"
            return (time.perf_counter() - start) * 1000
        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=4) as workers:
            timings = sorted(workers.map(query, range(40)))
        elapsed = time.perf_counter() - start
        return {"environment": "loopback Compose, PostgreSQL 16, offline lexical retrieval",
                "workload": "40 public knowledge lookups over loopback HTTP, same fictional query",
                "concurrency": 4, "successful_correct_responses": len(timings),
                "requests_per_second": round(len(timings)/elapsed, 2),
                "p95_ms": round(timings[math.ceil(len(timings)*0.95)-1], 2)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots", choices=["chrome", "msedge", "chromium"])
    args = parser.parse_args()
    with stack() as (ui, api):
        ready(ui + "/_stcore/health")
        ready(api + "/openapi.json")
        results = verify(api)
        (ROOT / "artifacts/load.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        print(results, flush=True)
        if args.screenshots:
            capture_ui(ui, args.screenshots)
