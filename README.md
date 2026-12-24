# Cloud Infrastructure & Automated Incident Management Platform

A local infrastructure engineering platform demonstrating
automated provisioning, continuous delivery, observability,
incident classification, controlled recovery and disaster recovery.

## Architecture

```mermaid
flowchart TD
    Dev[Developer] --> GitHub[GitHub Actions]
    GitHub --> Release[Verified Docker Release]
    Release --> Deploy[Deployment and Rollback Controller]
    Deploy --> App

    Terraform --> Gateway[NGINX Gateway]
    User[Client] --> Gateway
    Gateway --> App[Python Application]
    App --> DB[PostgreSQL]

    Gateway --> BB[Blackbox Exporter]
    App --> BB
    BB --> Prometheus
    Node[Node Exporter] --> Prometheus
    Prometheus --> Grafana
    Prometheus --> Alertmanager
    Alertmanager --> Worker[Python Incident Worker]
    Worker -->|Authorized recovery| App
    Worker --> Logs[Incident Logs]
    Logs --> Reports[Incident Reports]

    DB --> Backup[Backup and Restore Verification]
```

## Core capabilities

- Terraform-based NGINX infrastructure provisioning
- Docker Compose service orchestration
- GitHub Actions CI and verified release delivery
- Automated deployment verification and rollback
- Prometheus monitoring and Grafana dashboards
- CPU, memory and filesystem utilization monitoring
- Application, database API and gateway health checks
- Policy-based incident recovery and escalation
- PostgreSQL backup and verified restoration
- API rate limiting and controlled traffic testing
- Structured incident logging and CSV reporting

## Technologies

Python, Linux, Docker, Docker Compose, Terraform,
GitHub Actions, Prometheus, Grafana, Alertmanager,
PostgreSQL and NGINX.

## Validated results

| Test | Observed result |
|---|---|
| Application recovery | 2.68s and 3.20s in validated tests |
| Failed deployment rollback | 10.58 seconds |
| Backup and restoration verification | 5.03 seconds |
| Controlled API burst | 50 requests in 0.15 seconds |
| Rate-limited requests | 39 of 50 |
| Database connectivity loss | Detected and escalated |
| Gateway failure | Detected and escalated |
| Incident reporting | 10 incidents: 6 resolved, 4 escalated, 0 open |

Recovery timings are measured from incident opening to
verified resolution in the controlled local test environment,
not total downtime or production SLA measurements.

## Getting started

### Prerequisites

- Linux or Windows with WSL2
- Docker and Docker Compose
- Terraform
- Python 3
- GitHub CLI for verified release delivery

### Start the platform

```bash
./scripts/start.sh
```

Grafana administrator credentials are generated in `.env` during initialization. Keep this file private.

### Access services

| Service | URL |
|---|---|
| NGINX application gateway | http://localhost:8000 |
| Application debugging endpoint | http://localhost:8080 |
| Grafana | http://localhost:3000 |
| Prometheus | http://localhost:9090 |
| Alertmanager | http://localhost:9093 |

### Start automated recovery

In a separate terminal:

```bash
AUTO_RECOVER=1 python3 monitor/alert_worker.py
```

### Generate an incident report

```bash
python3 monitor/incident_report.py
```

### Create and verify a database backup

```bash
python3 monitor/backup.py
```

### Deploy a verified GitHub release

Stop the recovery worker before a planned deployment.

```bash
python3 monitor/release.py RUN_ID
```

Use the ID of a successful main-branch workflow with an
available release artifact.

### Shut down safely

Stop the recovery worker, then run:

```bash
./scripts/stop.sh
```

Persistent data is preserved.

## Project scope

This platform is a controlled local infrastructure lab.
Terraform provisions Docker infrastructure rather than
Azure resources. Release delivery is manually initiated,
with automated verification and rollback.

Database restoration is verified locally. Off-site backups,
external incident notifications, production-grade secrets
management and high availability are outside the current scope.

## Monitoring dashboard

![Infrastructure Operations Dashboard](docs/dashboard.png)
