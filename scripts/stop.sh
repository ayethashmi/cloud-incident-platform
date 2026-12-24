#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

project_name=$(docker compose config --format json | python3 -c 'import json, sys; print(json.load(sys.stdin)["name"])')
export TF_VAR_compose_network="${project_name}_default"

echo "Removing Terraform-managed gateway..."

if [ -f infra/terraform.tfstate ]; then
    terraform -chdir=infra destroy -auto-approve -input=false
fi

echo "Stopping application and monitoring..."

docker compose stop

echo "Platform stopped. Persistent data preserved."
