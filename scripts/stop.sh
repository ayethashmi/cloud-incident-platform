#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

echo "Removing Terraform-managed gateway..."

if [ -f infra/terraform.tfstate ]; then
    terraform -chdir=infra destroy -auto-approve -input=false
fi

echo "Stopping application and monitoring..."

docker compose stop

echo "Platform stopped. Persistent data preserved."
