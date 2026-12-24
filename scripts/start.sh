#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

project_name=$(docker compose config --format json | python3 -c 'import json, sys; print(json.load(sys.stdin)["name"])')
export TF_VAR_compose_network="${project_name}_default"

umask 077

python3 - <<'PY'
import secrets
from pathlib import Path

path = Path(".env")
lines = path.read_text().splitlines() if path.exists() else []

keys = {
    line.split("=", 1)[0]
    for line in lines if "=" in line
}

defaults = {
    "APP_IMAGE": "incident-demo:local",
    "POSTGRES_PASSWORD": secrets.token_hex(24),
    "DB_APP_PASSWORD": secrets.token_hex(24),
    "GRAFANA_ADMIN_PASSWORD": secrets.token_hex(24),
}

for key, value in defaults.items():
    if key not in keys:
        lines.append(f"{key}={value}")

path.write_text("\n".join(lines) + "\n")
path.chmod(0o600)
PY

echo "Initializing database..."

docker compose up -d --wait db

docker compose exec -T db psql \
  -U incidentadmin -d incidentdb \
  -v ON_ERROR_STOP=1 < database/schema.sql

reader_password=$(sed -n 's/^DB_APP_PASSWORD=//p' .env)

docker compose exec -T db psql \
  -U incidentadmin -d incidentdb \
  -v ON_ERROR_STOP=1 \
  -v app_password="$reader_password" \
  < database/permissions.sql

echo "Starting application and monitoring..."

image=$(sed -n 's/^APP_IMAGE=//p' .env)

if ! docker image inspect "$image" > /dev/null 2>&1; then
    if [ "$image" != "incident-demo:local" ]; then
        echo "Configured release image is missing."
        exit 1
    fi

    docker compose build app
fi

docker compose up -d --no-build --wait

echo "Provisioning gateway..."

terraform -chdir=infra init -input=false
terraform -chdir=infra apply -auto-approve -input=false

echo "Platform ready."
echo "Application: http://localhost:8000"
echo "Grafana: http://localhost:3000"
echo "Prometheus: http://localhost:9090"
echo "Alertmanager: http://localhost:9093"
