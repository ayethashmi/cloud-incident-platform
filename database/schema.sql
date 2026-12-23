CREATE TABLE IF NOT EXISTS service_registry (
    service_name TEXT PRIMARY KEY,
    owner_team TEXT NOT NULL,
    environment TEXT NOT NULL
);

INSERT INTO service_registry (
    service_name, owner_team, environment
)
VALUES
    ('incident-demo', 'Application Operations', 'lab'),
    ('prometheus', 'Infrastructure Operations', 'lab'),
    ('grafana', 'Infrastructure Operations', 'lab'),
    ('alertmanager', 'Incident Management', 'lab')
ON CONFLICT (service_name) DO NOTHING;
