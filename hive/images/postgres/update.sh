#!/bin/bash
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "template1" <<-EOSQL
    ALTER DATABASE template1 REFRESH COLLATION VERSION;
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "core" <<-EOSQL
    ALTER DATABASE core REFRESH COLLATION VERSION;
    REINDEX DATABASE core;
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "root" <<-EOSQL
    ALTER DATABASE root REFRESH COLLATION VERSION;
    REINDEX DATABASE root;
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "core" <<-EOSQL
    CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "root" <<-EOSQL
    DO \$\$ BEGIN
        IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'grafanareader') THEN
            CREATE ROLE grafanareader WITH LOGIN PASSWORD '$HIVE_GRAFANA_DATABASE_PASSWORD';
        END IF;
    END \$\$;

    GRANT pg_read_all_data TO grafanareader;
    GRANT pg_read_all_stats TO grafanareader;
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "core" <<-EOSQL
    ALTER USER core WITH REPLICATION;
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "root" <<-EOSQL
    SELECT 'CREATE DATABASE powersync_storage ENCODING ''utf8'' OWNER core'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'powersync_storage')\gexec
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "core" <<-EOSQL
    DO \$\$ BEGIN
        IF NOT EXISTS (SELECT FROM pg_publication WHERE pubname = 'powersync') THEN
            CREATE PUBLICATION powersync FOR ALL TABLES WITH (publish_generated_columns = stored);
        ELSE
            ALTER PUBLICATION powersync SET (publish_generated_columns = stored);
        END IF;
    END \$\$;
EOSQL
