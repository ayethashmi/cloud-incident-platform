import os
import re
import sys
import subprocess
import json
import tempfile
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4
from incident_log import record_event

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8080/"

def verify():
    with urlopen(URL, timeout=5) as response:
        body = response.read(4096)

        if response.status != 200:
            raise RuntimeError("HTTP health check failed")

        if b"Application is operational" not in body:
            raise RuntimeError("Application content check failed")

    with urlopen(URL + "api/services", timeout=5) as response:
        try:
            data = json.load(response)
        except ValueError:
            raise RuntimeError("Invalid API response")

        if not isinstance(data, dict) or not isinstance(
            data.get("services"), list
        ):
            raise RuntimeError("Database API verification failed")

        required_services = {
            "incident-demo",
            "prometheus",
            "grafana",
            "alertmanager"
        }

        service_names = {
            service["service_name"]
            for service in data["services"]
            if isinstance(service, dict)
            and isinstance(service.get("service_name"), str)
        }

        if not required_services.issubset(service_names):
            raise RuntimeError("Required database services missing")

def save_active_image(image):
    path = ROOT / ".env"
    lines = path.read_text().splitlines() if path.exists() else []

    lines = [
        line for line in lines
        if not line.startswith("APP_IMAGE=")
    ]

    lines.append(f"APP_IMAGE={image}")

    with tempfile.NamedTemporaryFile(
        mode="w",
        dir=ROOT,
        prefix=".env.",
        delete=False
    ) as temporary:
        temporary.write("\n".join(lines) + "\n")
        temporary_path = Path(temporary.name)

    temporary_path.chmod(0o600)
    temporary_path.replace(path)

def deploy(image):
    environment = dict(os.environ)
    environment["APP_IMAGE"] = image

    subprocess.run(
        [
            "docker", "compose", "up", "-d",
            "--no-deps", "--no-build", "--pull", "never",
            "--force-recreate", "--wait",
            "--wait-timeout", "30", "app"
        ],
        cwd=ROOT,
        env=environment,
        check=True,
        timeout=90
    )

    verify()
    save_active_image(image)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 monitor/deploy.py IMAGE")

    candidate = sys.argv[1]

    if not re.fullmatch(r"incident-demo:[a-zA-Z0-9_.-]+", candidate):
        raise SystemExit("Invalid application image")

    verify()

    subprocess.run(
        ["docker", "image", "inspect", candidate],
        stdout=subprocess.DEVNULL,
        check=True,
        timeout=10
    )

    previous_id = subprocess.check_output(
        ["docker", "inspect", "--format",
         "{{.Image}}", "incident-demo"],
        text=True,
        timeout=10
    ).strip()

    rollback_image = "incident-demo:rollback-" + previous_id[7:19]

    subprocess.run(
        ["docker", "image", "tag", previous_id, rollback_image],
        check=True,
        timeout=10
    )

    deployment_id = str(uuid4())

    record_event("deployment_started", deployment_id,
                 candidate=candidate, previous=rollback_image)

    try:
        deploy(candidate)
        record_event("deployment_succeeded", deployment_id)
        print("DEPLOYMENT SUCCESSFUL")
        return 0

    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print("DEPLOYMENT FAILED:", error)

        record_event("incident_opened", deployment_id,
                     source="deployment",
                     alert_name="DeploymentFailed",
                     severity="critical")

        record_event("recovery_attempted", deployment_id)
        print("ROLLBACK STARTED")

        try:
            deploy(rollback_image)
            record_event("recovery_result", deployment_id, verified=True)
            record_event("incident_resolved", deployment_id)
            print("ROLLBACK VERIFIED")
            return 1

        except (OSError, RuntimeError, subprocess.SubprocessError):
            record_event("recovery_result", deployment_id, verified=False)
            record_event("escalation_required", deployment_id)
            print("ROLLBACK FAILED: MANUAL INTERVENTION REQUIRED")
            return 2


if __name__ == "__main__":
    sys.exit(main())
