-- BM1 AI CodeCopilot Database Extensions and Tables
-- Create file: ./database/init-bm1-ai.sql

-- 02-init-bm1-ai.sql - BM1 AI CodeCopilot Tables and Extensions
DO $$ BEGIN RAISE NOTICE 'Running 02-init-bm1-ai.sql - Setting up AI tables and extensions'; END $$;

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- BM1 Unified Sessions Table
CREATE TABLE IF NOT EXISTS bm1_unified_sessions (
    session_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id VARCHAR(100) NOT NULL,
    librechat_session VARCHAR(100),
    code_server_session VARCHAR(100),
    odoo_session VARCHAR(100),
    unified_session_token VARCHAR(255),
    session_data JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    last_activity TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP,
    active BOOLEAN DEFAULT TRUE
);

-- BM1 AI Generated Modules Tracking
CREATE TABLE IF NOT EXISTS bm1_ai_modules (
    module_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    module_name VARCHAR(100) NOT NULL,
    module_path TEXT,
    created_by_ai BOOLEAN DEFAULT TRUE,
    ai_model_used VARCHAR(100),
    deployment_status VARCHAR(50) DEFAULT 'created',
    code_server_path TEXT,
    odoo_installation_status VARCHAR(50),
    constraint_intelligence_applied BOOLEAN DEFAULT FALSE,
    user_profile VARCHAR(50),
    module_metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    deployed_at TIMESTAMP,
    last_modified TIMESTAMP DEFAULT NOW()
);

-- BM1 Constraint Intelligence Validations
CREATE TABLE IF NOT EXISTS bm1_constraint_validations (
    validation_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID REFERENCES bm1_unified_sessions(session_id),
    file_path TEXT NOT NULL,
    constraint_type VARCHAR(50),
    validation_result JSONB,
    ai_suggestions JSONB,
    user_decision VARCHAR(20), -- approved, overridden, pending
    constraint_patterns_matched INTEGER,
    confidence_score DECIMAL(3,2),
    processing_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);

-- BM1 User Profiles and Preferences
CREATE TABLE IF NOT EXISTS bm1_user_profiles (
    user_id VARCHAR(100) PRIMARY KEY,
    profile_type VARCHAR(50), -- vibe_begin, vibe_inter, vibe_senior, dev_begin, dev_medium, dev_senior
    constraint_intelligence_level INTEGER DEFAULT 30, -- 30%, 70%, 100%
    preferred_ai_style VARCHAR(50),
    privacy_settings JSONB,
    learning_progress JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- BM1 Cross-Component Activity Logs
CREATE TABLE IF NOT EXISTS bm1_activity_logs (
    log_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID REFERENCES bm1_unified_sessions(session_id),
    component VARCHAR(50), -- librechat, code_server, odoo, gateway
    activity_type VARCHAR(100),
    activity_data JSONB,
    correlation_data JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_unified_sessions_user_id ON bm1_unified_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_unified_sessions_active ON bm1_unified_sessions(active, expires_at);
CREATE INDEX IF NOT EXISTS idx_ai_modules_status ON bm1_ai_modules(deployment_status);
CREATE INDEX IF NOT EXISTS idx_constraint_validations_session ON bm1_constraint_validations(session_id);
CREATE INDEX IF NOT EXISTS idx_activity_logs_session ON bm1_activity_logs(session_id);
CREATE INDEX IF NOT EXISTS idx_activity_logs_component ON bm1_activity_logs(component, created_at);

-- Grant permissions (adjust based on your database users)
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO odoo;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO odoo;
