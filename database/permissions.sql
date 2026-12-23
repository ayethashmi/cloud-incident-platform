SELECT 'CREATE ROLE incidentreader LOGIN'
WHERE NOT EXISTS (
    SELECT 1 FROM pg_roles
    WHERE rolname = 'incidentreader'
)
\gexec

ALTER ROLE incidentreader LOGIN PASSWORD :'app_password';

GRANT CONNECT ON DATABASE incidentdb TO incidentreader;
GRANT USAGE ON SCHEMA public TO incidentreader;
GRANT SELECT ON TABLE service_registry TO incidentreader;
