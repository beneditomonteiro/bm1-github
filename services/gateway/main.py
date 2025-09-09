# FILE: services/gateway/main.py
# PURPOSE: Enhanced BM1 AI CodeCopilot Gateway with User Context Propagation - FIXED VERSION

import asyncio
import json
import logging
import os
import socket
import subprocess
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, AsyncGenerator, Set, Any

import docker
import httpx
import jwt
import redis
from fastapi import FastAPI, WebSocket, HTTPException, WebSocketDisconnect, Depends, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from fastapi.responses import StreamingResponse


logger = logging.getLogger(__name__)

# ============================================================================
# FIXED: Add Missing UserContext Class
# ============================================================================

class UserContext(BaseModel):
    """User context for authenticated requests"""
    id: str
    email: str
    username: str
    full_name: str
    database_name: str
    workspace_path: str
    user_type: str = "developer"
    is_active: bool = True

# ============================================================================
# FIXED: Single UserContextPropagation Class (Consolidated)
# ============================================================================

class UserContextPropagation:
    """Handles user context propagation to backend services"""
    
    # Service URL mappings
    SERVICE_URLS = {
        "llm": os.getenv('LLM_SERVICE_URL', 'http://llm:8001'),
        "rag": os.getenv('RAG_SERVICE_URL', 'http://rag:8002'),
        "auditor": os.getenv('AUDITOR_SERVICE_URL', 'http://auditor:8003'),
        "feedback": os.getenv('FEEDBACK_SERVICE_URL', 'http://feedback:8004'),
    }
    
    @staticmethod
    def create_user_headers(user_context: Optional[UserContext]) -> Dict[str, str]:
        """Create headers with user context for service calls"""
        headers = {"Content-Type": "application/json"}
        
        if user_context:
            headers.update({
                # ✅ STANDARDIZED - lowercase with dashes to match LLM expectations
                "x-bm1-user-email": user_context.email,
                "x-bm1-user-database": user_context.database_name, 
                "x-bm1-user-workspace": user_context.workspace_path,
                "x-bm1-safe-username": user_context.username,  # ✅ FIXED NAME
                "x-bm1-user-id": user_context.id,
                "x-bm1-user-type": user_context.user_type
                })
            
        return headers
    
    @staticmethod
    async def call_service_with_context(
        service_name: str,
        endpoint: str,
        user_context: Optional[UserContext],
        method: str = "POST",
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        timeout: float = 120.0
    ) -> Dict[str, Any]:
        """Call backend service with user context headers"""
        
        # Get service URL
        service_url = UserContextPropagation.SERVICE_URLS.get(service_name)
        if not service_url:
            raise HTTPException(
                status_code=500, 
                detail=f"Unknown service: {service_name}"
            )
        
        # Create headers with user context
        headers = UserContextPropagation.create_user_headers(user_context)
        
        # Build full URL
        full_url = f"{service_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        # Log the request for debugging
        logger.info(f"Calling {method} {full_url} with user context: {user_context.email if user_context else 'anonymous'}")
        
         # 👇 ADD YOUR ENHANCED LOGGING HERE GEMINI
        logger.error("🔄 GATEWAY DEBUG: Sending headers to RAG service:")
        logger.error(f"  📧 x-bm1-user-email: {headers.get('x-bm1-user-email', 'MISSING')}")
        logger.error(f"  📁 x-bm1-user-workspace: {headers.get('x-bm1-user-workspace', 'MISSING')}")
        logger.error(f"  🗄️ x-bm1-user-database: {headers.get('x-bm1-user-database', 'MISSING')}")
            
         
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                
                if method == "GET":
                    response = await client.get(full_url, headers=headers, params=params)
                elif method == "POST":
                    response = await client.post(full_url, headers=headers, json=data, params=params)
                elif method == "PUT":
                    response = await client.put(full_url, headers=headers, json=data, params=params)
                elif method == "DELETE":
                    response = await client.delete(full_url, headers=headers, params=params)
                else:
                    raise HTTPException(status_code=405, detail=f"Method {method} not supported")
                
                response.raise_for_status()
                
                # Try to return JSON, fallback to text
                try:
                    return response.json()
                except:
                    return {"response": response.text, "status_code": response.status_code}
                    
        except httpx.TimeoutException:
            logger.error(f"Timeout calling {service_name} service at {full_url}")
            raise HTTPException(
                status_code=504, 
                detail=f"{service_name.upper()} service timeout"
            )
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error {e.response.status_code} from {service_name} service")
            raise HTTPException(
                status_code=e.response.status_code,
                detail=f"{service_name.upper()} service error: {e.response.text}"
            )
        except Exception as e:
            logger.error(f"Failed to call {service_name} service: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"{service_name.upper()} service unavailable: {str(e)}"
            )

# --- Enhanced FastAPI App Initialization ---
app = FastAPI(title="BM1 AI CodeCopilot Gateway - Enhanced with User Context")
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# --- CORS Middleware Configuration (Preserved) ---
origins = [
    "http://localhost",
    "http://localhost:80", 
    "http://127.0.0.1",
    "http://127.0.0.1:80",
    "*"  # Allow all origins for development
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# INLINE DEBUG CLASS - No External Import Needed
# ============================================================================

class ContextExtractorDebug:
    """Debug-enhanced context extraction with detailed logging - INLINE VERSION"""
    
    def __init__(self, redis_client=None):
        self.redis_client = redis_client
        
    async def extract_user_context_with_debug(self, request: Request) -> Optional[Dict[str, Any]]:
        """Extract user context with comprehensive debugging - INLINE VERSION"""
        
        logger.info("🔍 ===== ENHANCED CONTEXT EXTRACTION DEBUG =====")
        
        # Log all request details
        self._log_request_details(request)
        
        # Test each extraction method
        context = None
        
        # Method 1: JWT Authentication
        context = await self._test_jwt_extraction(request)
        if context:
            logger.info(f"✅ SUCCESS: JWT method extracted user: {context.get('email')}")
            return context
            
        # Method 2: Nginx Headers
        context = await self._test_nginx_headers(request)
        if context:
            logger.info(f"✅ SUCCESS: Nginx headers extracted user: {context.get('email')}")
            return context
            
        # Method 3: Cookies
        context = await self._test_cookies_extraction(request)
        if context:
            logger.info(f"✅ SUCCESS: Cookies extracted user: {context.get('email')}")
            return context
            
        # Method 4: Redis Session Scan
        context = await self._test_redis_session_scan(request)
        if context:
            logger.info(f"✅ SUCCESS: Redis scan found user: {context.get('email')}")
            return context
            
        # Method 5: LibreChat User-Agent Pattern
        context = await self._test_librechat_pattern(request)
        if context:
            logger.info(f"✅ SUCCESS: LibreChat pattern found user: {context.get('email')}")
            return context
        
        logger.error("❌ FAILURE: All context extraction methods failed")
        logger.info("🔍 ===== CONTEXT EXTRACTION DEBUG END =====")
        return None
    
    def _log_request_details(self, request: Request):
        """Log comprehensive request details"""
        logger.info("📋 REQUEST DETAILS:")
        logger.info(f"   URL: {request.url}")
        logger.info(f"   Method: {request.method}")
        logger.info(f"   Client IP: {request.client.host}")
        logger.info(f"   User-Agent: {request.headers.get('user-agent', 'None')}")
        
        logger.info("📋 ALL HEADERS:")
        for name, value in request.headers.items():
            if 'auth' in name.lower() or 'token' in name.lower():
                logger.info(f"   {name}: {value[:20]}..." if len(value) > 20 else f"   {name}: {value}")
            else:
                logger.info(f"   {name}: {value}")
        
        logger.info("📋 ALL COOKIES:")
        if request.cookies:
            for name, value in request.cookies.items():
                logger.info(f"   {name}: {value[:50]}..." if len(value) > 50 else f"   {name}: {value}")
        else:
            logger.info("   No cookies found")
    
    async def _test_jwt_extraction(self, request: Request) -> Optional[Dict[str, Any]]:
        """Test JWT-based extraction"""
        logger.info("🧪 Testing Method 1: JWT Authentication")
        
        auth_header = request.headers.get("authorization")
        if not auth_header:
            logger.info("   ❌ No Authorization header found")
            return None
            
        logger.info(f"   📝 Authorization header: {auth_header[:30]}...")
        
        if not auth_header.startswith("Bearer "):
            logger.info("   ❌ Authorization header does not start with 'Bearer '")
            return None
            
        token = auth_header.replace("Bearer ", "")
        logger.info(f"   📝 Extracted token: {token[:20]}...")
        
        try:
            payload = jwt.decode(token, "bm1_ai_codecopilot_jwt_secret_key_for_authentication_2025", algorithms=["HS256"])
            logger.info(f"   ✅ JWT decoded successfully: {payload}")
            
            session_id = payload.get("sid")
            if session_id and self.redis_client:
                logger.info(f"   📝 Looking for session: session:{session_id}")
                session_data = self.redis_client.get(f"session:{session_id}")
                if session_data:
                    user_context = json.loads(session_data)
                    logger.info(f"   ✅ Found session data: {user_context}")
                    return user_context
                else:
                    logger.info(f"   ❌ No session data found for: session:{session_id}")
            else:
                logger.info("   ❌ No session ID in JWT or Redis unavailable")
                
        except Exception as e:
            logger.info(f"   ❌ JWT decode error: {e}")
            
        return None
    
    async def _test_nginx_headers(self, request: Request) -> Optional[Dict[str, Any]]:
        """Test Nginx forwarded headers"""
        logger.info("🧪 Testing Method 2: Nginx Forwarded Headers")
        
        forwarded_user = request.headers.get("x-forwarded-user")
        if forwarded_user:
            logger.info(f"   ✅ Found x-forwarded-user: {forwarded_user}")
            return {"email": forwarded_user, "user_type": "developer"}
        else:
            logger.info("   ❌ No x-forwarded-user header found")
            
        # Check other forwarded headers
        other_headers = ["x-user-email", "x-remote-user", "x-authenticated-user"]
        for header in other_headers:
            value = request.headers.get(header)
            if value:
                logger.info(f"   ✅ Found {header}: {value}")
                return {"email": value, "user_type": "developer"}
            else:
                logger.info(f"   ❌ No {header} header found")
                
        return None
    
    async def _test_cookies_extraction(self, request: Request) -> Optional[Dict[str, Any]]:
        """Test cookie-based extraction"""
        logger.info("🧪 Testing Method 3: Cookie Extraction")
        
        # Test BM1 access token
        bm1_token = request.cookies.get("bm1_access_token")
        if bm1_token:
            logger.info(f"   📝 Found bm1_access_token: {bm1_token[:20]}...")
            # Test Redis lookup by token
            if self.redis_client:
                try:
                    for key in self.redis_client.scan_iter(match="session:*"):
                        session_data = self.redis_client.get(key)
                        if session_data:
                            user_data = json.loads(session_data)
                            if user_data.get("access_token") == bm1_token:
                                logger.info(f"   ✅ Found user by token: {user_data.get('email')}")
                                return user_data
                    logger.info("   ❌ No matching session found for BM1 token")
                except Exception as e:
                    logger.info(f"   ❌ Redis scan error: {e}")
        else:
            logger.info("   ❌ No bm1_access_token cookie found")
        
        # Test LibreChat tokens
        librechat_tokens = ["token", "refreshToken", "sessionId"]
        for token_name in librechat_tokens:
            token_value = request.cookies.get(token_name)
            if token_value:
                logger.info(f"   📝 Found {token_name}: {token_value[:20]}...")
            else:
                logger.info(f"   ❌ No {token_name} cookie found")
        
        # Test user cookie (JSON)
        user_cookie = request.cookies.get("user")
        if user_cookie:
            try:
                logger.info(f"   📝 Found user cookie: {user_cookie[:100]}...")
                user_info = json.loads(user_cookie)
                if user_info.get("platform") == "BM1_AI_CC":
                    logger.info(f"   ✅ BM1 platform user: {user_info.get('email')}")
                    return {
                        "email": user_info.get("email"),
                        "fullName": user_info.get("name"),
                        "user_type": "developer"
                    }
                else:
                    logger.info(f"   ❌ User cookie platform: {user_info.get('platform')} (not BM1_AI_CC)")
            except Exception as e:
                logger.info(f"   ❌ User cookie parse error: {e}")
        else:
            logger.info("   ❌ No user cookie found")
            
        return None
    
    async def _test_redis_session_scan(self, request: Request) -> Optional[Dict[str, Any]]:
        """Test Redis session scanning"""
        logger.info("🧪 Testing Method 4: Redis Session Scan")
        
        if not self.redis_client:
            logger.info("   ❌ Redis client not available")
            return None
            
        client_ip = (request.headers.get("x-real-ip") or 
                     request.headers.get("x-forwarded-for") or 
                     request.client.host)
        logger.info(f"   📝 Client IP: {client_ip}")
        
        try:
            # Scan for LibreChat sessions
            logger.info("   🔍 Scanning for librechat_session:* keys...")
            librechat_keys = list(self.redis_client.scan_iter(match="librechat_session:*"))
            logger.info(f"   📝 Found {len(librechat_keys)} LibreChat session keys")
            
            for key in librechat_keys[:5]:  # Check first 5
                key_str = key.decode() if isinstance(key, bytes) else key
                logger.info(f"   📝 Checking key: {key_str}")
                session_data = self.redis_client.get(key)
                if session_data:
                    try:
                        user_data = json.loads(session_data)
                        logger.info(f"   📝 Session data: {user_data}")
                        if user_data.get("email"):
                            logger.info(f"   ✅ Found LibreChat session: {user_data.get('email')}")
                            return user_data
                    except Exception as e:
                        logger.info(f"   ❌ Session parse error: {e}")
            
            # Scan for general sessions
            logger.info("   🔍 Scanning for session:* keys...")
            session_keys = list(self.redis_client.scan_iter(match="session:*"))
            logger.info(f"   📝 Found {len(session_keys)} general session keys")
            
            for key in session_keys[:3]:  # Check first 3
                key_str = key.decode() if isinstance(key, bytes) else key
                logger.info(f"   📝 Checking key: {key_str}")
                session_data = self.redis_client.get(key)
                if session_data:
                    try:
                        user_data = json.loads(session_data)
                        if user_data.get("email"):
                            logger.info(f"   ✅ Found general session: {user_data.get('email')}")
                            return user_data
                    except Exception as e:
                        logger.info(f"   ❌ Session parse error: {e}")
                        
        except Exception as e:
            logger.info(f"   ❌ Redis scan error: {e}")
            
        logger.info("   ❌ No valid sessions found in Redis")
        return None
    
    async def _test_librechat_pattern(self, request: Request) -> Optional[Dict[str, Any]]:
        """Test LibreChat User-Agent pattern matching"""
        logger.info("🧪 Testing Method 5: LibreChat Pattern Detection")
        
        user_agent = request.headers.get("user-agent", "")
        logger.info(f"   📝 User-Agent: {user_agent}")
        
        librechat_patterns = ["CustomOpenAIClient/JS", "LibreChat", "Mozilla/5.0"]
        
        for pattern in librechat_patterns:
            if pattern in user_agent:
                logger.info(f"   ✅ Detected LibreChat pattern: {pattern}")
                
                # If this is LibreChat, try to get the most recent session
                if self.redis_client:
                    try:
                        for key in self.redis_client.scan_iter(match="session:*"):
                            session_data = self.redis_client.get(key)
                            if session_data:
                                user_data = json.loads(session_data)
                                if user_data.get("email"):
                                    logger.info(f"   ✅ Using active session: {user_data.get('email')}")
                                    return user_data
                    except Exception as e:
                        logger.info(f"   ❌ LibreChat session lookup error: {e}")
                        
                logger.info("   ❌ LibreChat pattern detected but no session found")
                return None
        
        logger.info("   ❌ No LibreChat patterns detected")
        return None




# --- Enhanced Configuration Using Your Existing .env ---
class GatewayConfig:
    """Enhanced configuration using your existing environment variables"""
    def __init__(self):
        # Service URLs (using your docker-compose internal networking)
        self.llm_service_url = "http://llm:8001"
        self.rag_service_url = "http://rag:8002" 
        self.auditor_service_url = "http://auditor:8003"
        self.feedback_service_url = "http://feedback:8004"
        self.cloudcmd_service_url = "http://cloudcmd:8000"
        
        # User context configuration (using your existing .env variables)
        self.jwt_secret = "bm1_ai_codecopilot_jwt_secret_key_for_authentication_2025"
        self.redis_url = "redis://:991394@redis:6379"
        self.user_manager_url = "http://user-manager:8080"  # Your user-manager service
        
        # Timeouts (preserved)
        self.request_timeout = float(os.getenv("REQUEST_TIMEOUT", "30.0"))

config = GatewayConfig()

# --- Service Definitions (Preserved with Enhancements) ---
SERVICES = {
    "llm": config.llm_service_url,
    "rag": config.rag_service_url,
    "auditor": config.auditor_service_url,
    "feedback": config.feedback_service_url,
    "cloudcmd": config.cloudcmd_service_url
}

# --- Service-Specific Timeouts (Preserved) ---
SERVICE_TIMEOUTS = {
    "llm": 120.0,      # LLM operations take longer
    "rag": 30.0,       # RAG searches medium time
    "auditor": 60.0,   # Code auditing needs time
    "feedback": 10.0,  # Simple operations
    "cloudcmd": 5.0    # File operations quick
}

# --- Service to Container Mapping (Preserved) ---
SERVICE_CONTAINER_MAPPING = {
    'odoo': 'bm1_odoo',
    'postgres': 'bm1_postgres',
    'mongo': 'bm1_mongo',
    'gateway': 'bm1_gateway',
    'llm': 'bm1_llm',
    'rag': 'bm1_rag',
    'auditor': 'bm1_auditor',
    'feedback': 'bm1_feedback',
    'librechat': 'bm1_librechat',
    'cloudbeaver': 'bm1_cloudbeaver',
    'code-server': 'bm1_code-server',
    'meilisearch': 'bm1_meilisearch',
    'cloudcmd': 'bm1_cloudcmd'
}

# --- Redis Client for Session Management (Using Your Existing Pattern) ---
try:
    redis_client = redis.Redis(
        host="redis",
        port=6379,
        password="991394",  # Your existing Redis password
        decode_responses=True
    )
    redis_client.ping()  # Test connection
    logger.info("Redis client initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize Redis client: {e}")
    redis_client = None


context_debug = ContextExtractorDebug(redis_client)




# --- NEW: Authentication Classes ---
security = HTTPBearer(auto_error=False)

class AuthUser(BaseModel):
    email: str
    user_id: str
    database: str
    workspace_path: str
    session_id: str
    user_type: str = "developer"

# ============================================================================
# FIXED: Add Missing Authentication Functions
# ============================================================================

async def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[dict]:
    """Get current user if authenticated, None otherwise (for backward compatibility)"""
    if not credentials:
        return None
        
    try:
        payload = jwt.decode(credentials.credentials, "bm1_ai_codecopilot_jwt_secret_key_for_authentication_2025", algorithms=["HS256"])
        session_id = payload.get("sid")
        
        if not session_id or not redis_client:
            return None
        
        session_data = redis_client.get(f"session:{session_id}")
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
        payload = jwt.decode(credentials.credentials, "bm1_ai_codecopilot_jwt_secret_key_for_authentication_2025", algorithms=["HS256"])
        session_id = payload.get("sid")
        
        if not session_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        if not redis_client:
            raise HTTPException(status_code=500, detail="Session storage unavailable")
            
        session_data = redis_client.get(f"session:{session_id}")
        if not session_data:
            raise HTTPException(status_code=401, detail="Session expired")
        
        return json.loads(session_data)
        
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# FIXED: Add missing get_current_user function (alias for backward compatibility)
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Get current user (alias for get_current_user_required for backward compatibility)"""
    return await get_current_user_required(credentials)

# FIXED: Add missing get_user_context functions
async def get_user_context(current_user: dict = Depends(get_current_user)) -> UserContext:
    """Convert user dict to UserContext object"""
    # Create safe username for database/workspace names
    email = current_user.get("email", "")
    safe_username = ''.join(c for c in email.split('@')[0] if c.isalnum() or c in ('_'))
    
    return UserContext(
        id=current_user.get("user_id", email),
        email=email,
        username=safe_username,
        full_name=current_user.get("full_name", email.split('@')[0]),
        database_name=f"userdb_{safe_username}",
        workspace_path=f"/workspace/{safe_username}",
        user_type=current_user.get("user_type", "developer"),
        is_active=current_user.get("is_active", True)
    )

async def get_user_context_optional(current_user: Optional[dict] = Depends(get_current_user_optional)) -> Optional[UserContext]:
    """Get optional user context"""
    if not current_user:
        return None
    
    email = current_user.get("email", "")
    safe_username = ''.join(c for c in email.split('@')[0] if c.isalnum() or c in ('_'))
    
    return UserContext(
        id=current_user.get("user_id", email),
        email=email,
        username=safe_username,
        full_name=current_user.get("full_name", email.split('@')[0]),
        database_name=f"userdb_{safe_username}",
        workspace_path=f"/workspace/{safe_username}",
        user_type=current_user.get("user_type", "developer"),
        is_active=current_user.get("is_active", True)
    )

# --- Connection Manager for Memory Safety (Preserved) ---
class LogConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self.connection_count = 0
        self.max_connections = 50  # Limit total connections
        self.max_per_service = 10  # Limit per service
        
    def can_accept_connection(self, service: str) -> bool:
        service_count = len(self.active_connections.get(service, set()))
        return (self.connection_count < self.max_connections and 
                service_count < self.max_per_service)
    
    def add_connection(self, service: str, websocket: WebSocket):
        if service not in self.active_connections:
            self.active_connections[service] = set()
        self.active_connections[service].add(websocket)
        self.connection_count += 1
        logger.info(f"Connection added: {service} (total: {self.connection_count})")
    
    def remove_connection(self, service: str, websocket: WebSocket):
        if service in self.active_connections:
            self.active_connections[service].discard(websocket)
            if not self.active_connections[service]:
                del self.active_connections[service]
            self.connection_count = max(0, self.connection_count - 1)
            logger.info(f"Connection removed: {service} (total: {self.connection_count})")

# Initialize managers
log_manager = LogConnectionManager()

# --- Task Leak Prevention (Preserved) ---
active_tasks: Dict[str, Set[asyncio.Task]] = {}

# --- Initialize Docker client (Preserved) ---
try:
    docker_client = docker.from_env()
    logger.info("Docker client initialized successfully")
    docker_client.ping()
    logger.info("Docker daemon is accessible")
except Exception as e:
    logger.error(f"Failed to initialize Docker client: {type(e).__name__}: {e}")
    docker_client = None

# --- Enhanced Helper Functions ---
async def call_service(service: str, endpoint: str, data: Dict, user_context: Optional[dict] = None) -> Dict:
    """Enhanced helper function with user context support"""
    url = f"{SERVICES[service]}{endpoint}"
    timeout = SERVICE_TIMEOUTS.get(service, 30.0)
    
    # Add user context headers if provided (using old pattern for backward compatibility)
    headers = {"Content-Type": "application/json"}
    if user_context:
        safe_username = ''.join(c for c in user_context.get("email", "").split('@')[0] if c.isalnum() or c in ('_'))
        headers.update({
            "X-BM1-User-Email": user_context.get("email", ""),
            "X-BM1-User-ID": user_context.get("user_id", ""), 
            "X-BM1-Database": f"userdb_{safe_username}",
            "X-BM1-Workspace": f"/workspace/{safe_username}",
            "X-BM1-Session-ID": user_context.get("session_id", ""),
            "X-BM1-User-Type": user_context.get("user_type", "developer")
        })
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=data, headers=headers, timeout=timeout)
            response.raise_for_status()
            return response.json()
    except httpx.TimeoutException:
        logger.error(f"Service {service} timed out after {timeout}s")
        return {"error": f"Service timeout: {service}"}
    except httpx.RequestError as exc:
        logger.error(f"An error occurred while requesting {exc.request.url!r}.")
        return {"error": f"Service connection error: {service}"}
    except httpx.HTTPStatusError as exc:
        logger.error(f"Error response {exc.response.status_code} while requesting {exc.request.url!r}.")
        return {"error": f"Service error: {service} returned status {exc.response.status_code}"}

# --- Preserved Helper Functions ---
async def search_oca_modules(requirement: str) -> List[Dict]:
    """Search for OCA modules matching the requirement. (Preserved)"""
    logger.info(f"Searching OCA for: {requirement}")
    return [{
        "name": "account_cash_reconciliation",
        "repository": "OCA/account-financial-tools",
        "version": "18.0",
        "description": "Cash reconciliation similar to bank statements",
        "match_percentage": 85
    }]

async def generate_educational_content(requirement: str, phase: str, user_context: Optional[dict] = None) -> str:
    """Generate educational content with optional user context. (Enhanced)"""
    educational_prompt = f"""
    Explain in Portuguese (BR) for a non-technical user:
    - Current Odoo 18 behavior related to: {requirement}
    - Why it works this way
    - What are the limitations
    - How the proposed solution would improve it
    Phase: {phase}
    Be educational and use analogies when possible.
    """
    response = await call_service("llm", "/analyze_patterns", 
                                {"requirement": educational_prompt, "context": {}}, 
                                user_context)
    return response.get("patterns", "Educational content could not be generated.")

async def generate_optimizations(code: str, patterns: List[str]) -> List[str]:
    """Generate optimization suggestions for the code. (Preserved)"""
    return [
        "Use @api.model_create_multi for bulk inserts",
        "Add database indexes on frequently searched or sorted fields",
        "Implement caching with @tools.ormcache for computed fields with heavy calculations",
        "Use SQL views for complex reporting instead of the ORM for performance gains"
    ]

async def generate_security_recommendations(code: str, audit_results: Optional[Dict]) -> List[str]:
    """Generate security recommendations. (Preserved)"""
    return [
        "Add record rules for multi-company isolation",
        "Implement field-level access control using group-based permissions",
        "Add audit trail with `mail.thread` for tracking changes to critical records",
        "Validate all user inputs to prevent potential injection attacks"
    ]

async def stream_docker_logs(service: str, websocket: WebSocket) -> None:
    """Memory-safe Docker log streaming with rotation and limits (Preserved)"""
    if not docker_client:
        await websocket.send_text("Error: Docker client not available")
        return

    container_name = SERVICE_CONTAINER_MAPPING.get(service, f'bm1_{service}')
    log_count = 0
    max_logs = 1000  # Rotate after 1000 log lines
    max_runtime = 3600  # Max 1 hour streaming per connection
    start_time = asyncio.get_event_loop().time()

    try:
        # Get the container
        container = docker_client.containers.get(container_name)
        logger.info(f"Streaming logs for {container_name}")

        # Stream logs with limits
        log_stream = container.logs(
            stream=True,
            follow=True,
            timestamps=True,
            tail=50  # Reduced initial tail
        )

        for log_line in log_stream:
            # Check runtime limit
            current_time = asyncio.get_event_loop().time()
            if current_time - start_time > max_runtime:
                await websocket.send_text("[SYSTEM] Connection time limit reached. Reconnecting...")
                break
                
            # Check log count limit
            if log_count >= max_logs:
                await websocket.send_text("[SYSTEM] Log rotation limit reached. Starting fresh...")
                log_count = 0
                
            if log_line:
                try:
                    # Decode and truncate very long lines
                    decoded_line = log_line.decode('utf-8', errors='replace').strip()
                    if len(decoded_line) > 1000:  # Truncate extremely long lines
                        decoded_line = decoded_line[:1000] + "... [TRUNCATED]"
                        
                    if decoded_line:
                        await websocket.send_text(decoded_line)
                        log_count += 1
                        
                        # Rate limiting - small delay every 10 lines
                        if log_count % 10 == 0:
                            await asyncio.sleep(0.1)
                        else:
                            await asyncio.sleep(0.01)
                            
                except (WebSocketDisconnect, ConnectionResetError):
                    logger.info(f"Client disconnected from {service} logs")
                    break
                except Exception as e:
                    logger.error(f"Error sending log line for {service}: {e}")
                    break

    except docker.errors.NotFound:
        error_msg = f"Container {container_name} not found"
        logger.error(error_msg)
        await websocket.send_text(f"[ERROR] {error_msg}")
    except Exception as e:
        error_msg = f"Error streaming logs for {service}: {str(e)}"
        logger.error(error_msg)
        await websocket.send_text(f"[ERROR] {error_msg}")
    finally:
        # Cleanup: Close any open Docker connections
        try:
            if 'log_stream' in locals():
                log_stream.close()
        except:
            pass



# ADD THIS MISSING ENDPOINT REPLACE the existing incomplete LLM proxy endpoints with these complete 

@app.get("/llm/v1/models")
async def llm_models_proxy(
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """
    LLM models endpoint - for LibreChat model discovery
    Returns available models from LLM service with user context
    """
    try:
        # Get user context for scoped model access
        user_context = {}
        if current_user:
            safe_username = ''.join(c for c in current_user.get("email", "").split('@')[0] if c.isalnum() or c in ('_'))
            user_context = {
                "email": current_user.get("email", ""),
                "user_id": current_user.get("user_id", ""), 
                "database": f"userdb_{safe_username}",
                "workspace": f"/workspace/{safe_username}",
                "session_id": current_user.get("session_id", ""),
                "user_type": current_user.get("user_type", "developer")
            }

        # Call LLM service with user context headers
        headers = {"Content-Type": "application/json"}
        if user_context:
            headers.update({
                "X-BM1-User-Email": user_context.get("email", ""),
                "X-BM1-User-ID": user_context.get("user_id", ""), 
                "X-BM1-Database": user_context.get("database", ""),
                "X-BM1-Workspace": user_context.get("workspace", ""),
                "X-BM1-Session-ID": user_context.get("session_id", ""),
                "X-BM1-User-Type": user_context.get("user_type", "developer")
            })

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                "http://llm:8001/v1/models",
                headers=headers
            )
            response.raise_for_status()
            
            # Return the models data directly - LibreChat expects this format
            models_data = response.json()
            logger.info(f"✅ LLM models endpoint successful for user: {user_context.get('email', 'anonymous')}")
            return models_data
            
    except httpx.TimeoutException:
        logger.error("❌ LLM models endpoint timeout after 10 seconds")
        raise HTTPException(status_code=504, detail="LLM service timeout")
        
    except httpx.HTTPStatusError as exc:
        logger.error(f"❌ LLM models endpoint HTTP error: {exc.response.status_code}")
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=f"LLM service error: {exc.response.status_code}"
        )
        
    except Exception as e:
        logger.error(f"❌ LLM models endpoint unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


# --- ENHANCED: Main Analysis Endpoint with User Context ---
@app.post("/analyze")
async def analyze_requirement(request: Dict, current_user: Optional[dict] = Depends(get_current_user_optional)):
    """Enhanced main analysis endpoint with optional user context support"""
    requirement = request.get("requirement", "")
    context = request.get("context", {})
    session_id = request.get("session_id", "default_session")
    options = context.get("options", {})
    phase = context.get("phase", "discovery")

    # Add user context to results if authenticated
    results = {
        "session_id": session_id,
        "requirement": requirement,
        "user_context": current_user.get("email") if current_user else None,
        "layers": [],
        "suggested_modules": [],
        "generated_code": None,
        "audit_results": None,
        "education": None,
        "optimizations": None,
        "security": None
    }

    rag_response = {}
    if options.get("checkDuplicates", True):
        logger.info("Layer 1: Checking for duplicates with user context...")
        rag_response = await call_service("rag", "/check_duplicates", 
                                         {"query": requirement, "threshold": 0.85}, 
                                         current_user)
        results["layers"].append({
            "name": "Layer 1: Duplicate Prevention",
            "status": f"Found {rag_response.get('found_count', 0)} similar modules",
            "icon": "🔍",
            "data": rag_response
        })

        if rag_response.get("found_count", 0) > 0 and options.get("searchOCA", True):
            oca_modules = await search_oca_modules(requirement)
            results["suggested_modules"] = oca_modules

        if options.get("includeEducation", True):
            education = await generate_educational_content(requirement, phase, current_user)
            results["education"] = education

    logger.info("Layer 2: Analyzing patterns with user context...")
    pattern_response = await call_service("llm", "/analyze_patterns", 
                                        {"requirement": requirement, "context": context}, 
                                        current_user)
    results["layers"].append({
        "name": "Layer 2: Pattern Recognition",
        "status": "Patterns identified",
        "icon": "🧠",
        "data": pattern_response
    })

    logger.info("Layer 3: Validating knowledge with user context...")
    validation_response = await call_service("rag", "/validate_knowledge", {
        "requirement": requirement,
        "patterns": pattern_response.get("patterns", [])
    }, current_user)
    results["layers"].append({
        "name": "Layer 3: Knowledge Validation",
        "status": "Knowledge validated",
        "icon": "📚",
        "data": validation_response
    })

    should_generate = (
        (not rag_response.get("duplicates") or request.get("force_generate", False))
        and phase in ["requirements", "development"]
    )

    if should_generate:
        logger.info("Layer 4: Generating code with user context...")
        patterns_text = pattern_response.get("patterns", "")
        code_request = {
            "requirement": requirement,
            "patterns": [patterns_text] if patterns_text else [],
            "context": {
                **context,
                "includeOptimizations": options.get("enableOptimizations", True),
                "includeComments": True,
                "reuseExisting": True,
                "user_database": current_user.get("database") if current_user else None,
                "user_workspace": current_user.get("workspace_path") if current_user else None
            }
        }

        code_response = await call_service("llm", "/generate_code", code_request, current_user)
        results["generated_code"] = code_response.get("code")
        results["layers"].append({
            "name": "Layer 4: Code Generation",
            "status": "Code generated successfully",
            "icon": "💻",
            "data": code_response
        })

        if options.get("enableAuditor", True) and code_response.get("code"):
            logger.info("Layer 5: Auditing generated code with user context...")
            audit_response = await call_service("auditor", "/audit_module", {
                "code": code_response.get("code"),
                "requirement": requirement,
                "user_database": current_user.get("database") if current_user else None
            }, current_user)
            results["audit_results"] = audit_response
            results["layers"].append({
                "name": "Layer 5: Security Audit",
                "status": "Audit completed",
                "icon": "🔒",
                "data": audit_response
            })

        if options.get("enableOptimizations", True):
            results["optimizations"] = await generate_optimizations(
                code_response.get("code"),
                [patterns_text] if patterns_text else []
            )

        if results.get("audit_results"):
            results["security"] = await generate_security_recommendations(
                code_response.get("code"),
                results.get("audit_results")
            )

    logger.info(f"Analysis complete for user: {current_user.get('email') if current_user else 'anonymous'}")
    return results

# ============================================================================
# FIXED: LLM SERVICE PROXY ROUTES WITH USER CONTEXT
# ============================================================================

@app.api_route("/api/llm/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def llm_proxy(
    request: Request,
    path: str,
    user_context: UserContext = Depends(get_user_context)  # ✅ FIXED
):
    """Proxy to LLM service with user context"""
    
    # ✅ FIXED: Safe request body handling
    data = None
    if request.method in ["POST", "PUT"]:
        try:
            body = await request.body()
            if body:
                data = json.loads(body.decode())
        except Exception as e:
            logger.warning(f"Failed to parse request body: {e}")
            data = None
    
    params = dict(request.query_params) if request.query_params else None
    
    return await UserContextPropagation.call_service_with_context(
        service_name="llm",
        endpoint=f"/{path}",
        user_context=user_context,
        method=request.method,
        data=data,
        params=params
    )

# --- NEW: User-Scoped Analysis Endpoint ---
@app.post("/analyze/user")
async def analyze_requirement_user_scoped(request: Dict, current_user: dict = Depends(get_current_user_required)):
    """User-scoped analysis endpoint with guaranteed user context"""
    logger.info(f"User-scoped analysis request from: {current_user.get('email')}")
    
    # Add user context to request
    request["user_context"] = current_user
    
    # Call the main analyze function with user context
    return await analyze_requirement(request, current_user)

# --- Preserved WebSocket Endpoints ---
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Handles real-time communication with the frontend. (Preserved)"""
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "analyze":
                results = await analyze_requirement(data)
                await websocket.send_json({"type": "analysis_complete", "results": results})
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        try:
            await websocket.close()
        except:
            pass

@app.websocket("/api/ws/logs/{service}")
async def websocket_logs(websocket: WebSocket, service: str):
    """FIXED: WebSocket endpoint with single-reader pattern to prevent concurrency errors"""
    
    # Input validation (preserved)
    if service not in SERVICE_CONTAINER_MAPPING:
        await websocket.close(code=1008, reason=f"Invalid service: {service}")
        return
    
    # Check connection limits
    if not log_manager.can_accept_connection(service):
        await websocket.close(code=1008, reason="Connection limit reached")
        return
    
    await websocket.accept()
    log_manager.add_connection(service, websocket)
    
    logger.info(f"Client connected to {service} logs stream")
    
    # Task tracking
    client_id = f"{service}_{id(websocket)}"
    stream_task = None
    
    # Send initial connection message
    try:
        await websocket.send_text(f"[SYSTEM] Connected to {service} logs")
    except:
        log_manager.remove_connection(service, websocket)
        return

    # ✅ CRITICAL FIX: Single message receiver function
    async def handle_client_messages():
        """Single coroutine responsible for receiving WebSocket messages"""
        try:
            while True:
                # ✅ ONLY ONE websocket.receive_text() call in entire application
                message = await websocket.receive_text()
                logger.debug(f"Received client message: {message}")
                
                # Handle client commands
                if message == "ping":
                    await websocket.send_text("pong")
                    logger.debug(f"Sent pong to {service} client")
                    
                elif message == "restart":
                    logger.info(f"Restarting log stream for {service}")
                    
                    # Cancel existing stream task
                    nonlocal stream_task
                    if stream_task and not stream_task.done():
                        stream_task.cancel()
                        active_tasks[client_id].discard(stream_task)
                    
                    # Start new stream task
                    stream_task = asyncio.create_task(stream_docker_logs(service, websocket))
                    active_tasks[client_id].add(stream_task)
                    
                    await websocket.send_text("[SYSTEM] Log stream restarted")
                
                elif message == "stop":
                    logger.info(f"Stopping log stream for {service}")
                    if stream_task and not stream_task.done():
                        stream_task.cancel()
                        active_tasks[client_id].discard(stream_task)
                    await websocket.send_text("[SYSTEM] Log stream stopped")
                
                else:
                    # Unknown command
                    await websocket.send_text(f"[SYSTEM] Unknown command: {message}")
                    
        except WebSocketDisconnect:
            logger.info(f"Client disconnected from {service} logs")
        except Exception as e:
            logger.error(f"Error in client message handler for {service}: {e}")

    # ✅ CRITICAL FIX: Keepalive sender function
    async def send_keepalive():
        """Separate coroutine for sending keepalive messages"""
        try:
            while True:
                await asyncio.sleep(30)  # Send keepalive every 30 seconds
                await websocket.send_text("[SYSTEM] Connection alive")
                logger.debug(f"Sent keepalive to {service} client")
        except WebSocketDisconnect:
            pass
        except Exception as e:
            logger.error(f"Keepalive error for {service}: {e}")

    try:
        # ✅ FIXED: Initialize stream task
        stream_task = asyncio.create_task(stream_docker_logs(service, websocket))
        if client_id not in active_tasks:
            active_tasks[client_id] = set()
        active_tasks[client_id].add(stream_task)
        
        # ✅ CRITICAL FIX: Run all tasks concurrently without competing recv() calls
        await asyncio.gather(
            handle_client_messages(),  # ✅ ONLY coroutine that calls websocket.receive_text()
            stream_task,              # ✅ Only sends messages via websocket.send_text()
            send_keepalive(),          # ✅ Only sends keepalive messages
            return_exceptions=True     # ✅ Don't fail if one task raises exception
        )
        
    except Exception as e:
        logger.error(f"WebSocket error for {service}: {e}")
        try:
            await websocket.send_text(f"[ERROR] {str(e)}")
        except:
            pass
    finally:
        # ✅ PRESERVED: Cleanup all tasks
        if client_id in active_tasks:
            for task in active_tasks[client_id]:
                if not task.done():
                    task.cancel()
                    try:
                        await task  # Wait for task to complete cancellation
                    except asyncio.CancelledError:
                        pass
                    except Exception as e:
                        logger.warning(f"Task cleanup error: {e}")
            del active_tasks[client_id]
        
        log_manager.remove_connection(service, websocket)
        try:
            await websocket.close()
        except:
            pass
        
        logger.info(f"WebSocket connection cleaned up for {service}")

# FILE: services/gateway/main.py
# LOCATION: Add this AFTER your existing auth endpoints (around line 800)

@app.post("/api/session/heartbeat", tags=["Session Management"])
async def session_heartbeat(
    request: Request,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """
    Lightweight endpoint to extend session expiration when user is active.
    Called by client-side JavaScript during user activity (typing, clicking, etc.)
    """
    try:
        # ✅ Ensure user is authenticated
        if not current_user:
            return JSONResponse(
                status_code=401, 
                content={"status": "error", "message": "Not authenticated"}
            )
        
        user_email = current_user.get("email")
        if not user_email:
            return JSONResponse(
                status_code=400, 
                content={"status": "error", "message": "Invalid user data"}
            )
        
        # 🔄 Extend session in Redis
        session_extended = False
        librechat_extended = False
        
        if redis_client:
            try:
                # 1. Extend main BM1 AI CC session
                session_id = current_user.get("session_id")
                if session_id:
                    session_key = f"session:{session_id}"
                    if redis_client.exists(session_key):
                        # Extend for 7 days (604800 seconds)
                        redis_client.expire(session_key, 604800)
                        session_extended = True
                        logger.debug(f"🔄 Extended BM1 session for {user_email}")
                
                # 2. Extend LibreChat session if exists
                librechat_key = f"librechat_session:{user_email}"
                if redis_client.exists(librechat_key):
                    redis_client.expire(librechat_key, 604800)
                    librechat_extended = True
                    logger.debug(f"🔄 Extended LibreChat session for {user_email}")
                
            except Exception as redis_error:
                logger.warning(f"⚠️ Redis session extension failed for {user_email}: {redis_error}")
        
        # 📊 Return lightweight response
        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "session_extended": session_extended,
                "librechat_extended": librechat_extended,
                "timestamp": time.time()
            }
        )
        
    except Exception as e:
        logger.error(f"❌ Session heartbeat error: {e}")
        return JSONResponse(
            status_code=500, 
            content={"status": "error", "message": "Internal server error"}
        )


# --- Preserved Health Check Endpoints ---
@app.api_route("/health", methods=["GET", "HEAD"])
async def health_check():
    """
    SIMPLIFIED health check - no external service calls to prevent hanging
    
    PROBLEM: Your original health check was calling ALL services:
    - LLM service
    - RAG service  
    - Auditor service
    - Feedback service
    - CloudCMD service
    
    This caused 10+ second delays and Docker health check timeouts.
    
    SOLUTION: Simple health check that responds immediately.
    """
    try:
        return {
            "status": "healthy",
            "service": "gateway",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "quick_check": True
        }
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return {
            "status": "unhealthy", 
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

# ============================================================================
# NEW: Detailed health check on separate endpoint (OPTIONAL)
# ============================================================================

@app.get("/health/detailed")
async def detailed_health_check():
    """
    Detailed health check with external service verification
    
    Use this for monitoring dashboards, NOT for Docker health checks.
    This endpoint can take 10+ seconds but won't hang the container.
    """
    health_status = {"gateway": "healthy", "services": {}}

    # Your original SERVICES logic but with better error handling
    SERVICES_HEALTH = {
        "llm": os.getenv('LLM_SERVICE_URL', 'http://llm:8001'),
        "rag": os.getenv('RAG_SERVICE_URL', 'http://rag:8002'), 
        "auditor": os.getenv('AUDITOR_SERVICE_URL', 'http://auditor:8003'),
        "feedback": os.getenv('FEEDBACK_SERVICE_URL', 'http://feedback:8004'),
        "cloudcmd": os.getenv('CLOUDCMD_SERVICE_URL', 'http://cloudcmd:8000')
    }

    async with httpx.AsyncClient(timeout=3.0) as client:  # Reduced timeout
        for service, url in SERVICES_HEALTH.items():
            try:
                endpoint = "/" if service == "cloudcmd" else "/health"
                response = await client.get(f"{url}{endpoint}")
                
                if response.status_code == 200:
                    if service == "cloudcmd":
                        health_status["services"][service] = {"status": "healthy"}
                    else:
                        health_status["services"][service] = response.json()
                else:
                    health_status["services"][service] = {"status": "unhealthy"}
            except asyncio.TimeoutError:
                health_status["services"][service] = {"status": "timeout"}
            except Exception as e:
                health_status["services"][service] = {"status": "unreachable", "error": str(e)}

    return health_status

@app.get("/health/postgres")
async def postgres_health():
    """PostgreSQL health check (Preserved)"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex(('postgres', 5432))
        sock.close()
        return {"status": "healthy" if result == 0 else "unhealthy"}
    except Exception as e:
        logger.error(f"PostgreSQL health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}

@app.get("/health/mongo")
async def mongo_health():
    """MongoDB health check (Preserved)"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex(('mongo', 27017))
        sock.close()
        return {"status": "healthy" if result == 0 else "unhealthy"}
    except Exception as e:
        logger.error(f"MongoDB health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}

@app.get("/health/cloudcmd")
async def cloudcmd_health():
    """CloudCMD health check (Preserved)"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://cloudcmd:8000", timeout=5.0)
            return {"status": "healthy" if response.status_code == 200 else "unhealthy"}
    except Exception as e:
        logger.error(f"Cloud Commander health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}



# FILE: services/gateway/main.py
# FILE: services/gateway/main.py
# PURPOSE: STRICT auto-login only - forces proper login process, no random session selection
# FILE: services/gateway/main.py
# ENHANCED DEBUGGING VERSION of your existing function
# REPLACE your existing extract_user_from_nginx_librechat_session function with this version

async def extract_user_from_nginx_librechat_session(request: Request) -> Optional[dict]:
    """
    STRICT: Extract BM1 AI CC user context ONLY from proper auto-login cookies
    ENHANCED: with comprehensive debugging to identify the exact issue
    """
    try:
        logger.info("🔍 STRICT auto-login validation - checking proper login cookies only...")
        
        # 🔍 ENHANCED DEBUG: Log all available cookies
        logger.info("📋 ALL COOKIES RECEIVED:")
        if request.cookies:
            for cookie_name, cookie_value in request.cookies.items():
                if len(cookie_value) > 100:
                    logger.info(f"   {cookie_name}: {cookie_value[:100]}... (truncated)")
                else:
                    logger.info(f"   {cookie_name}: {cookie_value}")
        else:
            logger.info("   ❌ NO COOKIES FOUND IN REQUEST")
        
        # 🔍 ENHANCED DEBUG: Log all headers for cookie forwarding analysis
        logger.info("📋 RELEVANT HEADERS:")
        relevant_headers = ["cookie", "x-forwarded-for", "x-real-ip", "user-agent", "authorization"]
        for header in relevant_headers:
            value = request.headers.get(header, "NOT FOUND")
            if header == "cookie" and len(value) > 200:
                logger.info(f"   {header}: {value[:200]}... (truncated)")
            else:
                logger.info(f"   {header}: {value}")
        
        # ============================================================================
        # METHOD 1: LibreChat session ID from AUTO-LOGIN (STRICT VALIDATION)
        # ============================================================================
        logger.info("🧪 Testing Method 1: LibreChat Session ID from Auto-Login")
        
        session_id = request.cookies.get("sessionId")
        logger.info(f"   🔍 sessionId cookie: {session_id}")
        
        if session_id and redis_client:
            redis_key = f"librechat_session:{session_id}"
            logger.info(f"   🔍 Looking for Redis key: {redis_key}")
            
            session_data = redis_client.get(redis_key)
            if session_data:
                try:
                    user_context = json.loads(session_data)
                    email = user_context.get('email')
                    logger.info(f"   📋 Session data found: {user_context}")
                    
                    # STRICT: Validate this is a legitimate auto-login session
                    if email and "@" in email:
                        logger.info(f"✅ SUCCESS Method 1: Valid auto-login session: {email}")
                        return user_context
                    else:
                        logger.warning(f"   ⚠️ Invalid session data format - forcing fresh login")
                        
                except json.JSONDecodeError as e:
                    logger.warning(f"   ⚠️ Corrupted session data - forcing fresh login: {e}")
            else:
                logger.info(f"   ❌ No Redis data found for key: {redis_key}")
                
                # 🔍 DEBUG: Check if there are ANY librechat_session keys
                try:
                    all_librechat_keys = list(redis_client.scan_iter(match="librechat_session:*"))
                    logger.info(f"   🔍 DEBUG: Found {len(all_librechat_keys)} total librechat_session keys in Redis")
                    for key in all_librechat_keys[:3]:  # Show first 3
                        key_str = key.decode() if isinstance(key, bytes) else key
                        logger.info(f"     - {key_str}")
                except Exception as e:
                    logger.warning(f"   ⚠️ Could not scan Redis for librechat_session keys: {e}")
        else:
            if not session_id:
                logger.info("   ❌ No sessionId cookie found")
            if not redis_client:
                logger.error("   ❌ Redis client not available")
        
        # ============================================================================
        # METHOD 2: IP-based session mapping from AUTO-LOGIN (STRICT VALIDATION)
        # ============================================================================
        logger.info("🧪 Testing Method 2: IP-based Session Mapping")
        
        client_ip = (request.headers.get("x-real-ip") or 
                    request.headers.get("x-forwarded-for") or 
                    str(request.client.host) if request.client else None)
        
        logger.info(f"   🔍 Client IP determined: {client_ip}")
        
        if client_ip and redis_client:
            redis_key = f"ip_session:{client_ip}"
            logger.info(f"   🔍 Looking for Redis key: {redis_key}")
            
            session_data = redis_client.get(redis_key)
            if session_data:
                try:
                    user_context = json.loads(session_data)
                    email = user_context.get('email')
                    auth_method = user_context.get('auth_method', '')
                    logger.info(f"   📋 IP session data found: {user_context}")
                    
                    # STRICT: Validate this is from auto-login process
                    if email and "@" in email and 'bm1' in auth_method.lower():
                        logger.info(f"✅ SUCCESS Method 2: Valid auto-login IP mapping: {email} (IP: {client_ip})")
                        return user_context
                    else:
                        logger.warning(f"   ⚠️ Invalid IP session - not from auto-login process")
                        
                except json.JSONDecodeError as e:
                    logger.warning(f"   ⚠️ Corrupted IP session data - forcing fresh login: {e}")
            else:
                logger.info(f"   ❌ No Redis data found for key: {redis_key}")
                
                # 🔍 DEBUG: Check if there are ANY ip_session keys
                try:
                    all_ip_keys = list(redis_client.scan_iter(match="ip_session:*"))
                    logger.info(f"   🔍 DEBUG: Found {len(all_ip_keys)} total ip_session keys in Redis")
                    for key in all_ip_keys[:3]:  # Show first 3
                        key_str = key.decode() if isinstance(key, bytes) else key
                        logger.info(f"     - {key_str}")
                except Exception as e:
                    logger.warning(f"   ⚠️ Could not scan Redis for ip_session keys: {e}")
        else:
            if not client_ip:
                logger.info("   ❌ Could not determine client IP")
            if not redis_client:
                logger.error("   ❌ Redis client not available")
        
        # ============================================================================
        # METHOD 3: User cookie from AUTO-LOGIN (STRICT VALIDATION)
        # ============================================================================
        logger.info("🧪 Testing Method 3: User Cookie from Auto-Login")
        
        user_cookie = request.cookies.get("user")
        logger.info(f"   🔍 user cookie: {user_cookie[:100] if user_cookie and len(user_cookie) > 100 else user_cookie}")
        
        if user_cookie:
            try:
                user_info = json.loads(user_cookie)
                logger.info(f"   📋 Parsed user cookie: {user_info}")
                
                # STRICT: Only accept cookies created by BM1 AI CC auto-login
                platform = user_info.get("platform", "")
                email = user_info.get("email", "")
                
                logger.info(f"   🔍 Platform: '{platform}', Email: '{email}'")
                
                if platform in ["BM1_AI_CC", "BM1_AI_CC_Enhanced"] and email and "@" in email:
                    logger.info(f"✅ SUCCESS Method 3: Valid auto-login cookie: {email}")
                    return {
                        "email": email,
                        "fullName": user_info.get("name"),
                        "user_id": user_info.get("id"),
                        "workspace": user_info.get("workspace"),
                        "database": user_info.get("database"),
                        "user_type": "developer"
                    }
                else:
                    logger.warning(f"   ⚠️ Invalid user cookie - not from BM1 auto-login (platform: '{platform}', email: '{email}')")
                    
            except json.JSONDecodeError as e:
                logger.warning(f"   ⚠️ Corrupted user cookie - forcing fresh login: {e}")
        else:
            logger.info("   ❌ No user cookie found")
        
        # ============================================================================
        # ENHANCED DEBUG: Final Redis scan to see what sessions exist
        # ============================================================================
        logger.info("🔍 FINAL DEBUG: Scanning Redis for any existing sessions...")
        
        if redis_client:
            try:
                # Check all session types
                session_patterns = ["session:*", "librechat_session:*", "ip_session:*"]
                for pattern in session_patterns:
                    keys = list(redis_client.scan_iter(match=pattern))
                    logger.info(f"   📊 {pattern}: {len(keys)} keys found")
                    if keys:
                        # Show a sample key's data
                        sample_key = keys[0]
                        sample_key_str = sample_key.decode() if isinstance(sample_key, bytes) else sample_key
                        sample_data = redis_client.get(sample_key)
                        if sample_data:
                            logger.info(f"   📋 Sample data from {sample_key_str}: {sample_data[:200]}...")
            except Exception as e:
                logger.warning(f"   ⚠️ Could not perform final Redis scan: {e}")
        
        # ============================================================================
        # STRICT: NO OTHER METHODS - NO FALLBACKS - NO RANDOM SELECTION
        # ============================================================================
        logger.info("ℹ️ RESULT: No valid auto-login cookies found - user must login through BM1 AI CC")
        logger.info("🔄 User should go through: BM1 AI CC Dashboard → Click LibreChat → Auto-login flow")
        return None
        
    except Exception as e:
        logger.error(f"❌ Auto-login validation failed: {e}")
        import traceback
        logger.error(f"   📍 Full traceback: {traceback.format_exc()}")
        return None

# ============================================================================
# STRICT: Auto-Login Session Creation (ONLY WAY TO CREATE VALID SESSIONS)
# ============================================================================
async def create_strict_autologin_session(user_context: dict, request: Request, session_id: str) -> None:
    """
    STRICT: Create auto-login session with proper validation markers
    
    This is the ONLY way valid sessions should be created.
    All sessions created here will be accepted by the extraction function above.
    """
    if not redis_client or not user_context:
        return
    
    try:
        email = user_context.get('email')
        if not email or "@" not in email:
            logger.error("❌ Cannot create session - invalid email")
            return
        
        # Get client IP
        client_ip = (request.headers.get("x-real-ip") or 
                    request.headers.get("x-forwarded-for") or 
                    str(request.client.host) if request.client else "unknown")
        
        # Mark this as a legitimate auto-login session
        enhanced_user_context = {
            **user_context,
            "auth_method": "bm1_auto_login",  # ← Validation marker
            "created_via": "auto_login_endpoint",  # ← Validation marker
            "session_id": session_id,
            "created_at": int(time.time()),
            "last_activity": int(time.time())
        }
        
        # Session expiry (1 hour)
        expiry = 3600
        
        # Create ONLY the specific session types that extraction function accepts
        session_mappings = {
            f"librechat_session:{session_id}": enhanced_user_context,
        }
        
        # Only create IP mapping if we have valid IP
        if client_ip != "unknown":
            session_mappings[f"ip_session:{client_ip}"] = enhanced_user_context
        
        # Store all mappings
        for key, data in session_mappings.items():
            redis_client.setex(key, expiry, json.dumps(data))
        
        logger.info(f"✅ STRICT auto-login session created for: {email}")
        logger.debug(f"   Session ID: {session_id}, IP: {client_ip}")
        
    except Exception as e:
        logger.error(f"❌ Failed to create strict auto-login session: {e}")


# ============================================================================
# STRICT: Clean ALL Sessions (Force Fresh Login)
# ============================================================================
async def force_fresh_login_for_user(email: str) -> None:
    """
    STRICT: Remove ALL sessions for a user to force fresh login
    
    Use this when you want to ensure a user goes through proper login flow.
    """
    if not redis_client or not email:
        return
    
    try:
        # Remove all possible session types for this user
        patterns_to_clean = [
            f"librechat_session:*{email}*",
            f"user_session:{email}",
            f"enhanced_session:*{email}*"
        ]
        
        cleaned = 0
        for pattern in patterns_to_clean:
            for key in redis_client.scan_iter(match=pattern):
                redis_client.delete(key)
                cleaned += 1
        
        # Also clean IP sessions that might contain this user
        for key in redis_client.scan_iter(match="ip_session:*"):
            try:
                session_data = redis_client.get(key)
                if session_data:
                    user_data = json.loads(session_data)
                    if user_data.get('email') == email:
                        redis_client.delete(key)
                        cleaned += 1
            except:
                pass
        
        logger.info(f"✅ Forced fresh login for {email} - removed {cleaned} sessions")
        
    except Exception as e:
        logger.error(f"❌ Failed to force fresh login: {e}")


# ============================================================================
# INTEGRATION: Add to Your Auto-Login Endpoint
# ============================================================================
"""
ADD THIS TO YOUR EXISTING librechat_auto_login FUNCTION:

# After creating user_context, add this line:
await create_strict_autologin_session(user_context, request, session_id)

# If you want to force fresh login for a user before auto-login:
await force_fresh_login_for_user(user_email)
"""

# ============================================================================
# CRITICAL FIX: LibreChat LLM Integration Endpoints
# ============================================================================
# FILE: services/gateway/main.py
# REPLACE the entire llm_chat_completions function (around line 970-1150) with this COMPLETE FIXED version

# FILE: services/gateway/main.py
# REPLACE your entire llm_chat_completions function with this STREAMING-ENABLED version:
# FILE: services/gateway/main.py
# ENHANCED llm_chat_completions function with comprehensive debug logging
# ✅ PRESERVES all existing working functionality
# ✅ ADDS detailed debug logging for context extraction

@app.post("/llm/v1/chat/completions")
async def llm_chat_completions(
    request: Request,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """
    ✅ ENHANCED: LibreChat chat completions with comprehensive debug logging
    FORWARD: LibreChat → Gateway → LLM Service → DeepSeek V2
    REVERSE: DeepSeek V2 → LLM Service → Gateway → LibreChat → User
    """
    # ✅ PRESERVED: Declare all variables at function scope to prevent NameError
    user_context = None
    auth_method = "none"
    safe_username = "default"
    
    try:
        logger.info("=== BIDIRECTIONAL FLOW: LibreChat ↔ DeepSeek V2 START ===")
        
        # 🔍 DEBUG: Log comprehensive request details
        logger.info("🔍 ===== ENHANCED CONTEXT EXTRACTION DEBUG =====")
        logger.info(f"📋 REQUEST URL: {request.url}")
        logger.info(f"📋 REQUEST METHOD: {request.method}")
        logger.info(f"📋 CLIENT IP: {request.client.host}")
        logger.info(f"📋 USER-AGENT: {request.headers.get('user-agent', 'None')}")
        
        # 🔍 DEBUG: Log all headers
        logger.info("📋 ALL REQUEST HEADERS:")
        for name, value in request.headers.items():
            if 'auth' in name.lower() or 'token' in name.lower():
                logger.info(f"   {name}: {value[:20]}..." if len(value) > 20 else f"   {name}: {value}")
            else:
                logger.info(f"   {name}: {value}")
        
        # 🔍 DEBUG: Log all cookies
        logger.info("📋 ALL REQUEST COOKIES:")
        if request.cookies:
            for name, value in request.cookies.items():
                logger.info(f"   {name}: {value[:50]}..." if len(value) > 50 else f"   {name}: {value}")
        else:
            logger.info("   No cookies found")
        
        # ✅ PRESERVED: Parse and normalize LibreChat request
        request_data = await request.json()
        logger.info(f"📨 LibreChat request received: {len(request_data.get('messages', []))} messages")

        # ✅ PRESERVED: Check if streaming is requested
        is_streaming = request_data.get("stream", False)

        # ✅ ENHANCEMENT: Title generation detection and timeout optimization
        is_title_request = False
        if request_data.get("messages"):
            first_message = request_data["messages"][0]
            if (first_message.get("role") == "system" and 
                "title" in first_message.get("content", "").lower()):
                is_title_request = True

        request_type = "TITLE" if is_title_request else "CHAT"
        timeout_duration = 30.0 if is_title_request else 180.0

        logger.info(f"🎯 Request Type: {request_type} (timeout: {timeout_duration}s)")
        logger.info(f"🌊 Streaming requested: {is_streaming}")

        # 🔍 DEBUG: Log message details for title requests
        if is_title_request:
            logger.info("📋 TITLE GENERATION REQUEST DETECTED:")
            logger.info(f"   System Message: {first_message.get('content', '')[:100]}...")
            logger.info(f"   Total Messages: {len(request_data.get('messages', []))}")
            logger.info(f"   Model: {request_data.get('model', 'not-specified')}")
            logger.info(f"   Max Tokens: {request_data.get('max_tokens', 'not-specified')}")
            logger.info(f"   Temperature: {request_data.get('temperature', 'not-specified')}")
            logger.info(f"   Stream: {is_streaming}")
            logger.info("📋 END TITLE REQUEST DEBUG")
                
        
        
        # ✅ PRESERVED: Normalize message format for DeepSeek V2 compatibility
        if "messages" in request_data:
            normalized_messages = []
            for message in request_data["messages"]:
                normalized_message = message.copy()
                content = message.get("content")
                
                if isinstance(content, list):
                    text_parts = []
                    for item in content:
                        if isinstance(item, dict) and item.get("type") == "text":
                            text_parts.append(item.get("text", ""))
                    normalized_message["content"] = " ".join(text_parts)
                
                normalized_messages.append(normalized_message)
            
            request_data["messages"] = normalized_messages
        
        # ✅ ENHANCED: Extract BM1 AI CC user context with detailed debugging
        headers = {"Content-Type": "application/json"}
        
        # 🔍 DEBUG: Method 1 - Current user authentication (JWT tokens)
        logger.info("🧪 Testing Method 1: JWT Authentication")
        if current_user:
            user_context = current_user
            auth_method = "bm1_direct_auth"
            logger.info(f"✅ SUCCESS Method 1: BM1 AI CC direct auth: {current_user.get('email')}")
        else:
            logger.info("❌ Method 1: No current_user from JWT authentication")
        
        # 🔍 DEBUG: Method 2 - Nginx forwarded headers (if Method 1 failed)
        if not user_context:
            logger.info("🧪 Testing Method 2: Nginx Forwarded Headers")
            forwarded_user = request.headers.get("x-forwarded-user")
            if forwarded_user:
                user_context = {"email": forwarded_user, "user_type": "developer"}
                auth_method = "bm1_nginx_forwarded"
                logger.info(f"✅ SUCCESS Method 2: BM1 AI CC nginx forwarded: {forwarded_user}")
            else:
                logger.info("❌ Method 2: No x-forwarded-user header found")
                
                # Check other forwarded headers
                other_headers = ["x-user-email", "x-remote-user", "x-authenticated-user"]
                for header in other_headers:
                    value = request.headers.get(header)
                    if value:
                        user_context = {"email": value, "user_type": "developer"}
                        auth_method = "bm1_nginx_forwarded"
                        logger.info(f"✅ SUCCESS Method 2b: Found {header}: {value}")
                        break
                    else:
                        logger.info(f"❌ Method 2b: No {header} header found")
        
        # 🔍 DEBUG: Method 3 - LibreChat session extraction (if Methods 1&2 failed)
        if not user_context:
            logger.info("🧪 Testing Method 3: LibreChat Session Extraction")
            user_context = await extract_user_from_nginx_librechat_session(request)
            if user_context:
                auth_method = "librechat_session_extraction"
                logger.info(f"✅ SUCCESS Method 3: LibreChat session user: {user_context.get('email')}")
            else:
                logger.info("❌ Method 3: LibreChat session extraction failed")
        
        # 🔍 DEBUG: Method 4 - Cookie-based extraction (if Methods 1,2,3 failed)
        if not user_context:
            logger.info("🧪 Testing Method 4: Cookie-Based Extraction")
            
            # Test BM1 access token
            bm1_token = request.cookies.get("bm1_access_token")
            if bm1_token and redis_client:
                logger.info(f"📝 Found bm1_access_token: {bm1_token[:20]}...")
                try:
                    for key in redis_client.scan_iter(match="session:*"):
                        session_data = redis_client.get(key)
                        if session_data:
                            user_data = json.loads(session_data)
                            if user_data.get("access_token") == bm1_token:
                                user_context = user_data
                                auth_method = "bm1_cookie_token"
                                logger.info(f"✅ SUCCESS Method 4a: Found user by BM1 token: {user_data.get('email')}")
                                break
                    if not user_context:
                        logger.info("❌ Method 4a: No matching session found for BM1 token")
                except Exception as e:
                    logger.info(f"❌ Method 4a: Redis scan error: {e}")
            else:
                logger.info("❌ Method 4a: No bm1_access_token cookie or Redis unavailable")
            
            # Test LibreChat user cookie
            if not user_context:
                user_cookie = request.cookies.get("user")
                if user_cookie:
                    try:
                        logger.info(f"📝 Found user cookie: {user_cookie[:100]}...")
                        user_info = json.loads(user_cookie)
                        if user_info.get("platform") == "BM1_AI_CC":
                            user_context = {
                                "email": user_info.get("email"),
                                "fullName": user_info.get("name"),
                                "user_type": "developer"
                            }
                            auth_method = "bm1_librechat_cookie"
                            logger.info(f"✅ SUCCESS Method 4b: BM1 platform user: {user_info.get('email')}")
                        else:
                            logger.info(f"❌ Method 4b: User cookie platform: {user_info.get('platform')} (not BM1_AI_CC)")
                    except Exception as e:
                        logger.info(f"❌ Method 4b: User cookie parse error: {e}")
                else:
                    logger.info("❌ Method 4b: No user cookie found")
        
        # 🔍 DEBUG: Method 5 - Redis session scan (last resort)
        if not user_context and redis_client:
            logger.info("🧪 Testing Method 5: Redis Session Scan (Last Resort)")
            try:
                # Check for any LibreChat sessions
                librechat_keys = list(redis_client.scan_iter(match="librechat_session:*"))
                logger.info(f"📝 Found {len(librechat_keys)} LibreChat session keys")
                
                for key in librechat_keys[:3]:  # Check first 3
                    key_str = key.decode() if isinstance(key, bytes) else key
                    logger.info(f"📝 Checking LibreChat key: {key_str}")
                    session_data = redis_client.get(key)
                    if session_data:
                        try:
                            user_data = json.loads(session_data)
                            if user_data.get("email"):
                                user_context = user_data
                                auth_method = "redis_librechat_scan"
                                logger.info(f"✅ SUCCESS Method 5a: Found LibreChat session: {user_data.get('email')}")
                                break
                        except Exception as e:
                            logger.info(f"❌ Method 5a: Session parse error: {e}")
                
                # If still no context, check general sessions
                if not user_context:
                    session_keys = list(redis_client.scan_iter(match="session:*"))
                    logger.info(f"📝 Found {len(session_keys)} general session keys")
                    
                    for key in session_keys[:3]:  # Check first 3
                        key_str = key.decode() if isinstance(key, bytes) else key
                        logger.info(f"📝 Checking general key: {key_str}")
                        session_data = redis_client.get(key)
                        if session_data:
                            try:
                                user_data = json.loads(session_data)
                                if user_data.get("email"):
                                    user_context = user_data
                                    auth_method = "redis_general_scan"
                                    logger.info(f"✅ SUCCESS Method 5b: Found general session: {user_data.get('email')}")
                                    break
                            except Exception as e:
                                logger.info(f"❌ Method 5b: Session parse error: {e}")
                
                if not user_context:
                    logger.info("❌ Method 5: No valid sessions found in Redis")
                    
            except Exception as e:
                logger.info(f"❌ Method 5: Redis scan error: {e}")
        
        # 🔍 DEBUG: Final context extraction result
        if user_context:
            safe_username = "".join(c for c in user_context.get("email", "").split('@')[0] 
                                   if c.isalnum() or c in ('_'))
            logger.info("🎉 ===== CONTEXT EXTRACTION SUCCESS =====")
            logger.info(f"✅ User: {user_context.get('email')}")
            logger.info(f"✅ Method: {auth_method}")
            logger.info(f"✅ Safe Username: {safe_username}")
            logger.info(f"✅ Workspace: /workspace/{safe_username}")
            logger.info(f"✅ Database: userdb_{safe_username}")
        else:
            logger.warning("⚠️ ===== CONTEXT EXTRACTION FAILED =====")
            logger.warning("⚠️ All 5 methods failed to extract user context")
            logger.warning("⚠️ Using default context")
        
        # ✅ PRESERVED: Apply BM1 AI CC user context headers for DeepSeek V2
        if user_context:
            headers.update({
                "x-bm1-user-email": user_context.get("email", ""),
                "x-bm1-user-database": f"userdb_{safe_username}",
                "x-bm1-user-workspace": f"/workspace/{safe_username}",
                "x-bm1-safe-username": safe_username,
                "x-bm1-user-type": user_context.get("user_type", "developer"),
                "x-bm1-auth-method": auth_method,
                "x-bm1-platform": "librechat_via_bm1_ai_cc"
            })
            logger.info(f"🎯 BM1 AI CC context headers sent to DeepSeek V2: {user_context.get('email')}")
            
            # 🔍 DEBUG: Log all context headers being sent
            logger.info("📤 CONTEXT HEADERS BEING SENT TO LLM:")
            for header, value in headers.items():
                if 'bm1' in header.lower():
                    logger.info(f"   {header}: {value}")
        else:
            logger.warning("⚠️ No BM1 AI CC user context - using default context")
            headers.update({
                "x-bm1-user-email": "default@bm1.ai",
                "x-bm1-user-database": "userdb_default",
                "x-bm1-user-workspace": "/workspace/default",
                "x-bm1-safe-username": "default",
                "x-bm1-user-type": "developer",
                "x-bm1-auth-method": "default_fallback"
            })
        
        logger.info("🔍 ===== CONTEXT EXTRACTION DEBUG END =====")
        
        # ✅ PRESERVED: Handle streaming vs non-streaming requests differently
        if is_streaming:
            logger.info("🌊 Forwarding STREAMING request to DeepSeek V2")
            
            # ✅ PRESERVED: Streaming logic exactly as before
            async def stream_from_llm():
                try:
                    async with httpx.AsyncClient(timeout=timeout_duration) as client:
                        async with client.stream(
                            "POST",
                            "http://llm:8001/v1/chat/completions",
                            headers=headers,
                            json=request_data  # ✅ Includes stream: true
                        ) as response:
                            
                            logger.info(f"✅ LLM {request_type} streaming response status: {response.status_code}")
                            
                            if response.status_code == 200:
                                # ✅ Forward streaming chunks as they arrive
                                async for chunk in response.aiter_text():
                                    if chunk.strip():
                                        yield chunk
                                        logger.debug(f"📡 Forwarded streaming chunk: {chunk[:50]}...")
                            else:
                                # ✅ Handle streaming errors
                                error_text = await response.atext()
                                logger.error(f"❌ LLM streaming error {response.status_code}: {error_text}")
                                error_chunk = {
                                    "id": f"chatcmpl-{int(time.time())}",
                                    "object": "chat.completion.chunk",
                                    "created": int(time.time()),
                                    "model": request_data.get("model", "bm1-assistant"),
                                    "choices": [{
                                        "index": 0,
                                        "delta": {"content": f"Error: {response.status_code}"},
                                        "finish_reason": "stop"
                                    }]
                                }
                                yield f"data: {json.dumps(error_chunk)}\n\n"
                                yield "data: [DONE]\n\n"
                                
                except Exception as stream_error:
                    logger.error(f"❌ Streaming error: {stream_error}")
                    error_chunk = {
                        "id": f"chatcmpl-{int(time.time())}",
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": request_data.get("model", "bm1-assistant"),
                        "choices": [{
                            "index": 0,
                            "delta": {"content": f"Gateway streaming error: {str(stream_error)}"},
                            "finish_reason": "stop"
                        }]
                    }
                    yield f"data: {json.dumps(error_chunk)}\n\n"
                    yield "data: [DONE]\n\n"
            
            # ✅ PRESERVED: Return streaming response
            return StreamingResponse(
                stream_from_llm(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Headers": "*"
                }
            )
        
        else:
            # ✅ PRESERVED: NON-STREAMING logic exactly as before
            logger.info("📦 Forwarding NON-STREAMING request to DeepSeek V2")
            
            try:
                async with httpx.AsyncClient(timeout=timeout_duration) as client:
                    response = await client.post(
                        "http://llm:8001/v1/chat/completions",
                        headers=headers,
                        json=request_data
                    )
                    
                    logger.info(f"✅ LLM {request_type} non-streaming response status: {response.status_code}")
                    
                    if response.status_code == 200:
                        response_data = response.json()
                        
                        # ✅ PRESERVED: Enhance response with BM1 AI CC context
                        if user_context:
                            if "user_context" not in response_data:
                                response_data["user_context"] = {}
                            
                            response_data["user_context"].update({
                                "user": user_context.get("email"),
                                "workspace": f"/workspace/{safe_username}",
                                "database": f"userdb_{safe_username}",
                                "scoped_to_user": True,
                                "auth_method": auth_method
                            })
                            
                            response_data["bm1_ai_cc_context"] = {
                                "user": user_context.get("email"),
                                "workspace": f"/workspace/{safe_username}",
                                "database": f"userdb_{safe_username}",
                                "platform": "BM1_AI_CC_via_LibreChat",
                                "scoped_to_user": True,
                                "response_type": "workspace_aware"
                            }
                        
                        logger.info(f"✅ {request_type} response enhanced with BM1 AI CC context for LibreChat")
                        logger.info("=== BIDIRECTIONAL FLOW: COMPLETE - Response ready for LibreChat ===")
                        return response_data
                    
                    else:
                        # ✅ PRESERVED: Handle LLM service errors
                        error_text = response.text
                        logger.error(f"❌ LLM service error {response.status_code}: {error_text}")
                        
                        return {
                            "id": f"chatcmpl-{int(time.time())}",
                            "object": "chat.completion",
                            "created": int(time.time()),
                            "model": request_data.get("model", "bm1-assistant"),
                            "choices": [{
                                "index": 0,
                                "message": {
                                    "role": "assistant",
                                    "content": f"I apologize, but I'm experiencing a technical issue (HTTP {response.status_code}). Please try your request again."
                                },
                                "finish_reason": "stop"
                            }],
                            "usage": {"prompt_tokens": 0, "completion_tokens": 20, "total_tokens": 20},
                            "bm1_ai_cc_context": {
                                "error": f"llm_service_error_{response.status_code}",
                                "user": user_context.get("email") if user_context else "unknown",
                                "fallback_used": True
                            }
                        }
                        
            except httpx.TimeoutException as timeout_error:
                # ✅ PRESERVED: Handle timeouts
                logger.error(f"❌ LLM service timeout after {timeout_duration} seconds ({request_type}): {timeout_error}")
                return {
                    "id": f"chatcmpl-{int(time.time())}",
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": request_data.get("model", "bm1-assistant"),
                    "choices": [{
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": f"I apologize, but the AI service is taking longer than expected ({timeout_duration}s timeout for {request_type}). Please try again with a shorter message."
                        },
                        "finish_reason": "stop"
                    }],
                    "usage": {"prompt_tokens": 0, "completion_tokens": 20, "total_tokens": 20},
                    "bm1_ai_cc_context": {
                        "error": "llm_service_timeout",
                        "user": user_context.get("email") if user_context else "unknown",
                        "fallback_used": True
                    }
                }
                
            except Exception as e:
                # ✅ PRESERVED: Handle unexpected errors
                logger.error(f"❌ Unexpected error: {e}")
                return {
                    "id": f"chatcmpl-{int(time.time())}",
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": request_data.get("model", "bm1-assistant"),
                    "choices": [{
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": "I apologize, but I'm experiencing a technical issue. Please try your request again."
                        },
                        "finish_reason": "stop"
                    }],
                    "usage": {"prompt_tokens": 0, "completion_tokens": 20, "total_tokens": 20},
                    "bm1_ai_cc_context": {
                        "error": "gateway_error",
                        "user": user_context.get("email") if user_context else "unknown",
                        "fallback_used": True
                    }
                }
                
    except Exception as e:
        # ✅ PRESERVED: Handle gateway processing errors
        logger.error(f"💥 Gateway request processing error: {e}")
        return {
            "id": f"chatcmpl-{int(time.time())}",
            "object": "chat.completion", 
            "created": int(time.time()),
            "model": "bm1-assistant",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "I apologize, but I'm experiencing a technical issue. Please try your request again."
                },
                "finish_reason": "stop"
            }],
            "usage": {"prompt_tokens": 0, "completion_tokens": 20, "total_tokens": 20},
            "error": {
                "type": "gateway_error",
                "message": str(e)
            }
        }



async def extract_user_from_cookies(request: Request) -> Optional[dict]:
    """Extract user context from browser cookies (enhanced fallback method)"""
    try:
        # Check for BM1 specific cookies
        bm1_token = request.cookies.get("bm1_access_token")
        if bm1_token and redis_client:
            # Try to find user session by token
            for key in redis_client.scan_iter(match="session:*"):
                session_data = redis_client.get(key)
                if session_data:
                    user_data = json.loads(session_data)
                    # Simple token correlation (in production, use proper JWT validation)
                    if user_data.get("access_token") == bm1_token:
                        logger.info(f"Found user via BM1 token: {user_data.get('email')}")
                        return user_data
        
        # Check for LibreChat session cookies
        librechat_token = request.cookies.get("token") or request.cookies.get("refreshToken")
        if librechat_token:
            # Create default user context for LibreChat sessions
            return {"email": "librechat_user@bm1.ai", "user_type": "developer"}
            
        return None
        
    except Exception as e:
        logger.error(f"Failed to extract user from cookies: {e}")
        return None

# ADD THIS HELPER FUNCTION
async def extract_user_from_librechat_context(request: Request) -> Optional[dict]:
    """Extract user context from LibreChat request patterns"""
    try:
        # Method 1: Check for forwarded headers from nginx/LibreChat
        forwarded_user = request.headers.get("x-forwarded-user")
        if forwarded_user:
            return {"email": forwarded_user, "user_type": "developer"}
        
        # Method 2: Extract from request IP session mapping
        client_ip = request.client.host
        if client_ip and redis_client:
            # Look for active session by IP
            session_key = f"ip_session:{client_ip}"
            session_data = redis_client.get(session_key)
            if session_data:
                return json.loads(session_data)
        
        # Method 3: Check User-Agent for LibreChat patterns
        user_agent = request.headers.get("user-agent", "")
        if "CustomOpenAIClient/JS" in user_agent:
            # This is a LibreChat request - try to find active user session
            if redis_client:
                # Get most recent active session
                for key in redis_client.scan_iter(match="session:*"):
                    session_data = redis_client.get(key)
                    if session_data:
                        user_data = json.loads(session_data)
                        # Return first active session (in a real scenario you'd need better session mapping)
                        logger.info(f"Using active session for LibreChat request: {user_data.get('email')}")
                        return user_data
        
        return None
        
    except Exception as e:
        logger.error(f"Failed to extract LibreChat user context: {e}")
        return None


# --- LibreChat Auto-Login Endpoint (NEW) ---
# FILE: services/gateway/main.py
# REPLACE the existing librechat_auto_login function (around line 1100) with this enhanced version


# FILE: services/gateway/main.py
# REPLACE your entire librechat_auto_login function with this complete fixed version
# FILE: services/gateway/main.py
# LOCATION: Replace the existing librechat_auto_login function (around line 1100)

from fastapi import BackgroundTasks  # ← ADD this import at the top of file

@app.get("/librechat-auto-login", tags=["Auto-Login"])
async def librechat_auto_login(
    user: str,
    request: Request,
    background_tasks: BackgroundTasks,  # ← ADD this parameter
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """ENHANCED: LibreChat auto-login with NON-BLOCKING User Manager integration"""
    logger.info("=== BM1 AI CC → LIBRECHAT AUTO-LOGIN NON-BLOCKING ===")
    logger.info(f"Auto-login requested for user: {user}")
    logger.info(f"Current user from auth: {current_user}")
    
    try:
        # ✅ PRESERVED: Multi-method user context extraction for auto-login
        user_context = None
        auth_method = "none"
        
        # Method 1: Direct BM1 AI CC authentication (preferred)
        if current_user:
            user_context = current_user
            auth_method = "bm1_direct_auth"
            logger.info(f"✅ BM1 AI CC direct auth: {current_user.get('email')}")
        
        # Method 2: Nginx forwarded headers from BM1 AI CC
        elif request.headers.get("x-forwarded-user"):
            forwarded_user = request.headers.get("x-forwarded-user")
            user_context = {"email": forwarded_user, "user_type": "developer"}
            auth_method = "bm1_nginx_forwarded"
            logger.info(f"✅ BM1 AI CC nginx forwarded: {forwarded_user}")
        
        # Method 3: Authorization header extraction (Nginx-proxied)
        elif request.headers.get("authorization"):
            auth_header = request.headers.get("authorization")
            if auth_header.startswith("Bearer "):
                token = auth_header.replace("Bearer ", "")
                try:
                    payload = jwt.decode(token, "bm1_ai_codecopilot_jwt_secret_key_for_authentication_2025", algorithms=["HS256"])
                    session_id = payload.get("sid")
                    if session_id and redis_client:
                        session_data = redis_client.get(f"session:{session_id}")
                        if session_data:
                            user_context = json.loads(session_data)
                            auth_method = "bm1_token_extracted"
                            logger.info(f"✅ BM1 AI CC token extracted: {user_context.get('email')}")
                except jwt.PyJWTError:
                    pass
        
        # 🎯 ENHANCED: Create strict session if we have valid user context from Methods 1-3
        if user_context:
            try:
                import time
                session_id = f"bm1_strict_{int(time.time())}"
                await create_strict_autologin_session(user_context, request, session_id)
                logger.info(f"✅ Strict auto-login session created for: {user_context.get('email')}")
                
                # 🚀 NEW: Trigger User Manager session creation in BACKGROUND (non-blocking)
                background_tasks.add_task(
                    call_user_manager_to_create_session_background,
                    user_context
                )
                logger.info(f"🔄 Background User Manager session creation queued for: {user_context.get('email')}")
                
                # ⚡ IMMEDIATE: Return enhanced session redirect without waiting
                return await create_enhanced_librechat_session_with_strict_mapping(user_context, request)
                
            except Exception as session_error:
                logger.warning(f"⚠️ Failed to create strict session: {session_error}")
        
        # ✅ PRESERVED: Redis fallback instead of immediate failure
        if not user_context:
            logger.warning(f"⚠️ No direct auth context for {user}, trying Redis fallback...")
            
            # 🔧 REDIS FALLBACK: Use existing LibreChat session
            if redis_client:
                try:
                    # Get existing LibreChat session from Redis
                    session_key = f"librechat_session:{user}"
                    session_data = redis_client.get(session_key)
                    
                    if session_data:
                        librechat_session = json.loads(session_data)
                        logger.info(f"✅ Found existing LibreChat session for {user}")
                        
                        # 🎯 ENHANCED: Validate and refresh the existing session
                        session_user_context = librechat_session.get("user_context") or {"email": user, "user_type": "developer"}
                        try:
                            import time
                            session_id = f"bm1_fallback_{int(time.time())}"
                            await create_strict_autologin_session(session_user_context, request, session_id)
                            logger.info(f"✅ Refreshed strict session for fallback user: {user}")
                        except Exception as fallback_session_error:
                            logger.warning(f"⚠️ Failed to refresh fallback session: {fallback_session_error}")
                        
                        # Create redirect with existing LibreChat cookies
                        redirect_response = RedirectResponse(url="http://localhost:3001", status_code=302)
                        
                        # Set the real LibreChat cookies from Redis
                        if "cookies" in librechat_session:
                            cookies = librechat_session["cookies"]
                            
                            # Set refreshToken (most important for LibreChat)
                            if "refreshToken" in cookies:
                                redirect_response.set_cookie(
                                    key="refreshToken",
                                    value=cookies["refreshToken"],
                                    domain="localhost",
                                    path="/",
                                    httponly=True,
                                    secure=False,
                                    samesite="lax",
                                    max_age=604800  # 7 days
                                )
                                logger.info(f"✅ Set refreshToken cookie for {user}")
                        
                        # Set user data if available
                        if "user_data" in librechat_session and "token" in librechat_session["user_data"]:
                            user_token = librechat_session["user_data"]["token"]
                            redirect_response.set_cookie(
                                key="token",
                                value=user_token,
                                domain="localhost",
                                path="/",
                                httponly=False,
                                secure=False,
                                samesite="lax",
                                max_age=86400  # 24 hours
                            )
                            logger.info(f"✅ Set user token cookie for {user}")
                        
                        logger.info(f"🚀 Redis fallback auto-login successful for {user}")
                        return redirect_response
                    
                    else:
                        logger.warning(f"⚠️ No LibreChat session found in Redis for {user}")
                        
                except Exception as redis_error:
                    logger.error(f"❌ Redis fallback failed: {redis_error}")
            
            # Final fallback - no user context and no Redis session
            logger.error(f"❌ All auto-login methods failed for {user}")
            return RedirectResponse(url="http://localhost:3001/login", status_code=302)
            
    except Exception as e:
        logger.error(f"❌ BM1 AI CC auto-login error: {e}")
        logger.exception("Full auto-login error:")
        return RedirectResponse(url="http://localhost:3001/login", status_code=302)


# 🚀 NEW: Background task function for User Manager integration
async def call_user_manager_to_create_session_background(user_context: dict):
    """BACKGROUND TASK: Create User Manager session without blocking user redirect"""
    try:
        user_email = user_context.get("email")
        if not user_email:
            logger.warning("⚠️ Background task: No user email provided")
            return
            
        logger.info(f"🔄 Background task: Starting User Manager session creation for {user_email}")
        
        # Extract safe username for password
        safe_username = "".join(c for c in user_email.split('@')[0] 
                               if c.isalnum() or c in ('_'))
        
        session_request = {
            "user_email": user_email,
            "username": safe_username,
            "temp_password": "bm1_secure_password_123"  # ✅ Use consistent password
        }
        
        # Call User Manager service via HTTP (with extended timeout for background task)
        async with httpx.AsyncClient(timeout=60.0) as client:
            user_manager_url = f"http://user-manager:8080/create-librechat-session"
            
            logger.info(f"🔄 Background task: Calling User Manager: {user_manager_url}")
            response = await client.post(user_manager_url, json=session_request)
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"✅ Background task: User Manager response: {result}")
                
                if result.get("status") == "success" and result.get("session_created"):
                    logger.info(f"✅ Background task: Real LibreChat session created for {user_email}")
                    
                    # Optionally: Store enhanced session data in Redis for future use
                    if redis_client:
                        try:
                            # Get the actual session cookies from User Manager
                            session_cookies_response = await client.get(
                                f"http://user-manager:8080/user/{user_email}/librechat-session"
                            )
                            
                            if session_cookies_response.status_code == 200:
                                session_data = session_cookies_response.json()
                                if session_data.get("has_session") and session_data.get("cookies"):
                                    # Store in Redis for future auto-logins
                                    session_key = f"librechat_session:{user_email}"
                                    redis_session_data = {
                                        "user_context": user_context,
                                        "cookies": session_data["cookies"],
                                        "user_data": session_data.get("user_data", {}),
                                        "created_at": time.time()
                                    }
                                    redis_client.setex(
                                        session_key, 
                                        604800,  # 7 days
                                        json.dumps(redis_session_data)
                                    )
                                    logger.info(f"✅ Background task: Session data cached in Redis for {user_email}")
                        except Exception as redis_cache_error:
                            logger.warning(f"⚠️ Background task: Failed to cache session in Redis: {redis_cache_error}")
                
                else:
                    logger.warning(f"⚠️ Background task: User Manager session creation failed: {result}")
            
            else:
                logger.error(f"❌ Background task: User Manager returned status {response.status_code}: {response.text}")
                
    except Exception as background_error:
        logger.error(f"❌ Background task: User Manager call failed: {background_error}")
        logger.exception("Background task error details:")


# ✅ PRESERVED: All existing helper functions remain unchanged
# - create_librechat_redirect_with_real_cookies()
# - create_enhanced_librechat_session_with_strict_mapping()  
# - create_strict_autologin_session()
# (These functions are already working and should not be modified)


# ============================================================================
# 🆕 ENHANCED HELPER FUNCTIONS (Replace your existing ones)
# ============================================================================

async def create_librechat_redirect_with_real_cookies(cookies: dict, user_email: str) -> RedirectResponse:
    """Create redirect with real LibreChat cookies from User Manager"""
    try:
        redirect_response = RedirectResponse(url="http://localhost:3001", status_code=302)
        
        cookies_set = 0
        for cookie_name, cookie_value in cookies.items():
            redirect_response.set_cookie(
                key=cookie_name,
                value=cookie_value,
                domain="localhost",
                path="/",
                httponly=True if cookie_name == "refreshToken" else False,
                secure=False,
                samesite="lax"
            )
            cookies_set += 1
        
        logger.info(f"✅ LibreChat auto-login successful for {user_email} - {cookies_set} cookies set")
        return redirect_response
        
    except Exception as e:
        logger.error(f"❌ Failed to create cookie redirect: {e}")
        return RedirectResponse(url="http://localhost:3001/login", status_code=302)


async def create_enhanced_librechat_session_with_strict_mapping(user_context: dict, request: Request) -> RedirectResponse:
    """ENHANCED: Create LibreChat session with strict mapping"""
    try:
        logger.info(f"Creating enhanced LibreChat session for {user_context.get('email')}")
        
        # Generate session ID
        import time
        session_id = f"bm1_enhanced_{int(time.time())}"
        safe_username = "".join(c for c in user_context.get("email", "").split('@')[0] 
                               if c.isalnum() or c in ('_'))
        
        # 🎯 NEW: Create strict session mapping FIRST
        try:
            await create_strict_autologin_session(user_context, request, session_id)
        except Exception as strict_error:
            logger.warning(f"⚠️ Failed to create strict mapping: {strict_error}")
        
        # Enhanced user info with BM1 AI CC context
        user_info = {
            "email": user_context.get("email"),
            "name": safe_username,
            "id": user_context.get("user_id", user_context.get("email")),
            "workspace": f"/workspace/{safe_username}",
            "database": f"userdb_{safe_username}",
            "platform": "BM1_AI_CC_Enhanced",
            "session_id": session_id
        }
        
        # Create redirect with enhanced session cookies
        redirect_response = RedirectResponse(url="http://localhost:3001", status_code=302)
        
        # Set enhanced LibreChat session cookies
        redirect_response.set_cookie(
            key="sessionId",
            value=session_id,
            path="/",
            httponly=False,
            secure=False,
            samesite="lax",
            max_age=3600
        )
        
        redirect_response.set_cookie(
            key="user",
            value=json.dumps(user_info),
            path="/",
            httponly=False,
            secure=False,
            samesite="lax",
            max_age=3600
        )
        
        logger.info(f"✅ Enhanced LibreChat session created for {user_context.get('email')}")
        return redirect_response
        
    except Exception as e:
        logger.error(f"❌ Failed to create enhanced session: {e}")
        return RedirectResponse(url="http://localhost:3001/login", status_code=302)


# ✅ ADD these helper functions after the main function:

async def create_librechat_redirect_with_real_cookies(cookies: dict, user_email: str) -> RedirectResponse:
    """Create redirect with real LibreChat cookies from User Manager"""
    try:
        redirect_response = RedirectResponse(url="http://localhost:3001", status_code=302)
        
        cookies_set = 0
        for cookie_name, cookie_value in cookies.items():
            redirect_response.set_cookie(
                key=cookie_name,
                value=cookie_value,
                domain="localhost", # 👈 ADD THIS FOR FORCE FIND THE COOKIES
                path="/",
                httponly=True if cookie_name == "refreshToken" else False,
                secure=False,
                samesite="lax"
            )
            cookies_set += 1
        
        logger.info(f"✅ LibreChat auto-login successful for {user_email} - {cookies_set} cookies set")
        return redirect_response
        
    except Exception as e:
        logger.error(f"❌ Failed to create cookie redirect: {e}")
        return RedirectResponse(url="http://localhost:3001/login", status_code=302)


async def create_enhanced_librechat_session(user_context: dict, request: Request) -> RedirectResponse:
    """Create enhanced LibreChat session as fallback"""
    try:
        logger.info(f"Creating enhanced LibreChat session for {user_context.get('email')}")
        
        # Create enhanced LibreChat session cookies
        redirect_response = RedirectResponse(url="http://localhost:3001", status_code=302)
        
        # Enhanced session ID
        session_id = f"bm1_enhanced_{int(time.time())}"
        safe_username = "".join(c for c in user_context.get("email", "").split('@')[0] 
                               if c.isalnum() or c in ('_'))
        
        # Enhanced user info with BM1 AI CC context
        user_info = {
            "email": user_context.get("email"),
            "name": safe_username,
            "id": user_context.get("user_id", user_context.get("email")),
            "workspace": f"/workspace/{safe_username}",
            "database": f"userdb_{safe_username}",
            "platform": "BM1_AI_CC_Enhanced",
            "session_id": session_id
        }
        
        # Set enhanced LibreChat session cookies
        redirect_response.set_cookie(
            key="sessionId",
            value=session_id,
            path="/",
            httponly=False,
            secure=False,
            samesite="lax",
            max_age=3600
        )
        
        redirect_response.set_cookie(
            key="user",
            value=json.dumps(user_info),
            path="/",
            httponly=False,
            secure=False,
            samesite="lax",
            max_age=3600
        )
        
        # Store session mapping in Redis for future requests
        if redis_client:
            client_ip = (request.headers.get("x-real-ip") or 
                        request.headers.get("x-forwarded-for") or 
                        request.client.host)
            redis_client.setex(f"ip_session:{client_ip}", 3600, json.dumps(user_context))
            redis_client.setex(f"enhanced_session:{session_id}", 3600, json.dumps(user_context))
            logger.info(f"✅ Enhanced session mappings created for: {user_context.get('email')}")
        
        logger.info(f"✅ Enhanced LibreChat session created for {user_context.get('email')}")
        return redirect_response
        
    except Exception as e:
        logger.error(f"❌ Failed to create enhanced session: {e}")
        return RedirectResponse(url="http://localhost:3001/login", status_code=302)




async def create_librechat_redirect_with_cookies(session_data: dict, user: str) -> RedirectResponse:
    """Create redirect with LibreChat cookies from user-manager"""
    try:
        redirect_response = RedirectResponse(url="http://localhost:3001", status_code=302)
        
        cookies_set = 0
        for cookie_name, cookie_value in session_data["cookies"].items():
            redirect_response.set_cookie(
                key=cookie_name,
                value=cookie_value,
                path="/",
                httponly=True if cookie_name == "refreshToken" else False,
                secure=False,
                samesite="lax"
            )
            cookies_set += 1
        
        logger.info(f"LibreChat auto-login successful for {user} - {cookies_set} cookies set")
        return redirect_response
        
    except Exception as e:
        logger.error(f"Failed to create cookie redirect: {e}")
        return RedirectResponse(url="http://localhost:3001/login", status_code=302)


# ADD: Test endpoint to check auto-login
@app.get("/test-auto-login")
async def test_auto_login(request: Request, current_user: Optional[dict] = Depends(get_current_user_optional)):
    """Test auto-login functionality"""
    return {
        "auto_login_url": "/librechat-auto-login?user=test",
        "current_user": current_user,
        "headers": dict(request.headers),
        "cookies": dict(request.cookies),
        "client_ip": request.client.host if request.client else "unknown"
    }

# --- Preserved Log Viewer Endpoints ---
@app.get("/logs/{service}")
async def get_service_logs_page(service: str):
    """HTTP endpoint serving log viewer HTML page for iframes (Preserved)"""
    
    # Validate service
    if service not in SERVICE_CONTAINER_MAPPING:
        return HTMLResponse(
            content=f"<html><body><h1>Error: Unknown service '{service}'</h1></body></html>",
            status_code=404
        )
    
    # Generate HTML log viewer page (preserved exact functionality)
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{service.upper()} Logs</title>
        <style>
            body {{ 
                margin: 0; 
                padding: 10px; 
                font-family: 'Courier New', monospace; 
                background: #1a1a1a; 
                color: #00ff00; 
                font-size: 12px;
                line-height: 1.4;
            }}
            .log-container {{ 
                height: 100vh; 
                overflow-y: auto; 
                white-space: pre-wrap; 
                word-break: break-all;
            }}
            .log-line {{ 
                border-bottom: 1px solid #333; 
                padding: 2px 0; 
            }}
            .error {{ color: #ff4444; }}
            .warning {{ color: #ffaa00; }}
            .info {{ color: #4444ff; }}
            .timestamp {{ color: #888; }}
        </style>
    </head>
    <body>
        <div class="log-container" id="logContainer">
            <div class="log-line">Connecting to {service} logs...</div>
        </div>
        
        <script>
            const container = document.getElementById('logContainer');
            const ws = new WebSocket('ws://localhost:8000/api/ws/logs/{service}');
            
            ws.onopen = function() {{
                container.innerHTML = '<div class="log-line info">✅ Connected to {service} logs</div>';
            }};
            
            ws.onmessage = function(event) {{
                const logLine = document.createElement('div');
                logLine.className = 'log-line';
                
                // Color code different log levels
                const message = event.data;
                if (message.includes('ERROR') || message.includes('Failed')) {{
                    logLine.className += ' error';
                }} else if (message.includes('WARNING') || message.includes('WARN')) {{
                    logLine.className += ' warning';
                }} else if (message.includes('INFO')) {{
                    logLine.className += ' info';
                }}
                
                logLine.textContent = new Date().toISOString().substr(11, 8) + ' | ' + message;
                container.appendChild(logLine);
                
                // Auto-scroll to bottom
                container.scrollTop = container.scrollHeight;
                
                // Limit to 1000 lines
                if (container.children.length > 1000) {{
                    container.removeChild(container.firstChild);
                }}
            }};
            
            ws.onerror = function(error) {{
                const errorLine = document.createElement('div');
                errorLine.className = 'log-line error';
                errorLine.textContent = '❌ WebSocket error: ' + error;
                container.appendChild(errorLine);
            }};
            
            ws.onclose = function() {{
                const closeLine = document.createElement('div');
                closeLine.className = 'log-line warning';
                closeLine.textContent = '⚠️  Connection closed. Reconnecting in 5 seconds...';
                container.appendChild(closeLine);
                
                setTimeout(() => location.reload(), 5000);
            }};
        </script>
    </body>
    </html>
    """
    
    return HTMLResponse(content=html_content)


# ============================================================================
# ADDITIONAL DEBUG ENDPOINTS - Add these to your Gateway
# ============================================================================

@app.get("/debug/context/{user_email}", tags=["Debug"])
async def debug_user_context(user_email: str, request: Request):
    """Debug endpoint to test context extraction for specific user"""
    logger.info(f"🔍 Debug context extraction for: {user_email}")
    
    # Simulate request headers for testing
    test_headers = {
        "x-forwarded-user": user_email,
        "user-agent": "CustomOpenAIClient/JS v1.0"
    }
    
    # Create mock request with test headers
    class MockRequest:
        def __init__(self):
            self.headers = test_headers
            self.cookies = {}
            self.client = type('obj', (object,), {'host': '172.18.0.18'})()
            self.url = request.url
            self.method = "POST"
    
    mock_request = MockRequest()
    
    # Test context extraction
    context = await context_debug.extract_user_context_with_debug(mock_request)
    
    return {
        "user_email": user_email,
        "context_extracted": context is not None,
        "context_data": context,
        "test_headers": test_headers,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/debug/simulate-librechat", tags=["Debug"])
async def debug_simulate_librechat_request(request: Request):
    """Simulate a LibreChat request for testing"""
    logger.info("🧪 Simulating LibreChat request...")
    
    # Create mock LibreChat request
    mock_request_data = {
        "model": "deepseek-coder",
        "messages": [{"role": "user", "content": "Test context propagation"}],
        "stream": False
    }
    
    # Test the context extraction
    context = await context_debug.extract_user_context_with_debug(request)
    
    return {
        "simulation": "librechat_request",
        "context_extracted": context is not None,
        "context_data": context,
        "request_headers": dict(request.headers),
        "request_cookies": dict(request.cookies),
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health")
async def health_check():
    """Simple health check that responds immediately"""
    try:
        return {
            "status": "healthy",
            "service": "gateway",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "2.0.0",
            "debug_enabled": True
        }
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return {
            "status": "unhealthy", 
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

@app.get("/debug/redis/sessions")
async def debug_redis_sessions():
    """Debug endpoint to check Redis sessions"""
    if not redis_client:
        return {"error": "Redis client not available"}
    
    try:
        sessions = {}
        
        # Check LibreChat sessions
        librechat_keys = list(redis_client.scan_iter(match="librechat_session:*"))
        sessions["librechat_sessions"] = len(librechat_keys)
        sessions["librechat_keys"] = [key.decode() if isinstance(key, bytes) else key for key in librechat_keys[:5]]
        
        # Check general sessions
        general_keys = list(redis_client.scan_iter(match="session:*"))
        sessions["general_sessions"] = len(general_keys)
        sessions["general_keys"] = [key.decode() if isinstance(key, bytes) else key for key in general_keys[:5]]
        
        # Check for specific user
        user_sessions = list(redis_client.scan_iter(match="*bmmess*"))
        sessions["user_specific"] = [key.decode() if isinstance(key, bytes) else key for key in user_sessions]
        
        return sessions
        
    except Exception as e:
        return {"error": str(e)}

# ============================================================================
# TITLE GENERATION & USER CONTEXT DEBUG ENDPOINTS
# ============================================================================

@app.get("/llm/debug/title-stats")
async def get_title_generation_stats(
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """
    Debug endpoint compatible with your 5-method user context system
    """
    user_email = "anonymous"
    auth_method = "none"
    
    if current_user:
        user_email = current_user.get("email", "anonymous")
        auth_method = "jwt_direct"
    
    logger.info(f"📊 Title generation stats requested by: {user_email} (method: {auth_method})")
    
    return {
        "status": "monitoring_active_with_enhanced_context",
        "title_generation_enabled": True,
        "user_context_methods": [
            "jwt_authentication",
            "nginx_forwarded_headers", 
            "librechat_session_extraction",
            "cookie_based_extraction",
            "redis_session_scan"
        ],
        "gateway_features": {
            "bidirectional_flow_logging": "enabled",
            "message_normalization": "enabled", 
            "comprehensive_error_handling": "enabled",
            "response_enhancement": "enabled",
            "streaming_support": "enabled"
        },
        "configuration": {
            "title_timeout": "30s",
            "chat_timeout": "180s",
            "user_context_methods": 5,
            "debug_logging": "comprehensive"
        },
        "current_user": {
            "email": user_email,
            "auth_method": auth_method,
            "timestamp": time.time()
        }
    }

@app.post("/llm/debug/test-title-with-context")
async def test_title_generation_with_context(
    request: Request,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """
    Test title generation using your existing user context extraction system
    """
    logger.info("🧪 Testing title generation with full context extraction...")
    
    # Use your existing user context extraction logic
    user_context = None
    auth_method = "none"
    
    # Method 1: JWT Authentication
    if current_user:
        user_context = current_user
        auth_method = "bm1_direct_auth"
        logger.info(f"✅ Test using Method 1 (JWT): {current_user.get('email')}")
    
    # Method 2: Try other methods if JWT failed
    if not user_context:
        forwarded_user = request.headers.get("x-forwarded-user")
        if forwarded_user:
            user_context = {"email": forwarded_user, "user_type": "developer"}
            auth_method = "bm1_nginx_forwarded"
            logger.info(f"✅ Test using Method 2 (Nginx): {forwarded_user}")
    
    # Method 3: LibreChat session (if your function exists)
    if not user_context:
        try:
            user_context = await extract_user_from_nginx_librechat_session(request)
            if user_context:
                auth_method = "librechat_session_extraction"
                logger.info(f"✅ Test using Method 3 (LibreChat): {user_context.get('email')}")
        except:
            logger.info("❌ Method 3 (LibreChat session) not available or failed")
    
    # Create test title request
    test_request = {
        "model": "bm1-assistant",
        "messages": [
            {
                "role": "system",
                "content": "Generate a concise, descriptive title (max 50 chars) for this conversation. Focus on the main technical topic or problem being discussed."
            },
            {
                "role": "user", 
                "content": "Test conversation about BM1 AI CodeCopilot title generation debugging with comprehensive user context extraction using 5-method authentication system."
            }
        ],
        "max_tokens": 20,
        "temperature": 0.3,
        "stream": False
    }
    
    try:
        # Prepare headers using your existing system
        headers = {"Content-Type": "application/json"}
        
        if user_context:
            safe_username = "".join(c for c in user_context.get("email", "").split('@')[0] 
                                   if c.isalnum() or c in ('_'))
            headers.update({
                "x-bm1-user-email": user_context.get("email", ""),
                "x-bm1-user-database": f"userdb_{safe_username}",
                "x-bm1-user-workspace": f"/workspace/{safe_username}",
                "x-bm1-safe-username": safe_username,
                "x-bm1-user-type": user_context.get("user_type", "developer"),
                "x-bm1-auth-method": auth_method,
                "x-bm1-platform": "librechat_via_bm1_ai_cc"
            })
        
        # Test with 30-second timeout (title generation timeout)
        start_time = time.time()
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "http://llm:8001/v1/chat/completions",
                json=test_request,
                headers=headers
            )
            response.raise_for_status()
            
            result = response.json()
            generated_title = result.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
            response_time = (time.time() - start_time) * 1000
            
            logger.info(f"✅ Title generation test successful: '{generated_title}' ({response_time:.1f}ms)")
            
            return {
                "status": "success",
                "test_type": "title_generation_with_full_context",
                "generated_title": generated_title,
                "response_time_ms": round(response_time, 1),
                "user_context": {
                    "email": user_context.get("email") if user_context else "none",
                    "auth_method": auth_method,
                    "workspace": f"/workspace/{safe_username}" if user_context else "default",
                    "headers_sent": len([h for h in headers.keys() if 'bm1' in h])
                },
                "performance": "optimal" if response_time < 5000 else "slow" if response_time < 15000 else "critical",
                "timestamp": time.time()
            }
            
    except httpx.TimeoutException:
        logger.error("❌ Title generation test timeout after 30 seconds")
        return {
            "status": "timeout",
            "test_type": "title_generation_with_full_context", 
            "error": "timeout_after_30s",
            "user_context": {
                "email": user_context.get("email") if user_context else "none",
                "auth_method": auth_method
            },
            "timestamp": time.time(),
            "recommendation": "Check LLM service performance and your user context extraction"
        }
        
    except Exception as e:
        logger.error(f"❌ Title generation test failed: {e}")
        return {
            "status": "error",
            "test_type": "title_generation_with_full_context",
            "error": str(e),
            "user_context": {
                "email": user_context.get("email") if user_context else "none",
                "auth_method": auth_method
            },
            "timestamp": time.time(),
            "recommendation": "Check gateway implementation and service connectivity"
        }

# --- Root Endpoint (Preserved) ---
@app.get("/")
async def root():
    return {
        "message": "BM1 AI CodeCopilot Gateway - Enhanced with User Context", 
        "version": "2.0.0",
        "status": "healthy",
        "debug_enabled": True,  # ← Optional: Add this line
        "features": [
            "User context propagation",
            "LibreChat integration", 
            "AI service orchestration",
            "Real-time log streaming",
            "WebSocket support",
            "Health monitoring"
        ],
        "endpoints": {
            "health": "/health",
            "llm_chat": "/llm/v1/chat/completions",
            "llm_models": "/llm/v1/models", 
            "analyze": "/analyze",
            "logs": "/logs/{service}",
            "websocket": "/api/ws/logs/{service}"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)