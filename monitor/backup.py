import hashlib
import os
import subprocess
import time

from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
from incident_log import record_event

ROOT = Path(__file__).resolve().parents[1]
os.umask(0o077)


def db_command(*args, **kwargs):
    return subprocess.run(
        ["docker", "compose", "exec", "-T", "db", *args],
        cwd=ROOT,
        check=True,
        timeout=120,
        **kwargs
    )


def data_hash(database):
    result = db_command(
        "psql", "-X", "-U", "incidentadmin",
        "-d", database,
        "-v", "ON_ERROR_STOP=1",
        "-c", "COPY (SELECT * FROM service_registry "
        "ORDER BY service_name) TO STDOUT WITH CSV HEADER;",
        capture_output=True
    )
    return hashlib.sha256(result.stdout).hexdigest()


backup_id = uuid4().hex
stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

directory = ROOT / "backups"
directory.mkdir(exist_ok=True)

backup = directory / f"incidentdb-{stamp}-{backup_id[:8]}.dump"
restore_db = "incidentdb_verify_" + backup_id[:16]

created = False
started = time.monotonic()

try:
    expected = data_hash("incidentdb")

    with backup.open("xb") as archive:
        db_command(
            "pg_dump", "-U", "incidentadmin",
            "-d", "incidentdb", "--format=custom",
            stdout=archive
        )

    digest = hashlib.sha256(backup.read_bytes()).hexdigest()

    backup.with_suffix(".dump.sha256").write_text(
        f"{digest}  {backup.name}\n"
    )

    record_event("backup_created", backup_id,
                 filename=backup.name, sha256=digest)

    print("BACKUP CREATED:", backup.name)

    db_command("createdb", "-U", "incidentadmin", restore_db)
    created = True

    with backup.open("rb") as archive:
        db_command(
            "pg_restore", "-U", "incidentadmin",
            "--exit-on-error", "--single-transaction",
            "-d", restore_db,
            stdin=archive
        )

    actual = data_hash(restore_db)

    if actual != expected:
        raise RuntimeError("Restored data does not match source")

    duration = round(time.monotonic() - started, 2)

    record_event("backup_restore_verified", backup_id,
                 duration_seconds=duration,
                 data_sha256=actual)

    print("RESTORATION VERIFIED")
    print("Backup and verification duration:", duration, "seconds")

except Exception as error:
    record_event("backup_verification_failed", backup_id)
    raise SystemExit(f"BACKUP TEST FAILED: {error}")

finally:
    if created:
        db_command("dropdb", "-U", "incidentadmin", restore_db)
