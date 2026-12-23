import time
import os
import subprocess
from urllib.request import urlopen
from urllib.error import URLError
from recovery import recover
from uuid import uuid4
from incident_log import record_event

url = "http://127.0.0.1:8080/"
failures = 0
auto_recover = os.getenv("AUTO_RECOVER") == "1"

def check_health():
    try:
        start = time.perf_counter()

        with urlopen(url, timeout=3) as response:
            latency = (time.perf_counter() - start) * 1000
            print("HTTP:", response.status,
                  "Latency:", round(latency, 2), "ms")
            return response.status == 200

    except (URLError, TimeoutError) as error:
        print("DOWN:", error)
        return False

while True:
    if check_health():
        if failures >= 2:
            duration = time.monotonic() - incident_started

            record_event(
                "incident_resolved",
                incident_id,
                recovery_seconds=round(duration, 2)
            )

            print("INCIDENT RESOLVED")

        failures = 0

    else:
        failures += 1

        if failures == 2:
            incident_id = str(uuid4())
            incident_started = time.monotonic()

            record_event("incident_opened", incident_id)
            print("INCIDENT OPENED")

            if auto_recover:
                record_event("recovery_attempted", incident_id)

                try:
                    verified = recover()
                except (subprocess.SubprocessError, OSError) as error:
                    verified = False
                    record_event(
                        "recovery_error", incident_id,
                        error=str(error)
                    )

                record_event(
                    "recovery_result",
                    incident_id,
                    verified=verified
                )

                if not verified:
                    record_event("escalation_required", incident_id)
                    print("ESCALATION REQUIRED")

            else:
                record_event("manual_recovery_required", incident_id)

    time.sleep(5)
