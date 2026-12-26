import io
import json
import sys
import shutil
import tempfile
import subprocess
import unittest

from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "monitor"))

import deploy


class HardeningTests(unittest.TestCase):

    def test_credential_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(deploy, "ROOT", Path(directory)):
                deploy.save_active_image("incident-demo:test")
                path = Path(directory) / ".env"
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_fresh_incident_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "monitor").mkdir()
            script = root / "monitor/incident_report.py"

            shutil.copy(ROOT / "monitor/incident_report.py", script)

            subprocess.run(
                [sys.executable, str(script)],
                check=True,
                capture_output=True
            )

            self.assertTrue(
                (root / "reports/incident_report.csv").exists()
            )

    def verify_services(self, services):
        homepage = io.BytesIO(b"Application is operational")
        homepage.status = 200

        api = io.BytesIO(
            json.dumps({"services": services}).encode()
        )
        api.status = 200

        with patch.object(
            deploy, "urlopen", side_effect=[homepage, api]
        ):
            deploy.verify()

    def test_empty_registry_rejected(self):
        with self.assertRaises(RuntimeError):
            self.verify_services([])

    def test_incomplete_registry_rejected(self):
        with self.assertRaises(RuntimeError):
            self.verify_services([
                {"service_name": "incident-demo"}
            ])

    def test_healthy_registry_accepted(self):
        self.verify_services([
            {"service_name": "incident-demo"},
            {"service_name": "prometheus"},
            {"service_name": "grafana"},
            {"service_name": "alertmanager"}
        ])


if __name__ == "__main__":
    unittest.main()
