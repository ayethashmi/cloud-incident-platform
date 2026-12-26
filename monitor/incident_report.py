import json
import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

root = Path(__file__).resolve().parents[1]
incidents = defaultdict(list)

log_path = root / "logs/incidents.jsonl"

if log_path.exists():
    with log_path.open() as file:
        for line in file:
            if line.strip():
                event = json.loads(line)
                incidents[event["incident_id"]].append(event)

rows = []

for incident_id, events in incidents.items():

    opened = next(
        (e for e in events if e["event"] == "incident_opened"),
        None
    )

    if opened is None:
        continue

    resolved = next(
        (e for e in events if e["event"] == "incident_resolved"),
        None
    )

    escalated = any(
        e["event"] == "escalation_required" for e in events
    )

    duration = ""

    if resolved:
        status = "RESOLVED"
        start = datetime.fromisoformat(opened["timestamp"])
        end = datetime.fromisoformat(resolved["timestamp"])
        duration = round((end - start).total_seconds(), 2)

    elif escalated:
        status = "ESCALATED"

    else:
        status = "OPEN"

    rows.append({
        "incident_id": incident_id,
        "alert": opened.get("alert_name", "Unclassified"),
        "severity": opened.get("severity", "Unknown"),
        "opened_at": opened["timestamp"],
        "status": status,
        "recovery_seconds": duration
    })

output = root / "reports/incident_report.csv"
output.parent.mkdir(parents=True, exist_ok=True)

with open(output, "w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=[
        "incident_id", "alert", "severity",
        "opened_at", "status", "recovery_seconds"
    ])
    writer.writeheader()
    writer.writerows(rows)

print("Total incidents:", len(rows))

for status in ["RESOLVED", "ESCALATED", "OPEN"]:
    print(status, sum(row["status"] == status for row in rows))

print("Report saved:", output)
