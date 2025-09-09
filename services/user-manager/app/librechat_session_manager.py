# /services/user-manager/librechat_session_manager.py
# Simple LibreChat Auto-Login Implementation
# Replicates Odoo's session_id cookie mechanism

import asyncio
import requests
import json
import redis  # ✅ ADDED: Redis for session persistence
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger("bm1_user_manager.librechat_session")

class LibreChatSessionManager:
    """
    Creates LibreChat sessions programmatically, just like Odoo's session mechanism.
    
    How Odoo Works:
    1. POST /web/session/authenticate → Returns session_id
    2. Browser stores session_id cookie
    3. User navigates to Odoo → Already logged in
    
    How Our Solution Works:
    1. POST /api/auth/login → Returns JWT tokens
    2. We store the refresh token cookie
    3. User navigates to LibreChat → Already logged in
    """
    
    def __init__(self):
        self.librechat_url = "http://librechat:3000"
        
        # ✅ FIXED: Use Redis instead of memory for session persistence
        try:
            self.redis_client = redis.Redis(
                host="redis",
                port=6379,
                password="991394",  # Your existing Redis password
                decode_responses=True
            )
            self.redis_client.ping()  # Test connection
            logger.info("LibreChat session manager connected to Redis")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.redis_client = None
    
    def _store_session(self, user_email: str, session_data: Dict) -> bool:
        """Store session data in Redis with expiration"""
        if not self.redis_client:
            logger.error("Redis not available - cannot store session")
            return False
        
        try:
            # Store session with 7-day expiration
            session_key = f"librechat_session:{user_email}"
            self.redis_client.setex(
                session_key, 
                604800,  # 7 days in seconds
                json.dumps(session_data)
            )
            logger.info(f"LibreChat session stored in Redis for {user_email}")
            return True
        except Exception as e:
            logger.error(f"Failed to store session in Redis: {e}")
            return False
    
    def _get_session(self, user_email: str) -> Optional[Dict]:
        """Get session data from Redis"""
        if not self.redis_client:
            logger.error("Redis not available - cannot retrieve session")
            return None
        
        try:
            session_key = f"librechat_session:{user_email}"
            session_data = self.redis_client.get(session_key)
            if session_data:
                return json.loads(session_data)
            return None
        except Exception as e:
            logger.error(f"Failed to get session from Redis: {e}")
            return None
        
    async def create_user_session(self, user_email: str, username: str, temp_password: str = None) -> bool:
        """
        Create a LibreChat session for a user (like Odoo's session creation)
        
        Args:
            user_email: User's email address
            username: Safe username for LibreChat
            temp_password: Temporary password for initial login
            
        Returns:
            bool: True if session created successfully
        """
        try:
            # Step 1: Create LibreChat user if not exists
            await self._ensure_librechat_user_exists(user_email, username, temp_password)
            
            # Step 2: Perform programmatic login (like Odoo authenticate)
            session_data = await self._authenticate_librechat_user(user_email, temp_password or "bm1_default_password")
            
            if session_data:
                # ✅ FIXED: Store session cookies in Redis instead of memory
                if self._store_session(user_email, session_data):
                    logger.info(f"✅ LibreChat session created successfully for {user_email}")
                    return True
                else:
                    logger.error(f"Failed to store session for {user_email}")
                    return False
                
        except Exception as e:
            logger.error(f"❌ Failed to create LibreChat session for {user_email}: {e}")
            
        return False
    
    async def _ensure_librechat_user_exists(self, user_email: str, username: str, password: str) -> bool:
        """Ensure user exists in LibreChat (create if needed)"""
        
        # First, try to register the user
        # Ensure password meets LibreChat requirements (min 8 chars)
        register_data = {
            "name": username,
            "email": user_email,
            "password": password,  # This will now be the user's real password
            "confirm_password": password  # ✅ FIXED: LibreChat expects "confirm_password"
        }
     
        
        try:
            response = requests.post(
                f"{self.librechat_url}/api/auth/register",
                json=register_data,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            # User created or already exists - both are success cases
            if response.status_code in [200, 201, 409]:  # 409 = already exists
                return True
                
        except Exception as e:
            logger.warning(f"LibreChat registration attempt for {user_email}: {e}")
            
        return True  # Assume user exists if registration fails
    
    async def _authenticate_librechat_user(self, user_email: str, password: str) -> Optional[Dict]:
        """
        Authenticate with LibreChat API (like Odoo's /web/session/authenticate)
        
        Returns session data with cookies
        """
        
        login_data = {
            "email": user_email,
            "password": password
        }
        
        try:
            # Create a session to capture cookies
            session = requests.Session()
            
            response = session.post(
                f"{self.librechat_url}/api/auth/login",
                json=login_data,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                # Extract the session cookies (like Odoo's session_id)
                cookies = session.cookies.get_dict()
                response_data = response.json()
                
                return {
                    "cookies": cookies,
                    "user_data": response_data,
                }
                
        except Exception as e:
            logger.error(f"LibreChat authentication error for {user_email}: {e}")
            
            
        return None
    
    def get_user_session_cookies(self, user_email: str) -> Optional[Dict]:
        """Get stored session cookies for a user from Redis"""
        return self._get_session(user_email)
    
    async def create_auto_login_url(self, user_email: str) -> str:
        """
        Create auto-login URL that sets cookies and redirects to LibreChat
        Similar to how Odoo works with session_id
        """
        
        session_data = self.get_user_session_cookies(user_email)
        
        if session_data:
            # Create URL with session data embedded
            # This will be handled by the Gateway to set cookies and redirect
            return f"/librechat-auto-login?user={user_email}"
        else:
            # Fallback to normal LibreChat URL
            return f"{self.librechat_url}"