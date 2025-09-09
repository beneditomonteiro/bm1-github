# File: services/user-manager/provisioning_users_enhanced.py
# BM1 AI CodeCopilot Enhanced User Provisioning Service
# Enhanced with Phase 0 User Config Integration

# ===================================================================
# SECTION 1: IMPORTS & SETUP (Lines 1-50)
# ===================================================================

import os
import time
import json
import logging
import asyncio 
import psycopg2
import psycopg2.errors
import docker
import docker.errors
import traceback
from contextlib import contextmanager
from typing import Optional, Dict, Any, Tuple, List
from functools import wraps
from dataclasses import dataclass
from .librechat_session_manager import LibreChatSessionManager

# ✅ LOGGER SETUP FIRST - Move this before any logger usage
logger = logging.getLogger("bm1_user_manager.provisioning")

# ===================================================================
# 🎯 LAZY IMPORT SOLUTION: Replace the entire import block with these lazy functions
# ===================================================================

def safe_add_log_entry(user_email: str, log_data):
    """
    🎯 LAZY IMPORT FIX: Route events to log_processor for EventSource streaming
    
    This preserves your existing fallback logic but uses lazy import to break
    the circular dependency that prevents log_processor initialization.
    """
    try:
        # ✅ LAZY IMPORT: Only import when function is called (breaks circular import)
        from .log_processor import log_processor
        
        if log_processor:
            # ✅ SUCCESS PATH: Send to log_processor → EventSource → Frontend
            return log_processor.add_log_entry(user_email, log_data)
        else:
            # ✅ FALLBACK: Use your existing enhanced fallback logic
            return _fallback_add_log_entry(user_email, log_data)
            
    except (ImportError, AttributeError):
        # ✅ FALLBACK: Use your existing enhanced fallback logic
        return _fallback_add_log_entry(user_email, log_data)

def _fallback_add_log_entry(user_email: str, log_data):
    """
    🎯 PRESERVED: Your existing enhanced fallback logic (moved here)
    
    This is your existing fallback code, just moved into a separate function
    to keep the lazy import function clean.
    """
    try:
        event_type = log_data.get('type', 'unknown')
        message = log_data.get('message', 'no message')
        timestamp = log_data.get('timestamp', time.time())
        
        # ✅ YOUR EXISTING BASE LOGGING (preserved exactly)
        base_msg = f"[FALLBACK] [{user_email}] {event_type}: {message}"
        
        # ✅ YOUR EXISTING ENHANCED CONTEXT LOGGING (preserved exactly)
        context_parts = []
        
        # Phase information (crucial for BM1's 5-phase provisioning)
        if 'phase' in log_data:
            context_parts.append(f"Phase {log_data['phase']}")
        
        # Operation tracking
        if 'operation' in log_data:
            context_parts.append(f"Op: {log_data['operation']}")
        
        # Performance tracking
        if 'duration' in log_data:
            context_parts.append(f"Duration: {log_data['duration']:.2f}s")
        
        # Database context (important for userdb_username tracking)
        if 'database' in log_data:
            context_parts.append(f"DB: {log_data['database']}")
            
        # User workspace context
        if 'workspace' in log_data:
            context_parts.append(f"Workspace: {log_data['workspace']}")
        
        # Add context to message if available
        if context_parts:
            base_msg += f" [{' | '.join(context_parts)}]"
        
        logger.info(base_msg)
        
        # ✅ YOUR EXISTING SPECIAL HANDLING (preserved exactly)
        if event_type.endswith('_error') and log_data.get('error'):
            logger.error(f"[FALLBACK] [{user_email}] Error details: {log_data['error']}")
        
        if event_type.endswith('_completed') or event_type.endswith('_complete'):
            logger.info(f"[FALLBACK] [{user_email}] ✅ {event_type} finished successfully")
        
        return True
        
    except Exception as fallback_error:
        # ✅ YOUR EXISTING FALLBACK FOR THE FALLBACK (preserved exactly)
        logger.error(f"[CRITICAL] Fallback logging failed for {user_email}: {fallback_error}")
        logger.info(f"[CRITICAL] [{user_email}] Raw event: {log_data}")
        return False

def safe_get_user_stats(user_email: str):
    """Get user stats with lazy import (preserves your existing fallback)"""
    try:
        from .log_processor import log_processor
        if log_processor:
            return log_processor.get_user_module_stats(user_email)
        else:
            # ✅ YOUR EXISTING FALLBACK (preserved)
            return _fallback_get_user_stats(user_email)
    except (ImportError, AttributeError):
        return _fallback_get_user_stats(user_email)

def _fallback_get_user_stats(user_email: str):
    """Your existing fallback user stats logic"""
    logger.debug(f"[FALLBACK] User stats requested for {user_email}")
    return {
        'user_email': user_email,
        'total_events': 0,
        'provisioning_status': 'unknown',
        'fallback_mode': True,
        'last_activity': None,
        'timestamp': time.time()
    }

def safe_get_phase_progress(user_email: str):
    """Get phase progress with lazy import (preserves your existing fallback)"""
    try:
        from .log_processor import log_processor
        if log_processor:
            return log_processor.get_phase_progress(user_email)
        else:
            return _fallback_get_phase_progress(user_email)
    except (ImportError, AttributeError):
        return _fallback_get_phase_progress(user_email)

def _fallback_get_phase_progress(user_email: str):
    """Your existing fallback phase progress logic"""
    logger.debug(f"[FALLBACK] Phase progress requested for {user_email}")
    return {
        'user_email': user_email,
        'current_phase': 0,
        'phase_status': 'unknown',
        'total_phases': 5,  # BM1 AI CodeCopilot phases: 0-4
        'progress_percentage': 0,
        'fallback_mode': True,
        'last_update': time.time()
    }

def safe_get_provisioning_stats():
    """Get provisioning stats with lazy import"""
    try:
        from .log_processor import log_processor
        if log_processor:
            return log_processor.get_provisioning_statistics()
        else:
            return _fallback_get_provisioning_stats()
    except (ImportError, AttributeError):
        return _fallback_get_provisioning_stats()

def _fallback_get_provisioning_stats():
    """Fallback provisioning stats"""
    logger.debug("[FALLBACK] Provisioning stats requested")
    return {
        'total_users_registered': 0,
        'successful_provisioning': 0,
        'failed_provisioning': 0,
        'fallback_mode': True,
        'last_updated': time.time()
    }

# ✅ SUCCESS MESSAGE
logger.info("✅ Provisioning safe functions initialized with lazy import - circular import resolved")

# ✅ UPDATED SAFE ERROR LOGGING FUNCTION - Compatible with Lazy Import
def safe_log_error(user_email: str, error_msg: str, error_context: dict = None):
    """
    Safe error logging with comprehensive fallback for BM1 AI CodeCopilot
    Compatible with lazy import system - no dependency on log_processor_available
    """
    try:
        # ✅ UPDATED: Use the lazy import safe_add_log_entry directly
        safe_add_log_entry(user_email, {
            "type": "provisioning_error",
            "message": error_msg,
            "error_context": error_context or {},
            "phase": error_context.get('phase', 'unknown') if error_context else 'unknown',
            "operation": error_context.get('operation', 'unknown') if error_context else 'unknown',
            "database": error_context.get('database', '') if error_context else '',
            "timestamp": time.time()
        })
        return True
            
    except Exception as streaming_error:
        # ✅ FALLBACK TO STANDARD LOGGING if streaming fails
        logger.warning(f"EventSource streaming failed for error logging: {streaming_error}")
    
    # ✅ ALWAYS LOG TO STANDARD LOGGER (guaranteed fallback)
    logger.error(f"[ERROR] [{user_email}] {error_msg}")
    
    if error_context:
        # Enhanced context logging
        context_parts = []
        for key, value in error_context.items():
            if value:  # Only add non-empty values
                context_parts.append(f"{key}: {value}")
        
        if context_parts:
            logger.error(f"[ERROR] [{user_email}] Context: {' | '.join(context_parts)}")
    
    return True

# ✅ SAFE PROVISIONING ERROR HANDLER - PRODUCTION READY (KEEP AS-IS)
def safe_handle_provisioning_error(user_email: str, error: Exception, operation: str, **context):
    """
    Comprehensive error handling for BM1 AI CodeCopilot provisioning failures
    Prevents the 'log_processor not defined' critical errors
    """
    import traceback
    
    try:
        # Extract error information
        error_msg = f"{operation} failed: {str(error)}"
        tb = traceback.format_exc()
        
        # Build error context
        error_context = {
            "operation": operation,
            "error_type": type(error).__name__,
            "traceback": tb[:1000],  # Limit traceback length
            **context  # Include any additional context passed
        }
        
        # ✅ USE SAFE ERROR LOGGING
        safe_log_error(user_email, error_msg, error_context)
        
        # ✅ ALSO LOG FULL TRACEBACK for debugging (but safely)
        logger.error(f"[TRACEBACK] [{user_email}] {operation} detailed error:\n{tb}")
        
        return False  # Indicate operation failed
        
    except Exception as handler_error:
        # ✅ ULTIMATE FALLBACK - prevent complete system failure
        logger.critical(f"[CRITICAL] Error handler itself failed for {user_email}: {handler_error}")
        logger.critical(f"[CRITICAL] Original error was: {operation} - {str(error)}")
        return False


# ===================================================================



# ===================================================================
# SECTION 2: DECORATORS & UTILITIES (Lines 51-200)
# ===================================================================

# Logger setup (LEGACY)
logger = logging.getLogger("bm1_user_manager.provisioning")

# Performance monitoring decorators (LEGACY)

def provisioning_performance_monitor(operation_name):
    """Performance monitor decorator for provisioning operations"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            operation_id = f"{operation_name}_{int(start_time)}"
            
            # Extract user_email for context
            user_email = "unknown"
            if args:
                if len(args) >= 2 and "@" in str(args[1]):
                    user_email = args[1]
                elif len(args) >= 1 and "@" in str(args[0]):
                    user_email = args[0]

            try:
                # ✅ SAFE START EVENT
                safe_add_log_entry(user_email, {
                    "type": f"performance_monitor_start",
                    "operation": operation_name,
                    "operation_id": operation_id,
                    "timestamp": start_time
                })

                result = func(*args, **kwargs)
                end_time = time.time()
                duration = end_time - start_time

                # ✅ SAFE COMPLETE EVENT  
                safe_add_log_entry(user_email, {
                    "type": f"performance_monitor_complete",
                    "operation": operation_name,
                    "operation_id": operation_id,
                    "duration": duration,
                    "timestamp": end_time
                })

                logger.info(f"⚡ {operation_name} completed in {duration:.2f}s")
                return result

            except Exception as e:
                end_time = time.time()
                duration = end_time - start_time
                
                # ✅ SAFE ERROR EVENT
                safe_add_log_entry(user_email, {
                    "type": f"performance_monitor_error", 
                    "operation": operation_name,
                    "operation_id": operation_id,
                    "error": str(e),
                    "duration": duration,
                    "timestamp": end_time
                })

                logger.error(f"💥 {operation_name} failed after {duration:.2f}s: {e}")
                raise

        return wrapper
    return decorator



def performance_monitor(operation_name):
    """Performance monitor decorator for general operations"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                end_time = time.time()
                logger.info(f"⚡ {operation_name} completed in {end_time - start_time:.2f}s")
                return result
            except Exception as e:
                end_time = time.time()
                logger.error(f"💥 {operation_name} failed after {end_time - start_time:.2f}s: {e}")
                raise
        return wrapper
    return decorator

# ✅ NEW: Enhanced logger function (MISSING - needs creation)
def enhanced_logger(user_email: str, db_name: str, operation: str, message: str, level: str = "info", **kwargs):
    """Enhanced logger: Consistent logging with context for provisioning operations"""
    log_message = f"[{db_name}] {operation}: {message}"
    extra = {
        "user_email": user_email,
        "database": db_name,
        "operation": operation,
        **kwargs
    }

    if level == "error":
        logger.error(log_message, extra=extra)
    elif level == "warning":
        logger.warning(log_message, extra=extra)
    else:
        logger.info(log_message, extra=extra)

    # ✅ SAFE STREAMING (FIXED)
    log_entry = {
        "user_email": user_email,
        "identifier": db_name,
        "operation": operation,
        "message": message,
        "timestamp": time.time(),
        "level": level
    }
    
    safe_add_log_entry(user_email, log_entry)


# ===================================================================
# SECTION 3: CONFIGURATION (Lines 201-300)
# ===================================================================

class ProvisioningConfig:
    """Centralized configuration for provisioning service with main.py integration"""
    def __init__(self):
        # Core database configuration (preserved exactly)
        self.db_host = os.getenv('DB_HOST', 'postgres')
        self.db_port = int(os.getenv('DB_PORT', 5437))
        self.db_user = os.getenv('DB_USER', 'odoo')
        self.db_password = os.getenv('DB_PASSWORD', '991394')
        self.database_url = os.getenv('DATABASE_URL')
        self.odoo_container_name = os.getenv('ODOO_CONTAINER_NAME', 'bm1_odoo')
        
        # Timeout configurations (preserved exactly)
        self.db_connection_timeout = int(os.getenv('DB_CONNECTION_TIMEOUT', 30))
        self.provisioning_timeout = int(os.getenv('PROVISIONING_TIMEOUT', 600))
        self.request_timeout = int(os.getenv('REQUEST_TIMEOUT', 30))
        self.docker_exec_timeout = int(os.getenv('DOCKER_EXEC_TIMEOUT', 300))
        self.admin_verification_timeout = int(os.getenv('ADMIN_VERIFICATION_TIMEOUT', 120))
        self.module_install_timeout = int(os.getenv('MODULE_INSTALL_TIMEOUT', 600))
        
        # ✅ NEW: Workspace configuration for shared code server
        self.shared_workspace_base = os.getenv('SHARED_WORKSPACE_BASE', '/workspace')
        self.code_server_container_name = os.getenv('CODE_SERVER_CONTAINER_NAME', 'bm1_code_server')
        self.workspace_permissions_mode = int(os.getenv('WORKSPACE_PERMISSIONS_MODE', 755))
        
        # Retry configurations (preserved exactly)
        self.max_retries = int(os.getenv('MAX_RETRIES', 3))
        self.retry_delay = float(os.getenv('RETRY_DELAY', 2.0))
        self.backoff_multiplier = float(os.getenv('BACKOFF_MULTIPLIER', 1.5))
        
        # Build database_url if not provided (preserved exactly)
        if not self.database_url:
            self.database_url = f"postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/postgres"
        
        self.validate()

    # ✅ ENHANCED: validate() method with workspace validation
    def validate(self):
        """Enhanced configuration validation for production readiness"""
        errors = []
        
        # Basic validations (preserved exactly)
        if not self.db_host:
            errors.append("DB_HOST is required")
        if not (1 <= self.db_port <= 65535):
            errors.append("DB_PORT must be between 1-65535")
        if not self.db_user:
            errors.append("DB_USER is required")
        if not self.db_password:
            errors.append("DB_PASSWORD is required")
        if not self.odoo_container_name:
            errors.append("ODOO_CONTAINER_NAME is required")
            
        # Timeout validations (preserved exactly)
        if self.provisioning_timeout <= 0 or self.provisioning_timeout > 3600:
            errors.append("PROVISIONING_TIMEOUT must be between 1-3600 seconds")
        if self.request_timeout <= 0 or self.request_timeout > 300:
            errors.append("REQUEST_TIMEOUT must be between 1-300 seconds")
        if self.module_install_timeout <= 0 or self.module_install_timeout > 1800:
            errors.append("MODULE_INSTALL_TIMEOUT must be between 1-1800 seconds")
        
        # ✅ NEW: Workspace validation for Phase 0
        if not self.shared_workspace_base:
            errors.append("SHARED_WORKSPACE_BASE is required")
        if not self.code_server_container_name:
            errors.append("CODE_SERVER_CONTAINER_NAME is required")
            
        if errors:
            error_message = f"Provisioning configuration validation failed:\n" + "\n".join(f"  ❌ {error}" for error in errors)
            raise ValueError(error_message)
            
        logger.info("✅ Provisioning configuration validation completed successfully")

# Initialize config (LEGACY)
config = ProvisioningConfig()

class CodeServerWorkspaceProvisioner:
    """Shared code server with user workspace integration"""
    
    def __init__(self, config: ProvisioningConfig):
        self.config = config
        
    @provisioning_performance_monitor("workspace_provisioning")
    def provision_user_workspace_access(self, user_email: str, safe_username: str, user_name: str, db_name: str, tracker):
        """Provision complete user workspace access for shared code server"""
        try:
            enhanced_logger(user_email, db_name, "workspace_provisioning", f"Setting up workspace access for {safe_username}")
            
            # Create user workspace directory
            workspace_path = f"{self.config.shared_workspace_base}/{safe_username}"
            os.makedirs(workspace_path, mode=self.config.workspace_permissions_mode, exist_ok=True)
            
            # Setup database integration
            self._setup_database_integration(safe_username, db_name, user_email)
            
            # Create AI development structure
            self._prepare_ai_development_structure(workspace_path, safe_username)
            
            tracker.set_status(user_email, "workspace_ready", 90, 
                              f"✅ Workspace provisioned: {workspace_path}")
            
            enhanced_logger(user_email, db_name, "workspace_provisioning", 
                           f"✅ Workspace access provisioned successfully")
            return True
            
        except Exception as e:
            enhanced_logger(user_email, db_name, "workspace_provisioning", 
                           f"❌ Failed to provision workspace: {e}", "error")
            return False

    def _setup_database_integration(self, safe_username: str, db_name: str, user_email: str):
        """Setup database integration in workspace"""
        try:
            workspace_path = f"{self.config.shared_workspace_base}/{safe_username}"
            
            # Database connection info for development tools
            db_info = {
                "database_name": db_name,
                "username": safe_username,
                "workspace_path": workspace_path,
                "connection_string": f"postgresql://{self.config.db_user}@{self.config.db_host}:{self.config.db_port}/{db_name}",
                "created_at": time.time()
            }
            
            os.makedirs(f"{workspace_path}/.config", mode=self.config.workspace_permissions_mode, exist_ok=True)
            
            with open(f"{workspace_path}/.config/database.json", 'w') as f:
                json.dump(db_info, f, indent=2)
            
            enhanced_logger(user_email, db_name, "database_integration", 
                           f"📁 Database integration configured for {safe_username}")
            
        except Exception as e:
            enhanced_logger(user_email, db_name, "database_integration", 
                           f"🚨 Failed to setup database integration: {e}", "error")
            raise
    
    def _prepare_ai_development_structure(self, workspace_path: str, safe_username: str):
        """Setup BM1 AI CC development environment structure"""
        try:
            # BM1 AI CC project structure
            ai_structure = {
                "projects": f"{workspace_path}/bm1_ai_projects",
                "templates": f"{workspace_path}/bm1_ai_projects/templates",
                "generated_modules": f"{workspace_path}/bm1_ai_projects/generated_modules",
                "requirements": f"{workspace_path}/bm1_ai_projects/requirements",
                "documentation": f"{workspace_path}/bm1_ai_projects/documentation"
            }
            
            for dir_name, dir_path in ai_structure.items():
                os.makedirs(dir_path, exist_ok=True)
            
            # Create BM1 AI CC configuration
            ai_config = {
                "user": safe_username,
                "workspace_path": workspace_path,
                "ai_features": {
                    "code_generation": "enabled",
                    "module_creation": "enabled",
                    "odoo_integration": "enabled",
                    "database_interaction": "enabled"
                },
                "development_tools": {
                    "vscode_integration": "enabled",
                    "git_integration": "enabled",
                    "testing_framework": "enabled"
                }
            }
            
            with open(f"{workspace_path}/bm1_ai_projects/bm1_config.json", 'w') as f:
                json.dump(ai_config, f, indent=2)
            
        except Exception as e:
            enhanced_logger("", "", "ai_development_structure", 
                           f"🚨 Failed to create AI development structure: {e}", "error")
            raise

def _setup_database_integration(safe_username: str, db_name: str, user_email: str):
    """LEGACY: Setup database integration in workspace"""
    try:
        workspace_path = f"{config.shared_workspace_base}/{safe_username}"
        
        # Database connection info for development tools
        db_info = {
            "database_name": db_name,
            "username": safe_username,
            "workspace_path": workspace_path,
            "connection_string": f"postgresql://{config.db_user}@{config.db_host}:{config.db_port}/{db_name}",
            "created_at": time.time()
        }
        
        os.makedirs(f"{workspace_path}/.config", mode=config.workspace_permissions_mode, exist_ok=True)
        
        with open(f"{workspace_path}/.config/database.json", 'w') as f:
            json.dump(db_info, f, indent=2)
        
        enhanced_logger(user_email, db_name, "database_integration", 
                       f"Database integration configured for {safe_username}")
        
    except Exception as e:
        enhanced_logger(user_email, db_name, "database_integration", 
                       f"Failed to setup database integration: {e}", "error")
        raise

def _link_odoo_modules_to_workspace(safe_username: str, db_name: str, user_email: str):
    """LEGACY: Link Odoo modules to workspace for development"""
    try:
        workspace_path = f"{config.shared_workspace_base}/{safe_username}"
        
        # Create symbolic links for Odoo development
        custom_addons_path = f"{workspace_path}/custom_addons"
        os.makedirs(custom_addons_path, mode=config.workspace_permissions_mode, exist_ok=True)
        
        # Create development configuration
        dev_config = {
            "addons_path": custom_addons_path,
            "database": db_name,
            "auto_reload": True,
            "log_level": "debug"
        }
        
        with open(f"{workspace_path}/.config/odoo_dev.json", 'w') as f:
            json.dump(dev_config, f, indent=2)
        
        enhanced_logger(user_email, db_name, "odoo_modules_integration", 
                       f"Odoo modules linked to workspace for {safe_username}")
        
    except Exception as e:
        enhanced_logger(user_email, db_name, "odoo_modules_integration", 
                       f"🚨 Failed to link Odoo modules: {e}", "error")
        raise

def retry_with_backoff(func, max_retries: int = 3, base_delay: float = 1.0, backoff_multiplier: float = 2.0):
    """Retry function with exponential backoff"""
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt == max_retries - 1:  # Last attempt
                raise e
            delay = base_delay * (backoff_multiplier ** attempt)
            logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay:.1f}s...")
            time.sleep(delay)
    return None



# FIX: NameError: name 'log_processor' is not defined
def handle_provisioning_error_enhanced(user_email: str, tracker, error_message: str, step: str, context: dict = None):
    """Enhanced: Handle provisioning errors with comprehensive context"""
    try:
        tracker.set_status(user_email, "error", 0, f"Error in {step}: {error_message}")
        
        error_event = {
            "type": "provisioning_error",
            "step": step,
            "error": error_message,
            "user_email": user_email,
            "context": context or {},
            "timestamp": time.time()
        }
        
        # ✅ FIX: Use the imported safe wrapper function to prevent NameError.
        safe_add_log_entry(user_email, error_event)
        
        logger.error(f"🚨 Provisioning error for {user_email} in {step}: {error_message}", extra={"context": context})
        
    except Exception as e:
        logger.critical(f"🚨  Failed to track provisioning error: {e}")

        
        
# NameError: name 'log_processor' is not defined bug
def mark_provisioning_complete(user_email: str, tracker):
    """Mark provisioning as complete"""
    try:
        tracker.set_status(user_email, "completed", 100, "Provisioning completed successfully")
        
        completion_event = {
            "type": "provisioning_completed",
            "user_email": user_email,
            "completion_time": time.time(),
            "timestamp": time.time()
        }
        
        # ✅ FIX: Use the imported safe wrapper function to prevent NameError.
        safe_add_log_entry(user_email, completion_event)
        
        tracker.add_event(user_email, "provisioning_complete", {
            "user_email": user_email,
            "completion_time": time.time()
        })
        
        logger.info(f"Provisioning completed successfully for {user_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to mark provisioning as complete for {user_email}: {e}")
        return False



# ===================================================================
# SECTION 4: NEW PHASE 0 CLASSES (Lines 301-600)
# ===================================================================

# ✅ NEW: Extract username helper function
def extract_username_from_db(db_name: str) -> Optional[str]:
    """Extract username from database name (userdb_john → john)"""
    if db_name and db_name.startswith('userdb_'):
        return db_name.replace('userdb_', '')
    return None

# ✅ NEW: Complete User Workspace Provisioner
class CompleteUserWorkspaceProvisioner:
    """
    NEW: Complete user workspace ecosystem provisioner for all BM1 AI CC services
    
    This handles STEP 1 of Phase 0: Create complete workspace structure for:
    - Development Environment (Code Server, ttyd)
    - AI Services (LLM, RAG, Auditor, Feedback)
    - Communication (LibreChat)
    - Database Management (CloudBeaver, CloudCMD)
    - Service Integration (Gateway, User-Manager, MongoDB)
    """
    
    def __init__(self, config: ProvisioningConfig):
        self.config = config
    
    @provisioning_performance_monitor("complete_workspace_provisioning")
    def create_complete_user_workspace_ecosystem(self, user_email: str, username: str) -> bool:
        """STEP 1: Create complete user workspace for all BM1 AI CC services"""
        try:
            enhanced_logger(user_email, username, "workspace_ecosystem", 
                           f"🔧 Creating complete workspace ecosystem for user: {username}")
            
            # Core workspace structure
            if not self._create_core_workspace_structure(user_email, username):
                return False
            
            # Development environment setup
            if not self._provision_development_environment(user_email, username):
                return False
            
            # AI services workspace
            if not self._provision_ai_services_workspace(user_email, username):
                return False
            
            # Communication & collaboration
            if not self._provision_communication_workspace(user_email, username):
                return False
            
            # Database & file management
            if not self._provision_database_management_workspace(user_email, username):
                return False
            
            # Service integration
            if not self._provision_service_integration_workspace(user_email, username):
                return False
            
            enhanced_logger(user_email, username, "workspace_ecosystem", 
                           "✅ Complete workspace ecosystem created successfully")
            return True
            
        except Exception as e:
            enhanced_logger(user_email, username, "workspace_ecosystem", 
                           f"❌ Failed to create workspace ecosystem: {e}", "error")
            return False
    
    def _create_core_workspace_structure(self, user_email: str, username: str) -> bool:
        """Create core workspace directories"""
        try:
            workspace_base = f"{self.config.shared_workspace_base}/{username}"
            
            core_directories = [
                workspace_base,
                f"{workspace_base}/database_config",  # For odoo.conf (Step 2)
                f"{workspace_base}/custom_addons",     # User's Odoo modules
                f"{workspace_base}/data",              # Odoo data directory
                f"{workspace_base}/logs",              # All service logs
                f"{workspace_base}/backups"            # User data backups
            ]
            
            for directory in core_directories:
                os.makedirs(directory, mode=self.config.workspace_permissions_mode, exist_ok=True)
                enhanced_logger(user_email, username, "core_workspace", 
                               f"📁 Created core directory: {directory}")
            
            return True
            
        except Exception as e:
            enhanced_logger(user_email, username, "core_workspace", 
                           f"❌ Failed to create core workspace: {e}", "error")
            return False
    
    def _provision_development_environment(self, user_email: str, username: str) -> bool:
        """Create development environment workspace"""
        try:
            workspace_base = f"{self.config.shared_workspace_base}/{username}"
            
            dev_directories = [
                f"{workspace_base}/code_projects",      # Code Server workspace
                f"{workspace_base}/vscode_configs",     # VSCode settings, extensions
                f"{workspace_base}/git_configs",        # User-specific git setup
                f"{workspace_base}/terminal_configs",   # ttyd workspace paths
                f"{workspace_base}/bm1_ai_projects",    # BM1 AI CC project structure
                f"{workspace_base}/development_tools"   # Development scripts
            ]
            
            for directory in dev_directories:
                os.makedirs(directory, mode=self.config.workspace_permissions_mode, exist_ok=True)
            
            # Create default VSCode settings
            vscode_settings = {
                "workbench.colorTheme": "BM1 AI CodeCopilot Dark",
                "python.defaultInterpreterPath": "/usr/bin/python3",
                "files.autoSave": "onDelay",
                "editor.fontSize": 14,
                "terminal.integrated.shell.linux": "/bin/bash"
            }
            
            os.makedirs(f"{workspace_base}/.vscode", mode=self.config.workspace_permissions_mode, exist_ok=True)
            with open(f"{workspace_base}/.vscode/settings.json", 'w') as f:
                json.dump(vscode_settings, f, indent=2)
            
            enhanced_logger(user_email, username, "dev_environment", 
                           "🧑‍💻 Development environment workspace created")
            return True
            
        except Exception as e:
            enhanced_logger(user_email, username, "dev_environment", 
                           f"❌ Failed to create development environment: {e}", "error")
            return False
    
    def _provision_ai_services_workspace(self, user_email: str, username: str) -> bool:
        """Create AI services workspace"""
        try:
            workspace_base = f"{self.config.shared_workspace_base}/{username}"
            
            ai_directories = [
                f"{workspace_base}/ai_context",         # LLM context storage
                f"{workspace_base}/rag_documents",      # RAG knowledge base
                f"{workspace_base}/ai_audit",           # Auditor logs
                f"{workspace_base}/feedback_data"       # User-specific AI feedback
            ]
            
            for directory in ai_directories:
                os.makedirs(directory, mode=self.config.workspace_permissions_mode, exist_ok=True)
            
            # Create AI context metadata
            ai_context = {
                "user": username,
                "created_at": time.time(),
                "llm_preferences": {
                    "model": "DeepSeek-Coder-V2-Lite-Instruct",
                    "temperature": 0.1,
                    "max_tokens": 2048
                },
                "rag_enabled": True,
                "audit_enabled": True
            }
            
            with open(f"{workspace_base}/ai_context/user_preferences.json", 'w') as f:
                json.dump(ai_context, f, indent=2)
            
            enhanced_logger(user_email, username, "ai_services", 
                           "🤖🛠️ AI services workspace created")
            return True
            
        except Exception as e:
            enhanced_logger(user_email, username, "ai_services", 
                           f"❌ Failed to create AI services workspace: {e}", "error")
            return False
    
    def _provision_communication_workspace(self, user_email: str, username: str) -> bool:
        """Create communication & collaboration workspace"""
        try:
            workspace_base = f"{self.config.shared_workspace_base}/{username}"
            
            comm_directories = [
                f"{workspace_base}/chat_history",           # LibreChat data
                f"{workspace_base}/chat_preferences",       # User chat settings
                f"{workspace_base}/conversation_contexts"   # Project-specific histories
            ]
            
            for directory in comm_directories:
                os.makedirs(directory, mode=self.config.workspace_permissions_mode, exist_ok=True)
            
            # Create LibreChat user preferences
            chat_preferences = {
                "user": username,
                "theme": "dark",
                "language": "en",
                "ai_model_preference": "DeepSeek-Coder",
                "conversation_history_enabled": True,
                "code_highlighting": True
            }
            
            with open(f"{workspace_base}/chat_preferences/librechat_config.json", 'w') as f:
                json.dump(chat_preferences, f, indent=2)
            
            enhanced_logger(user_email, username, "communication", 
                           "✅ Communication workspace created")
            return True
            
        except Exception as e:
            enhanced_logger(user_email, username, "communication", 
                           f"❌ Failed to create communication workspace: {e}", "error")
            return False
    
    def _provision_database_management_workspace(self, user_email: str, username: str) -> bool:
        """Create database & file management workspace"""
        try:
            workspace_base = f"{self.config.shared_workspace_base}/{username}"
            
            db_directories = [
                f"{workspace_base}/cloudbeaver_configs",    # Database connection profiles
                f"{workspace_base}/cloudcmd_bookmarks",     # File manager preferences
                f"{workspace_base}/personal_files"          # Personal file storage
            ]
            
            for directory in db_directories:
                os.makedirs(directory, mode=self.config.workspace_permissions_mode, exist_ok=True)
            
            # Create CloudBeaver connection config
            db_connection = {
                "user_database": f"userdb_{username}",
                "connection_name": f"{username}_personal_db",
                "driver": "postgresql",
                "host": self.config.db_host,
                "port": self.config.db_port,
                "database": f"userdb_{username}",
                "username": f"userrole_{username}",
                "description": f"Personal Odoo database for {username}"
            }
            
            with open(f"{workspace_base}/cloudbeaver_configs/connections.json", 'w') as f:
                json.dump(db_connection, f, indent=2)
            
            enhanced_logger(user_email, username, "database_management", 
                           "💽✅ Database management workspace created")
            return True
            
        except Exception as e:
            enhanced_logger(user_email, username, "database_management", 
                           f"❌ Failed to create database management workspace: {e}", "error")
            return False
    
    def _provision_service_integration_workspace(self, user_email: str, username: str) -> bool:
        """Create service integration workspace"""
        try:
            workspace_base = f"{self.config.shared_workspace_base}/{username}"
            
            integration_directories = [
                f"{workspace_base}/gateway_routing",        # User-specific API routes
                f"{workspace_base}/user_profile",           # Extended user metadata
                f"{workspace_base}/mongodb_collections"     # Document storage paths
            ]
            
            for directory in integration_directories:
                os.makedirs(directory, mode=self.config.workspace_permissions_mode, exist_ok=True)
            
            # Create user profile metadata
            user_profile = {
                "username": username,
                "email": user_email,
                "workspace_path": workspace_base,
                "database_name": f"userdb_{username}",
                "services_enabled": [
                    "odoo", "librechat", "code_server", "cloudbeaver", 
                    "cloudcmd", "llm", "rag", "auditor", "feedback"
                ],
                "created_at": time.time(),
                "last_login": None,
                "workspace_version": "phase_0_v1.0"
            }
            
            with open(f"{workspace_base}/user_profile/metadata.json", 'w') as f:
                json.dump(user_profile, f, indent=2)
            
            # Create workspace info file
            workspace_info = {
                "user_email": user_email,
                "username": username,
                "created_at": time.time(),
                "workspace_type": "complete_bm1_ecosystem",
                "version": "phase_0_v1.0",
                "services_configured": True
            }
            
            with open(f"{workspace_base}/workspace_info.json", 'w') as f:
                json.dump(workspace_info, f, indent=2)
            
            enhanced_logger(user_email, username, "service_integration", 
                           "💽✅ Service integration workspace created")
            return True
            
        except Exception as e:
            enhanced_logger(user_email, username, "service_integration", 
                           f"❌ Failed to create service integration workspace: {e}", "error")
            return False
            
    # ADD these methods to your existing CompleteUserWorkspaceProvisioner class
# Place them at the end of the class, after _provision_service_integration_workspace()

    @provisioning_performance_monitor("ownership_synchronization")
    def fix_workspace_ownership_for_odoo_access(self, user_email: str, username: str) -> bool:
        """
        Fix workspace ownership so Odoo container can access and modify directories.
        Called after User Manager creates workspace but before Odoo config creation.
        """
        try:
            enhanced_logger(user_email, username, "ownership_fix", 
                           f"🔧 Fixing workspace ownership for Odoo access: /workspace/{username}")
            
            with self._get_docker_container() as odoo_container:
                # Fix ownership of entire user workspace for Odoo access
                chown_command = f"chown -R odoo:odoo /workspace/{username}"
                
                enhanced_logger(user_email, username, "ownership_fix", 
                               f"Executing: {chown_command}")
                
                exit_code, output = odoo_container.exec_run(
                    cmd=chown_command,
                    user="root"  # Run as root to change ownership
                )
                
                if exit_code == 0:
                    enhanced_logger(user_email, username, "ownership_fix", 
                                   f"🔧✅ Successfully fixed ownership for /workspace/{username}")
                    
                    # Verify ownership was applied correctly
                    verify_command = f"ls -la /workspace/{username}"
                    verify_exit, verify_output = odoo_container.exec_run(cmd=verify_command)
                    
                    if verify_exit == 0:
                        enhanced_logger(user_email, username, "ownership_verification", 
                                       f"📋✅ Ownership verification: {verify_output.decode().strip()}")
                    
                    return True
                else:
                    error_msg = output.decode('utf-8') if output else "No output"
                    enhanced_logger(user_email, username, "ownership_fix", 
                                   f"❌ Failed to fix ownership: {error_msg}", "error")
                    return False
                    
        except Exception as e:
            enhanced_logger(user_email, username, "ownership_fix", 
                           f"❌ Exception during ownership fix: {e}", "error")
            return False

    @contextmanager
    def _get_docker_container(self):
        """Get Docker container context manager for ownership operations"""
        client = None
        container = None
        try:
            client = docker.from_env()
            container = client.containers.get(self.config.odoo_container_name)
            enhanced_logger("", "", "docker", f"Connected to container: {self.config.odoo_container_name}")
            yield container
        except docker.errors.NotFound:
            enhanced_logger("", "", "docker", f"Container {self.config.odoo_container_name} not found", "error")
            raise Exception(f"Odoo container '{self.config.odoo_container_name}' not found")
        except Exception as e:
            enhanced_logger("", "", "docker", f"Docker connection failed: {e}", "error")
            raise
        finally:
            if client:
                client.close()

# ✅ NEW: User Config Creator
class UserConfigCreator:
    """
    NEW: User-specific odoo.conf creator using simple_entrypoint.sh
    
    This handles STEP 2 of Phase 0: Create user-specific odoo.conf
    """
    
    def __init__(self, config: ProvisioningConfig):
        self.config = config
    

    @provisioning_performance_monitor("user_config_creation")
    def create_user_config_via_entrypoint(self, username: str, db_name: str, user_email: str) -> bool:
        """STEP 2: Create user-specific odoo.conf via simple_entrypoint.sh"""
        try:
            enhanced_logger(user_email, db_name, "user_config", 
                           f"Creating user config for {username} via simple_entrypoint.sh")
            
            with self._get_docker_container() as odoo_container:
                command = [
                    "/bin/bash", "-c",
                    f"source /usr/local/bin/simple_entrypoint.sh && create_user_config_if_missing {username} {db_name}"
                ]
                
                enhanced_logger(user_email, db_name, "user_config", 
                               f"Executing: {command}")
                
                exit_code, output = odoo_container.exec_run(cmd=command)
                
                if exit_code == 0:
                    enhanced_logger(user_email, db_name, "user_config", 
                                   "👨‍💻✅ User config created successfully via simple_entrypoint.sh")
                    
                    # ✅ FIX: Verify the config at the correct /workspace path.
                    config_path = f"/workspace/{username}/database_config/odoo.conf"
                    verify_command = ["/bin/bash", "-c", f"test -f {config_path} && echo 'Config exists' || echo 'Config missing'"]   # ✅ FIX: Problem: Docker exec treats && and || as separate arguments 
                    verify_exit, verify_output = odoo_container.exec_run(cmd=verify_command)
                    
                    if verify_exit == 0 and b'Config exists' in verify_output:
                        enhanced_logger(user_email, db_name, "user_config", 
                                       f"⚙️✅ Verified: Config exists at {config_path}")
                        return True
                    else:
                        enhanced_logger(user_email, db_name, "user_config", 
                                       f"❌ Config verification failed: {verify_output.decode()}", "error")
                        return False
                else:
                    error_msg = output.decode('utf-8') if output else "No output"
                    enhanced_logger(user_email, db_name, "user_config", 
                                   f"❌ Failed to create config: {error_msg}", "error")
                    return False
                    
        except Exception as e:
            enhanced_logger(user_email, db_name, "user_config", 
                           f"❌ Exception during config creation: {e}", "error")
            return False
    
    @contextmanager
    def _get_docker_container(self):
        """Get Docker container context manager (reusing existing pattern)"""
        client = None
        container = None
        try:
            client = docker.from_env()
            container = client.containers.get(self.config.odoo_container_name)
            enhanced_logger("", "", "docker", f"Connected to container: {self.config.odoo_container_name}")
            yield container
        except docker.errors.NotFound:
            enhanced_logger("", "", "docker", f"Container {self.config.odoo_container_name} not found", "error")
            raise Exception(f"Odoo container '{self.config.odoo_container_name}' not found")
        except Exception as e:
            enhanced_logger("", "", "docker", f"Docker connection failed: {e}", "error")
            raise
        finally:
            if client:
                client.close()

# ===================================================================
# SECTION 5: DATABASE UTILITIES (Lines 601-800)
# ===================================================================

# Database connection context manager (LEGACY)
@contextmanager
def get_database_connection(db_name: str, autocommit: bool = False):
    """Context manager for database connections with proper timeout handling"""
    conn = None
    try:
        # Check if this is a user database
        if db_name.startswith('userdb_'):
            # Use user-specific role credentials
            safe_username = db_name.replace('userdb_', '')
            role_name = f"userrole_{safe_username}"
            role_password = f"userpass_{safe_username}"  # Or get from config
            
            database_url_with_user = f"postgresql://{role_name}:{role_password}@postgres:5432/{db_name}"
        else:
            # Use main database credentials for system databases
            database_url_with_user = config.database_url.replace('/postgres', f'/{db_name}')
        
        conn = psycopg2.connect(
            database_url_with_user,
            connect_timeout=config.db_connection_timeout
        )
        
        if autocommit:
            conn.autocommit = True
            
        yield conn
        
    except Exception as e:
        if conn and not autocommit:
            conn.rollback()
        raise e
    finally:
        if conn:
            conn.close()

# Docker client management functions (LEGACY)
def get_docker_client():
    """Get Docker client with error handling"""
    try:
        client = docker.from_env()
        client.ping()
        return client
    except Exception as e:
        logger.error(f"Failed to connect to Docker daemon: {e}")
        raise

@contextmanager
def get_docker_container():
    """Context manager: Safely manage Docker container access with automatic cleanup"""
    container = None
    client = None
    try:
        client = get_docker_client()
        container = client.containers.get(config.odoo_container_name)
        
        # Verify container is running
        container.reload()
        if container.status != 'running':
            raise Exception(f"Container {config.odoo_container_name} is not running (status: {container.status})")
        
        yield container
        
    except docker.errors.NotFound:
        logger.error(f"Container {config.odoo_container_name} not found")
        raise Exception(f"Container not found: {config.odoo_container_name}")
    except Exception as e:
        logger.error(f"Error accessing Docker container: {e}")
        raise
    finally:
        if client:
            try:
                client.close()
            except:
                pass

# Database validation functions (LEGACY)
def check_database_exists(db_name: str) -> bool:
    """Check if database exists"""
    try:
        conn = psycopg2.connect(config.database_url)
        conn.autocommit = True
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
        exists = cursor.fetchone() is not None
        cursor.close()
        conn.close()
        return exists
    except Exception as e:
        logger.error(f"Error checking if database {db_name} exists: {e}")
        return False

def check_role_exists(role_name: str) -> bool:
    """Check if database role exists"""
    try:
        conn = psycopg2.connect(config.database_url)
        conn.autocommit = True
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role_name,))
        exists = cursor.fetchone() is not None
        cursor.close()
        conn.close()
        return exists
    except Exception as e:
        logger.error(f"Error checking if role {role_name} exists: {e}")
        return False


def execute_with_timeout(container, command: list, timeout: int = 300):
    """Execute command in container with timeout"""
    try:
        exec_result = container.exec_run(
            command,
            stdout=True,
            stderr=True,
            stream=False,
            demux=True
        )
        return exec_result
    except Exception as e:
        logger.error(f"Command execution failed: {e}")
        raise
		
def cleanup_failed_provisioning(db_name: str, role_name: str, user_email: str):
    """Clean up resources after failed provisioning"""
    try:
        enhanced_logger(user_email, db_name, "cleanup", "Starting cleanup of failed provisioning")
        
        # Drop database if it exists
        if check_database_exists(db_name):
            conn = psycopg2.connect(config.database_url)
            conn.autocommit = True
            cursor = conn.cursor()
            
            # Terminate connections to the database
            cursor.execute(f"""
                SELECT pg_terminate_backend(pg_stat_activity.pid)
                FROM pg_stat_activity
                WHERE pg_stat_activity.datname = '{db_name}'
                  AND pid <> pg_backend_pid()
            """)
            
            # Drop database
            cursor.execute(f"DROP DATABASE IF EXISTS {db_name}")
            enhanced_logger(user_email, db_name, "cleanup", f"Database {db_name} dropped")
            
            cursor.close()
            conn.close()
        
        # Drop role if it exists
        if check_role_exists(role_name):
            conn = psycopg2.connect(config.database_url)
            conn.autocommit = True
            cursor = conn.cursor()
            cursor.execute(f"DROP ROLE IF EXISTS {role_name}")
            enhanced_logger(user_email, db_name, "cleanup", f"Role {role_name} dropped")
            cursor.close()
            conn.close()
        
        enhanced_logger(user_email, db_name, "cleanup", "Cleanup completed successfully")
        return True
        
    except Exception as e:
        enhanced_logger(user_email, db_name, "cleanup", f"Cleanup failed: {e}", "error")
        return False		


def check_odoo_database_ready(db_name: str) -> bool:
    """Check if Odoo database is properly initialized"""
    try:
        with get_database_connection(db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM information_schema.tables WHERE table_name = 'ir_module_module'")
            ready = cursor.fetchone() is not None
            cursor.close()
            return ready
    except Exception as e:
        logger.error(f"Error checking Odoo database readiness for {db_name}: {e}")
        return False

def get_module_count(db_name: str) -> int:
    """Get total count of installed modules"""
    try:
        with get_database_connection(db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM ir_module_module WHERE state = 'installed'")
            count = cursor.fetchone()[0]
            cursor.close()
            return count
    except Exception as e:
        logger.error(f"Error getting module count for {db_name}: {e}")
        return 0

def get_module_count_by_type(db_name: str) -> Tuple[int, int, int]:
    """Get module counts by type (total, community, enterprise)"""
    try:
        with get_database_connection(db_name) as conn:
            cursor = conn.cursor()
            
            # Total installed modules
            cursor.execute("SELECT COUNT(*) FROM ir_module_module WHERE state = 'installed'")
            total = cursor.fetchone()[0]
            
            # Community modules (basic heuristic)
            cursor.execute("""
                SELECT COUNT(*) FROM ir_module_module 
                WHERE state = 'installed' 
                AND name NOT LIKE '%enterprise%' 
                AND name NOT LIKE '%studio%'
                AND name NOT LIKE '%_ee'
            """)
            community = cursor.fetchone()[0]
            
            # Enterprise modules
            enterprise = total - community
            
            cursor.close()
            return total, community, enterprise
            
    except Exception as e:
        logger.error(f"Error getting module counts by type for {db_name}: {e}")
        return 0, 0, 0

# ===================================================================
# SECTION 6: VALIDATION & ERROR HANDLING (Lines 801-900)
# ===================================================================

def handle_provisioning_error_enhanced(user_email: str, tracker, error_message: str, step: str, context: dict = None):
    """Enhanced error handling for provisioning operations"""
    try:
        error_event = {
            "type": "provisioning_error",
            "step": step,
            "error": error_message,
            "user_email": user_email,
            "context": context or {},
            "timestamp": time.time()
        }
        
        safe_add_log_entry(user_email, error_event)
        
        tracker.add_event(user_email, "provisioning_error", {
            "step": step,
            "error": error_message,
            "user_email": user_email,
            "context": context
        })
        
        logger.error(f"Provisioning error for {user_email} in {step}: {error_message}", extra={"context": context})
        
    except Exception as e:
        logger.critical(f"Failed to track provisioning error: {e}")

def validate_installation_script(script_name: str, db_name: str) -> Tuple[str, str]:
    """Validate and normalize script name with type detection"""
    if not script_name:
        logger.error(f"❌ UNDEFINED MODULE: Empty script name for {db_name}")
        return "install_basic_modules.py", "foundation"
    
    # Known valid scripts with their types
    valid_scripts = {
        "install_basic_modules.py": "foundation",
        "install_modules_users.py": "core",
        "install_enterprise_modules_users.py": "enterprise",
        "install_enterprise_modules.py": "enterprise",
        "install_core_modules.py": "core",
        "install_community_modules.py": "core",
        "install_foundation_modules.py": "foundation"
    }
    
    # Direct match - script is known and valid
    if script_name in valid_scripts:
        logger.info(f"📋✅ Validated script: {script_name} -> {valid_scripts[script_name]}")
        return script_name, valid_scripts[script_name]
    
    # Pattern matching for unknown scripts
    script_lower = script_name.lower()
    if "enterprise" in script_lower:
        logger.warning(f"Unknown enterprise script '{script_name}', using enterprise type")
        return script_name, "enterprise"
    elif any(keyword in script_lower for keyword in ["modules_users", "basic", "core", "community"]):
        logger.warning(f"Unknown core script '{script_name}', using core type")
        return script_name, "core"
    else:
        logger.error(f"❌ UNDEFINED MODULE: Unknown script '{script_name}' for {db_name}, using safe default")
        return "install_basic_modules.py", "foundation"

# ✅ ENHANCED: validate_module_installation_prereqs() - Skip Odoo check for new DBs
def validate_module_installation_prereqs(db_name: str, user_email: str) -> bool:
    """Validate prerequisites for module installation"""
    try:
        # Check database exists and is accessible
        if not check_database_exists(db_name):
            enhanced_logger(user_email, db_name, "validation", "Database does not exist", "error")
            return False
        
        # ✅ ENHANCED: Skip Odoo readiness check for new user databases
        # Brand new user databases don't have Odoo tables yet - that's what Phase 0/1 create
        if db_name.startswith('userdb_'):
            enhanced_logger(user_email, db_name, "validation", "New user database - skipping Odoo table check")
        else:
            # Check Odoo database is properly initialized (only for existing databases)
            if not check_odoo_database_ready(db_name):
                enhanced_logger(user_email, db_name, "validation", "Odoo database not properly initialized", "error")
                return False
        
        # Check Docker container is available
        try:
            with get_docker_container() as container:
                enhanced_logger(user_email, db_name, "validation", "Docker container validation passed")
        except Exception as e:
            enhanced_logger(user_email, db_name, "validation", f"Docker container validation failed: {e}", "error")
            return False
        
        enhanced_logger(user_email, db_name, "validation", "All prerequisites validated successfully")
        return True
        
    except Exception as e:
        enhanced_logger(user_email, db_name, "validation", f"Prerequisites validation failed: {e}", "error")
        return False

# ===================================================================
# SECTION 7: DATABASE CREATION (Lines 901-1000)
# ===================================================================

# Database creation function (LEGACY)
@performance_monitor("database_creation")
@provisioning_performance_monitor("database_provisioning")
def create_user_database_and_role_with_tracking(db_name: str, role_name: str, password: str, user_email: str, tracker):
    """Enhanced: Database creation with improved error handling and tracking"""
    try:
        enhanced_logger(user_email, db_name, "database_creation",
                       f"🐘✅ Starting PostgreSQL database '{db_name}' and role '{role_name}' creation...")
        
        # Check if database and role already exist
        db_exists = check_database_exists(db_name)
        role_exists = check_role_exists(role_name)
        
        if db_exists and role_exists:
            enhanced_logger(user_email, db_name, "database_creation",
                           f"Database '{db_name}' and role '{role_name}' already exist. Skipping creation.")
            return True
        
        conn = psycopg2.connect(config.database_url)
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Create role if doesn't exist
        if not role_exists:
            cursor.execute(f"CREATE ROLE {role_name} WITH LOGIN PASSWORD %s;", (password,))
            enhanced_logger(user_email, db_name, "database_creation",
                           f"Created role: {role_name}")
        
        # Create database if doesn't exist
        if not db_exists:
            cursor.execute(f"CREATE DATABASE {db_name} OWNER {role_name};")
            enhanced_logger(user_email, db_name, "database_creation",
                           f"Created database: {db_name}")
        
        cursor.close()
        conn.close()
        
        enhanced_logger(user_email, db_name, "database_creation",
                       "🐘💿✅ PostgreSQL database and role creation completed successfully")
        return True
        
    except psycopg2.errors.DuplicateObject:
        enhanced_logger(user_email, db_name, "database_creation",
                       f"Database '{db_name}' or role '{role_name}' already exists. Continuing.", "warning")
        return True
    except Exception as e:
        enhanced_logger(user_email, db_name, "database_creation",
                       f"Failed to create PostgreSQL resources: {e}", "error")
        return False

def create_user_database_and_role(db_name: str, role_name: str, password: str):
    """Legacy function - enhanced with improved error handling"""
    try:
        logger.info(f"🐘💿✅ Provisioning PostgreSQL database '{db_name}' and role '{role_name}'...")
        
        # Check if already exists
        if check_database_exists(db_name) and check_role_exists(role_name):
            logger.warning(f"Database '{db_name}' and role '{role_name}' already exist. Skipping.")
            return True
        
        conn = psycopg2.connect(config.database_url)
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Create role if doesn't exist
        if not check_role_exists(role_name):
            cursor.execute(f"CREATE ROLE {role_name} WITH LOGIN PASSWORD %s;", (password,))
        
        # Create database if doesn't exist
        if not check_database_exists(db_name):
            cursor.execute(f"CREATE DATABASE {db_name} OWNER {role_name};")
        
        cursor.close()
        conn.close()
        
        logger.info(f"Successfully provisioned PostgreSQL resources.")
        return True
        
    except psycopg2.errors.DuplicateObject:
        logger.warning(f"Database '{db_name}' or role '{role_name}' already exists. Skipping.")
        return True
    except Exception as e:
        logger.error(f"Failed to provision PostgreSQL resources: {e}")
        return False

# ===================================================================
# SECTION 8: VERIFICATION FUNCTIONS (Lines 1001-1200)
# ===================================================================

def verify_admin_user_ready(db_name: str, user_email: str, max_wait: int = 60) -> bool:
    """Enhanced: Verify admin user is ready with configurable timeout"""
    try:
        enhanced_logger(user_email, db_name, "admin_verification", f"Starting admin user verification (max wait: {max_wait}s)")
        
        wait_time = 0
        check_interval = 5
        
        while wait_time < max_wait:
            try:
                with get_database_connection(db_name) as conn:
                    cursor = conn.cursor()
                    
                    # Check for admin user and basic tables
                    cursor.execute("""
                        SELECT u.id, u.login, u.active 
                        FROM res_users u 
                        WHERE u.id = 2 AND u.active = true
                    """)
                    
                    admin_user = cursor.fetchone()
                    cursor.close()
                    
                    if admin_user:
                        enhanced_logger(user_email, db_name, "admin_verification",
                                       f"👨‍💻✅ Admin user verified: ID {admin_user[0]}, Login: {admin_user[1]}")
                        return True
                        
            except Exception as check_error:
                enhanced_logger(user_email, db_name, "admin_verification",
                               f"Admin check attempt failed: {check_error}", "warning")
            
            enhanced_logger(user_email, db_name, "admin_verification",
                           f"Admin user not ready, waiting {check_interval}s... ({wait_time}/{max_wait}s)")
            time.sleep(check_interval)
            wait_time += check_interval
        
        enhanced_logger(user_email, db_name, "admin_verification",
                       f"❌ Admin user verification timeout after {max_wait}s", "error")
        return False
        
    except Exception as e:
        enhanced_logger(user_email, db_name, "admin_verification",
                       f"Admin verification error: {e}", "error")
        return False

def verify_user_creation_success(db_name: str, user_email: str):
    """Enhanced: Verify that user creation was successful with detailed checks"""
    try:
        with get_database_connection(db_name) as conn:
            cursor = conn.cursor()
            
            # Check if user exists and has groups
            cursor.execute("""
                SELECT u.id, u.login, u.active, COUNT(g.gid) as group_count,
                       u.partner_id, p.name as partner_name
                FROM res_users u
                LEFT JOIN res_groups_users_rel g ON u.id = g.uid
                LEFT JOIN res_partner p ON u.partner_id = p.id
                WHERE u.login = %s AND u.active = true
                GROUP BY u.id, u.login, u.active, u.partner_id, p.name
            """, (user_email,))
            
            result = cursor.fetchone()
            cursor.close()
            
            if result and result[3] > 0:  # User exists and has groups
                enhanced_logger(user_email, db_name, "user_verification",
                               f"👨‍💻✅ User created successfully: {user_email} (ID: {result[0]}, Groups: {result[3]}, Partner: {result[5]})")
                return True
            else:
                enhanced_logger(user_email, db_name, "user_verification",
                               f"❌ User creation verification failed: {user_email}", "warning")
                return False
                
    except Exception as e:
        enhanced_logger(user_email, db_name, "user_verification",
                       f"Error verifying user creation for {user_email}: {e}", "error")
        return False

# ===================================================================
# SECTION 9: MODULE INSTALLATION (Lines 1201-1600)
# ===================================================================

def trigger_odoo_db_initialization(db_name: str, user_email: str, tracker) -> bool:
    """Enhanced: Trigger Odoo database initialization"""
    try:
        enhanced_logger(user_email, db_name, "db_initialization", "Starting Odoo database initialization")
        
        tracker.set_status(user_email, "initializing_db", 10, "Initializing Odoo database structure...")
        
        with get_docker_container() as container:
            # Initialize empty Odoo database
            command = [
                "odoo", 
                "-d", db_name,
                "--init", "base",
                "--stop-after-init",
                "--without-demo=all",
                "--no-http"
            ]
            
            exec_result = container.exec_run(
                command,
                stdout=True,
                stderr=True,
                stream=False,
                demux=True
            )
            
            if exec_result.exit_code == 0:
                enhanced_logger(user_email, db_name, "db_initialization", "✅ Odoo database initialization completed")
                tracker.set_status(user_email, "db_initialized", 15, "Odoo database structure initialized")
                return True
            else:
                error_output = exec_result.stderr.decode('utf-8') if exec_result.stderr else "No error output"
                enhanced_logger(user_email, db_name, "db_initialization", f"❌ Initialization failed: {error_output}", "error")
                return False
                
    except Exception as e:
        enhanced_logger(user_email, db_name, "db_initialization", f"Exception during initialization: {e}", "error")
        return False

def trigger_basic_modules_installation_with_tracking(db_name: str, user_email: str, tracker) -> bool:
    """Enhanced: Trigger basic foundation modules with tracking"""
    enhanced_logger(user_email, db_name, "foundation_modules", "Starting basic foundation modules installation")
    
    tracker.set_status(user_email, "installing_foundation", 15, "Installing foundation modules...")
    
    safe_add_log_entry(user_email, {
        "type": "foundation_installing",
        "timestamp": time.time()
    })
    
    success = trigger_odoo_module_installation_with_tracking(db_name, "install_basic_modules.py", user_email, tracker)
    
    if success:
        safe_add_log_entry(user_email, {
            "type": "foundation_complete",
            "timestamp": time.time()
        })
        tracker.set_status(user_email, "foundation_ready", 30, "Foundation modules installed successfully")
        enhanced_logger(user_email, db_name, "foundation_modules", "Foundation modules installation completed")
        return True
    else:
        safe_add_log_entry(user_email, {
            "type": "foundation_installation_failed",
            "timestamp": time.time()
        })
        tracker.set_status(user_email, "error", 15, "Foundation modules installation failed")
        enhanced_logger(user_email, db_name, "foundation_modules", "Foundation modules installation failed", "error")
        return False

# ✅ NEW: Basic modules installation with user config
def trigger_basic_modules_installation_with_user_config(db_name: str, user_email: str, username: str, tracker) -> bool:
    """
    NEW: Trigger basic modules installation using user-specific config
    
    This calls: install_basic_modules.py -c /workspace/{username}/database_config/odoo.conf
    """
    try:
        enhanced_logger(user_email, db_name, "basic_modules_with_config", 
                       f"💽 Installing basic modules with user config for {username}")
        
        tracker.set_status(user_email, "installing_basic_modules_with_config", 30, 
                          f"💿Installing foundation modules with user config...")
        
        # Send start event to log processor
        start_event = {
            "type": "basic_modules_installing_with_config",
            "script": "install_basic_modules.py",
            "user_config": f"/workspace/{username}/database_config/odoo.conf",
            "phase": 2,
            "timestamp": time.time(),
            "user_email": user_email
        }
        
        safe_add_log_entry(user_email, start_event)
        
        # Execute basic modules installation with user config
        with get_docker_container() as odoo_container:
            environment = {
                "DB_NAME": db_name,
                "HOST": config.db_host,
                "PORT": str(config.db_port),
                "USER": config.db_user, 
                "PASSWORD": config.db_password
            }
            
            # ✅ CRITICAL: Use -c parameter with user-specific config 
            # Set config file via environment variable instead of -c parameter
            environment["ODOO_RC"] = f"/workspace/{username}/database_config/odoo.conf"
            command = f"python3 /usr/local/bin/install_basic_modules.py {db_name}"
            
            enhanced_logger(user_email, db_name, "basic_modules_with_config", 
                           f"Executing: {command}")

            exit_code, output = odoo_container.exec_run(
                cmd=command,
                environment=environment
            )

            if exit_code == 0:
                enhanced_logger(user_email, db_name, "basic_modules_with_config", 
                               "💽✅ Basic modules installation with user config completed successfully")
                
                # Success event
                success_event = {
                    "type": "basic_modules_installed_with_config",
                    "script": "install_basic_modules.py",
                    "user_config": f"/workspace/{username}/database_config/odoo.conf",
                    "phase": 2,
                    "timestamp": time.time(),
                    "user_email": user_email
                }
                
                safe_add_log_entry(user_email, success_event)
                
                tracker.set_status(user_email, "basic_modules_completed_with_config", 40, 
                                  "💽✅ Foundation modules installed with user config")
                
                return True
            else:
                error_output = output.decode('utf-8') if output else "No output"
                error_msg = f"Basic modules installation with user config failed. Exit code: {exit_code}, Output: {error_output}"
                
                enhanced_logger(user_email, db_name, "basic_modules_with_config", error_msg, "error")
                
                # Error event
                error_event = {
                    "type": "basic_modules_error_with_config",
                    "script": "install_basic_modules.py",
                    "user_config": f"/workspace/{username}/database_config/odoo.conf",
                    "error": error_msg,
                    "phase": 2,
                    "timestamp": time.time(),
                    "user_email": user_email
                }
                
                safe_add_log_entry(user_email, error_event)
                
                tracker.set_status(user_email, "basic_modules_error_with_config", 0, 
                                  f"❌ Foundation modules installation failed")
                
                return False
                
    except Exception as e:
        error_msg = f"Exception during basic modules installation with user config: {str(e)}"
        enhanced_logger(user_email, db_name, "basic_modules_with_config", error_msg, "error")
        
        # Exception event
        exception_event = {
            "type": "basic_modules_exception_with_config",
            "script": "install_basic_modules.py",
            "user_config": f"/workspace/{username}/database_config/odoo.conf",
            "error": error_msg,
            "phase": 2,
            "timestamp": time.time(),
            "user_email": user_email
        }
        
        safe_add_log_entry(user_email, exception_event)
        
        tracker.set_status(user_email, "basic_modules_exception_with_config", 0, 
                          f"❌ Exception: {error_msg}")
        
        return False

def trigger_odoo_module_installation_with_tracking(db_name: str, script_name: str, user_email: str, tracker):
    """Enhanced: Module installation with comprehensive tracking and dynamic counting"""
    try:
        enhanced_logger(user_email, db_name, "module_installation_with_tracking", 
                       f"Starting module installation with tracking: {script_name}")
        
        # Validate and determine module type
        try:
            validated_script, module_type = validate_installation_script(script_name, db_name)
            script_name = validated_script
        except Exception as e:
            enhanced_logger(user_email, db_name, "module_installation_with_tracking", 
                           f"Script validation warning: {e}", "warning")
            module_type = "foundation"  # Safe default
        
        # Get initial module count for comparison
        initial_count = get_module_count(db_name)
        enhanced_logger(user_email, db_name, "module_installation_with_tracking", 
                       f"Initial module count: {initial_count}")
        
        # Send start event with module count to log processor
        start_event = {
            "type": f"{module_type}_installing",
            "script": script_name,
            "initial_count": initial_count,
            "timestamp": time.time()
        }
        safe_add_log_entry(user_email, start_event)
        
        # Execute installation using Docker
        with get_docker_container() as container:
            exec_command = [
                "python3", f"/opt/odoo/provisioning_scripts/{script_name}",
                "--database", db_name
            ]
            
            enhanced_logger(user_email, db_name, "module_installation_with_tracking", 
                           f"Executing command: {' '.join(exec_command)}")
            
            exec_result = container.exec_run(
                exec_command,
                stdout=True,
                stderr=True,
                stream=False,
                demux=True
            )
            
            exit_code = exec_result.exit_code
            
            if exit_code == 0:
                # Get final module count for success tracking
                final_count = get_module_count(db_name)
                modules_added = final_count - initial_count
                
                enhanced_logger(user_email, db_name, "module_installation_with_tracking", 
                               f"🖥️✅ Installation completed. Modules added: {modules_added} (Total: {final_count})")
                
                # Send success event with counts
                success_event = {
                    "type": f"{module_type}_complete",
                    "script": script_name,
                    "initial_count": initial_count,
                    "final_count": final_count,
                    "modules_added": modules_added,
                    "timestamp": time.time()
                }
                safe_add_log_entry(user_email, success_event)
                
                return True
            else:
                error_output = exec_result.stderr.decode('utf-8') if exec_result.stderr else "No error output"
                enhanced_logger(user_email, db_name, "module_installation_with_tracking", 
                               f"❌ Installation failed with exit code {exit_code}: {error_output}", "error")
                
                # Send error event
                error_event = {
                    "type": f"{module_type}_installation_failed",
                    "script": script_name,
                    "error": error_output,
                    "exit_code": exit_code,
                    "timestamp": time.time()
                }
                safe_add_log_entry(user_email, error_event)
                
                return False
                
    except Exception as e:
        enhanced_logger(user_email, db_name, "module_installation_with_tracking", 
                       f"Exception during installation: {e}", "error")
        
        # Send exception event
        exception_event = {
            "type": f"module_installation_exception",
            "script": script_name,
            "error": str(e),
            "timestamp": time.time()
        }
        safe_add_log_entry(user_email, exception_event)
        
        return False
		
def trigger_odoo_module_installation(db_name: str, script_name: str):
    """Legacy function - basic module installation without tracking"""
    try:
        logger.info(f"Triggering Odoo module installation for database '{db_name}' using script '{script_name}'...")
        
        validated_script, module_type = validate_installation_script(script_name, db_name)
        
        with get_docker_container() as container:
            exec_command = [
                "python3", f"/opt/odoo/provisioning_scripts/{validated_script}",
                "--database", db_name
            ]
            
            exec_result = container.exec_run(
                exec_command,
                stdout=True,
                stderr=True,
                stream=False,
                demux=True
            )
            
            exit_code = exec_result.exit_code
            
            if exit_code == 0:
                logger.info(f"Successfully completed Odoo module installation.")
                return True
            else:
                logger.error(f"Module installation failed with exit code {exit_code}")
                return False
                
    except Exception as e:
        logger.error(f"Failed to trigger Odoo installation: {e}")
        return False		

def trigger_odoo_module_installation_with_user_and_tracking(db_name: str, script_name: str, user_email: str, user_name: str, user_password: str, user_email_for_odoo: str, tracker):
    """Enhanced: Module installation with user creation and comprehensive tracking"""
    try:
        enhanced_logger(user_email, db_name, "module_installation_with_user", 
                       f"📦 Starting module installation with user creation: {script_name}")
        
        # Validate and determine module type
        try:
            validated_script, module_type = validate_installation_script(script_name, db_name)
            script_name = validated_script
        except Exception as e:
            module_type = "community" if "community" in script_name.lower() else "enterprise"
            enhanced_logger(user_email, db_name, "module_installation_with_user", 
                           f"Script validation warning: {e}", "warning")
        
        # Get initial module count
        initial_count = get_module_count(db_name)
        
        # Update progress based on module type
        progress = 60 if module_type == "enterprise" else 40
        tracker.set_status(user_email, f"installing_{module_type}_modules", progress, 
                          f"📦 Installing {module_type} modules and creating user...")
        
        # Send start event to log processor
        start_event = {
            "type": "modules_installing_with_user",
            "script": script_name,
            "module_type": module_type,
            "initial_count": initial_count,
            "user_creation": True,
            "timestamp": time.time()
        }
        safe_add_log_entry(user_email, start_event)
        
        # Execute installation with user creation using Docker
        try:
            with get_docker_container() as container:
                environment = {
                    "DB_NAME": db_name,
                    "HOST": config.db_host,
                    "PORT": str(config.db_port),
                    "USER": config.db_user, 
                    "PASSWORD": config.db_password,
                    "USER_EMAIL": user_email,
                    "USER_NAME": user_name,
                    "USER_PASSWORD": user_password
                }
                
                exec_command = f"python3 /opt/odoo/provisioning_scripts/{script_name} {db_name} {user_email} \"{user_name}\" \"{user_password}\""
                
                enhanced_logger(user_email, db_name, "module_installation_with_user", 
                               f"Executing: {exec_command}")
                
                exit_code, output = container.exec_run(
                    cmd=exec_command,
                    environment=environment
                )
                
                if exit_code == 0:
                    # Get final counts
                    final_count = get_module_count(db_name)
                    modules_added = final_count - initial_count
                    
                    enhanced_logger(user_email, db_name, "module_installation_with_user", 
                                   f"📦✅ {module_type.title()} modules and user creation completed. Modules added: {modules_added}")
                    
                    # Success event
                    success_event = {
                        "type": "modules_installed_with_user",
                        "script": script_name,
                        "module_type": module_type,
                        "initial_count": initial_count,
                        "final_count": final_count,
                        "modules_added": modules_added,
                        "user_creation": True,
                        "timestamp": time.time()
                    }
                    safe_add_log_entry(user_email, success_event)
                    
                    # Update tracker with completion
                    completed_progress = 80 if module_type == "enterprise" else 60
                    tracker.set_status(user_email, f"{module_type}_modules_with_user_ready", completed_progress, 
                                     f"{module_type.title()} modules installed and user created successfully")
                    
                    enhanced_logger(user_email, db_name, "module_installation_with_user", 
                                   f"📦✅ Successfully completed {module_type} module installation with user creation")
                    return True
                else:
                    error_output = output.decode('utf-8') if output else "No output"
                    error_msg = f"{module_type.title()} modules installation with user creation failed. Exit code: {exit_code}, Output: {error_output}"
                    
                    enhanced_logger(user_email, db_name, "module_installation_with_user", error_msg, "error")
                    tracker.set_status(user_email, "error", progress, error_msg)
                    raise Exception(error_msg)
                    
        except Exception as docker_error:
            enhanced_logger(user_email, db_name, "module_installation_with_user", 
                           f"Docker execution failed: {docker_error}", "error")
            return False
        
    except Exception as e:
        enhanced_logger(user_email, db_name, "module_installation_with_user", 
                       f"Failed to install modules with user creation: {e}", "error")
        
        # Send error event to log processor
        error_event = {
            "type": "modules_installation_with_user_failed",
            "script": script_name,
            "error": str(e),
            "timestamp": time.time()
        }
        safe_add_log_entry(user_email, error_event)
            
        return False

# ✅ NEW: Module installation with user config
def trigger_odoo_module_installation_with_user_config(
    db_name: str, script_name: str, user_email: str, user_name: str, 
    user_password: str, username: str, tracker) -> bool:
    """
    NEW: Trigger Odoo module installation with user creation using user-specific config
    
    This calls:
    - install_modules_users.py -c /workspace/{username}/database_config/odoo.conf
    - install_enterprise_modules_users.py -c /workspace/{username}/database_config/odoo.conf
    """
    try:
        module_type = "enterprise" if "enterprise" in script_name else "community"
        
        enhanced_logger(user_email, db_name, "modules_with_user_config", 
                       f"Installing {module_type} modules with user creation using user config for {username}")
        
        progress = 70 if module_type == "enterprise" else 50
        tracker.set_status(user_email, f"installing_{module_type}_modules_with_user_config", progress, 
                          f"📦✅ Installing {module_type} modules and creating user with config...")
        
        # Send start event to log processor
        start_event = {
            "type": "modules_installing_with_user_config",
            "moduleType": module_type,
            "script": script_name,
            "user_config": f"/workspace/{username}/database_config/odoo.conf",
            "user_creation": True,
            "phase": 4 if module_type == "enterprise" else 3,
            "timestamp": time.time(),
            "user_email": user_email
        }
        
        safe_add_log_entry(user_email, start_event)
        
        # Execute module installation with user creation using user config
        with get_docker_container() as odoo_container:
            environment = {
                "DB_NAME": db_name,
                "HOST": config.db_host,
                "PORT": str(config.db_port),
                "USER": config.db_user, 
                "PASSWORD": config.db_password,
                # User creation parameters
                "USER_EMAIL": user_email,
                "USER_NAME": user_name,
                "USER_PASSWORD": user_password
            }
            
            # ✅ CRITICAL: Use -c parameter with user-specific config
            # Set config file via environment variable instead of -c parameter
            environment["ODOO_RC"] = f"/workspace/{username}/database_config/odoo.conf"
            command = f"python3 /usr/local/bin/{script_name} {db_name} {user_email} \"{user_name}\" \"{user_password}\""
                        
            enhanced_logger(user_email, db_name, "modules_with_user_config", 
                           f"Executing: {command}")

            exit_code, output = odoo_container.exec_run(
                cmd=command,
                environment=environment
            )

            if exit_code == 0:
                enhanced_logger(user_email, db_name, "modules_with_user_config", 
                               f"🖥️🏢 {module_type.title()} modules installation with user creation using user config completed successfully")
                
                # Success event
                success_event = {
                    "type": "modules_installed_with_user_config",
                    "moduleType": module_type,
                    "script": script_name,
                    "user_config": f"/workspace/{username}/database_config/odoo.conf",
                    "user_creation": True,
                    "phase": 4 if module_type == "enterprise" else 3,
                    "timestamp": time.time(),
                    "user_email": user_email
                }
                
                safe_add_log_entry(user_email, success_event)
                
                tracker.set_status(user_email, f"{module_type}_modules_completed_with_user_config", 
                                  progress + 10, f"✅ {module_type.title()} modules installed with user config")
                
                return True
            else:
                error_output = output.decode('utf-8') if output else "No output"
                error_msg = f"{module_type.title()} modules installation with user config failed. Exit code: {exit_code}, Output: {error_output}"
                
                enhanced_logger(user_email, db_name, "modules_with_user_config", error_msg, "error")
                
                # Error event
                error_event = {
                    "type": "modules_error_with_user_config",
                    "moduleType": module_type,
                    "script": script_name,
                    "user_config": f"/workspace/{username}/database_config/odoo.conf",
                    "error": error_msg,
                    "phase": 4 if module_type == "enterprise" else 3,
                    "timestamp": time.time(),
                    "user_email": user_email
                }
                
                safe_add_log_entry(user_email, error_event)
                
                tracker.set_status(user_email, f"{module_type}_modules_error_with_user_config", 0, 
                                  f"❌ {module_type.title()} modules installation failed")
                
                return False
                
    except Exception as e:
        module_type = "enterprise" if "enterprise" in script_name else "community"
        error_msg = f"Exception during {module_type} modules installation with user config: {str(e)}"
        enhanced_logger(user_email, db_name, "modules_with_user_config", error_msg, "error")
        
        # Exception event
        exception_event = {
            "type": "modules_exception_with_user_config",
            "moduleType": module_type,
            "script": script_name,
            "user_config": f"/workspace/{username}/database_config/odoo.conf",
            "error": error_msg,
            "phase": 4 if module_type == "enterprise" else 3,
            "timestamp": time.time(),
            "user_email": user_email
        }
        
        safe_add_log_entry(user_email, exception_event)
        
        tracker.set_status(user_email, f"{module_type}_modules_exception_with_user_config", 0, 
                          f"❌ Exception: {error_msg}")
        
        return False

# ===================================================================
# SECTION 10: WORKSPACE INTEGRATION (Lines 1601-1700)
# ===================================================================

# Workspace integration functions (LEGACY)
# These are already defined above in the CodeServerWorkspaceProvisioner class
# Keeping the standalone versions for backward compatibility

# ===================================================================
# SECTION 11: MAIN PROVISIONING WORKFLOWS (Lines 1701-2000)
# ===================================================================



def provision_complete_user_environment(db_name: str, user_email: str, user_name: str, user_password: str, tracker):
    """LEGACY: Complete environment provisioning with shared code server workspace integration"""
    try:
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Starting complete environment provisioning with shared code server workspace")
        
        # Validate prerequisites
        if not validate_module_installation_prereqs(db_name, user_email):
            raise Exception("Prerequisites validation failed")
        
        # Phase 0: Odoo DB Initialization (preserved exactly)
        enhanced_logger(user_email, db_name, "environment_provisioning", "Phase 0: Initializing Odoo DB structure")
        if not trigger_odoo_db_initialization(db_name, user_email, tracker):
            raise Exception("Odoo DB initialization failed")
        
        enhanced_logger(user_email, db_name, "environment_provisioning", "Waiting 5 seconds for initialization to stabilize...")
        time.sleep(5)
        
        # Phase 1: Install Basic Foundation Modules (preserved exactly)
        enhanced_logger(user_email, db_name, "environment_provisioning", "Phase 1: Installing basic foundation modules")
        if not trigger_basic_modules_installation_with_tracking(db_name, user_email, tracker):
            raise Exception("Basic modules installation failed")
        
        enhanced_logger(user_email, db_name, "environment_provisioning", "Waiting 15 seconds for Phase 1 to stabilize...")
        time.sleep(15)
        
        # Comprehensive admin user verification (preserved exactly)
        enhanced_logger(user_email, db_name, "environment_provisioning", "Comprehensive admin user verification after Phase 1...")
        if not verify_admin_user_ready(db_name, user_email, max_wait=120):
            raise Exception("Admin user not ready after basic modules installation")
        
        safe_add_log_entry(user_email, {
            "type": "foundation_complete",
            "message": "Phase 1 complete: Foundation and admin user ready for Phase 2",
            "phase": 1,
            "timestamp": time.time()
        })
        
        enhanced_logger(user_email, db_name, "environment_provisioning", "Additional 10-second stabilization before Phase 2...")
        time.sleep(10)
        
        # Phase 2: Install Core Business Modules with User Creation (preserved exactly)
        enhanced_logger(user_email, db_name, "environment_provisioning", "Phase 2: Installing core business modules and creating user")
        if not trigger_odoo_module_installation_with_user_and_tracking(
            db_name, "install_modules_users.py", user_email, user_name, user_password, user_email, tracker):
            raise Exception("Core modules installation and user creation failed")
        
        # Verify user creation was successful (preserved exactly)
        enhanced_logger(user_email, db_name, "environment_provisioning", "Verifying user creation success...")
        if not verify_user_creation_success(db_name, user_email):
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "User creation verification failed - attempting to continue", "warning")
        
        # Phase 3: Install Enterprise Modules (preserved exactly)
        enhanced_logger(user_email, db_name, "environment_provisioning", "Phase 3: Installing enterprise modules")
        if not trigger_odoo_module_installation_with_user_and_tracking(
            db_name, "install_enterprise_modules_users.py", user_email, user_name, user_password, user_email, tracker):
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "Enterprise modules installation failed - continuing", "warning")
        
        # Phase 4: Code Server Workspace Integration (preserved exactly)
        enhanced_logger(user_email, db_name, "environment_provisioning", "Phase 4: Code server workspace integration")
        
        safe_username = user_email.split('@')[0].replace('.', '_').replace('-', '_')
        workspace_provisioner = CodeServerWorkspaceProvisioner(config)
        workspace_success = False
        
        try:
            workspace_success = workspace_provisioner.provision_user_workspace_access(
                user_email, safe_username, user_name, db_name, tracker
            )
            if workspace_success:
                enhanced_logger(user_email, db_name, "environment_provisioning", 
                               "🖥️✅ Code server workspace integration completed successfully")
            else:
                enhanced_logger(user_email, db_name, "environment_provisioning", 
                               "⚠️ Code server workspace integration failed", "warning")
        except Exception as workspace_error:
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           f"⚠️ Code server workspace integration failed: {workspace_error}", "warning")
        
        # Final completion tracking (preserved exactly)
        try:
            # Get final module count for completion tracking
            total_installed, ce_modules, enterprise_modules = get_module_count_by_type(db_name)
            
            workspace_info = f"workspace_path='/workspace/{safe_username}', " if workspace_success else ""
            
            tracker.set_status(user_email, "completed", 100, 
                              f"🖥️✅ Environment ready! Database: {db_name}, CE: {ce_modules}, Enterprise: {enterprise_modules}, {workspace_info}Access your BM1 AI CodeCopilot environment now!")
            
            safe_add_log_entry(user_email, {
                "type": "provisioning_completed",
                "message": f"🤖✅ Complete BM1 AI CodeCopilot environment ready! Database: {db_name}, CE: {ce_modules}, Enterprise: {enterprise_modules}, {workspace_info}",
                "user_email": user_email,
                "database": db_name,
                "code_server": "shared_instance",
                "workspace": f"{config.shared_workspace_base}/{safe_username}" if workspace_success else "shared",
                "completion_time": time.time(),
                "timestamp": time.time()
            })
            
        except Exception as count_error:
            workspace_info = f"workspace_path='/workspace/{safe_username}', " if workspace_success else ""
            
            tracker.set_status(user_email, "completed", 100, 
                              f"💻✅ Environment ready! Database: {db_name}, {workspace_info}Access your BM1 AI CodeCopilot environment now!")
            
            safe_add_log_entry(user_email, {
                "type": "provisioning_completed",
                "message": f"🤖✅ Complete BM1 AI CodeCopilot environment ready! Database: {db_name}, {workspace_info}",
                "user_email": user_email,
                "database": db_name,
                "code_server": "shared_instance",
                "workspace": f"{config.shared_workspace_base}/{safe_username}" if workspace_success else "shared",
                "completion_time": time.time(),
                "timestamp": time.time()
            })
            
            enhanced_logger(user_email, db_name, "environment_provisioning",
                           f"Could not get final module count: {count_error}", "warning")
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "🎉 Complete environment provisioning SUCCESSFUL!")
        
        return True
        
    except Exception as e:
        # LOG FULL TRACEBACK for debugging (preserved exactly)
        error_msg = f"Complete environment provisioning failed: {str(e)}"
        tb = traceback.format_exc()
        enhanced_logger(user_email, db_name, "environment_provisioning", f"{error_msg}\nFull Traceback:\n{tb}", "error")
        
        handle_provisioning_error_enhanced(user_email, tracker, f"{error_msg}\n{tb}", "complete_provisioning_workflow", {
            "database": db_name,
            "user_name": user_name
        })
        
        return False

def provision_user_environment(db_name: str, user_email: str, user_name: str, user_password: str):
    """Legacy function - basic environment provisioning without tracking"""
    try:
        logger.info(f"Starting basic environment provisioning for {user_email}")
        
        # Basic modules installation
        if not trigger_odoo_module_installation_with_tracking(db_name, "install_basic_modules.py", user_email, None):
            raise Exception("Basic modules installation failed")
        
        # Core modules with user creation
        if not trigger_odoo_module_installation_with_user_and_tracking(
            db_name, "install_modules_users.py", user_email, user_name, user_password, user_email, None):
            raise Exception("Core modules installation and user creation failed")
        
        logger.info(f"Environment provisioning completed for {user_email}")
        return True
        
    except Exception as e:
        logger.error(f"Environment provisioning failed for {user_email}: {e}")
        return False


@provisioning_performance_monitor("complete_environment_with_phase_0")
def provision_complete_user_environment_with_phase_0(db_name: str, user_email: str, user_name: str, user_password: str, tracker):
    """
    Complete BM1 AI CodeCopilot provisioning WITH Phase 0 user config integration
    """
    try:
        # ===================================================================
        # PHASE 0: USER WORKSPACE & CONFIG CREATION (FIRST)
        # ===================================================================
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Phase 0: Creating user workspace and config FIRST")
        
        # Extract username from database name
        username = extract_username_from_db(db_name)
        if not username:
            raise Exception(f"Could not extract username from database name: {db_name}")
        
        # STEP 1: Create user workspace ecosystem
        tracker.set_status(user_email, "workspace_creation", 20, 
                          "Creating complete user workspace ecosystem...")
        
        workspace_provisioner = CompleteUserWorkspaceProvisioner(config)
        if not workspace_provisioner.create_complete_user_workspace_ecosystem(user_email, username):
            raise Exception("Phase 0: User workspace creation failed")
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "🔗✅ User workspace ecosystem created successfully")
        
        # STEP 2: Fix ownership for Odoo access (NEW)
        tracker.set_status(user_email, "ownership_sync", 25, 
                          "Synchronizing workspace permissions for container access...")
        
        ownership_success = workspace_provisioner.fix_workspace_ownership_for_odoo_access(user_email, username)
        
        if ownership_success:
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "🔗✅ Workspace ownership synchronized successfully")
        else:
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "⚠️ Ownership fix failed, attempting config creation anyway", "warning")
        
        # STEP 3: Create user-specific odoo.conf
        tracker.set_status(user_email, "user_config_creation", 30, 
                          "Creating user-specific Odoo configuration...")
        
        config_creator = UserConfigCreator(config)
        if not config_creator.create_user_config_via_entrypoint(username, db_name, user_email):
            raise Exception("Phase 0: User config creation failed")
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "🏭✅ Phase 0 complete: User workspace and config ready")
        
        # ===================================================================
        # PHASE 1: DATABASE CREATION (PRESERVED FROM ORIGINAL)
        # ===================================================================
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Phase 1: Database and role creation")
        
        # Create database and role with tracking
        role_name = f"userrole_{username}"
        user_password_final = user_password or f"userpass_{username}"
        
        if not create_user_database_and_role_with_tracking(db_name, role_name, user_password_final, user_email, tracker):
            raise Exception("Database and role creation failed")
        
        # ===================================================================
        # PHASE 2: FOUNDATION MODULES WITH USER CONFIG (ENHANCED)
        # ===================================================================
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Phase 2: Installing foundation modules with user config")
        
        # ✅ NEW: Use trigger_basic_modules_installation_with_user_config instead
        if not trigger_basic_modules_installation_with_user_config(db_name, user_email, username, tracker):
            raise Exception("Foundation modules installation with user config failed")
            
        safe_add_log_entry(user_email, {
            "type": "foundation_complete",
            "message": "Phase 2 complete: Foundation and admin user ready for Phase 3",
            "phase": 2,
            "timestamp": time.time()
        })
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Additional 10-second stabilization before Phase 3...")
        time.sleep(10)
        
        # ===================================================================
        # PHASE 3: CORE MODULES + USER CREATION WITH USER CONFIG (ENHANCED)
        # ===================================================================
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Phase 3: Installing core business modules and creating user with user config")
        
        # ✅ NEW: Use trigger_odoo_module_installation_with_user_config instead
        if not trigger_odoo_module_installation_with_user_config(
            db_name, "install_modules_users.py", user_email, user_name, user_password, username, tracker):
            raise Exception("Core modules installation and user creation with user config failed")
        
        # Verify user creation was successful (preserved exactly)
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Verifying user creation success...")
        if not verify_user_creation_success(db_name, user_email):
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "User creation verification failed - attempting to continue", "warning")
        
        # ===================================================================
        # PHASE 4: ENTERPRISE MODULES WITH USER CONFIG (ENHANCED)
        # ===================================================================
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Phase 4:🏢📦✅ Installing enterprise modules with user config")
        
        # ✅ NEW: Use trigger_odoo_module_installation_with_user_config for enterprise
        if not trigger_odoo_module_installation_with_user_config(
            db_name, "install_enterprise_modules_users.py", user_email, user_name, user_password, username, tracker):
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "Enterprise modules installation failed - continuing", "warning")
        

        # ===================================================================
        # PHASE 5: WORKSPACE INTEGRATION & COMPLETION (FIXED LIBRECHAT)
        # ===================================================================
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Phase 5:📋🔗✅ Finalizing workspace integration with LibreChat auto-login")
        
        # Setup database integration in workspace (preserved exactly)
        safe_username = user_email.split('@')[0].replace('.', '_').replace('-', '_')
        workspace_success = False
        
        try:
            _setup_database_integration(safe_username, db_name, user_email)
            workspace_success = True
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "🔗📦✅ Database integration completed successfully")
        except Exception as workspace_error:
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           f"⚠️ Database integration failed: {workspace_error}", "warning")
        
        # 🤖 FIXED: LibreChat Session Creation with proper async handling
        librechat_success = False
        
        # Send creating event (matches your JavaScript case)
        safe_add_log_entry(user_email, {
            "type": "librechat_session_creating",  # ✅ MATCHES JS: 'librechat_session_creating'
            "message": "📋 Creating Librechat X 🤖 AI Assistant auto-login session...",
            "phase": 5,
            "timestamp": time.time()
        })
        
        try:
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "📋 Creating LibreChat session for auto-login...")
            
            session_manager = LibreChatSessionManager()
            
            # ✅ FIXED: Use asyncio.run() to handle async call in sync function
            librechat_success = asyncio.run(session_manager.create_user_session(
                user_email=user_email,
                username=username,
                temp_password=user_password  # ✅ USER'S ACTUAL PASSWORD
            ))
            
            if librechat_success:
                enhanced_logger(user_email, db_name, "environment_provisioning", 
                               "📋 ✅ LibreChat session created - Auto-login enabled")
                
                # Send success event (matches your JavaScript case)
                safe_add_log_entry(user_email, {
                    "type": "librechat_session_created",  # ✅ MATCHES JS: 'librechat_session_created'
                    "message": "📋 ✅ AI Assistant auto-login session created successfully",
                    "phase": 5,
                    "timestamp": time.time()
                })
                
            else:
                enhanced_logger(user_email, db_name, "environment_provisioning", 
                               "⚠️ LibreChat session creation failed - Manual login required", "warning")
                
                # Send failure event (matches your JavaScript case)
                safe_add_log_entry(user_email, {
                    "type": "librechat_session_failed",  # ✅ MATCHES JS: 'librechat_session_failed'
                    "message": "⚠️ AI Assistant auto-login setup failed - manual login required",
                    "phase": 5,
                    "timestamp": time.time()
                })
                
        except Exception as librechat_error:
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           f"⚠️ LibreChat session creation failed: {librechat_error}", "warning")
            librechat_success = False
            
            # Send failure event for exceptions
            safe_add_log_entry(user_email, {
                "type": "librechat_session_failed",  # ✅ MATCHES JS: 'librechat_session_failed'
                "message": f"⚠️ AI Assistant auto-login failed: {librechat_error}",
                "phase": 5,
                "timestamp": time.time()
            })
        
        # Final completion tracking (enhanced with LibreChat status)
        try:
            # Get final module count for completion tracking
            total_installed, ce_modules, enterprise_modules = get_module_count_by_type(db_name)
            
            workspace_info = f"workspace_path='/workspace/{safe_username}', " if workspace_success else ""
            user_config_info = f"user_config='/workspace/{username}/database_config/odoo.conf', "
            librechat_info = f"librechat_auto_login={'enabled' if librechat_success else 'manual'}, "
            
            tracker.set_status(user_email, "completed", 100, 
                              f"🏭 ✅ Environment ready! Database: {db_name}, CE: {ce_modules}, Enterprise: {enterprise_modules}, {user_config_info}{workspace_info}{librechat_info}Access your BM1 AI CodeCopilot environment now!")
            
            # ✅ FIXED: Enhanced completion event with LibreChat status for JavaScript
            safe_add_log_entry(user_email, {
                "type": "provisioning_completed_with_phase_0",
                "message": f"✅ Complete 🤖 BM1 AI CodeCopilot environment ready! Database: {db_name}, CE: {ce_modules}, Enterprise: {enterprise_modules}, {user_config_info}{workspace_info}{librechat_info}",
                "user_email": user_email,
                "database": db_name,
                "workspace": f"{config.shared_workspace_base}/{safe_username}",
                "user_config": f"/workspace/{username}/database_config/odoo.conf",
                "ownership_fix": "applied" if ownership_success else "failed",
                "librechat_auto_login": librechat_success,  # ✅ MATCHES JS: hasLibreChatAutoLogin
                "code_server": "shared",  # ✅ MATCHES JS: hasCodeServer check
                "completion_time": time.time(),
                "timestamp": time.time()
            })
            
        except Exception as count_error:
            # Fallback completion without module count (enhanced with LibreChat status)
            workspace_info = f"workspace_path='/workspace/{safe_username}', " if workspace_success else ""
            user_config_info = f"user_config='/workspace/{username}/database_config/odoo.conf', "
            librechat_info = f"librechat_auto_login={'enabled' if librechat_success else 'manual'}, "
            
            tracker.set_status(user_email, "completed", 100, 
                              f"🏭 ✅ Environment ready! Database: {db_name}, {user_config_info}{workspace_info}{librechat_info}Access your BM1 AI CodeCopilot environment now!")
            
            # ✅ FIXED: Fallback completion event with LibreChat status
            safe_add_log_entry(user_email, {
                "type": "provisioning_completed_with_phase_0",
                "message": f"🏭 ✅ Complete BM1 AI CodeCopilot environment ready! Database: {db_name}, {user_config_info}{workspace_info}{librechat_info}",
                "user_email": user_email,
                "database": db_name,
                "workspace": f"{config.shared_workspace_base}/{safe_username}",
                "user_config": f"/workspace/{username}/database_config/odoo.conf",
                "ownership_fix": "applied" if ownership_success else "failed",
                "librechat_auto_login": librechat_success,  # ✅ MATCHES JS: hasLibreChatAutoLogin
                "code_server": "shared",  # ✅ MATCHES JS: hasCodeServer check
                "completion_time": time.time(),
                "timestamp": time.time()
            })
            
            enhanced_logger(user_email, db_name, "environment_provisioning",
                           f"Could not get final module count: {count_error}", "warning")
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "🎉🤖 Complete provisioning with Phase 0 user config integration + LibreChat auto-login SUCCESSFUL 🍾🍾 🥂🥂 !!!")
        
        return True  # ✅ FIXED: Complete return statement
        
    except Exception as e:
        # LOG FULL TRACEBACK for debugging (preserved exactly)
        error_msg = f"Enhanced provisioning with Phase 0 failed: {str(e)}"
        tb = traceback.format_exc()
        enhanced_logger(user_email, db_name, "environment_provisioning", f"{error_msg}\nFull Traceback:\n{tb}", "error")
        
        handle_provisioning_error_enhanced(user_email, tracker, f"{error_msg}\n{tb}", "phase_0_provisioning_workflow", {
            "database": db_name,
            "user_name": user_name,
            "username": username if 'username' in locals() else 'unknown'
        })
        
        return False  # ✅ FIXED: Complete return statement

# ===================================================================
# SECTION 12: INITIALIZATION (Lines 2001-2100)
# ===================================================================

# ✅ ENHANCED: Configuration logging statements - Add Phase 0 info
logger.info(f"✅ BM1 AI CodeCopilot Provisioning Service initialized with configuration:")
logger.info(f"  - DB Host: {config.db_host}:{config.db_port}")
logger.info(f"  - DB User: {config.db_user}")
logger.info(f"  - Container: {config.odoo_container_name}")
logger.info(f"  - Database URL: {'✅ Set' if config.database_url else '❌ Missing'}")
logger.info(f"  - Timeouts: DB={config.db_connection_timeout}s, Provisioning={config.provisioning_timeout}s, Module Install={config.module_install_timeout}s")
logger.info(f"  - Workspace: {config.shared_workspace_base}")
logger.info(f"🔢 Dynamic Module Counting: ENABLED - Real-time feedback during provisioning")
logger.info(f"📊 Performance Monitoring: ENABLED - Advanced observability and tracking")
logger.info(f"🔍 Structured Logging: ENABLED - Complete context in all log entries")
logger.info(f"🛡️ Enhanced Error Handling: ENABLED - Comprehensive error recovery and reporting")
logger.info(f"🔄 Retry Logic: ENABLED - {config.max_retries} retries with {config.backoff_multiplier}x backoff")
logger.info(f"🖥️ Code Server Integration: ENABLED - Personal development environments per user")
logger.info(f"🚀 Phase 0 User Config: ENABLED - User-specific odoo.conf creation")
logger.info(f"🎯 User Isolation: ENABLED - Complete workspace and configuration separation")
logger.info(f"✅ BM1 AI CodeCopilot Provisioning Service ready for production deployment with Phase 0 user isolation")

        

# ✅ ENHANCED: provision_complete_user_environment_enhanced() - Call Phase 0 first
@performance_monitor("environment_provisioning")
@provisioning_performance_monitor("complete_environment_enhanced")
def provision_complete_user_environment_enhanced(db_name: str, user_email: str, user_name: str, user_password: str, tracker):
    """
    ✅ ENHANCED: Complete BM1 AI CodeCopilot provisioning with shared code server workspace integration
    
    This is the enhanced function that main.py currently calls.
    It includes all existing Odoo provisioning PLUS shared code server workspace setup.
    
    ✅ ENHANCEMENT: Now calls Phase 0 workspace creation FIRST for user isolation
    """
    try:
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Starting enhanced environment provisioning with shared code server workspace")
        
        # Extract username for workspace creation
        username = extract_username_from_db(db_name)
        if not username:
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "Warning: Could not extract username, proceeding without Phase 0", "warning")
        
        # Validate prerequisites
        if not validate_module_installation_prereqs(db_name, user_email):
            raise Exception("Prerequisites validation failed")
        
        # ===================================================================
        # ✅ NEW: OPTIONAL PHASE 0 INTEGRATION
        # If username extracted successfully, create workspace + config first
        # ===================================================================
        
        if username:
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "Phase 0: Creating user workspace ecosystem and config")
            
            # STEP 1: Create complete workspace ecosystem
            workspace_provisioner = CompleteUserWorkspaceProvisioner(config)
            if workspace_provisioner.create_complete_user_workspace_ecosystem(user_email, username):
                tracker.set_status(user_email, "workspace_creation", 15, 
                                  f"✅ Workspace ecosystem created for {username}")
                
                # STEP 2: Create user-specific odoo.conf via simple_entrypoint.sh
                config_creator = UserConfigCreator(config)
                if config_creator.create_user_config_via_entrypoint(username, db_name, user_email):
                    tracker.set_status(user_email, "user_config_creation", 20, 
                                      f"✅ User config created: /workspace/{username}/database_config/odoo.conf")
                    
                    enhanced_logger(user_email, db_name, "environment_provisioning", 
                                   "✅ Phase 0 completed: User workspace and config ready")
                    
                    # ✅ ENHANCED: Use user-config aware functions if Phase 0 succeeded
                    use_user_config = True
                else:
                    enhanced_logger(user_email, db_name, "environment_provisioning", 
                                   "⚠️ User config creation failed, proceeding with standard provisioning", "warning")
                    use_user_config = False
            else:
                enhanced_logger(user_email, db_name, "environment_provisioning", 
                               "⚠️ Workspace creation failed, proceeding with standard provisioning", "warning")
                use_user_config = False
        else:
            use_user_config = False
        
        # Phase 0: Odoo DB Initialization (preserved exactly)
        enhanced_logger(user_email, db_name, "environment_provisioning", "Phase 1: Initializing Odoo DB structure")
        if not trigger_odoo_db_initialization(db_name, user_email, tracker):
            raise Exception("Odoo DB initialization failed")
        
        enhanced_logger(user_email, db_name, "environment_provisioning", "Waiting 5 seconds for initialization to stabilize...")
        time.sleep(5)
        
        # Phase 1: Install Basic Foundation Modules (enhanced with user config if available)
        enhanced_logger(user_email, db_name, "environment_provisioning", "Phase 2: Installing basic foundation modules")
        
        # ✅ ENHANCED: Use user config if available, otherwise use standard method
        if use_user_config and username:
            if not trigger_basic_modules_installation_with_user_config(db_name, user_email, username, tracker):
                enhanced_logger(user_email, db_name, "environment_provisioning", 
                               "User config basic modules failed, falling back to standard", "warning")
                if not trigger_basic_modules_installation_with_tracking(db_name, user_email, tracker):
                    raise Exception("Basic modules installation failed")
        else:
            if not trigger_basic_modules_installation_with_tracking(db_name, user_email, tracker):
                raise Exception("Basic modules installation failed")
        
        enhanced_logger(user_email, db_name, "environment_provisioning", "Waiting 15 seconds for Phase 2 to stabilize...")
        time.sleep(15)
        
        # Comprehensive admin user verification (preserved exactly)
        enhanced_logger(user_email, db_name, "environment_provisioning", "Comprehensive admin user verification after Phase 2...")
        if not verify_admin_user_ready(db_name, user_email, max_wait=120):
            raise Exception("Admin user not ready after basic modules installation")
        
        safe_add_log_entry(user_email, {
            "type": "foundation_complete",
            "message": "Phase 2 complete: Foundation and admin user ready for Phase 3",
            "phase": 2,
            "timestamp": time.time()
        })
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Additional 10-second stabilization before Phase 3...")
        time.sleep(10)
        
        # ===================================================================
        # PHASE 3: CORE MODULES + USER CREATION WITH USER CONFIG (ENHANCED)
        # ===================================================================
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Phase 3: Installing core business modules and creating user with user config")
        
        # ✅ NEW: Use trigger_odoo_module_installation_with_user_config instead
        if not trigger_odoo_module_installation_with_user_config(
            db_name, "install_modules_users.py", user_email, user_name, user_password, username, tracker):
            raise Exception("Core modules installation and user creation with user config failed")
        
        # Verify user creation was successful (preserved exactly)
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Verifying user creation success...")
        if not verify_user_creation_success(db_name, user_email):
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "User creation verification failed - attempting to continue", "warning")
        
        # ===================================================================
        # PHASE 4: ENTERPRISE MODULES WITH USER CONFIG (ENHANCED)
        # ===================================================================
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Phase 4: Installing enterprise modules with user config")
        
        # ✅ NEW: Use trigger_odoo_module_installation_with_user_config for enterprise
        if not trigger_odoo_module_installation_with_user_config(
            db_name, "install_enterprise_modules_users.py", user_email, user_name, user_password, username, tracker):
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "Enterprise modules installation failed - continuing", "warning")
        
        # ===================================================================
        # PHASE 5: WORKSPACE INTEGRATION & COMPLETION (PRESERVED)
        # ===================================================================
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "Phase 5: Finalizing workspace integration")
        
        # Setup database integration in workspace (preserved exactly)
        safe_username = user_email.split('@')[0].replace('.', '_').replace('-', '_')
        workspace_success = False
        
        try:
            _setup_database_integration(safe_username, db_name, user_email)
            workspace_success = True
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           "🔗✅ Database integration completed successfully")
        except Exception as workspace_error:
            enhanced_logger(user_email, db_name, "environment_provisioning", 
                           f"⚠️ Database integration failed: {workspace_error}", "warning")
        
        # Final completion tracking (preserved exactly)
        try:
            # Get final module count for completion tracking
            total_installed, ce_modules, enterprise_modules = get_module_count_by_type(db_name)
            
            workspace_info = f"workspace_path='/workspace/{safe_username}', " if workspace_success else ""
            user_config_info = f"user_config='/workspace/{username}/database_config/odoo.conf', "
            
            tracker.set_status(user_email, "completed", 100, 
                              f"🖥️✅ Environment ready! Database: {db_name}, CE: {ce_modules}, Enterprise: {enterprise_modules}, {user_config_info}{workspace_info}Access your BM1 AI CodeCopilot environment now!")
            
            safe_add_log_entry(user_email, {
                "type": "provisioning_completed_with_phase_0",
                "message": f"🤖✅ Complete BM1 AI CodeCopilot environment ready! Database: {db_name}, CE: {ce_modules}, Enterprise: {enterprise_modules}, {user_config_info}{workspace_info}",
                "user_email": user_email,
                "database": db_name,
                "workspace": f"{config.shared_workspace_base}/{safe_username}",
                "user_config": f"/workspace/{username}/database_config/odoo.conf",
                "completion_time": time.time(),
                "timestamp": time.time()
            })
            
        except Exception as count_error:
            # Fallback completion without module count
            workspace_info = f"workspace_path='/workspace/{safe_username}', " if workspace_success else ""
            user_config_info = f"user_config='/workspace/{username}/database_config/odoo.conf', "
            
            tracker.set_status(user_email, "completed", 100, 
                              f"🏭✅ Environment ready! Database: {db_name}, {user_config_info}{workspace_info}Access your BM1 AI CodeCopilot environment now!")
            
            safe_add_log_entry(user_email, {
                "type": "provisioning_completed_with_phase_0",
                "message": f"🏭🤖✅ Complete BM1 AI CodeCopilot environment ready! Database: {db_name}, {user_config_info}{workspace_info}",
                "user_email": user_email,
                "database": db_name,
                "workspace": f"{config.shared_workspace_base}/{safe_username}",
                "user_config": f"/workspace/{username}/database_config/odoo.conf",
                "completion_time": time.time(),
                "timestamp": time.time()
            })
            
            enhanced_logger(user_email, db_name, "environment_provisioning",
                           f"Could not get final module count: {count_error}", "warning")
        
        enhanced_logger(user_email, db_name, "environment_provisioning", 
                       "🎉🏭🤖Complete provisioning with Phase 0 user config integration SUCCESSFUL!")
        
        return True
        
    except Exception as e:
        # LOG FULL TRACEBACK for debugging (preserved exactly)
        error_msg = f"Enhanced provisioning with Phase 0 failed: {str(e)}"
        tb = traceback.format_exc()
        enhanced_logger(user_email, db_name, "environment_provisioning", f"{error_msg}\nFull Traceback:\n{tb}", "error")
        
        handle_provisioning_error_enhanced(user_email, tracker, f"{error_msg}\n{tb}", "phase_0_provisioning_workflow", {
            "database": db_name,
            "user_name": user_name,
            "username": username if 'username' in locals() else 'unknown'
        })
        
        return False