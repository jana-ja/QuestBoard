-- Database users with only the rights they need. Run by the service "db-roles" in
-- compose.yaml before every start, so it must work on an empty and on an existing
-- database, any number of times. A changed password in .env is applied here, too.
--
--   quest_board_owner  owns the tables, runs the migrations
--   quest_board_api    reads and writes rows, cannot change the schema
--
-- The names are also in backend/src/quest_board/config.py.

\getenv owner_password POSTGRES_OWNER_PASSWORD
\getenv api_password POSTGRES_API_PASSWORD
SELECT current_database() AS db \gset

-- PostgreSQL has no CREATE ROLE IF NOT EXISTS: build the command only if it is
-- needed, \gexec runs the result.
SELECT format('CREATE ROLE %I', name)
FROM unnest(ARRAY['quest_board_owner', 'quest_board_api']) AS name
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = name) \gexec

ALTER ROLE quest_board_owner LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'owner_password';
ALTER ROLE quest_board_api LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'api_password';

-- By default every user may connect and create temporary tables.
REVOKE ALL ON DATABASE :"db" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"db" TO quest_board_owner, quest_board_api;

ALTER SCHEMA public OWNER TO quest_board_owner;
GRANT USAGE ON SCHEMA public TO quest_board_api;

-- Tables that a superuser created earlier.
SELECT format('ALTER TABLE %I.%I OWNER TO quest_board_owner', schemaname, tablename)
FROM pg_tables
WHERE schemaname = 'public' AND tableowner <> 'quest_board_owner' \gexec

-- Rows only, for existing tables and for all that future migrations create.
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO quest_board_api;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO quest_board_api;
ALTER DEFAULT PRIVILEGES FOR ROLE quest_board_owner IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO quest_board_api;
ALTER DEFAULT PRIVILEGES FOR ROLE quest_board_owner IN SCHEMA public
    GRANT USAGE ON SEQUENCES TO quest_board_api;
