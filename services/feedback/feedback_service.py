import os
import time
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, String, Integer, TIMESTAMP, JSON, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Read Postgres connection settings from environment variables
DB_HOST = os.getenv('DB_HOST', 'postgres')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'bm1_feedback')
DB_USER = os.getenv('DB_USER', 'feedback_user')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'securepass')
DB_TYPE = os.getenv('DB_TYPE', 'postgresql')
EXTERNAL_PORT = os.getenv('PORT', '8004')

# ✅ RUNTIME PRIVILEGE ESCALATION: Postgres superuser credentials
POSTGRES_USER = os.getenv('POSTGRES_USER', 'postgres')
POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD', '991394')

# ✅ DUAL CONNECTION STRATEGY: Primary and admin database URLs
SQLALCHEMY_DATABASE_URL = f"{DB_TYPE}://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
POSTGRES_DATABASE_URL = f"{DB_TYPE}://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Set up SQLAlchemy engines (dual connection approach)
engine = create_engine(SQLALCHEMY_DATABASE_URL, pool_pre_ping=True)
postgres_engine = create_engine(POSTGRES_DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Feedback(Base):
    __tablename__ = 'feedback'

    id = Column(
        String,
        primary_key=True,
        server_default=text("uuid_generate_v4()")
    )
    user_id = Column(String, nullable=True)
    submitted_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text('NOW()')
    )
    category = Column(String, nullable=False)
    message = Column(String)
    rating = Column(Integer)
    metadata_ = Column('metadata', JSON)

class FeedbackRequest(BaseModel):
    user_id: Optional[str] = None
    category: str
    message: Optional[str] = None
    rating: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None

# Create the FastAPI app
app = FastAPI(title="BM1 AI CodeCopilot Feedback Service")

# ✅ ENHANCED STARTUP WITH UUID EXTENSION CREATION
@app.on_event("startup")
def startup_event():
    """Runtime privilege escalation with proper transaction management for PostgreSQL 15+ compatibility"""
    max_retries = 20
    
    for attempt in range(max_retries):
        try:
            print("🔄 Starting BM1 AI CodeCopilot feedback service with runtime privilege escalation")
            
            # Step 1: Verify both database connections work
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("✅ Feedback user (feedback_user) connection verified")
            
            with postgres_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("✅ Postgres superuser connection verified")
            
            # Step 2: Use postgres connection with explicit transaction management
            with postgres_engine.connect() as postgres_conn:
                print("🔧 Switching to postgres superuser for extension and table setup")
                
                # ✅ CRITICAL FIX: Create extension and commit immediately
                postgres_conn.execute(text('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"'))
                postgres_conn.commit()  # Force commit before proceeding
                print("✅ UUID extension (uuid-ossp) created and committed by postgres superuser")
                
                # Verify extension is available immediately
                result = postgres_conn.execute(text("SELECT 1 FROM pg_extension WHERE extname = 'uuid-ossp'")).scalar()
                if not result:
                    raise Exception("UUID extension creation failed - not found after commit")
                print("✅ UUID extension availability confirmed")
                
                # Check if feedback table exists
                result = postgres_conn.execute(text("""
                    SELECT EXISTS (
                        SELECT 1 FROM information_schema.tables 
                        WHERE table_name = 'feedback' 
                        AND table_schema = 'public'
                    )
                """)).scalar()
                
                if result:
                    print("✅ Feedback table already exists - verified by postgres superuser")
                else:
                    print("📦 Feedback table not found - creating with postgres superuser authority")
                    
                    # Create table as postgres superuser (uuid_generate_v4 now available)
                    Base.metadata.create_all(bind=postgres_engine)
                    
                    # Transfer ownership to feedback_user
                    postgres_conn.execute(text("ALTER TABLE feedback OWNER TO feedback_user"))
                    postgres_conn.commit()  # Commit ownership transfer
                    print("✅ Table created by postgres superuser and ownership transferred to feedback_user")
                
                print("🔄 Exiting postgres superuser context - returning to feedback_user")
            
            # Step 3: Verify feedback_user can access the table
            with engine.connect() as feedback_conn:
                feedback_conn.execute(text("SELECT COUNT(*) FROM feedback LIMIT 1"))
                print("✅ feedback_user can access table successfully")
            
            print("🎉 BM1 AI CodeCopilot Feedback service ready - runtime privilege escalation completed")
            print("🚀 Phase 2 Log Processor Integration enabled - EventSource streaming ready")
            break
            
        except Exception as e:
            print(f"⏳ Retry {attempt+1}/{max_retries}: {e}")
            time.sleep(2)
    else:
        raise RuntimeError("❌ Database connection failed after multiple attempts")




# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "ok", "db": DB_NAME}

# Only mount feedback endpoints if feature flag is enabled
if os.getenv('ENABLE_FEEDBACK_COLLECTION', 'true').lower() == 'true':
    @app.post("/feedback")
    async def save_feedback(payload: FeedbackRequest):
        # Normal operations use feedback_user connection (no privilege escalation needed)
        db = SessionLocal()
        try:
            feedback = Feedback(
                user_id=payload.user_id,
                category=payload.category,
                message=payload.message,
                rating=payload.rating,
                metadata_=payload.metadata,
            )
            db.add(feedback)
            db.commit()
            db.refresh(feedback)
            return {"status": "success", "feedback_id": feedback.id}
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            db.close()

    @app.get("/feedback/stats")
    async def get_feedback_stats():
        # Normal operations use feedback_user connection
        db = SessionLocal()
        try:
            total = db.query(Feedback).count()
            corrections = db.query(Feedback).filter(Feedback.category == 'correction').count()
            return {"total_feedback": total, "corrections": corrections}
        finally:
            db.close()

# If run as script
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        app,
        host='0.0.0.0',
        port=int(EXTERNAL_PORT),
        log_level='info'
    )
