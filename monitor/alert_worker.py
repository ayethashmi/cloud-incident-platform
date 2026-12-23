import json
import os
import time
import subprocess
from urllib.request import urlopen
from urllib.error import URLError
from uuid import uuid4
from recovery import recover
from incident_log import record_event

api = "http://127.0.0.1:9093/api/v2/alerts"

processed = set()

if os.getenv("AUTO_RECOVER") != "1":
    raise SystemExit("Automatic recovery is disabled")

print("Alert worker running...")

while True:
    try:
        with urlopen(api, timeout=3) as response:
            alerts = json.load(response)

        for alert in alerts:
            labels = alert["labels"]

            alert_name = labels.get("alertname", "UnknownAlert")
            instance = labels.get("instance", "unknown")
            severity = labels.get("severity", "unknown")

            if alert["status"]["state"] != "active":
                continue

            key = (alert["fingerprint"], alert["startsAt"])

            if key in processed:
                continue

            processed.add(key)

            incident_id = str(uuid4())

            record_event("incident_opened", incident_id,
                         source="alertmanager",
                         alert_name=alert_name,
                         instance=instance,
                         severity=severity)

            print("ALERT RECEIVED:", alert_name, incident_id)

            if (
                alert_name != "ApplicationUnavailable"
                or instance != "http://app:8080/"
                or labels.get("job") != "application"
            ):
                record_event("escalation_required", incident_id,
                             reason="no_authorized_recovery_policy")

                print("ESCALATION REQUIRED:", alert_name)
                continue

            record_event("recovery_attempted", incident_id)

            try:
                verified = recover()
            except (subprocess.SubprocessError, OSError):
                verified = False

            record_event("recovery_result", incident_id,
                         verified=verified)

            if verified:
                record_event("incident_resolved", incident_id)
                print("INCIDENT RESOLVED")
            else:
                record_event("escalation_required", incident_id)
                print("ESCALATION REQUIRED")

    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        print("Alertmanager connection error:", error)

    time.sleep(3)
