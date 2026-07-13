CREATE ROLE analytics_ro LOGIN PASSWORD 'ro_pass';
GRANT CONNECT ON DATABASE health TO analytics_ro;
GRANT USAGE ON SCHEMA public TO analytics_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analytics_ro;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO analytics_ro;
-- No INSERT/UPDATE/DELETE/DDL is ever granted.
ALTER ROLE analytics_ro SET default_transaction_read_only = on;
