# /services/llm/user_context_integration.py
"""
LLM Service User Context Integration - Professional Version
Transforms your LLM service from shared to user-isolated responses
"""

from fastapi import Request, HTTPException, Depends
from typing import Optional, Dict, Any
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class UserContext:
    """User context extracted from Gateway headers"""
    
    def __init__(
        self,
        user_id: str,
        email: str,
        full_name: str,
        user_type: str,
        database_name: str,
        workspace_path: str,
        safe_username: str,
        session_id: Optional[str] = None,
        request_time: Optional[str] = None
    ):
        self.user_id = user_id
        self.email = email
        self.full_name = full_name
        self.user_type = user_type
        self.database_name = database_name
        self.workspace_path = workspace_path
        self.safe_username = safe_username
        self.session_id = session_id
        self.request_time = request_time or datetime.utcnow().isoformat()

    @classmethod
    def from_headers(cls, request: Request) -> Optional["UserContext"]:
        """Extract user context from Gateway headers - Production Ready"""
        headers = request.headers
        
        logger.debug(f"🔍 Extracting user context from {len(headers)} headers")
        
        # ✅ FIXED: Match actual Gateway headers from your logs
        required_headers = [
            "x-bm1-user-email",      # ✅ Gateway sends this
            "x-bm1-user-database",   # ✅ Gateway sends this  
            "x-bm1-user-workspace",  # ✅ Gateway sends this
            "x-bm1-safe-username"    # ✅ FIXED: Gateway sends this (not x-bm1-user-username)
        ]
        
        # ✅ PROFESSIONAL: Check headers without breaking the system
        missing_headers = [h for h in required_headers if h not in headers]
        if missing_headers:
            logger.warning(f"⚠️ Missing user context headers: {missing_headers}")
            logger.debug(f"Available headers: {[h for h in headers.keys() if 'bm1' in h.lower()]}")
            return None  # ✅ FIXED: Return None instead of raising HTTPException
        
        # ✅ FIXED: Generate user_id from email since Gateway doesn't send it
        email = headers.get("x-bm1-user-email", "")
        user_id = email.split('@')[0] if email else "unknown"
        
        try:
            return cls(
                user_id=user_id,  # ✅ FIXED: Generated from email
                email=email,
                full_name=headers.get("x-bm1-user-name", user_id.replace('_', ' ').title()),
                user_type=headers.get("x-bm1-user-type", "developer"),
                database_name=headers.get("x-bm1-user-database", ""),
                workspace_path=headers.get("x-bm1-user-workspace", ""),
                safe_username=headers.get("x-bm1-safe-username", ""),  # ✅ FIXED: Correct header name
                session_id=headers.get("x-bm1-session-id"),
                request_time=headers.get("x-bm1-request-time")
            )
        except Exception as e:
            logger.error(f"❌ UserContext creation failed: {e}")
            return None

    def to_dict(self) -> dict:
        """Convert to dictionary for logging/context"""
        return {
            "user_id": self.user_id,
            "email": self.email,
            "database": self.database_name,
            "workspace": self.workspace_path,
            "user_type": self.user_type,
            "safe_username": self.safe_username
        }

    def get_workspace_addons_path(self) -> str:
        """Get full custom addons path"""
        return f"{self.workspace_path}/custom_addons"

def get_user_context(request: Request) -> Optional[UserContext]:  # ✅ FIXED: Return Optional
    """Dependency to extract user context from Gateway headers"""
    return UserContext.from_headers(request)

class UserScopedLLM:
    """
    Professional User-Scoped LLM Response Generator
    
    This class ensures all AI responses are contextualized to the specific user:
    - References user's workspace and database
    - Applies user-specific patterns and preferences  
    - Maintains user isolation in responses
    - Integrates with BM1 AI CC Intelligence System
    """
    
    def __init__(self, llm_model, knowledge_base=None, deduplication=None):
        self.llm_model = llm_model
        # ✅ ENHANCED: Connect with existing intelligence system
        self.knowledge_base = knowledge_base      # Your existing KnowledgeBaseInterface
        self.deduplication = deduplication        # Your existing DeduplicationInterface

    def create_user_context_prompt(self, user_context: Optional[UserContext], user_prompt: str) -> str:
        """
        Create user-contextualized prompt with intelligence integration
        
        This transforms generic requests into user-specific contexts with AI intelligence
        """
        
        # ✅ PROFESSIONAL: Handle case when user_context is None
        if not user_context:
            base_prompt = f"""You are BM1 AI CodeCopilot, an expert Odoo developer assistant.

⚠️ SYSTEM NOTICE: Operating without user context - providing general assistance.

USER REQUEST: {user_prompt}

I'll respond with expert Odoo development guidance while user context is being established."""
            
            # ✅ ENHANCED: Add intelligence even without user context
            if self.knowledge_base and hasattr(self.knowledge_base, 'get_similarity_intelligence'):
                try:
                    intelligence_context = self.knowledge_base.get_similarity_intelligence(user_prompt)
                    return f"{base_prompt}\n\n{intelligence_context}"
                except Exception as e:
                    logger.warning(f"Intelligence system error: {e}")
            
            return base_prompt

        # ✅ ENHANCED: Full intelligence integration with user context
        intelligence_context = ""
        
        if self.knowledge_base and hasattr(self.knowledge_base, 'get_similarity_intelligence'):
            try:
                similarity_intel = self.knowledge_base.get_similarity_intelligence(user_prompt)
                tier_guidance = self.knowledge_base.get_tier_recommendation("general") if hasattr(self.knowledge_base, 'get_tier_recommendation') else ""
                
                # Get deduplication analysis if available
                duplicate_analysis = ""
                if self.deduplication and hasattr(self.deduplication, 'get_faiss_duplicate_analysis'):
                    duplicate_analysis = self.deduplication.get_faiss_duplicate_analysis(user_prompt)
                
                # ✅ FIXED: Proper deduplication vector count handling
                dedup_info = 'N/A'
                if self.deduplication:
                    try:
                        vector_count = self.deduplication.get_deduplication_stats().get('total_vectors', 0)
                        dedup_info = f"{vector_count:,} vectors"
                    except:
                        dedup_info = 'Error'
                
                intelligence_context = f"""
🧠 INTELLIGENCE SYSTEM ACCESS:
{similarity_intel}
{duplicate_analysis}
📊 KNOWLEDGE BASE STATUS:
- Components: {len(getattr(self.knowledge_base, 'components', [])):,} loaded
- FAISS Index: {'Active' if getattr(self.knowledge_base, 'faiss_index', None) else 'Inactive'}
- Deduplication: {dedup_info}
{tier_guidance}
"""
            except Exception as e:
                logger.warning(f"Intelligence system error: {e}")
                intelligence_context = "\n🧠 Intelligence system temporarily unavailable - using core expertise."

        # ✅ FIXED: Proper indentation for context_prompt assignment
        context_prompt = f"""You are BM1 AI CodeCopilot, an expert Odoo developer assistant with advanced intelligence.

IMPORTANT: You are responding to {user_context.full_name} ({user_context.user_type}).

👤 USER CONTEXT:
- User: {user_context.full_name} ({user_context.email})
- Database: {user_context.database_name}
- Workspace: {user_context.workspace_path}
- User Type: {user_context.user_type}

{intelligence_context}

🚨 CRITICAL WORKSPACE INSTRUCTIONS:
1. ALL responses must be scoped to THIS USER'S environment
2. When referencing modules: "{user_context.get_workspace_addons_path()}/"
3. When discussing database: "{user_context.database_name}"
4. Tailor complexity to: {user_context.user_type}
5. NEVER reference other users' data or workspaces
6. Address user as: {user_context.full_name}

USER REQUEST: {user_prompt}

Respond as an expert Odoo developer with intelligence-enhanced guidance, keeping everything scoped to {user_context.full_name}'s workspace and database."""
        
        # ✅ FIXED: Proper indentation for return statement
        return context_prompt
    
    def generate_user_scoped_response(
        self, 
        user_context: Optional[UserContext], 
        user_prompt: str,
        analysis_type: str = "general"
    ) -> Dict[str, Any]:
        """
        Generate user-scoped AI response with professional error handling
        
        This is the core method that transforms generic AI into user-specific AI
        """
        try:
            # Create user-contextualized prompt
            scoped_prompt = self.create_user_context_prompt(user_context, user_prompt)
            
            # Log user request with context
            user_id = user_context.user_id if user_context else "anonymous"
            logger.info(f"LLM request from {user_id}: {analysis_type}")
            
            # ✅ FIXED: Use proper llama-cpp-python API
            ai_response = ""
            if hasattr(self.llm_model, '__call__'):
                # Standard llama-cpp-python API
                response = self.llm_model(
                    scoped_prompt,
                    max_tokens=2048,
                    temperature=0.7,
                    stop=["User:", "<|end|>"]
                )
                ai_response = response.get("choices", [{}])[0].get("text", "").strip()
            elif hasattr(self.llm_model, 'generate'):
                # Alternative API
                ai_response = self.llm_model.generate(
                    prompt=scoped_prompt,
                    max_tokens=2048,
                    temperature=0.7,
                    user_context=user_context.to_dict() if user_context else None
                )
            else:
                raise Exception("LLM model does not have compatible API")
            
            # Post-process response to ensure user scoping
            processed_response = self._post_process_user_response(ai_response, user_context)
            
            response_data = {
                "user_id": user_id,
                "response": processed_response,
                "context": {
                    "database": user_context.database_name if user_context else None,
                    "workspace": user_context.workspace_path if user_context else None,
                    "user_type": user_context.user_type if user_context else None,
                    "scoped_to_user": bool(user_context)
                },
                "analysis_type": analysis_type,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            return response_data
            
        except Exception as e:
            logger.error(f"LLM generation failed for user {user_id}: {e}")
            raise HTTPException(status_code=500, detail="AI response generation failed")
    
    def _post_process_user_response(self, ai_response: str, user_context: Optional[UserContext]) -> str:
        """
        Professional post-process AI response to ensure user-specific references
        """
        if not user_context:
            return ai_response
        
        # ✅ ENHANCED: More comprehensive workspace reference replacement
        processed = ai_response.replace(
            "your workspace", f"`{user_context.workspace_path}`"
        ).replace(
            "your database", f"`{user_context.database_name}`"
        ).replace(
            "your modules", f"`{user_context.get_workspace_addons_path()}/`"
        ).replace(
            "your project", f"{user_context.full_name}'s project"
        ).replace(
            "custom_addons/", f"{user_context.get_workspace_addons_path()}/"
        ).replace(
            "/workspace/default/", f"{user_context.workspace_path}/"
        ).replace(
            "userdb_default", user_context.database_name
        ).replace(
            "workspace/default", user_context.workspace_path
        ).replace(
            "default/custom_addons", f"{user_context.workspace_path.split('/')[-1]}/custom_addons"
        )
        
        return processed

# Enhanced LLM endpoints with user context
def create_user_aware_llm_endpoints(app, llm_model, knowledge_base=None, deduplication=None):
    """
    Add user-aware endpoints to your existing LLM FastAPI app
    """
    
    user_scoped_llm = UserScopedLLM(llm_model, knowledge_base, deduplication)
    
    @app.post("/analyze")
    async def analyze_code_with_user_context(
        request_data: Dict[str, Any],
        user_context: Optional[UserContext] = Depends(get_user_context)
    ):
        """
        Enhanced code analysis with user context
        
        Now when Dev A asks to analyze code, the AI knows:
        - It's Dev A asking
        - Dev A's specific workspace and database
        - Dev A's user type and preferences
        """
        
        try:
            code = request_data.get("code", "")
            analysis_type = request_data.get("analysis_type", "full")
            file_path = request_data.get("file_path", "")
            
            # Create user-specific analysis prompt
            if user_context:
                user_prompt = f"""
Analyze this code from {user_context.full_name}'s workspace:

File: {file_path}
Code:
{code}

Provide analysis specific to {user_context.database_name} database and {user_context.workspace_path} workspace.
"""
            else:
                user_prompt = f"""
Analyze this code:

File: {file_path}
Code:
{code}

Provide general analysis with Odoo best practices.
"""
            
            # Generate user-scoped response
            response = user_scoped_llm.generate_user_scoped_response(
                user_context=user_context,
                user_prompt=user_prompt,
                analysis_type=analysis_type
            )
            
            user_id = user_context.user_id if user_context else "anonymous"
            logger.info(f"Code analysis completed for user {user_id}")
            return response
            
        except Exception as e:
            user_id = user_context.user_id if user_context else "anonymous"
            logger.error(f"Code analysis failed for user {user_id}: {e}")
            raise HTTPException(status_code=500, detail="Code analysis failed")
    
    @app.post("/generate")
    async def generate_code_with_user_context(
        request_data: Dict[str, Any],
        user_context: Optional[UserContext] = Depends(get_user_context)
    ):
        """
        Enhanced code generation with user context
        
        Generated code will be specific to user's workspace and patterns
        """
        
        try:
            description = request_data.get("description", "")
            module_type = request_data.get("module_type", "custom")
            
            if user_context:
                user_prompt = f"""
Generate Odoo code for {user_context.full_name}'s project:

Description: {description}
Module Type: {module_type}
Target Database: {user_context.database_name}
Workspace: {user_context.workspace_path}

Generate code that follows {user_context.full_name}'s patterns and integrates with their existing {user_context.database_name} database.
"""
            else:
                user_prompt = f"""
Generate Odoo code:

Description: {description}
Module Type: {module_type}

Generate code following Odoo best practices.
"""
            
            response = user_scoped_llm.generate_user_scoped_response(
                user_context=user_context,
                user_prompt=user_prompt,
                analysis_type="code_generation"
            )
            
            user_id = user_context.user_id if user_context else "anonymous"
            logger.info(f"Code generation completed for user {user_id}")
            return response
            
        except Exception as e:
            user_id = user_context.user_id if user_context else "anonymous"
            logger.error(f"Code generation failed for user {user_id}: {e}")
            raise HTTPException(status_code=500, detail="Code generation failed")
    
    @app.post("/explain")
    async def explain_code_with_user_context(
        request_data: Dict[str, Any],
        user_context: Optional[UserContext] = Depends(get_user_context)
    ):
        """
        Enhanced code explanation with user context
        
        Explanations reference user's specific environment
        """
        
        try:
            code = request_data.get("code", "")
            complexity_level = request_data.get("complexity", user_context.user_type if user_context else "developer")
            
            if user_context:
                user_prompt = f"""
Explain this code from {user_context.full_name}'s workspace:

Code: {code}

Provide explanation appropriate for: {complexity_level}
Reference how this fits into {user_context.database_name} database structure.
"""
            else:
                user_prompt = f"""
Explain this code:

Code: {code}

Provide explanation appropriate for: {complexity_level}
Reference general Odoo development patterns.
"""
            
            response = user_scoped_llm.generate_user_scoped_response(
                user_context=user_context,
                user_prompt=user_prompt,
                analysis_type="explanation"
            )
            
            user_id = user_context.user_id if user_context else "anonymous"
            logger.info(f"Code explanation completed for user {user_id}")
            return response
            
        except Exception as e:
            user_id = user_context.user_id if user_context else "anonymous"
            logger.error(f"Code explanation failed for user {user_id}: {e}")
            raise HTTPException(status_code=500, detail="Code explanation failed")

# Professional middleware to log all user requests
async def log_user_requests_middleware(request: Request, call_next):
    """Log all requests with user context for monitoring and debugging"""
    start_time = datetime.utcnow()
    
    # Skip user context extraction for system endpoints
    system_endpoints = ['/health', '/metrics', '/status', '/docs', '/openapi.json', '/v1/models']
    path = request.url.path
    
    if any(path.startswith(endpoint) for endpoint in system_endpoints):
        # System endpoint - pass through without context extraction or warnings
        response = await call_next(request)
        return response
    
    try:
        user_context = UserContext.from_headers(request)
        
        if user_context:
            logger.info(f"✅ LLM Request: {request.method} {request.url.path} from {user_context.user_id}")
            # Add user context to request state for other middleware
            request.state.user_context = user_context
        else:
            logger.warning(f"⚠️ LLM Request: {request.method} {request.url.path} without user context")
        
    except Exception as e:
        logger.warning(f"❌ LLM Request: {request.method} {request.url.path} - context extraction error: {e}")
    
    response = await call_next(request)
    
    # Log processing time
    processing_time = (datetime.utcnow() - start_time).total_seconds()
    logger.debug(f"Request processed in {processing_time:.3f}s")
    
    return response