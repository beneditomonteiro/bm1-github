-- 01-init.sql - Database Creation Script
DO $$ BEGIN RAISE NOTICE 'Running 01-init.sql - Creating core databases'; END $$;

-- BM1 Database initialization (PostgreSQL compatible)
CREATE DATABASE bm1_deploydb;
CREATE DATABASE bm1_copilot;
CREATE DATABASE bm1_feedback;

-- Create odoo user only if it doesn't exist
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_user WHERE usename = 'odoo') THEN
        CREATE USER odoo WITH PASSWORD '991394';
    END IF;
END
$$;

-- Grant database-level permissions to odoo user
GRANT ALL PRIVILEGES ON DATABASE bm1_feedback TO odoo;
GRANT ALL PRIVILEGES ON DATABASE bm1_copilot TO odoo;
GRANT ALL PRIVILEGES ON DATABASE bm1_deploydb TO odoo;
GRANT ALL PRIVILEGES ON DATABASE postgres TO odoo;

-- Connect to bm1_deploydb and grant schema permissions
\c bm1_deploydb;

-- Grant comprehensive schema permissions
GRANT ALL ON SCHEMA public TO odoo;
GRANT USAGE ON SCHEMA public TO odoo;
GRANT CREATE ON SCHEMA public TO odoo;

-- Grant permissions on all existing tables and sequences
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO odoo;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO odoo;

-- Grant default permissions for future objects
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO odoo;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO odoo;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON FUNCTIONS TO odoo;

-- Make odoo a superuser for this specific database context
ALTER USER odoo WITH SUPERUSER;
