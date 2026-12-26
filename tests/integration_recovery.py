import json
import os
import subprocess
import sys
import time

from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

if os.getenv("GITHUB_ACTIONS") != "true":
    raise SystemExit("This destructive test runs only in GitHub Actions")

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)

sys.path.insert(0, str(ROOT / "monitor"))
from deploy import verify

log = ROOT / "logs/incidents.jsonl"


def wait_for(check, timeout=90):
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        try:
            if check():
                return
        except (OSError, ValueError):
            pass

        time.sleep(2)

    raise RuntimeError("Integration test timed out")


def probe_healthy():
    query = urlencode({
        "query": 'probe_success{job="application"}'
    })

    with urlopen(
        "http://127.0.0.1:9090/api/v1/query?" + query,
        timeout=3
    ) as response:
        data = json.load(response)

    return any(
        result["value"][1] == "1"
        for result in data["data"]["result"]
    )


def check_recovery():
    if worker.poll() is not None:
        raise RuntimeError("Recovery worker exited unexpectedly")

    if not log.exists():
        return False

    with log.open() as file:
        file.seek(offset)
        events = [
            json.loads(line)
            for line in file
            if line.strip()
        ]

    opened = {
        event["incident_id"]
        for event in events
        if event["event"] == "incident_opened"
        and event.get("alert_name") == "ApplicationUnavailable"
        and event.get("source") == "alertmanager"
    }

    verified = {
        event["incident_id"]
        for event in events
        if event["event"] == "recovery_result"
        and event.get("verified") is True
    }

    resolved = {
        event["incident_id"]
        for event in events
        if event["event"] == "incident_resolved"
    }

    return bool(opened & verified & resolved)


wait_for(probe_healthy)
verify()

offset = log.stat().st_size if log.exists() else 0

worker = subprocess.Popen(
    [sys.executable, "-u", "monitor/alert_worker.py"],
    env={**os.environ, "AUTO_RECOVER": "1"}
)

try:
    subprocess.run(
        ["docker", "kill", "incident-demo"],
        check=True
    )

    wait_for(check_recovery)
    verify()
    wait_for(probe_healthy)

    print("PASS: End-to-end automated recovery verified")

finally:
    worker.terminate()

    try:
        worker.wait(timeout=5)
    except subprocess.TimeoutExpired:
        worker.kill()
        worker.wait()
