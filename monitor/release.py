import json
import sys
import subprocess
import tempfile
from pathlib import Path

REPO = "ayethashmi/cloud-incident-platform"
ROOT = Path(__file__).resolve().parents[1]

if len(sys.argv) != 2 or not sys.argv[1].isdigit():
    raise SystemExit("Usage: python3 monitor/release.py RUN_ID")

run_id = sys.argv[1]

metadata = json.loads(
    subprocess.check_output(
        ["gh", "api", f"repos/{REPO}/actions/runs/{run_id}"],
        text=True
    )
)

if (
    metadata["status"] != "completed"
    or metadata["conclusion"] != "success"
    or metadata["head_branch"] != "main"
    or metadata["event"] != "push"
    or metadata["name"] != "Infrastructure CI"
):
    raise SystemExit("Release rejected: unauthorized workflow run")

expected_image = "incident-demo:release-" + metadata["head_sha"][:12]

print("Verified successful main-branch workflow")

with tempfile.TemporaryDirectory() as directory:
    release = Path(directory)

    subprocess.run(
        ["gh", "run", "download", run_id,
         "--repo", REPO,
         "--name", "verified-release",
         "--dir", directory],
        check=True
    )

    subprocess.run(
        ["sha256sum", "-c", "SHA256SUMS"],
        cwd=release,
        check=True
    )

    image = (release / "image.txt").read_text().strip()

    if image != expected_image:
        raise SystemExit("Release rejected: image identifier mismatch")

    subprocess.run(
        ["docker", "load", "-i", str(release / "application.tar.gz")],
        check=True
    )

    result = subprocess.run(
        [sys.executable, str(ROOT / "monitor/deploy.py"), image],
        cwd=ROOT
    )

    sys.exit(result.returncode)
