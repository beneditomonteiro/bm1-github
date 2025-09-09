-- 03-init-feedback.sql - TABLE OWNERSHIP TRANSFER APPROACH
-- Enhanced for BM1 AI CodeCopilot - PostgreSQL 15+ Compatible

-- Startup notification
DO $$ BEGIN RAISE NOTICE 'Running 03-init-feedback.sql - Setting up feedback service with ownership transfer'; END $$;

-- Create uuid-ossp extension (as postgres superuser)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create or update feedback_user with proper password management
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT FROM pg_catalog.pg_roles WHERE rolname = 'feedback_user'
    ) THEN
        CREATE USER feedback_user WITH PASSWORD 'securepass';
        RAISE NOTICE 'Created feedback_user successfully';
    ELSE
        ALTER ROLE feedback_user WITH PASSWORD 'securepass';
        RAISE NOTICE 'Updated feedback_user password';
    END IF;
END
$$;

-- ✅ YOUR BRILLIANT APPROACH: Switch to postgres superuser context for table creation and ownership
DO $$ BEGIN RAISE NOTICE 'Switching to postgres superuser for table creation and privilege management'; END $$;

-- Step 1: Grant schema privileges as postgres superuser (PostgreSQL 15+ requirement)
GRANT USAGE ON SCHEMA public TO feedback_user;
GRANT CREATE ON SCHEMA public TO feedback_user;
DO $$ BEGIN RAISE NOTICE 'Granted schema privileges to feedback_user as postgres superuser'; END $$;

-- Step 2: Create feedback table as postgres superuser
CREATE TABLE IF NOT EXISTS feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NULL,
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    category TEXT NOT NULL CHECK (length(category) > 0),
    message TEXT,
    rating INTEGER CHECK (rating IS NULL OR (rating >= 1 AND rating <= 5)),
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

DO $$ BEGIN RAISE NOTICE 'Created feedback table as postgres superuser'; END $$;

-- Step 3: Create performance indexes as postgres superuser
CREATE INDEX IF NOT EXISTS idx_feedback_category ON feedback(category);
CREATE INDEX IF NOT EXISTS idx_feedback_submitted_at ON feedback(submitted_at);
CREATE INDEX IF NOT EXISTS idx_feedback_user_id ON feedback(user_id) WHERE user_id IS NOT NULL;

-- Step 4: Transfer table ownership to feedback_user
ALTER TABLE feedback OWNER TO feedback_user;
DO $$ BEGIN RAISE NOTICE 'Transferred feedback table ownership to feedback_user'; END $$;

-- ✅ CRITICAL ADDITION: Grant CREATE privilege for runtime SQLAlchemy operations
GRANT CREATE ON SCHEMA public TO feedback_user;
DO $$ BEGIN RAISE NOTICE 'Granted CREATE privilege for runtime table operations'; END $$;

-- Step 5: Grant comprehensive privileges to feedback_user
GRANT ALL PRIVILEGES ON TABLE feedback TO feedback_user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO feedback_user;

-- Step 6: Set default privileges for future objects (schema evolution support)
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO feedback_user;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO feedback_user;

-- ✅ Exit postgres superuser context - privileges granted, ownership transferred
DO $$ BEGIN RAISE NOTICE 'Completed privilege grants and ownership transfer - exiting postgres superuser context'; END $$;

-- Final confirmation
DO $$ BEGIN RAISE NOTICE 'Feedback service ready - table owned by feedback_user with full privileges'; END $$;

-- Documentation comment
COMMENT ON TABLE feedback IS 'User-submitted feedback for LibreChat and BM1 AI CodeCopilot integration - PostgreSQL 15+ compatible with ownership transfer';
