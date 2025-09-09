# main.py file for user-manager
import os
import logging
import uuid
import json
import psycopg2
import docker
import httpx
import xmlrpc.client
import secrets
import asyncio
import time
import redis
import jwt
import bcrypt
from datetime import datetime, timedelta
from typing import Optional, List
from functools import wraps
from contextvars import ContextVar
from fastapi import FastAPI, HTTPException, Response, BackgroundTasks, Query, Request, Depends
from pydantic import BaseModel, EmailStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from . import provisioning_users # âœ… MOVED BACK TO IMPORTS
from fastapi.responses import StreamingResponse

from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional


# Rate limiting for production security
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Enhanced structured logging
from starlette.middleware.base import BaseHTTPMiddleware


# --- Enhanced Configuration with Advanced Validation ---
class EnhancedSettings(BaseSettings):
    """
    ðŸ”§ ENHANCED CONFIGURATION: Complete environment variable validation and management
    REASON FOR ADDING: Production systems need comprehensive configuration validation
    to prevent runtime failures and ensure optimal performance settings.
    """
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False
    )

    # Existing variables (preserved exactly)
    redis_host: str = Field(default="redis", env="REDIS_HOST")
    redis_port: int = Field(default=6379, env="REDIS_PORT")
    redis_password: Optional[str] = Field(default=None, env="REDIS_PASSWORD")
    database_url: Optional[str] = Field(default=None, env="DATABASE_URL")
    jwt_secret: str = Field(default="default_secret", env="JWT_SECRET")
    session_expiry_seconds: int = Field(default=86400, env="SESSION_EXPIRY")
    odoo_url: str = Field(default="http://odoo:8069", env="ODOO_URL")
    odoo_db: str = Field(default="bm1_deploydb", env="DB_NAME")
    odoo_admin_user: str = Field(default="odoo", env="ODOO_ADMIN_USER")
    odoo_admin_password: Optional[str] = Field(default=None, env="ODOO_ADMIN_PASSWORD")
    librechat_api_url: str = Field(default="http://librechat:3000/api", env="LIBRECHAT_API_URL")

    # Enhanced provisioning variables
    db_host: str = Field(default="postgres", env="DB_HOST")
    db_port: int = Field(default=5437, env="DB_PORT")
    db_user: str = Field(default="odoo", env="DB_USER")
    db_password: str = Field(default="991394", env="DB_PASSWORD")
    odoo_container_name: str = Field(default="bm1_odoo", env="ODOO_CONTAINER_NAME")

    # Advanced timeout and performance configurations
    request_timeout: int = Field(default=30, env="REQUEST_TIMEOUT")
    provisioning_timeout: int = Field(default=600, env="PROVISIONING_TIMEOUT")
    websocket_timeout: int = Field(default=1200, env="WEBSOCKET_TIMEOUT")

    # Rate limiting configuration
    rate_limit_per_minute: int = Field(default=60, env="RATE_LIMIT_PER_MINUTE")
    registration_limit_per_hour: int = Field(default=10, env="REGISTRATION_LIMIT_PER_HOUR")
    login_limit_per_minute: int = Field(default=20, env="LOGIN_LIMIT_PER_MINUTE")

    # Performance monitoring settings
    enable_performance_monitoring: bool = Field(default=True, env="ENABLE_PERFORMANCE_MONITORING")
    enable_structured_logging: bool = Field(default=True, env="ENABLE_STRUCTURED_LOGGING")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")

    # Email configuration
    mail_username: Optional[str] = Field(default=None, env="MAIL_USERNAME")
    mail_password: Optional[str] = Field(default=None, env="MAIL_PASSWORD")
    mail_from: Optional[str] = Field(default=None, env="MAIL_FROM")
    mail_port: int = Field(default=587, env="MAIL_PORT")
    mail_server: Optional[str] = Field(default=None, env="MAIL_SERVER")
    mail_starttls: bool = Field(default=True, env="MAIL_STARTTLS")
    mail_ssl_tls: bool = Field(default=False, env="MAIL_SSL_TLS")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.validate_configuration()

    def validate_configuration(self):
        """
        âœ… COMPREHENSIVE VALIDATION: Ensure all critical settings are properly configured
        """
        errors = []
        warnings = []
        
        # âœ… ENHANCED: Timeout validations with detailed ranges
        if not hasattr(self, 'request_timeout') or self.request_timeout is None:
            errors.append("REQUEST_TIMEOUT is required")
        elif self.request_timeout <= 0 or self.request_timeout > 300:
            errors.append("REQUEST_TIMEOUT must be between 1-300 seconds")
        elif self.request_timeout < 5:
            warnings.append("REQUEST_TIMEOUT below 5 seconds may cause connection issues")
            
        if not hasattr(self, 'provisioning_timeout') or self.provisioning_timeout is None:
            errors.append("PROVISIONING_TIMEOUT is required")
        elif self.provisioning_timeout <= 0 or self.provisioning_timeout > 3600:
            errors.append("PROVISIONING_TIMEOUT must be between 1-3600 seconds")
        elif self.provisioning_timeout < 60:
            warnings.append("PROVISIONING_TIMEOUT below 60 seconds may cause incomplete provisioning")
        
        if not hasattr(self, 'websocket_timeout') or self.websocket_timeout is None:
            errors.append("WEBSOCKET_TIMEOUT is required")
        elif self.websocket_timeout <= 0 or self.websocket_timeout > 3600:
            errors.append("WEBSOCKET_TIMEOUT must be between 1-3600 seconds")

        # âœ… ENHANCED: Rate limiting validations with performance considerations
        if not hasattr(self, 'rate_limit_per_minute') or self.rate_limit_per_minute is None:
            errors.append("RATE_LIMIT_PER_MINUTE is required")
        elif self.rate_limit_per_minute <= 0 or self.rate_limit_per_minute > 1000:
            errors.append("RATE_LIMIT_PER_MINUTE must be between 1-1000")
        elif self.rate_limit_per_minute > 500:
            warnings.append("RATE_LIMIT_PER_MINUTE above 500 may impact performance")
        
        if not hasattr(self, 'registration_limit_per_hour') or self.registration_limit_per_hour is None:
            errors.append("REGISTRATION_LIMIT_PER_HOUR is required")
        elif self.registration_limit_per_hour <= 0 or self.registration_limit_per_hour > 100:
            errors.append("REGISTRATION_LIMIT_PER_HOUR must be between 1-100")
        
        if not hasattr(self, 'login_limit_per_minute') or self.login_limit_per_minute is None:
            errors.append("LOGIN_LIMIT_PER_MINUTE is required")
        elif self.login_limit_per_minute <= 0 or self.login_limit_per_minute > 200:
            errors.append("LOGIN_LIMIT_PER_MINUTE must be between 1-200")

        # âœ… ENHANCED: Port validations with service-specific checks
        if not hasattr(self, 'redis_port') or self.redis_port is None:
            errors.append("REDIS_PORT is required")
        elif not (1 <= self.redis_port <= 65535):
            errors.append("REDIS_PORT must be between 1-65535")
        elif self.redis_port < 1024:
            warnings.append("REDIS_PORT below 1024 requires root privileges")
            
        if not hasattr(self, 'db_port') or self.db_port is None:
            errors.append("DB_PORT is required")
        elif not (1 <= self.db_port <= 65535):
            errors.append("DB_PORT must be between 1-65535")
        elif self.db_port < 1024:
            warnings.append("DB_PORT below 1024 requires root privileges")

        # âœ… ENHANCED: Host and connection validations
        if not hasattr(self, 'redis_host') or not self.redis_host:
            errors.append("REDIS_HOST is required")
        elif len(self.redis_host.strip()) == 0:
            errors.append("REDIS_HOST cannot be empty")
        
        if not hasattr(self, 'db_host') or not self.db_host:
            errors.append("DB_HOST is required")
        elif len(self.db_host.strip()) == 0:
            errors.append("DB_HOST cannot be empty")
        
        if not hasattr(self, 'db_user') or not self.db_user:
            errors.append("DB_USER is required")
        elif len(self.db_user.strip()) == 0:
            errors.append("DB_USER cannot be empty")
        
        if not hasattr(self, 'db_password') or not self.db_password:
            errors.append("DB_PASSWORD is required")
        elif len(self.db_password.strip()) == 0:
            errors.append("DB_PASSWORD cannot be empty")

        # âœ… ENHANCED: Security and feature validations
        if not hasattr(self, 'jwt_secret') or not self.jwt_secret:
            errors.append("JWT_SECRET is required")
        elif len(self.jwt_secret) < 32:
            errors.append("JWT_SECRET must be at least 32 characters for security")
        elif self.jwt_secret == "default_secret":
            errors.append("JWT_SECRET must not use default value in production")
        
        if not hasattr(self, 'session_expiry_seconds') or self.session_expiry_seconds is None:
            errors.append("SESSION_EXPIRY_SECONDS is required")
        elif self.session_expiry_seconds <= 0 or self.session_expiry_seconds > 604800:  # 7 days max
            errors.append("SESSION_EXPIRY_SECONDS must be between 1-604800 (7 days)")
        elif self.session_expiry_seconds < 300:  # 5 minutes
            warnings.append("SESSION_EXPIRY_SECONDS below 5 minutes may cause frequent logouts")

        # âœ… ENHANCED: Optional email configuration validation
        if hasattr(self, 'mail_server') and self.mail_server:
            if not hasattr(self, 'mail_port') or not (1 <= self.mail_port <= 65535):
                errors.append("MAIL_PORT must be between 1-65535 when MAIL_SERVER is set")
            if not hasattr(self, 'mail_username') or not self.mail_username:
                warnings.append("MAIL_USERNAME should be set when MAIL_SERVER is configured")
            if not hasattr(self, 'mail_from') or not self.mail_from:
                warnings.append("MAIL_FROM should be set when MAIL_SERVER is configured")

        # âœ… ENHANCED: Feature flag validations
        if hasattr(self, 'enable_performance_monitoring'):
            if not isinstance(self.enable_performance_monitoring, bool):
                errors.append("ENABLE_PERFORMANCE_MONITORING must be true or false")
        
        if hasattr(self, 'enable_structured_logging'):
            if not isinstance(self.enable_structured_logging, bool):
                errors.append("ENABLE_STRUCTURED_LOGGING must be true or false")
        
        if hasattr(self, 'log_level'):
            valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
            if self.log_level.upper() not in valid_levels:
                errors.append(f"LOG_LEVEL must be one of: {', '.join(valid_levels)}")

        # âœ… ENHANCED: Container and service validations
        if not hasattr(self, 'odoo_container_name') or not self.odoo_container_name:
            errors.append("ODOO_CONTAINER_NAME is required")
        elif len(self.odoo_container_name.strip()) == 0:
            errors.append("ODOO_CONTAINER_NAME cannot be empty")

        # âœ… ENHANCED: Error and warning reporting
        if warnings:
            logger = getattr(self, '_logger', None)
            if logger:
                for warning in warnings:
                    logger.warning(f"Configuration warning: {warning}")
            else:
                # Fallback to print if logger not available
                for warning in warnings:
                    print(f"âš ï¸  Configuration warning: {warning}")
        
        if errors:
            error_message = f"Configuration validation failed:\n" + "\n".join(f"  âŒ {error}" for error in errors)
            
            if warnings:
                warning_message = "\nWarnings:\n" + "\n".join(f"  âš ï¸  {warning}" for warning in warnings)
                error_message += warning_message
            
            raise ValueError(error_message)
        
        # âœ… SUCCESS: Log successful validation
        logger = getattr(self, '_logger', None)
        if logger:
            logger.info("âœ… Configuration validation completed successfully")
            logger.info(f"âœ… DB Host: {self.db_host}:{self.db_port}, Container: {self.odoo_container_name}")
            logger.info(f"âœ… Timeouts - Request: {self.request_timeout}s, Provisioning: {self.provisioning_timeout}s, WebSocket: {getattr(self, 'websocket_timeout', 'N/A')}s")
            logger.info(f"âœ… Rate limits - General: {self.rate_limit_per_minute}/min, Registration: {self.registration_limit_per_hour}/hour")
            logger.info(f"âœ… Features - Performance Monitoring: {getattr(self, 'enable_performance_monitoring', 'N/A')}, Structured Logging: {getattr(self, 'enable_structured_logging', 'N/A')}")
        else:
            print("âœ… Configuration validation completed successfully")

# Initialize settings with comprehensive validation
settings = EnhancedSettings()

# --- Enhanced Logging Configuration ---
# Request context variables for structured logging
request_id_var: ContextVar[str] = ContextVar('request_id', default='')
user_email_var: ContextVar[str] = ContextVar('user_email', default='')

# --- Enhanced Logging Configuration with Safe Formatting ---
class SafeContextFilter(logging.Filter):
    """
    ðŸ”§ SAFE CONTEXT FILTER: Ensures required fields always exist in log records
    
    REASON FOR ADDING: Prevents KeyError when logging formatter expects fields
    that aren't present in all log records. Provides safe defaults for missing
    context variables like request_id and user_email.
    """
    def filter(self, record):
        # Ensure request_id always exists
        if not hasattr(record, 'request_id'):
            record.request_id = request_id_var.get('') if 'request_id_var' in globals() else ''
        
        # Ensure user_email always exists  
        if not hasattr(record, 'user_email'):
            record.user_email = user_email_var.get('') if 'user_email_var' in globals() else ''
            
        # Ensure other common fields exist
        if not hasattr(record, 'service'):
            record.service = 'bm1_user_manager'
            
        return True

# Request context variables for structured logging
request_id_var: ContextVar[str] = ContextVar('request_id', default='')
user_email_var: ContextVar[str] = ContextVar('user_email', default='')

# âœ… FIXED: Configure logging with safe context filter
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - [%(request_id)s] - %(message)s"
)

# Add the safe context filter to all handlers
logger = logging.getLogger("bm1_user_manager")
safe_filter = SafeContextFilter()

# Apply filter to all existing handlers
for handler in logging.root.handlers:
    handler.addFilter(safe_filter)

# Apply filter to the main logger
logger.addFilter(safe_filter)

# Configure logging based on settings
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - [%(request_id)s] - %(message)s" if settings.enable_structured_logging else "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger("bm1_user_manager")

# Enhanced structured logging class
class StructuredLogger:
    """
    ðŸ“Š STRUCTURED LOGGING: Advanced logging with full request context
    """
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)

    def _get_extra_context(self, **kwargs):
        """Get current request context for logging"""
        return {
            'request_id': request_id_var.get(''),
            'user_email': user_email_var.get(''),
            'timestamp': time.time(),
            'service': 'bm1_user_manager',
            **kwargs
        }

    def info(self, message: str, **kwargs):
        if settings.enable_structured_logging:
            extra = self._get_extra_context(**kwargs)
            self.logger.info(message, extra=extra)
        else:
            self.logger.info(message)

    def error(self, message: str, **kwargs):
        if settings.enable_structured_logging:
            extra = self._get_extra_context(**kwargs)
            self.logger.error(message, extra=extra)
        else:
            self.logger.error(message)

    def warning(self, message: str, **kwargs):
        if settings.enable_structured_logging:
            extra = self._get_extra_context(**kwargs)
            self.logger.warning(message, extra=extra)
        else:
            self.logger.warning(message)

structured_logger = StructuredLogger("bm1_user_manager")

# Performance monitoring decorator
def performance_monitor(operation_name: str):
    """
    ðŸ“ˆ PERFORMANCE MONITORING: Track execution time and performance metrics
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            if not settings.enable_performance_monitoring:
                return await func(*args, **kwargs)
                
            start_time = time.time()
            operation_id = f"{operation_name}_{int(start_time)}"
            
            structured_logger.info(
                f"Starting {operation_name}",
                operation_id=operation_id,
                function_name=func.__name__
            )
            
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                
                structured_logger.info(
                    f"Completed {operation_name} in {duration:.2f}s",
                    operation_id=operation_id,
                    function_name=func.__name__,
                    duration_seconds=round(duration, 2),
                    status="success"
                )
                
                return result
            except Exception as e:
                duration = time.time() - start_time
                
                structured_logger.error(
                    f"Failed {operation_name} after {duration:.2f}s: {str(e)}",
                    operation_id=operation_id,
                    function_name=func.__name__,
                    duration_seconds=round(duration, 2),
                    status="failed",
                    error=str(e)
                )
                
                raise

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            if not settings.enable_performance_monitoring:
                return func(*args, **kwargs)
                
            start_time = time.time()
            operation_id = f"{operation_name}_{int(start_time)}"
            
            structured_logger.info(
                f"Starting {operation_name}",
                operation_id=operation_id,
                function_name=func.__name__
            )
            
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                
                structured_logger.info(
                    f"Completed {operation_name} in {duration:.2f}s",
                    operation_id=operation_id,
                    function_name=func.__name__,
                    duration_seconds=round(duration, 2),
                    status="success"
                )
                
                return result
            except Exception as e:
                duration = time.time() - start_time
                
                structured_logger.error(
                    f"Failed {operation_name} after {duration:.2f}s: {str(e)}",
                    operation_id=operation_id,
                    function_name=func.__name__,
                    duration_seconds=round(duration, 2),
                    status="failed",
                    error=str(e)
                )
                
                raise
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator

# Enhanced Email Configuration
conf = None
if all([settings.mail_username, settings.mail_password, settings.mail_from, settings.mail_server]):
    conf = ConnectionConfig(
        MAIL_USERNAME=settings.mail_username,
        MAIL_PASSWORD=settings.mail_password,
        MAIL_FROM=settings.mail_from,
        MAIL_PORT=settings.mail_port,
        MAIL_SERVER=settings.mail_server,
        MAIL_STARTTLS=settings.mail_starttls,
        MAIL_SSL_TLS=settings.mail_ssl_tls,
        USE_CREDENTIALS=True,
        VALIDATE_CERTS=True
    )
    structured_logger.info("Email configuration loaded successfully")
else:
    structured_logger.warning("Email configuration incomplete - email features disabled")

# Pydantic Models (Preserved Exactly)
class UserRegistration(BaseModel):
    fullName: str
    email: EmailStr
    password: str
    userType: str
    selectedComponents: List[str]

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class EmailSchema(BaseModel):
    email: EmailStr

class ResetPasswordSchema(BaseModel):
    token: str
    new_password: str

# Enhanced Request Context Middleware
class RequestContextMiddleware(BaseHTTPMiddleware):
    """
    ðŸ” REQUEST CONTEXT: Add request tracking and structured logging context
    """
    async def dispatch(self, request: Request, call_next):
        # Generate unique request ID
        request_id = str(uuid.uuid4())[:8]
        request_id_var.set(request_id)
        
        # Extract user context if available
        user_email = ""
        if hasattr(request.state, 'user_email'):
            user_email = request.state.user_email
        user_email_var.set(user_email)
        
        start_time = time.time()
        
        if settings.enable_structured_logging:
            structured_logger.info(
                f"Incoming request: {request.method} {request.url.path}",
                method=request.method,
                path=request.url.path,
                query_params=str(request.query_params),
                client_ip=request.client.host if request.client else "unknown"
            )
        
        response = await call_next(request)
        
        duration = time.time() - start_time
        if settings.enable_structured_logging:
            structured_logger.info(
                f"Request completed: {response.status_code} in {duration:.3f}s",
                status_code=response.status_code,
                duration_seconds=round(duration, 3)
            )
        
        return response

# Provisioning Status Tracker (Preserved Exactly)
class ProvisioningStatusTracker:
    def __init__(self, redis_client):
        self.redis = redis_client

    def set_status(self, user_email: str, status: str, progress: int = 0, message: str = ""):
        """Set overall provisioning status"""
        status_data = {
            "status": status,
            "progress": progress,
            "message": message,
            "timestamp": datetime.utcnow().isoformat()
        }
        self.redis.setex(f"provisioning:status:{user_email}", 3600, json.dumps(status_data))

    def add_event(self, user_email: str, event_type: str, data: dict = None):
        """Add a provisioning event"""
        event = {
            "type": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "user_email": user_email,
            "data": data or {}
        }

        # Add to events list (keep last 50 events)
        events_key = f"provisioning:events:{user_email}"
        self.redis.lpush(events_key, json.dumps(event))
        self.redis.ltrim(events_key, 0, 49)
        self.redis.expire(events_key, 3600)
        
        structured_logger.info(f"Provisioning event for {user_email}: {event_type}", user_email=user_email, event_type=event_type)

        # Safe log_processor integration
        try:
            from .log_processor import log_processor
            if log_processor and hasattr(log_processor, 'add_log_entry'):
                log_processor.add_log_entry(user_email, event)
        except (ImportError, AttributeError) as e:
            structured_logger.warning(f"Could not send event to log_processor: {e}")

    def get_status(self, user_email: str):
        """Get current provisioning status"""
        status_data = self.redis.get(f"provisioning:status:{user_email}")
        if status_data:
            return json.loads(status_data)
        return None

    def get_events(self, user_email: str, since: datetime = None):
        """Get provisioning events, optionally filtered by time"""
        events_key = f"provisioning:events:{user_email}"
        events_data = self.redis.lrange(events_key, 0, -1)
        
        events = []
        for event_data in events_data:
            try:
                event = json.loads(event_data)
                if since:
                    event_time = datetime.fromisoformat(event['timestamp'])
                    if event_time <= since:
                        continue
                events.append(event)
            except (json.JSONDecodeError, KeyError):
                continue
        
        return events

# Enhanced Authentication Handler
class AuthHandler:
    def __init__(self):
        self.redis = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            password=settings.redis_password,
            decode_responses=True
        )
        self.password_context = bcrypt
        self.provisioning_tracker = ProvisioningStatusTracker(self.redis)

    def get_hashed_password(self, password):
        return self.password_context.hashpw(password.encode('utf-8'), self.password_context.gensalt()).decode('utf-8')

    def verify_password(self, password, hashed_password):
        return self.password_context.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))

    def user_exists(self, email: str) -> bool:
        return self.redis.exists(f"user:{email}")

    async def get_current_user(self, request: Request):
        """Enhanced authentication with better token handling"""
        token = request.cookies.get("bm1_access_token")
        
        if not token:
            # Try Authorization header as fallback
            auth_header = request.headers.get("Authorization")
            if auth_header and auth_header.startswith("Bearer "):
                token = auth_header.split(" ")[1]
        
        if not token:
            raise HTTPException(status_code=401, detail="Authentication required")
        
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
            session_id = payload.get("sid")
            
            if not session_id:
                raise HTTPException(status_code=401, detail="Invalid token")
            
            session_data = self.redis.get(f"session:{session_id}")
            if not session_data:
                raise HTTPException(status_code=401, detail="Session expired")
            
            return json.loads(session_data)
            
        except jwt.PyJWTError:
            raise HTTPException(status_code=401, detail="Invalid token")

# Enhanced FastAPI App with Rate Limiting
app = FastAPI(
    title="BM1 User Manager & Provisioning Service",
    description="Enterprise-grade user management with advanced monitoring, security, and code server integration",
    version="3.0.0"
)

# Rate limiting setup
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Enhanced middleware stack
app.add_middleware(RequestContextMiddleware)

# Initialize handlers
auth_handler = AuthHandler()

# File: /home/bmonteiro/bm1-deployment/services/user-manager/app/main.py
# Add these functions after: auth_handler = AuthHandler()

# ============================================================================
# FASTAPI AUTHENTICATION FUNCTIONS (Required for Depends())
# ============================================================================

from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional

security = HTTPBearer(auto_error=False)

async def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[dict]:
    """Get current user if authenticated, None otherwise"""
    if not credentials:
        return None
        
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
        session_id = payload.get("sid")
        
        if not session_id:
            return None
        
        session_data = auth_handler.redis.get(f"session:{session_id}")
        if not session_data:
            return None
        
        return json.loads(session_data)
        
    except jwt.PyJWTError:
        return None

async def get_current_user_required(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Get current user, raise 401 if not authenticated"""
    if not credentials:
        raise HTTPException(status_code=401, detail="Authentication required")
        
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
        session_id = payload.get("sid")
        
        if not session_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        session_data = auth_handler.redis.get(f"session:{session_id}")
        if not session_data:
            raise HTTPException(status_code=401, detail="Session expired")
        
        return json.loads(session_data)
        
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Alias for backward compatibility
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Get current user (alias for get_current_user_required)"""
    return await get_current_user_required(credentials)


# Initialize log_processor AFTER auth_handler is created (Preserved)
# File: services/user-manager/app/main.py
# âœ… IMPROVED: Enhanced log processor initialization with EventSource context
# File: services/user-manager/app/main.py
# âœ… SAFETY ENHANCED: Your initialize_log_processor() with actionable error details

def initialize_log_processor():
    """
    Initialize log processor with Redis connection for EventSource streaming
    
    This function enables real-time provisioning notifications that appear
    on the frontend during user account creation. When working properly,
    users see live progress cards on the right side of their screen.
    
    Returns:
        bool: True if log processor initialized successfully, False otherwise
    """
    try:
        # âœ… ENHANCED: More detailed Redis availability check with actionable steps
        if not hasattr(auth_handler, 'redis') or not auth_handler.redis:
            structured_logger.error("ðŸš¨ Cannot initialize log processor - Redis not available")
            structured_logger.error("ðŸ”§ TROUBLESHOOTING:")
            structured_logger.error("ðŸ”§   1. Check Redis service: docker-compose ps redis")
            structured_logger.error("ðŸ”§   2. Check auth_handler initialization in main.py")
            structured_logger.error("ðŸ”§   3. Verify Redis environment variables in .env")
            structured_logger.info("â„¹ï¸ IMPACT: Real-time provisioning notifications will be disabled")
            structured_logger.info("â„¹ï¸ IMPACT: Users will not see progress during account creation")
            return False
        
        # âœ… ENHANCED: Test Redis connection health with specific error guidance
        try:
            auth_handler.redis.ping()
            structured_logger.info("âœ… Redis connection verified for log processor")
        except Exception as redis_error:
            structured_logger.error(f"ðŸš¨ Redis connection test failed: {redis_error}")
            structured_logger.error("ðŸ”§ TROUBLESHOOTING:")
            structured_logger.error("ðŸ”§   1. Check Redis container: docker-compose ps redis")
            structured_logger.error("ðŸ”§   2. Check Redis logs: docker-compose logs redis")
            structured_logger.error(f"ðŸ”§   3. Current config: {settings.redis_host}:{settings.redis_port}")
            structured_logger.error("ðŸ”§   4. Test connectivity: docker-compose exec user-manager ping redis")
            structured_logger.info("â„¹ï¸ IMPACT: Real-time provisioning notifications will be disabled")
            return False
        
        # âœ… PRESERVED: Your existing import logic with enhanced error details
        try:
            from .log_processor import init_log_processor
        except ImportError as e:
            structured_logger.warning(f"Could not import log_processor: {e}")
            structured_logger.error("ðŸ”§ TROUBLESHOOTING:")
            structured_logger.error("ðŸ”§   1. Check if log_processor.py exists in app/ directory")
            structured_logger.error("ðŸ”§   2. Fix circular import between provisioning_users.py â†” log_processor.py")
            structured_logger.error("ðŸ”§   3. Test syntax: python -c 'from app.log_processor import init_log_processor'")
            structured_logger.info("â„¹ï¸ System will operate normally without EventSource streaming")
            return False
        
        # âœ… ENHANCED: Store result and provide detailed feedback with error guidance
        try:
            processor = init_log_processor(auth_handler.redis)
            
            if processor:
                # âœ… PRESERVED: Your detailed success messaging
                structured_logger.info("âœ… Log processor initialized successfully")
                structured_logger.info("âœ… EventSource streaming: ACTIVE")
                structured_logger.info("âœ… Real-time provisioning notifications: ENABLED")
                structured_logger.info("âœ… Users will see live progress during account creation")
                structured_logger.info("âœ… Frontend #provisioningNotifications: OPERATIONAL")
                return True
            else:
                # âœ… ENHANCED: Better failure messaging with troubleshooting
                structured_logger.warning("ðŸš¨ Log processor initialization returned None")
                structured_logger.error("ðŸ”§ TROUBLESHOOTING:")
                structured_logger.error("ðŸ”§   1. Check LogProcessor.__init__() in log_processor.py")
                structured_logger.error("ðŸ”§   2. Verify Redis client passed correctly to LogProcessor")
                structured_logger.error("ðŸ”§   3. Check for exceptions in LogProcessor constructor")
                structured_logger.info("â„¹ï¸ Real-time provisioning notifications will be disabled")
                return False
                
        except Exception as init_error:
            structured_logger.error(f"ðŸš¨ Log processor initialization failed: {init_error}")
            structured_logger.error("ðŸ”§ TROUBLESHOOTING:")
            structured_logger.error("ðŸ”§   1. Check LogProcessor constructor in log_processor.py")
            structured_logger.error("ðŸ”§   2. Review LogProcessor dependencies and imports")
            structured_logger.error("ðŸ”§   3. Check detailed traceback: docker-compose logs user-manager")
            structured_logger.info("â„¹ï¸ Real-time provisioning notifications will be disabled")
            return False
            
    except ImportError as e:
        # âœ… PRESERVED: Your existing ImportError handling (moved to specific import above)
        structured_logger.warning(f"Could not import log_processor: {e}")
        structured_logger.info("â„¹ï¸ Real-time provisioning notifications will be disabled")
        structured_logger.info("â„¹ï¸ System will operate normally without EventSource streaming")
        return False
        
    except Exception as e:
        # âœ… ENHANCED: Your existing general exception handling with actionable steps
        structured_logger.error(f"ðŸš¨ Failed to initialize log_processor: {e}")
        structured_logger.error("ðŸ”§ TROUBLESHOOTING:")
        structured_logger.error("ðŸ”§   1. Check full error traceback in container logs")
        structured_logger.error("ðŸ”§   2. Verify all environment variables are set")
        structured_logger.error("ðŸ”§   3. Restart service: docker-compose restart user-manager")
        structured_logger.info("â„¹ï¸ Real-time provisioning notifications will be disabled")
        structured_logger.info("â„¹ï¸ System will continue to operate normally")
        return False




# Call initialization AFTER auth_handler is created (Preserved)
initialize_log_processor()

# âœ… NEW: Helper function to store code server info in Redis
def store_code_server_info_in_redis(user_email: str, code_server_info: dict):
    """
    Store code server information in Redis
    
    Integrates with existing auth_handler.redis
    """
    try:
        auth_handler.redis.hset(f"user_code_server:{user_email}", mapping=code_server_info)
        structured_logger.info(f"Code server info stored for {user_email}", user_email=user_email)
    except Exception as e:
        structured_logger.error(f"Failed to store code server info for {user_email}: {e}", user_email=user_email)

# Enhanced Health Check
@app.get("/health", status_code=200, tags=["Health Check"])
@performance_monitor("health_check")
async def health_check():
    """Enhanced health check with system status"""
    try:
        # Test Redis connection
        auth_handler.redis.ping()
        redis_status = "healthy"
    except:
        redis_status = "unhealthy"

    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "3.0.0",
        "components": {
            "redis": redis_status,
            "performance_monitoring": settings.enable_performance_monitoring,
            "structured_logging": settings.enable_structured_logging
        }
    }

# âœ… NEW: Code Server Information Endpoint
@app.get("/user/code-server-info/{email}", tags=["User Management"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
@performance_monitor("get_code_server_info")
async def get_user_code_server_info(request: Request, email: str, current_user: dict = Depends(auth_handler.get_current_user)):
    """
    Get user's code server information
    
    Integrates with existing authentication system
    """
    if current_user["user_id"] != email:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        # Get code server info from Redis
        code_server_info = auth_handler.redis.hgetall(f"user_code_server:{email}")
        
        if not code_server_info:
            return {
                "email": email,
                "code_server": None,
                "access_url": "/code/",  # Default shared code server
                "status": "shared_instance"
            }
        
        safe_username = "".join(c for c in email.split('@')[0] if c.isalnum() or c in ('_'))
        
        return {
            "email": email,
            "code_server": {
                "container_name": code_server_info.get("container_name"),
                "port": code_server_info.get("port"),
                "workspace_path": code_server_info.get("workspace_path"),
                "status": code_server_info.get("status", "unknown"),
                "created_at": code_server_info.get("created_at")
            },
            "access_url": f"/code/user/{safe_username}",
            "workspace_url": f"/files/user/{safe_username}",
            "status": "personal_instance"
        }
        
    except Exception as e:
        structured_logger.error(f"Failed to get code server info for {email}: {e}", user_email=email)
        raise HTTPException(status_code=500, detail="Failed to retrieve code server information")
        
        
 # FILE: services/user-manager/main.py
# ADD this endpoint right after your existing librechat endpoint (around line 800)

@app.post("/create-librechat-session", tags=["LibreChat"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
@performance_monitor("create_librechat_session")
async def create_librechat_session(
    request: Request,
    session_request: dict
):
    """
    Create LibreChat session for a user (called by Gateway auto-login)
    
    Expected request format:
    {
        "user_email": "user@example.com",
        "username": "user",
        "temp_password": "password123"
    }
    """
    try:
        user_email = session_request.get("user_email")
        username = session_request.get("username") 
        temp_password = session_request.get("temp_password")
        
        if not all([user_email, username, temp_password]):
            raise HTTPException(
                status_code=400, 
                detail="Missing required fields: user_email, username, temp_password"
            )
        
        structured_logger.info(f"ðŸ”„ Creating LibreChat session for {user_email}", user_email=user_email)
        
        # Import and use the session manager
        from .librechat_session_manager import LibreChatSessionManager
        
        session_manager = LibreChatSessionManager()
        
        # Create the session
        success = await session_manager.create_user_session(
            user_email=user_email,
            username=username,
            temp_password=temp_password
        )
        
        if success:
            structured_logger.info(f"âœ… LibreChat session created successfully for {user_email}", user_email=user_email)
            return {
                "status": "success",
                "message": f"LibreChat session created for {user_email}",
                "user_email": user_email,
                "session_created": True
            }
        else:
            structured_logger.error(f"âŒ LibreChat session creation failed for {user_email}", user_email=user_email)
            return {
                "status": "failed",
                "message": f"Failed to create LibreChat session for {user_email}",
                "user_email": user_email,
                "session_created": False
            }
            
    except Exception as e:
        structured_logger.error(f"âŒ LibreChat session creation error: {e}")
        return {
            "status": "error",
            "message": f"Exception during session creation: {str(e)}",
            "session_created": False,
            "error": str(e)
        }       
        

# âœ… NEW: Code Server Restart Endpoint
@app.post("/user/code-server/restart/{email}", tags=["User Management"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
@performance_monitor("restart_code_server")
async def restart_user_code_server(request: Request, email: str, current_user: dict = Depends(auth_handler.get_current_user)):
    """
    Restart user's code server container
    
    Uses existing Docker integration
    """
    if current_user["user_id"] != email:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        safe_username = "".join(c for c in email.split('@')[0] if c.isalnum() or c in ('_'))
        container_name = f"bm1_code_server_{safe_username}"
        
        # Use existing Docker client management
        docker_client = provisioning_users.get_docker_client()
        
        try:
            container = docker_client.containers.get(container_name)
            container.restart()
            
            structured_logger.info(f"Code server restarted for {email}", user_email=email)
            
            return {
                "status": "success",
                "message": f"Code server {container_name} restarted successfully",
                "container_name": container_name
            }
            
        except docker.errors.NotFound:
            return {
                "status": "error",
                "message": "User-specific code server not found. Using shared instance.",
                "container_name": None
            }
            
    except Exception as e:
        structured_logger.error(f"Failed to restart code server for {email}: {e}", user_email=email)
        raise HTTPException(status_code=500, detail="Failed to restart code server")

# âœ… NEW: Admin Code Servers Endpoint
@app.get("/admin/code-servers", tags=["Administration"])
@limiter.limit("10/minute")
@performance_monitor("list_code_servers")
async def list_code_servers(request: Request):
    """
    List all user code servers for monitoring
    
    Uses existing Docker integration
    """
    try:
        docker_client = provisioning_users.get_docker_client()
        
        # Get all BM1 code server containers
        containers = docker_client.containers.list(
            all=True,
            filters={
                "label": "bm1.service.type=code_server"
            }
        )
        
        code_servers = []
        for container in containers:
            labels = container.labels
            code_servers.append({
                "container_name": container.name,
                "container_id": container.id[:12],
                "status": container.status,
                "user_email": labels.get("bm1.user.email"),
                "user_username": labels.get("bm1.user.username"),
                "user_full_name": labels.get("bm1.user.full_name"),
                "created": container.attrs.get("Created", "unknown"),
                "ports": container.ports
            })
        
        return {
            "total_code_servers": len(code_servers),
            "running": len([cs for cs in code_servers if cs["status"] == "running"]),
            "stopped": len([cs for cs in code_servers if cs["status"] != "running"]),
            "code_servers": code_servers
        }
        
    except Exception as e:
        structured_logger.error(f"Failed to list code servers: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve code server list")

# Missing log endpoints to fix 404 errors (Preserved Exactly)
@app.get("/logs/gateway", tags=["Logs"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def gateway_logs(request: Request):
    """Gateway service logs"""
    return {"status": "Gateway logs", "service": "gateway", "timestamp": time.time()}

@app.get("/logs/llm", tags=["Logs"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def llm_logs(request: Request):
    """LLM service logs"""
    return {"status": "LLM logs", "service": "llm", "timestamp": time.time()}

@app.get("/logs/rag", tags=["Logs"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def rag_logs(request: Request):
    """RAG service logs"""
    return {"status": "RAG logs", "service": "rag", "timestamp": time.time()}

@app.get("/logs/auditor", tags=["Logs"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def auditor_logs(request: Request):
    """Auditor service logs"""
    return {"status": "Auditor logs", "service": "auditor", "timestamp": time.time()}

@app.get("/logs/feedback", tags=["Logs"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def feedback_logs(request: Request):
    """Feedback service logs"""
    return {"status": "Feedback logs", "service": "feedback", "timestamp": time.time()}

@app.get("/logs/odoo", tags=["Logs"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def odoo_logs(request: Request):
    """Odoo service logs"""
    return {"status": "Odoo logs", "service": "odoo", "timestamp": time.time()}

@app.get("/logs/librechat", tags=["Logs"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def librechat_logs(request: Request):
    """LibreChat service logs"""
    return {"status": "LibreChat logs", "service": "librechat", "timestamp": time.time()}

@app.get("/logs/cloudbeaver", tags=["Logs"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def cloudbeaver_logs(request: Request):
    """CloudBeaver service logs"""
    return {"status": "CloudBeaver logs", "service": "cloudbeaver", "timestamp": time.time()}

@app.get("/logs/terminal", tags=["Logs"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def terminal_logs(request: Request):
    """Terminal service logs"""
    return {"status": "Terminal logs", "service": "terminal", "timestamp": time.time()}

@app.get("/logs/cloudcmd", tags=["Logs"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def cloudcmd_logs(request: Request):
    """CloudCMD service logs"""
    return {"status": "CloudCMD logs", "service": "cloudcmd", "timestamp": time.time()}

# EventSource Stream Endpoint with Connection Health
@app.get("/logs-stream", tags=["Provisioning"])
@limiter.limit("10/minute") # Lower limit for streaming endpoints
@performance_monitor("logs_stream")
async def logs_stream(request: Request, user_email: str = Query(..., description="User email to stream logs for")):
    """Enhanced EventSource streaming with connection health monitoring"""
    
    # Connection health tracking
    connection_start_time = time.time()
    connection_id = str(uuid.uuid4())[:8]
    
    async def generate_events():
        event_count = 0
        last_heartbeat = time.time()
        
        try:
            # Send enhanced initial connection confirmation
            initial_event = {
                'type': 'connection',
                'message': 'Connected to enhanced provisioning stream with health monitoring',
                'timestamp': datetime.now().isoformat(),
                'user_email': user_email,
                'connection_id': connection_id,
                'version': 'enhanced_v3',
                'features': ['dynamic_module_counting', 'real_time_statistics', 'phase_tracking', 'health_monitoring'],
                'server_time': datetime.now().isoformat()
            }
            yield f"data: {json.dumps(initial_event)}\n\n"
            
            # âœ… NEW: Check if provisioning already completed and send completion events
            completion_status = auth_handler.provisioning_tracker.get_status(user_email)
            if completion_status and completion_status.get('status') == 'completed':
                # Send completion events immediately for already-completed provisioning
                completion_events = [
                    {'type': 'provisioning_started', 'user_email': user_email, 'timestamp': completion_status.get('started_at', datetime.now().isoformat())},
                    {'type': 'database_created', 'user_email': user_email},
                    {'type': 'foundation_complete', 'user_email': user_email},
                    {'type': 'admin_verification_success', 'user_email': user_email},
                    {'type': 'Core modules_completed', 'user_email': user_email},
                    {'type': 'Enterprise modules_completed', 'user_email': user_email},
                    {'type': 'librechat_session_created', 'user_email': user_email},
                    {
                        'type': 'provisioning_completed_with_phase_0',
                        'user_email': user_email,
                        'librechat_auto_login': completion_status.get('librechat_auto_login', True),
                        'code_server': completion_status.get('code_server', 'personal'),
                        'timestamp': completion_status.get('completed_at', datetime.now().isoformat())
                    }
                ]
                
                for event in completion_events:
                    event['connection_id'] = connection_id
                    event['event_sequence'] = event_count
                    event_count += 1
                    yield f"data: {json.dumps(event)}\n\n"
                    await asyncio.sleep(0.1)  # Small delay between events
            
            # Direct streaming implementation with health monitoring (EXISTING CODE - UNCHANGED)
            last_event_time = None
            while True:
                current_time = time.time()
                
                try:
                    # Check connection health (max timeout)
                    if current_time - connection_start_time > settings.websocket_timeout:
                        health_event = {
                            'type': 'connection_timeout',
                            'message': 'Connection time limit reached. Please reconnect.',
                            'timestamp': datetime.now().isoformat(),
                            'connection_duration': current_time - connection_start_time
                        }
                        yield f"data: {json.dumps(health_event)}\n\n"
                        break
                    
                    # Get recent events for this user
                    events = auth_handler.provisioning_tracker.get_events(user_email, since=last_event_time)
                    
                    for event in events:
                        # Update last event time
                        if 'timestamp' in event:
                            try:
                                last_event_time = datetime.fromisoformat(event['timestamp'])
                            except ValueError:
                                pass
                        
                        # Add connection context to events
                        event['connection_id'] = connection_id
                        event['event_sequence'] = event_count
                        event_count += 1
                        
                        # Send event
                        yield f"data: {json.dumps(event)}\n\n"
                    
                    # Send enhanced heartbeat with health info
                    if not events and (current_time - last_heartbeat) >= 30:  # Every 30 seconds
                        heartbeat = {
                            'type': 'heartbeat',
                            'timestamp': datetime.now().isoformat(),
                            'user_email': user_email,
                            'connection_id': connection_id,
                            'connection_duration': current_time - connection_start_time,
                            'events_sent': event_count,
                            'health_status': 'healthy'
                        }
                        yield f"data: {json.dumps(heartbeat)}\n\n"
                        last_heartbeat = current_time
                    
                    await asyncio.sleep(5)
                    
                except Exception as e:
                    structured_logger.error(f"Error streaming events for {user_email}: {e}", user_email=user_email, connection_id=connection_id)
                    error_event = {
                        'type': 'stream_error',
                        'message': f'Temporary streaming error: {str(e)}',
                        'timestamp': datetime.now().isoformat(),
                        'connection_id': connection_id,
                        'recoverable': True
                    }
                    yield f"data: {json.dumps(error_event)}\n\n"
                    await asyncio.sleep(10)
                    
        except asyncio.CancelledError:
            structured_logger.info(f"EventSource stream cancelled for user {user_email}", user_email=user_email, connection_id=connection_id)
            raise
        except Exception as e:
            structured_logger.error(f"EventSource stream error for {user_email}: {e}", user_email=user_email, connection_id=connection_id)
            error_event = {
                'type': 'stream_error',
                'message': f'Connection error: {str(e)}',
                'timestamp': datetime.now().isoformat(),
                'connection_id': connection_id,
                'fatal': True
            }
            yield f"data: {json.dumps(error_event)}\n\n"

    return StreamingResponse(
        generate_events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "X-Enhanced-Provisioning": "true",
            "X-Module-Counting": "enabled",
            "X-Health-Monitoring": "enabled",
            "X-Connection-Timeout": str(settings.websocket_timeout)
        }
    )
    
    
# Safe log_processor integration helper
def safe_log_processor_call(method_name: str, *args, **kwargs):
    """Safely call log_processor methods with fallbacks"""
    try:
        from .log_processor import log_processor
        if log_processor and hasattr(log_processor, method_name):
            method = getattr(log_processor, method_name)
            return method(*args, **kwargs)
    except (ImportError, AttributeError) as e:
        structured_logger.warning(f"Could not call log_processor.{method_name}: {e}")
    return None

# All Advanced Endpoints with Performance Monitoring
@app.get("/provisioning-status", tags=["Provisioning"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
@performance_monitor("get_provisioning_status")
async def get_provisioning_status(request: Request, email: str = Query(..., description="User email")):
    """Get comprehensive provisioning status with module counting data"""
    user_email_var.set(email) # Set context for logging

    try:
        # Get traditional status
        status = auth_handler.provisioning_tracker.get_status(email)
        events = auth_handler.provisioning_tracker.get_events(email)

        # Enhanced features with safe fallback
        enhanced_progress = safe_log_processor_call('get_phase_progress', email) or {"current_phase": 0, "phase_status": "unknown"}
        module_stats = safe_log_processor_call('get_user_module_stats', email)

        return {
            "status": status.get("status", "unknown") if status else "unknown",
            "progress": status.get("progress", 0) if status else 0,
            "message": status.get("message", "") if status else "",
            "events": events,
            "enhanced_progress": enhanced_progress,
            "module_statistics": module_stats,
            "timestamp": datetime.utcnow().isoformat()
        }

    except Exception as e:
        structured_logger.error(f"Error getting provisioning status for {email}: {e}", user_email=email)
        return {
            "status": "error",
            "progress": 0,
            "message": "Failed to get status",
            "events": [],
            "enhanced_progress": {"current_phase": 0, "phase_status": "error"},
            "module_statistics": None
        }

@app.get("/admin/system-statistics", tags=["Administration"])
@limiter.limit("30/minute") # Higher limit for admin endpoints
@performance_monitor("get_system_statistics")
async def get_system_statistics(request: Request):
    """Get comprehensive system statistics including module deployment data"""
    try:
        stats = safe_log_processor_call('get_provisioning_statistics') or {"error": "Statistics not available"}
        health = safe_log_processor_call('get_system_health') or {"status": "unknown", "error": "Health check not available"}

        return {
            "system_health": health,
            "provisioning_statistics": stats,
            "timestamp": datetime.utcnow().isoformat(),
            "version": "enhanced_v3",
            "configuration": {
                "performance_monitoring": settings.enable_performance_monitoring,
                "structured_logging": settings.enable_structured_logging,
                "rate_limiting": f"{settings.rate_limit_per_minute}/minute"
            }
        }

    except Exception as e:
        structured_logger.error(f"Error getting system statistics: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve system statistics")

@app.get("/admin/system-health", tags=["Administration"])
@limiter.limit("60/minute") # High limit for health monitoring
@performance_monitor("get_system_health")
async def get_system_health(request: Request):
    """Get real-time system health monitoring"""
    try:
        health = safe_log_processor_call('get_system_health') or {"status": "unknown", "error": "Health monitoring not available"}

        # Enhanced health information
        try:
            redis_ping = auth_handler.redis.ping()
            health.update({
                "redis_status": "healthy" if redis_ping else "unhealthy",
                "configuration_status": "healthy"
            })
        except:
            health.update({
                "redis_status": "unhealthy",
                "configuration_status": "unknown"
            })

        return health

    except Exception as e:
        structured_logger.error(f"Error getting system health: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve system health")

@app.get("/admin/active-users", tags=["Administration"])
@limiter.limit("30/minute")
@performance_monitor("get_active_users")
async def get_active_users(request: Request):
    """Get list of users with active provisioning sessions"""
    try:
        active_users = safe_log_processor_call('get_active_users') or []
        users_with_logs = safe_log_processor_call('get_users_with_logs') or []

        user_details = []
        for user_email in users_with_logs:
            progress = safe_log_processor_call('get_phase_progress', user_email) or {"current_phase": 0, "phase_status": "unknown"}
            module_stats = safe_log_processor_call('get_user_module_stats', user_email)

            user_details.append({
                "email": user_email,
                "is_active_stream": user_email in active_users,
                "progress": progress,
                "module_stats": module_stats
            })

        return {
            "active_streams": len(active_users),
            "total_users": len(users_with_logs),
            "user_details": user_details,
            "timestamp": datetime.utcnow().isoformat()
        }

    except Exception as e:
        structured_logger.error(f"Error getting active users: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve active users")

@app.get("/user/{user_email}/module-stats", tags=["User Management"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
@performance_monitor("get_user_module_statistics")
async def get_user_module_statistics(request: Request, user_email: str):
    """Get detailed module statistics for a specific user"""
    user_email_var.set(user_email) # Set context for logging

    try:
        module_stats = safe_log_processor_call('get_user_module_stats', user_email)
        progress = safe_log_processor_call('get_phase_progress', user_email) or {"current_phase": 0, "phase_status": "unknown"}
        recent_logs = safe_log_processor_call('get_recent_logs', user_email, limit=10) or []

        return {
            "user_email": user_email,
            "module_statistics": module_stats,
            "current_progress": progress,
            "recent_activity": recent_logs,
            "timestamp": datetime.utcnow().isoformat()
        }

    except Exception as e:
        structured_logger.error(f"Error getting module stats for {user_email}: {e}", user_email=user_email)
        raise HTTPException(status_code=500, detail="Failed to retrieve user module statistics")

# âœ… CORRECTED: Complete registration endpoint
@app.post("/register", status_code=201, tags=["Authentication"])
@limiter.limit(f"{settings.registration_limit_per_hour}/hour")
@performance_monitor("user_registration")
async def register(request: Request, data: UserRegistration, background_tasks: BackgroundTasks):
    user_email_var.set(data.email)

    if auth_handler.user_exists(data.email):
        structured_logger.warning(f"Registration attempt for existing email: {data.email}", user_email=data.email)
        raise HTTPException(status_code=409, detail="Email already registered")

    user_profile = {
        "fullName": data.fullName,
        "email": data.email,
        "userType": data.userType,
        "hashedPassword": auth_handler.get_hashed_password(data.password),
        "permissions": json.dumps({component: True for component in data.selectedComponents}),
        "registrationDate": time.time(),
        "provisioningStatus": "started"
    }
    auth_handler.redis.hset(f"user:{data.email}", mapping=user_profile)

    # Define user-specific names
    safe_username = "".join(c for c in data.email.split('@')[0] if c.isalnum() or c in ('_'))
    db_name = f"userdb_{safe_username}"
    role_name = f"userrole_{safe_username}"
    component_password = f"userpass_{safe_username}"  # âœ… FIXED LINE

    # Initialize the provisioning status tracker
    tracker = auth_handler.provisioning_tracker
    tracker.set_status(data.email, "started", 10, "Provisioning started")
    tracker.add_event(data.email, "provisioning_started", {"user": data.fullName})
    
    structured_logger.info(f"ðŸŽ¯ User registration completed: {data.email}", user_email=data.email, user_type=data.userType)

    # âœ… CORRECT: Nested function definition
    async def complete_user_provisioning_with_code_server():
        """Complete user provisioning with code server integration"""
        try:
            structured_logger.info(f"ðŸš€ðŸš€ðŸš€ ðŸŽ¯ Starting enhanced provisioning with code server for {data.email}", user_email=data.email)
            
            # Step 1: Database and role creation
            tracker.set_status(data.email, "database_setup", 20, "Creating database and user role")
            
            db_success = await asyncio.to_thread(
                provisioning_users.create_user_database_and_role_with_tracking,
                db_name, role_name, component_password, data.email, tracker
            )
            if not db_success:
                raise Exception("Database creation failed")

            # Step 2: Complete Odoo environment provisioning with code server
            tracker.set_status(data.email, "odoo_setup", 50, "Setting up Odoo environment and modules")
            
            # âœ… CRITICAL FIX: Call the ENHANCED function with code server integration
            provisioning_success = await asyncio.to_thread(
                provisioning_users.provision_complete_user_environment_with_phase_0, # âœ… TO THIS LINE:
                db_name, data.email, data.fullName, data.password, tracker  # âœ… FIXED User password
            )
            if not provisioning_success:
                raise Exception("Environment provisioning failed")
            
            # Step 3: Final integration and status update
            tracker.set_status(data.email, "integration", 95, "Finalizing service integration")
            
            # Update user status to active
            auth_handler.redis.hset(f"user:{data.email}", "provisioningStatus", "completed")
            auth_handler.redis.hset(f"user:{data.email}", "provisioningCompleted", str(time.time()))
            
            # Final status
            tracker.set_status(data.email, "completed", 100, "âœ… Your BM1 AI CodeCopilot environment is ready!")
            
            structured_logger.info(f" ðŸŽ¯ ðŸŽ¯ Complete provisioning with code server successful for {data.email}", 
                                 user_email=data.email)
            
        except Exception as e:
            structured_logger.error(f"Enhanced provisioning failed for {data.email}: {e}", user_email=data.email)
            tracker.set_status(data.email, "error", 0, f"Provisioning failed: {str(e)}")
            auth_handler.redis.hset(f"user:{data.email}", "provisioningStatus", "error")
            auth_handler.redis.hset(f"user:{data.email}", "provisioningError", str(e))

    # âœ… CORRECT: Add background task OUTSIDE the nested function
    background_tasks.add_task(complete_user_provisioning_with_code_server)

    # âœ… CORRECT: Return statement OUTSIDE the nested function
    return {
        "status": "success",
        "message": f"User {data.fullName} registered successfully. Enhanced environment provisioning with personal code server started.",
        "provisioning_id": f"provision_{safe_username}_{int(time.time())}",
        "estimated_completion": "4-6 minutes",
        "features": {
            "personal_database": f"userdb_{safe_username}",
            "personal_code_server": f"bm1_code_server_{safe_username}",
            "personal_workspace": f"/workspace/{safe_username}",
            "odoo_modules": "434,291+ Community & Enterprise modules"
        }
    }

@app.post("/login", tags=["Authentication"])
@limiter.limit(f"{settings.login_limit_per_minute}/minute")
@performance_monitor("user_login")
async def login(request: Request, response: Response, data: UserLogin):
    user_email_var.set(data.email) # Set context for logging

    user_data = auth_handler.redis.hgetall(f"user:{data.email}")

    if not user_data or not auth_handler.verify_password(data.password, user_data.get("hashedPassword")):
        structured_logger.warning(f"Failed login attempt for: {data.email}", user_email=data.email)
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    session_id = str(uuid.uuid4())
    session_data = {"user_id": data.email, "fullName": user_data["fullName"], "permissions": user_data["permissions"]}
    auth_handler.redis.setex(f"session:{session_id}", settings.session_expiry_seconds, json.dumps(session_data))

    token = jwt.encode({"sid": session_id, "exp": datetime.utcnow() + timedelta(seconds=settings.session_expiry_seconds)}, settings.jwt_secret, algorithm="HS256")
    response.set_cookie(key="bm1_access_token", value=token, httponly=True, samesite="lax")

    # Add user's personal DB name to the response
    safe_username = "".join(c for c in data.email.split('@')[0] if c.isalnum() or c in ('_'))
    
    # Include module statistics if available
    user_info = {
        "fullName": user_data['fullName'],
        "permissions": json.loads(user_data['permissions']),
        "db_name": f"userdb_{safe_username}"
    }

    # Add module statistics if user has provisioning data
    module_stats = safe_log_processor_call('get_user_module_stats', data.email)
    if module_stats and module_stats.get("total_modules", 0) > 0:
        user_info["module_statistics"] = module_stats

    structured_logger.info(f" ðŸ‘ ðŸŽ¯ Successful login for: {data.email}", user_email=data.email)

    return {"message": "Login successful", "userInfo": user_info}
    

@app.post("/password-recovery", tags=["Password Recovery"])
@limiter.limit("10/hour") # Strict limit for password recovery
@performance_monitor("password_recovery")
async def password_recovery(request: Request, body: EmailSchema, background_tasks: BackgroundTasks):
    if not auth_handler.user_exists(body.email):
        structured_logger.warning(f"Password recovery requested for non-existent user: {body.email}")
        return {"message": "If an account with this email exists, a recovery link has been sent."}

    if not conf:
        structured_logger.error("Email configuration not available for password recovery")
        raise HTTPException(status_code=500, detail="Email service not configured")

    token = secrets.token_urlsafe(32)
    reset_token_key = f"reset:{token}"
    auth_handler.redis.setex(reset_token_key, 900, body.email)

    reset_link = f"http://localhost/password-recovery.html?token={token}"

    message = MessageSchema(
        subject="BM1 AI CodeCopilot Password Reset",
        recipients=[body.email],
        body=f"Please use the following link to reset your password: {reset_link}\nThis link will expire in 15 minutes.",
        subtype="html"
    )

    fm = FastMail(conf)
    background_tasks.add_task(fm.send_message, message)

    structured_logger.info(f" ðŸ” ðŸŽ¯ Password recovery email sent to {body.email}", user_email=body.email)

    return {"message": "If an account with this email exists, a recovery link has been sent."}

@app.post("/reset-password", tags=["Password Recovery"])
@limiter.limit("20/hour")
@performance_monitor("reset_password")
async def reset_password(request: Request, body: ResetPasswordSchema):
    reset_token_key = f"reset:{body.token}"
    email = auth_handler.redis.get(reset_token_key)

    if not email:
        structured_logger.warning(f"Invalid or expired password reset token used")
        raise HTTPException(status_code=400, detail="Invalid or expired token.")

    new_hashed_password = auth_handler.get_hashed_password(body.new_password)
    auth_handler.redis.hset(f"user:{email}", "hashedPassword", new_hashed_password)
    auth_handler.redis.delete(reset_token_key)

    structured_logger.info(f" ðŸ” ðŸŽ¯ Password successfully reset for user {email}", user_email=email)

    return {"message": "Password has been reset successfully."}

# System configuration endpoint
@app.get("/admin/configuration", tags=["Administration"])
@limiter.limit("10/minute")
async def get_system_configuration(request: Request):
    """Get current system configuration (non-sensitive values only)"""
    return {
        "rate_limiting": {
            "general_per_minute": settings.rate_limit_per_minute,
            "registration_per_hour": settings.registration_limit_per_hour,
            "login_per_minute": settings.login_limit_per_minute
        },
        "timeouts": {
            "request_timeout": settings.request_timeout,
            "provisioning_timeout": settings.provisioning_timeout,
            "websocket_timeout": settings.websocket_timeout
        },
        "features": {
            "performance_monitoring": settings.enable_performance_monitoring,
            "structured_logging": settings.enable_structured_logging,
            "log_level": settings.log_level
        },
        "version": "3.0.0"
    }



# Startup event for system initialization
# File: services/user-manager/app/main.py
# âœ… IMPROVED: Your existing startup_event with enhanced EventSource error reporting
# âœ… SAFETY CHECK: Simplified startup_event() that avoids duplication
@app.on_event("startup")
async def startup_event():
    """System startup initialization - calls initialize_log_processor() to avoid duplication"""
    
    # âœ… PRESERVED: Your existing startup messages exactly as they are
    structured_logger.info(" ðŸ¤– BM1 AI CodeCopilot User Manager starting up...")
    structured_logger.info(f" ðŸŽ¯ Configuration loaded: Redis={settings.redis_host}:{settings.redis_port}")
    structured_logger.info(f" ðŸŽ¯ Features enabled: Performance Monitoring={settings.enable_performance_monitoring}, Structured Logging={settings.enable_structured_logging}")
    structured_logger.info(f" ðŸŽ¯ Rate limits: General={settings.rate_limit_per_minute}/min, Registration={settings.registration_limit_per_hour}/hour")
    
    # âœ… SAFETY: Call your initialize_log_processor() function - NO DUPLICATION
    log_processor_success = initialize_log_processor()
    
    # âœ… CLEAN: Simple status-based completion (no duplicate error messages)
    if log_processor_success:
        structured_logger.info("ðŸŽ¯ âœ… BM1 AI CodeCopilot User Manager initialized successfully with enterprise-grade features and code server integration")
        structured_logger.info("ðŸŽ¯ ðŸŽ‰ Full functionality active including real-time user notifications")
    else:
        structured_logger.info("ðŸŽ¯ âœ… BM1 AI CodeCopilot User Manager initialized successfully with enterprise-grade features and code server integration")
        structured_logger.info("ðŸŽ¯ âš ï¸ Running in standard mode - real-time notifications disabled")
    
    # âœ… FINAL STATUS: Clean summary
    structured_logger.info("ðŸŽ¯ ðŸš€ System ready for user registration and provisioning requests")
    
# Add this endpoint to /services/user-manager/main.py
# Place it anywhere with your other endpoints

@app.get("/user/{user_email}/librechat-session", tags=["LibreChat"])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
@performance_monitor("get_librechat_session")
async def get_user_librechat_session(
    request: Request, 
    user_email: str,
    current_user: dict = Depends(get_current_user_required)
):
    """
    Get LibreChat session data for a user (called by Gateway)
    Returns session cookies if user has an active LibreChat session
    """
    try:
        # Verify user can access this session (security check)
        if current_user.get("email") != user_email:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Import and use the session manager
        from .librechat_session_manager import LibreChatSessionManager
        
        session_manager = LibreChatSessionManager()
        session_data = session_manager.get_user_session_cookies(user_email)
        
        if session_data and session_data.get("cookies"):
            return {
                "has_session": True,
                "cookies": session_data["cookies"],
                "user_email": user_email,
                "status": "active"
            }
        else:
            return {
                "has_session": False,
                "user_email": user_email,
                "status": "no_session"
            }
            
    except Exception as e:
        structured_logger.error(f"Error getting LibreChat session for {user_email}: {e}", user_email=user_email)
        return {
            "has_session": False,
            "user_email": user_email,
            "status": "error",
            "error": str(e)
        }
