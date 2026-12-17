#!/bin/bash
set -e
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE DATABASE core ENCODING 'utf8';
    CREATE USER core WITH PASSWORD '$HIVE_CORE_DATABASE_PASSWORD';
    GRANT ALL PRIVILEGES ON DATABASE core TO core;
    ALTER USER core CREATEDB;
    ALTER DATABASE core OWNER TO core;
    ALTER USER core WITH REPLICATION;

    CREATE USER grafanareader WITH PASSWORD '$HIVE_GRAFANA_DATABASE_PASSWORD';
    GRANT pg_read_all_data TO grafanareader;
    GRANT pg_read_all_stats TO grafanareader;
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "core" <<-EOSQL
    CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE DATABASE powersync_storage ENCODING 'utf8' OWNER core;
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "core" <<-EOSQL
    CREATE PUBLICATION powersync FOR ALL TABLES WITH (publish_generated_columns = stored);
EOSQL