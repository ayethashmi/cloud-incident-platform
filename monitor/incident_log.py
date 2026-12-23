import json
from datetime import datetime, timezone
from pathlib import Path

log_path = Path("logs/incidents.jsonl")

def record_event(event, incident_id, **details):
    log_path.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "incident_id": incident_id,
        **details
    }

    with log_path.open("a") as file:
        file.write(json.dumps(record) + "\n")
