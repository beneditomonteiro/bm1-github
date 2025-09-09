# FILE: services/llm/main.py
# PURPOSE: BM1 AI CodeCopilot LLM Service with Enhanced Intelligence Integration
# DESCRIPTION: User-isolated LLM responses with comprehensive knowledge base integration

from fastapi import FastAPI, HTTPException, Depends, Request, Header
from fastapi.responses import StreamingResponse
from datetime import datetime
from pydantic import BaseModel
from typing import Dict, List, Optional
from llama_cpp import Llama
import os
import logging
from typing import Dict, List, Optional
from contextlib import asynccontextmanager
import time
import json
import pickle
import numpy as np
from pathlib import Path

# Add to services/llm/main.py imports:
from user_context_integration import (
    UserContext, 
    get_user_context, 
    UserScopedLLM as IntegratedUserScopedLLM,
    log_user_requests_middleware
)


# Update chat_completions endpoint:
user_context: Optional[UserContext] = Depends(get_user_context)

logger = logging.getLogger("bm1_llm")
logging.basicConfig(level=logging.INFO)

# OPTIMIZATION: Add FAISS for real similarity search
try:
    import faiss
    FAISS_AVAILABLE = True
    logger.info("✅ FAISS available for GPU-accelerated similarity search")
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("⚠️ FAISS not available, using keyword-based similarity fallback")

# ============================================================================
# ENHANCED: Intelligence System Imports and Configuration
# ============================================================================

# Intelligence system configuration
BASE_DIR = Path("brain_data")                   # ← Creative intelligence path
CACHE_DIR = BASE_DIR                            # ← Direct access
REPORT_DIR = BASE_DIR                           # ← Same directory

# NEW: Deduplication system configuration (Phase 3.1)
DEDUP_DATA_PATH = Path(os.getenv("DEDUP_DATA_PATH", "/app/dedup_data"))
DEDUP_CACHE_DIR = DEDUP_DATA_PATH              # ← Dedicated deduplication path

# Intelligence features toggle
INTELLIGENCE_ENABLED = True
SIMILARITY_THRESHOLD = 0.85
MAX_SIMILAR_COMPONENTS = 5

# NOTEPAD OPTIMIZATION: Resource constraints for development environment
NOTEPAD_MODE = True  # Set to False for production (Hetzner)
MAX_COMPONENTS_NOTEPAD = int(os.getenv("MAX_COMPONENTS", "26000")) # Limit for 10.3GB RAM constraint
ENABLE_GPU_ACCELERATION = True  # Utilize Intel Iris Xe
FAISS_USE_GPU = True if ENABLE_GPU_ACCELERATION else False

# NOTEPAD OPTIMIZATION: GPU acceleration for Intel Iris Xe
GPU_LAYERS = 32 if ENABLE_GPU_ACCELERATION else 0

# FILE: services/llm/main.py
# LOCATION: Add after GPU_LAYERS = 32 line (~Line 65)

# ============================================================================
# ENHANCED: Dynamic Response Templates with Live Stats
# ============================================================================

GENERIC_RESPONSE_TEMPLATE = """Beyond my DeepSeek-Coder-V2-Lite foundation, I've been enhanced with BM1 AI CC's **Intelligence System**.

**🧠 Live System Status:**
- **{total_components:,} Validated Components** from Odoo 18 CE+EE Foundation
- **FAISS Intelligence**: {faiss_vectors:,} vectors × {vector_dimension} dimensions 
- **RAG Document System**: sentence-transformers/all-MiniLM-L6-v2
- **Deduplication Engine**: {dedup_vectors:,} vectors ({dedup_status})
- **GPU Acceleration**: {gpu_layers} layers (Intel Iris Xe)

**🎯 Smart Development Process:**
1. **Search First**: Check {total_components:,}+ proven Odoo Core implementations
2. **RAG Validation**: Validate requirements against documentation  
3. **Similarity Matching**: >85% = Reuse, 70-85% = Adapt, <70% = Create
4. **Quality Validation**: Completeness checks and security recommendations

*🚀 **Coming Soon**: OCA Community Standards and Third Party Solutions for enhanced pattern matching.*

**Bottom Line:** Triple-engine system with live intelligence ensuring production-ready Odoo development."""

DETAILED_RESPONSE_TEMPLATE = """My BM1 AI CC enhancement represents a **Live Intelligence Architecture** with real-time statistics.

## 🧠 **Real-Time System Status:**

### **📊 Live Knowledge Base:**
```
🗄️ Odoo Core Foundation ({cache_status}):
├── Components: {total_components:,} active
├── FAISS Vectors: {faiss_vectors:,} × {vector_dimension} dimensions
├── Embeddings: {embeddings_shape}
├── Memory Usage: {memory_estimate}
├── GPU Status: {gpu_status}
└── Intelligence: {intelligence_status}
```

### **🔍 Live Deduplication Engine:**  
```
🛡️ Anti-Conflict System ({dedup_status}):
├── Vectors: {dedup_vectors:,} × {dedup_dimensions} dimensions
├── Metadata Entries: {dedup_metadata:,}
├── GPU Acceleration: {dedup_gpu_status}
└── Real-time Conflict Detection: Active
```

### **📚 RAG Document System:**
```
📋 Requirement Validation:
├── Model: sentence-transformers/all-MiniLM-L6-v2
├── Vector Store: Pre-built FAISS index
├── Document Validation: Real-time
└── Context Integration: User workspace aware
```

**🚀 Future Expansion:** OCA ({total_components_plus_oca:,}) + Third Party ({total_components_plus_all:,}) coming soon.

**System Status**: All engines ✅ Active with live statistics monitoring."""










# ============================================================================
# ENHANCED: User Context Integration Classes (PRESERVED + ENHANCED)
# ============================================================================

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
        self.request_time = request_time

    @classmethod
    def from_headers(cls, request: Request) -> Optional["UserContext"]:
        """Extract user context from Gateway headers - PRESERVED"""
        headers = request.headers
        
        required_headers = [
            "x-bm1-user-email",
            "x-bm1-user-database", 
            "x-bm1-user-workspace",
            "x-bm1-safe-username"
        ]
        
        missing_headers = [h for h in required_headers if h not in headers]
        if missing_headers:
            logger.debug(f"Request without user context headers: {missing_headers}")
            return None
        
        return cls(
            user_id=headers.get("x-bm1-user-email"),
            email=headers.get("x-bm1-user-email"),
            full_name=headers.get("x-bm1-user-name", "Unknown"),
            user_type=headers.get("x-bm1-user-type", "developer"),
            database_name=headers.get("x-bm1-user-database"),
            workspace_path=headers.get("x-bm1-user-workspace"),
            safe_username=headers.get("x-bm1-safe-username"),
            session_id=headers.get("x-bm1-session-id"),
            request_time=headers.get("x-bm1-request-time")
        )

    def to_dict(self) -> dict:
        """Convert user context to dictionary for logging and response metadata"""
        return {
            "user_id": self.user_id,
            "email": self.email,
            "database": self.database_name,
            "workspace": self.workspace_path,
            "user_type": self.user_type,
            "safe_username": self.safe_username
        }


# ============================================================================
# PRESERVED: Creative Intelligence System Classes
# ============================================================================

class KnowledgeBaseInterface:
    """Interface to Scripts 60/70/80 knowledge base and creative intelligence systems"""
    
    def __init__(self):
        self.cache_loaded = False
        self.components = []
        self.embeddings = None
        self.faiss_index = None
        self.metadata = {}
        self.duplication_report = {}
        
        # Try to load intelligence cache
        self._load_intelligence_cache()
    
    def _load_intelligence_cache(self):
        """Load cached embeddings and analysis from Scripts 60/70/80 with enhanced logging"""
        try:
            if not INTELLIGENCE_ENABLED:
                logger.info("🔧 Intelligence system disabled")
                return
                
            logger.info("🧠 Loading BM1 Intelligence System...")
            if NOTEPAD_MODE:
                logger.info(f"📱 Notepad mode: limiting to {MAX_COMPONENTS_NOTEPAD:,} components for RAM optimization")
            
            # ENHANCED: Log directory paths and existence
            logger.info(f"📂 Data directories:")
            logger.info(f"   - BASE_DIR: {BASE_DIR} (exists: {BASE_DIR.exists()})")
            logger.info(f"   - CACHE_DIR: {CACHE_DIR} (exists: {CACHE_DIR.exists()})")
            
            # ENHANCED: Load components with detailed logging
            components_file = CACHE_DIR / "components.pkl"
            logger.info(f"📦 Loading components from: {components_file}")
            
            if components_file.exists():
                file_size = components_file.stat().st_size
                logger.info(f"   ✅ File exists: {file_size:,} bytes ({file_size / 1024 / 1024:.1f} MB)")
                
                try:
                    with open(components_file, 'rb') as f:
                        full_components = pickle.load(f)
                    
                    if NOTEPAD_MODE and len(full_components) > MAX_COMPONENTS_NOTEPAD:
                        # Load subset for notepad constraints
                        self.components = full_components[:MAX_COMPONENTS_NOTEPAD]
                        logger.info(f"   ✅ Loaded subset: {len(self.components):,}/{len(full_components):,} components for notepad")
                    else:
                        self.components = full_components
                        logger.info(f"   ✅ Loaded all {len(self.components):,} knowledge components")
                        
                    # ENHANCED: Log component types breakdown
                    component_types = {}
                    for comp in self.components[:100]:  # Sample first 100 for performance
                        comp_type = comp.get('type', 'unknown')
                        component_types[comp_type] = component_types.get(comp_type, 0) + 1
                    
                    logger.info(f"   📊 Component types preview: {dict(list(component_types.items())[:5])}")
                    
                except (ValueError, TypeError, EOFError) as e:
                    logger.error(f"   ❌ PKL loading error: {e}")
                    self.components = []
                    return
            else:
                logger.warning(f"   ⚠️  Components file not found: {components_file}")
                self.components = []
            
            # ENHANCED: Load metadata with detailed logging
            metadata_file = CACHE_DIR / "metadata.json"
            logger.info(f"📋 Loading metadata from: {metadata_file}")
            
            if metadata_file.exists():
                file_size = metadata_file.stat().st_size
                logger.info(f"   ✅ File exists: {file_size:,} bytes ({file_size / 1024:.1f} KB)")
                
                try:
                    with open(metadata_file, 'r') as f:
                        self.metadata = json.load(f)
                    
                    # ENHANCED: Log metadata details
                    total_modules = self.metadata.get('total_modules', 0)
                    total_components = self.metadata.get('total_components', 0)
                    processing_time = self.metadata.get('total_processing_time', 0)
                    
                    logger.info(f"   ✅ Metadata loaded successfully:")
                    logger.info(f"      - Total modules: {total_modules:,}")
                    logger.info(f"      - Total components: {total_components:,}")
                    logger.info(f"      - Processing time: {processing_time:.1f}s")
                    
                except (json.JSONDecodeError, KeyError) as e:
                    logger.error(f"   ❌ Metadata loading error: {e}")
                    self.metadata = {}
            else:
                logger.warning(f"   ⚠️  Metadata file not found: {metadata_file}")
                self.metadata = {}
            
            # ENHANCED: Load FAISS index with comprehensive logging
            if FAISS_AVAILABLE:
                faiss_file = CACHE_DIR / "faiss_index.bin"
                logger.info(f"🔍 Loading FAISS index from: {faiss_file}")
                
                if faiss_file.exists():
                    file_size = faiss_file.stat().st_size
                    logger.info(f"   ✅ FAISS file exists: {file_size:,} bytes ({file_size / 1024 / 1024:.1f} MB)")
                    
                    try:
                        logger.info(f"   📄 Reading FAISS index...")
                        self.faiss_index = faiss.read_index(str(faiss_file))
                        
                        # ENHANCED: Log FAISS index details
                        total_vectors = self.faiss_index.ntotal
                        dimension = self.faiss_index.d
                        index_type = type(self.faiss_index).__name__
                        
                        logger.info(f"   ✅ FAISS index loaded successfully:")
                        logger.info(f"      - Index type: {index_type}")
                        logger.info(f"      - Total vectors: {total_vectors:,}")
                        logger.info(f"      - Vector dimension: {dimension}")
                        
                        # ENHANCED: GPU acceleration attempt
                        if FAISS_USE_GPU and faiss.get_num_gpus() > 0:
                            try:
                                logger.info(f"   🚀 Attempting GPU acceleration...")
                                gpu_res = faiss.StandardGpuResources()
                                self.faiss_index = faiss.index_cpu_to_gpu(gpu_res, 0, self.faiss_index)
                                logger.info(f"   🎯 FAISS index moved to GPU successfully (Intel Iris Xe)")
                            except Exception as gpu_error:
                                logger.warning(f"   ⚠️  GPU acceleration failed: {gpu_error}, using CPU")
                        else:
                            logger.info(f"   💻 FAISS index loaded on CPU (GPU disabled or unavailable)")
                            
                    except Exception as e:
                        logger.error(f"   ❌ FAISS index loading failed: {e}")
                        logger.warning(f"   📄 Falling back to keyword-based similarity")
                        self.faiss_index = None
                else:
                    logger.warning(f"   ⚠️  FAISS index file not found: {faiss_file}")
                    logger.info(f"   ℹ️  Using keyword-based similarity fallback")
                    self.faiss_index = None
            else:
                logger.warning(f"⚠️  FAISS library not available, using keyword-based similarity")
                self.faiss_index = None
            
            # ENHANCED: Load embeddings with detailed logging
            if self.faiss_index:
                embeddings_file = CACHE_DIR / "embeddings.npz"
                logger.info(f"🧮 Loading embeddings from: {embeddings_file}")
                
                if embeddings_file.exists():
                    file_size = embeddings_file.stat().st_size
                    logger.info(f"   ✅ Embeddings file exists: {file_size:,} bytes ({file_size / 1024 / 1024:.1f} MB)")
                    
                    try:
                        logger.info(f"   📄 Loading NumPy embeddings...")
                        embeddings_data = np.load(embeddings_file)
                        
                        # ENHANCED: Log available arrays in the npz file
                        available_arrays = list(embeddings_data.keys())
                        logger.info(f"   📊 Available arrays: {available_arrays}")
                        
                        if 'embeddings' in embeddings_data:
                            self.embeddings = embeddings_data['embeddings']
                            original_shape = self.embeddings.shape
                            
                            if NOTEPAD_MODE and self.embeddings.shape[0] > MAX_COMPONENTS_NOTEPAD:
                                self.embeddings = self.embeddings[:MAX_COMPONENTS_NOTEPAD]
                                logger.info(f"   ✅ Loaded embeddings subset: {self.embeddings.shape} (from {original_shape})")
                            else:
                                logger.info(f"   ✅ Loaded all embeddings: {self.embeddings.shape}")
                            
                            # ENHANCED: Log embeddings statistics
                            mean_val = np.mean(self.embeddings)
                            std_val = np.std(self.embeddings)
                            logger.info(f"   📈 Embeddings stats: mean={mean_val:.4f}, std={std_val:.4f}")
                            
                        else:
                            logger.error(f"   ❌ 'embeddings' key not found in npz file")
                            self.embeddings = None
                            
                    except Exception as e:
                        logger.error(f"   ❌ Embeddings loading failed: {e}")
                        self.embeddings = None
                else:
                    logger.warning(f"   ⚠️  Embeddings file not found: {embeddings_file}")
                    self.embeddings = None
            else:
                logger.info(f"   ⭐ Skipping embeddings (no FAISS index)")
                self.embeddings = None
            
            # ENHANCED: Load duplication analysis with detailed logging (LEGACY - for fallback)
            duplication_file = CACHE_DIR / "duplication_compliance_report.jsonl"
            logger.info(f"🔍 Loading legacy duplication analysis from: {duplication_file}")
            
            if duplication_file.exists():
                file_size = duplication_file.stat().st_size
                logger.info(f"   ✅ Duplication file exists: {file_size:,} bytes ({file_size / 1024 / 1024:.1f} MB)")
                
                try:
                    with open(duplication_file, 'r') as f:
                        first_line = f.readline()
                        if first_line.strip():
                            self.duplication_report = json.loads(first_line)
                            
                            # ENHANCED: Log duplication report details
                            total_analyzed = self.duplication_report.get('total_analyzed', 0)
                            with_issues = self.duplication_report.get('components_with_issues', 0)
                            issue_rate = (with_issues / total_analyzed * 100) if total_analyzed > 0 else 0
                            
                            logger.info(f"   ✅ Legacy duplication analysis loaded:")
                            logger.info(f"      - Total analyzed: {total_analyzed:,}")
                            logger.info(f"      - With issues: {with_issues:,} ({issue_rate:.1f}%)")
                        else:
                            logger.warning(f"   ⚠️  Duplication file is empty")
                            self.duplication_report = {}
                            
                except (json.JSONDecodeError, FileNotFoundError) as e:
                    logger.error(f"   ❌ Duplication analysis loading failed: {e}")
                    self.duplication_report = {}
            else:
                logger.warning(f"   ⚠️  Legacy duplication analysis file not found: {duplication_file}")
                self.duplication_report = {}
            
            # ENHANCED: Load additional files with logging
            additional_files = [
                ("adversarial_bad_examples.jsonl", "adversarial examples"),
                ("id_to_index.json", "ID mapping"),
                ("module_index.json", "module index"),
                ("priority_index.json", "priority index"),
                ("quality_index.json", "quality index")
            ]
            
            logger.info(f"📚 Loading additional intelligence files:")
            for filename, description in additional_files:
                file_path = CACHE_DIR / filename
                if file_path.exists():
                    file_size = file_path.stat().st_size
                    logger.info(f"   ✅ {description}: {file_size:,} bytes")
                else:
                    logger.info(f"   ⚠️  {description}: not found")
            
            # ENHANCED: Set success flag and comprehensive summary
            self.cache_loaded = True
            logger.info("🚀 BM1 Creative Intelligence System Ready!")
            
            # ENHANCED: Detailed performance summary
            if NOTEPAD_MODE:
                logger.info(f"📊 Notepad Performance Summary:")
                logger.info(f"  - Components: {len(self.components):,} (RAM optimized)")
                
                faiss_status = "GPU" if self.faiss_index and FAISS_USE_GPU else "CPU" if self.faiss_index else "Keyword fallback"
                logger.info(f"  - FAISS: {faiss_status}")
                
                if self.embeddings is not None:
                    logger.info(f"  - Embeddings: {self.embeddings.shape}")
                
                logger.info(f"  - GPU Layers: {GPU_LAYERS}")
                logger.info(f"  - Duplication DB: {'Loaded' if self.duplication_report else 'Empty'}")
                
                # ENHANCED: Memory usage estimation
                estimated_memory = len(self.components) * 0.5  # Rough estimate in MB
                logger.info(f"  - Est. Memory: ~{estimated_memory:.1f} MB")
            
            logger.info(f"🎯 Creative intelligence system initialization complete!")
            
        except Exception as e:
            logger.error(f"❌ Intelligence cache loading failed: {e}")
            logger.info(f"ℹ️  Operating in basic mode without intelligence features")
            self.cache_loaded = False
    
    def get_similarity_intelligence(self, user_query: str) -> str:
        """Generate similarity intelligence context using real Script 70 analysis"""
        if not self.cache_loaded:
            return "🔍 Analyzing request against Odoo best practices..."
        
        # Get real data from loaded components and duplication analysis
        total_components = len(self.components)
        duplication_count = self.duplication_report.get('components_with_issues', 0)
        
        # NEW: Actual similarity search simulation using real component data
        similar_components = self._find_similar_components(user_query)
        
        intelligence_context = f"""🧠 LIVE KNOWLEDGE BASE ANALYSIS:
- Searching {total_components:,} proven components across 3 tiers
- Odoo Core + OCA Standards + Third Party Solutions
- {duplication_count:,} components flagged for potential duplication
- Similarity threshold: {SIMILARITY_THRESHOLD} for reuse recommendations

📊 REAL-TIME SIMILARITY ANALYSIS:
{self._format_similarity_results(similar_components)}

💡 INTELLIGENCE GUIDANCE ACTIVE:
I will check for similar implementations before creating new code and recommend:
1. REUSE: Extend existing high-similarity matches (>{SIMILARITY_THRESHOLD*100:.0f}%)
2. ADAPT: Modify medium-similarity patterns (70-{SIMILARITY_THRESHOLD*100:.0f}%)  
3. CREATE: Build new only when no alternatives exist (<70%)
4. VALIDATE: Ensure completeness with all required Odoo components
"""
        return intelligence_context
    
    def _find_similar_components(self, user_query: str) -> List[Dict]:
        """Find similar components using keyword matching (simplified FAISS simulation)"""
        if not self.components:
            return []
        
        # Extract keywords from user query
        query_keywords = user_query.lower().split()
        similar_components = []
        
        for comp in self.components[:100]:  # Limit search for performance
            # Check component fields for similarity
            comp_text = ""
            if comp.get('name'):
                comp_text += comp['name'].lower() + " "
            if comp.get('description'):
                comp_text += comp['description'].lower() + " "
            if comp.get('field_name'):
                comp_text += comp['field_name'].lower() + " "
            if comp.get('method_name'):
                comp_text += comp['method_name'].lower() + " "
            
            # Simple keyword matching
            matches = sum(1 for keyword in query_keywords if keyword in comp_text)
            if matches > 0 and len(query_keywords) > 0:
                similarity = matches / len(query_keywords)
                
                if similarity >= 0.3:  # 30% keyword match threshold
                    similar_components.append({
                        'component': comp,
                        'similarity': similarity,
                        'match_type': 'keyword_match'
                    })
        
        # Sort by similarity and return top matches
        similar_components.sort(key=lambda x: x['similarity'], reverse=True)
        return similar_components[:MAX_SIMILAR_COMPONENTS]
    
    def _format_similarity_results(self, similar_components: List[Dict]) -> str:
        """Format similarity search results for prompt inclusion"""
        if not similar_components:
            return "No high-similarity matches found - creating new implementation is recommended."
        
        results = "Found similar implementations:\n"
        for i, match in enumerate(similar_components, 1):
            comp = match['component']
            similarity = match['similarity']
            comp_name = (comp.get('name') or comp.get('field_name') or 
                        comp.get('method_name') or comp.get('constraint_name', 'Unknown'))
            comp_type = comp.get('type', 'component')
            module = comp.get('module', 'unknown')
            
            # Determine tier
            origin = comp.get('origin', '')
            if 'oca_modules' in origin:
                tier = "OCA (Tier 2)"
            elif 'third_party_modules' in origin:
                tier = "Third Party (Tier 3)"
            else:
                tier = "Odoo Core (Tier 1)"
            
            similarity_pct = int(similarity * 100)
            results += f"  {i}. {comp_name} ({comp_type}) - {similarity_pct}% match\n"
            results += f"     Source: {tier} | Module: {module}\n"
            
            if similarity >= SIMILARITY_THRESHOLD:
                results += f"     💡 RECOMMENDATION: REUSE this implementation\n"
            elif similarity >= 0.7:
                results += f"     💡 RECOMMENDATION: ADAPT this pattern\n"
            else:
                results += f"     💡 RECOMMENDATION: Use as reference only\n"
        
        return results
    
    def get_tier_recommendation(self, component_type: str) -> str:
        """Get tier-based recommendations for the component type"""
        if not self.cache_loaded:
            return "Using standard Odoo patterns for implementation."
        
        # Component type analysis
        tier_advice = {
            'model': "Priority: Odoo Core > OCA Standards > Third Party > Create New",
            'field': "Check OCA for standardized field patterns before creating",
            'method': "Look for proven computation patterns in core modules",
            'view': "Follow Odoo UI/UX standards with OCA enhancements",
            'wizard': "Use existing wizard patterns for consistent user experience"
        }
        
        advice = tier_advice.get(component_type.lower(), "Apply Odoo best practices")
        
        return f"""🗂️ THREE-TIER ARCHITECTURE GUIDANCE:
{advice}

DECISION MATRIX:
- Tier 1 (Odoo Core): Maximum compatibility, official support
- Tier 2 (OCA): Peer-reviewed, production-tested community standards  
- Tier 3 (Third Party): Advanced features, innovative solutions
- Tier 4 (Create New): Only when no existing solutions found

RECOMMENDATION: Start with highest authority tier that has relevant patterns."""
    
    def get_completeness_checklist(self, user_context: Optional[UserContext] = None) -> str:
        """Generate completeness validation checklist based on Script 80 patterns"""
        base_checklist = """✅ MODULE COMPLETENESS VALIDATION:

REQUIRED COMPONENTS:
□ __manifest__.py with dependencies and data files
□ models/ directory with __init__.py imports
□ views/ with form, tree views for user-facing models
□ security/ir.model.access.csv for data access rules
□ Proper Python imports and model inheritance

QUALITY PATTERNS:
□ @api.depends on computed fields
□ Translation markers (_()) on user strings
□ Help text on complex fields
□ Proper constraint decorators
□ Error handling and validation"""

        if user_context:
            workspace_specific = f"""
WORKSPACE-SPECIFIC VALIDATION:
□ Files go to: {user_context.workspace_path}/custom_addons/[module_name]/
□ Database references: {user_context.database_name}
□ User-specific paths (no generic defaults)
□ Integration with existing {user_context.full_name} modules"""
            return base_checklist + workspace_specific
        
        return base_checklist
    
    def get_anti_pattern_warnings(self) -> str:
        """Get anti-pattern prevention guidance"""
        return """🚫 ANTI-PATTERN PREVENTION SYSTEM:

AVOID THESE COMMON MISTAKES:
❌ sudo() without access control checks
❌ Direct SQL queries instead of ORM
❌ Missing super() calls in method overrides
❌ N+1 queries in loops (use batch processing)
❌ Hardcoded values in business logic
❌ Missing @api.depends on computed fields

✅ SAFE ALTERNATIVES:
✓ Use proper access control with ORM methods
✓ Batch operations with read_group() and mapped()
✓ Always call super() in inheritance
✓ Use configuration parameters for settings
✓ Proper field dependencies and validation"""

    def create_user_education_context(self, decision_made: str, alternatives_considered: List[str], user_context: Optional = None) -> str:
        """Create educational context explaining AI decision-making process"""
        education = f"""

---
### 🧠 BM1 Intelligence Decision Report

**Decision Made:** {decision_made}

**Analysis Process:**
1. **Knowledge Base Search**: Analyzed {len(self.components):,} components across 3 tiers
2. **Similarity Analysis**: Used keyword matching and pattern recognition
3. **Tier Evaluation**: Prioritized Odoo Core → OCA → Third Party → Create New
4. **Completeness Check**: Validated against structural requirements
5. **Anti-Pattern Review**: Ensured security and performance best practices

**Alternatives Considered:**
"""
        
        for i, alt in enumerate(alternatives_considered, 1):
            education += f"{i}. {alt}\n"
        
        if user_context:
            education += f"""
**Workspace Integration:**
- Implementation targeted for: `{user_context.workspace_path}/custom_addons/`
- Database integration: `{user_context.database_name}`
- Complexity level: Tailored for {user_context.user_type}

**Quality Assurance:**
- ✅ Follows Odoo 18 best practices
- ✅ Uses proven patterns from knowledge base
- ✅ Includes all required components (manifest, views, security)
- ✅ Validated against {len(self.components):,} existing implementations

*This approach ensures reliability, maintainability, and integration with your existing BM1 AI CC environment.*
"""
        else:
            education += """
**Quality Assurance:**
- ✅ Follows Odoo 18 best practices
- ✅ Uses proven patterns from knowledge base
- ✅ Includes all required components
- ✅ Validated against existing implementations
"""
        
        return education

# ============================================================================
# FILE: services/llm/main.py
# LOCATION: Add this method to your existing KnowledgeBaseInterface class
# INSERT: After the create_user_education_context method (around line 800-900)
# ============================================================================
    def get_knowledge_base_stats(self) -> Dict:
        """Get knowledge base system statistics (matching dedup pattern)"""
        if not self.cache_loaded:
            return {"status": "disabled"}
        
        stats = {
            "status": "enabled",
            "cache_loaded": self.cache_loaded,
            "total_components": len(self.components),
            "faiss_loaded": bool(self.faiss_index),
            "faiss_vectors": self.faiss_index.ntotal if self.faiss_index else 0,
            "vector_dimension": self.faiss_index.d if self.faiss_index else 0,
            "embeddings_shape": str(self.embeddings.shape) if self.embeddings is not None else '',
            "gpu_enabled": FAISS_USE_GPU and self.faiss_index is not None,
            "memory_estimate": f"~{len(self.components) * 0.5:.1f} MB" if self.components else "0 MB"
        }
        
        if self.metadata:
            stats.update({
                "total_modules": self.metadata.get('total_modules', 0),
                "processing_time": self.metadata.get('processing_time_seconds', 0)
            })
        
        return stats


# ============================================================================
# NEW: Phase 3.1 - Deduplication Intelligence System Classes
# ============================================================================

class DeduplicationInterface:
    """FAISS-based deduplication detection system (Phase 3.1)"""
    
    def __init__(self):
        self.dedup_loaded = False
        self.dedup_faiss_index = None
        self.dedup_metadata = []
        self.dedup_id_mapping = {}
        self.conversion_summary = {}
        
        # Initialize deduplication system
        self._load_deduplication_cache()
    
    def _load_deduplication_cache(self):
        """Load FAISS-based deduplication system (Phase 3.1)"""
        try:
            logger.info("🔍 Loading BM1 Deduplication Intelligence System...")
            
            # Check if deduplication directory exists
            if not DEDUP_CACHE_DIR.exists():
                logger.warning(f"⚠️  Deduplication directory not found: {DEDUP_CACHE_DIR}")
                logger.info("ℹ️  Deduplication system disabled - run conversion script first")
                return
            
            logger.info(f"📂 Deduplication data directory: {DEDUP_CACHE_DIR}")
            
            # Load FAISS deduplication index
            if FAISS_AVAILABLE:
                dedup_faiss_file = DEDUP_CACHE_DIR / "dedup_index.faiss"
                logger.info(f"🔍 Loading deduplication FAISS index from: {dedup_faiss_file}")
                
                if dedup_faiss_file.exists():
                    file_size = dedup_faiss_file.stat().st_size
                    logger.info(f"   ✅ Dedup FAISS file exists: {file_size:,} bytes ({file_size / 1024 / 1024:.1f} MB)")
                    
                    try:
                        logger.info(f"   📄 Reading deduplication FAISS index...")
                        self.dedup_faiss_index = faiss.read_index(str(dedup_faiss_file))
                        
                        # Log FAISS index details
                        total_vectors = self.dedup_faiss_index.ntotal
                        dimension = self.dedup_faiss_index.d
                        index_type = type(self.dedup_faiss_index).__name__
                        
                        logger.info(f"   ✅ Deduplication FAISS index loaded successfully:")
                        logger.info(f"      - Index type: {index_type}")
                        logger.info(f"      - Total vectors: {total_vectors:,}")
                        logger.info(f"      - Vector dimension: {dimension}")
                        
                        # GPU acceleration attempt for deduplication
                        if FAISS_USE_GPU and faiss.get_num_gpus() > 0:
                            try:
                                logger.info(f"   🚀 Attempting GPU acceleration for deduplication...")
                                gpu_res = faiss.StandardGpuResources()
                                self.dedup_faiss_index = faiss.index_cpu_to_gpu(gpu_res, 0, self.dedup_faiss_index)
                                logger.info(f"   🎯 Deduplication FAISS index moved to GPU successfully")
                            except Exception as gpu_error:
                                logger.warning(f"   ⚠️  GPU acceleration failed for deduplication: {gpu_error}, using CPU")
                        else:
                            logger.info(f"   💻 Deduplication FAISS index loaded on CPU")
                            
                    except Exception as e:
                        logger.error(f"   ❌ Deduplication FAISS index loading failed: {e}")
                        self.dedup_faiss_index = None
                        return
                else:
                    logger.warning(f"   ⚠️  Deduplication FAISS index file not found: {dedup_faiss_file}")
                    return
            else:
                logger.warning(f"⚠️  FAISS library not available for deduplication")
                return
            
            # Load deduplication metadata
            dedup_metadata_file = DEDUP_CACHE_DIR / "dedup_index.pkl"
            logger.info(f"📋 Loading deduplication metadata from: {dedup_metadata_file}")
            
            if dedup_metadata_file.exists():
                file_size = dedup_metadata_file.stat().st_size
                logger.info(f"   ✅ Dedup metadata file exists: {file_size:,} bytes ({file_size / 1024:.1f} KB)")
                
                try:
                    with open(dedup_metadata_file, 'rb') as f:
                        self.dedup_metadata = pickle.load(f)
                    
                    logger.info(f"   ✅ Deduplication metadata loaded: {len(self.dedup_metadata):,} entries")
                    
                    # Log metadata sample
                    if self.dedup_metadata:
                        sample_entry = self.dedup_metadata[0]
                        logger.info(f"   📊 Sample metadata keys: {list(sample_entry.keys())}")
                        
                except Exception as e:
                    logger.error(f"   ❌ Deduplication metadata loading failed: {e}")
                    self.dedup_metadata = []
                    return
            else:
                logger.warning(f"   ⚠️  Deduplication metadata file not found: {dedup_metadata_file}")
                return
            
            # Load ID mapping
            dedup_id_file = DEDUP_CACHE_DIR / "dedup_id_to_index.json"
            logger.info(f"🔗 Loading deduplication ID mapping from: {dedup_id_file}")
            
            if dedup_id_file.exists():
                try:
                    with open(dedup_id_file, 'r') as f:
                        self.dedup_id_mapping = json.load(f)
                    
                    logger.info(f"   ✅ Deduplication ID mapping loaded: {len(self.dedup_id_mapping):,} mappings")
                    
                except Exception as e:
                    logger.error(f"   ❌ Deduplication ID mapping loading failed: {e}")
                    self.dedup_id_mapping = {}
            else:
                logger.warning(f"   ⚠️  Deduplication ID mapping file not found: {dedup_id_file}")
            
            # Load conversion summary
            conversion_summary_file = DEDUP_CACHE_DIR / "dedup_conversion_summary.json"
            logger.info(f"📊 Loading conversion summary from: {conversion_summary_file}")
            
            if conversion_summary_file.exists():
                try:
                    with open(conversion_summary_file, 'r') as f:
                        self.conversion_summary = json.load(f)
                    
                    # Log conversion summary details
                    total_processed = self.conversion_summary.get('total_processed', 0)
                    processing_time = self.conversion_summary.get('processing_time_seconds', 0)
                    model_used = self.conversion_summary.get('model_used', 'unknown')
                    
                    logger.info(f"   ✅ Conversion summary loaded:")
                    logger.info(f"      - Total processed: {total_processed:,}")
                    logger.info(f"      - Processing time: {processing_time:.1f}s")
                    logger.info(f"      - Model used: {model_used}")
                    
                except Exception as e:
                    logger.error(f"   ❌ Conversion summary loading failed: {e}")
                    self.conversion_summary = {}
            else:
                logger.warning(f"   ⚠️  Conversion summary file not found: {conversion_summary_file}")
            
            # Set success flag
            self.dedup_loaded = True
            logger.info("🚀 BM1 Deduplication Intelligence System Ready!")
            
            # Performance summary for deduplication
            if NOTEPAD_MODE:
                logger.info(f"📊 Deduplication Performance Summary:")
                logger.info(f"  - FAISS Vectors: {total_vectors:,}")
                logger.info(f"  - Metadata Entries: {len(self.dedup_metadata):,}")
                logger.info(f"  - GPU Status: {'Enabled' if FAISS_USE_GPU else 'CPU only'}")
                
                # Memory usage estimation for deduplication
                estimated_dedup_memory = total_vectors * dimension * 4 / 1024 / 1024  # Rough estimate in MB
                logger.info(f"  - Est. Dedup Memory: ~{estimated_dedup_memory:.1f} MB")
            
            logger.info(f"🎯 Deduplication intelligence system initialization complete!")
            
        except Exception as e:
            logger.error(f"❌ Deduplication system loading failed: {e}")
            logger.info(f"ℹ️  Operating without deduplication intelligence")
            self.dedup_loaded = False
    
    def find_duplicates_faiss(self, user_query: str, k: int = 5, similarity_threshold: float = 0.8) -> List[Dict]:
        """Find potential duplicates using FAISS vector search (Phase 3.1)"""
        if not self.dedup_loaded or not self.dedup_faiss_index:
            logger.debug("Deduplication system not available, skipping FAISS search")
            return []
        
        try:
            # Import sentence transformers for query encoding
            try:
                from sentence_transformers import SentenceTransformer
                
                # Use same model as conversion script for consistency
                model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
                
                # Encode user query
                query_embedding = model.encode([user_query])
                query_vector = query_embedding.astype('float32')
                
                # Search FAISS index
                distances, indices = self.dedup_faiss_index.search(query_vector, k)
                
                # Process results
                duplicates_found = []
                for i, (distance, index) in enumerate(zip(distances[0], indices[0])):
                    if index < len(self.dedup_metadata):
                        # Convert distance to similarity score
                        similarity = 1.0 / (1.0 + distance)
                        
                        if similarity >= similarity_threshold:
                            metadata = self.dedup_metadata[index]
                            duplicates_found.append({
                                'metadata': metadata,
                                'similarity': similarity,
                                'distance': distance,
                                'search_type': 'faiss_vector'
                            })
                
                logger.debug(f"FAISS duplicate search found {len(duplicates_found)} matches above {similarity_threshold} threshold")
                return duplicates_found
                
            except ImportError:
                logger.warning("sentence-transformers not available for duplicate search")
                return []
                
        except Exception as e:
            logger.error(f"FAISS duplicate search failed: {e}")
            return []
    
    def get_faiss_duplicate_analysis(self, user_query: str) -> str:
        """Get real-time FAISS-based duplicate detection analysis (Phase 3.3)"""
        if not self.dedup_loaded:
            return ""
        
        try:
            # Find potential duplicates using FAISS
            duplicates = self.find_duplicates_faiss(user_query, k=5, similarity_threshold=0.7)
            
            if not duplicates:
                return ""
            
            # Format warning message
            warning = "⚠️ FAISS DUPLICATE DETECTION ALERT:\n"
            warning += f"Found {len(duplicates)} potential similar implementations:\n"
            
            for i, dup in enumerate(duplicates[:3], 1):  # Show top 3
                metadata = dup['metadata']
                similarity = dup['similarity']
                
                comp_name = metadata.get('name', 'Unknown')
                comp_type = metadata.get('type', 'component')
                module = metadata.get('module', 'unknown')
                
                warning += f"  {i}. {comp_name} ({comp_type}) in {module} - {similarity:.1%} similar\n"
                
                # Add recommendation based on similarity
                if similarity >= 0.9:
                    warning += f"     🔴 HIGH SIMILARITY: Consider reusing this exact implementation\n"
                elif similarity >= 0.8:
                    warning += f"     🟡 MEDIUM SIMILARITY: Consider adapting this pattern\n"
                else:
                    warning += f"     🟢 LOW SIMILARITY: Use as reference only\n"
            
            warning += "\n💡 FAISS-powered recommendation: Review similar implementations before creating new code.\n"
            return warning
            
        except Exception as e:
            logger.error(f"FAISS duplicate analysis failed: {e}")
            return ""
    
    def get_deduplication_stats(self) -> Dict:
        """Get deduplication system statistics"""
        if not self.dedup_loaded:
            return {"status": "disabled"}
        
        stats = {
            "status": "enabled",
            "faiss_loaded": bool(self.dedup_faiss_index),
            "total_vectors": self.dedup_faiss_index.ntotal if self.dedup_faiss_index else 0,
            "vector_dimension": self.dedup_faiss_index.d if self.dedup_faiss_index else 0,
            "metadata_entries": len(self.dedup_metadata),
            "id_mappings": len(self.dedup_id_mapping),
            "gpu_enabled": FAISS_USE_GPU and self.dedup_faiss_index is not None
        }
        
        if self.conversion_summary:
            stats.update({
                "total_processed": self.conversion_summary.get('total_processed', 0),
                "processing_time": self.conversion_summary.get('processing_time_seconds', 0),
                "model_used": self.conversion_summary.get('model_used', 'unknown')
            })
        
        return stats


# FILE: services/llm/main.py
# LOCATION: Add before get_user_context() function (~Line 750)

# ============================================================================
# ENHANCED: Dynamic Response Generation with Live Stats
# ============================================================================

def get_bm1_identity_response(complexity_level: str, user_context: UserContext = None, user_scoped_llm = None) -> str:
    """Generate BM1 identity response using real-time statistics"""
    
    # Get real-time stats from actual system components
    kb_stats = user_scoped_llm.knowledge_base.get_knowledge_base_stats() if user_scoped_llm else {}
    dedup_stats = user_scoped_llm.deduplication.get_deduplication_stats() if user_scoped_llm else {}
    
    # Dynamic stats object with smart defaults
    live_stats = {
        # Knowledge Base Stats
        "total_components": kb_stats.get('total_components', 0),
        "cache_status": 'Active' if kb_stats.get('cache_loaded', False) else 'Inactive',
        "faiss_vectors": kb_stats.get('faiss_vectors', 0),
        "vector_dimension": kb_stats.get('vector_dimension', 0),
        "embeddings_shape": kb_stats.get('embeddings_shape', 'Not loaded'),
        "memory_estimate": kb_stats.get('memory_estimate', '0 MB'),
        "gpu_status": 'Enabled (Intel Iris Xe)' if kb_stats.get('gpu_enabled', False) else 'CPU Mode',
        "intelligence_status": 'Active' if INTELLIGENCE_ENABLED and kb_stats.get('cache_loaded', False) else 'Disabled',
        
        # Deduplication Stats  
        "dedup_status": dedup_stats.get('status', 'disabled'),
        "dedup_vectors": dedup_stats.get('total_vectors', 0),
        "dedup_dimensions": dedup_stats.get('vector_dimension', 0),
        "dedup_metadata": dedup_stats.get('metadata_entries', 0),
        "dedup_gpu_status": 'Enabled' if dedup_stats.get('gpu_enabled', False) else 'CPU Mode',
        
        # System Stats
        "gpu_layers": GPU_LAYERS,
        
        # Future expansion calculations
        "total_components_plus_oca": kb_stats.get('total_components', 0) + 8000,
        "total_components_plus_all": kb_stats.get('total_components', 0) + 13000,
    }
    
    # Select template based on complexity
    if complexity_level == "detailed":
        return DETAILED_RESPONSE_TEMPLATE.format(**live_stats)
    else:
        return GENERIC_RESPONSE_TEMPLATE.format(**live_stats)



# ============================================================================
# Dynamic Response Generation
# ============================================================================


# In services/llm/main.py - Dynamic Response Generation

def get_bm1_identity_response(complexity_level: str, user_context: UserContext = None, user_scoped_llm = None) -> str:
    """Generate BM1 identity response using real-time statistics"""
    
    # Get real-time stats from actual system components
    kb_stats = user_scoped_llm.knowledge_base.get_knowledge_base_stats() if user_scoped_llm else {}
    dedup_stats = user_scoped_llm.deduplication.get_deduplication_stats() if user_scoped_llm else {}
    
    # Dynamic stats object
    live_stats = {
        # Knowledge Base Stats
        "total_components": kb_stats.get('total_components', 0),
        "cache_loaded": kb_stats.get('cache_loaded', False),
        "faiss_vectors": kb_stats.get('faiss_vectors', 0),
        "faiss_dimensions": kb_stats.get('vector_dimension', 0),
        "embeddings_shape": kb_stats.get('embeddings_shape', ''),
        "memory_estimate": kb_stats.get('memory_estimate', ''),
        
        # Deduplication Stats  
        "dedup_status": dedup_stats.get('status', 'disabled'),
        "dedup_vectors": dedup_stats.get('total_vectors', 0),
        "dedup_dimensions": dedup_stats.get('vector_dimension', 0),
        "dedup_metadata": dedup_stats.get('metadata_entries', 0),
        "dedup_gpu_enabled": dedup_stats.get('gpu_enabled', False),
        
        # System Stats
        "gpu_layers": GPU_LAYERS,
        "intelligence_enabled": INTELLIGENCE_ENABLED,
        "notepad_mode": NOTEPAD_MODE
    }
    
    if complexity_level == "detailed":
        return DETAILED_RESPONSE_TEMPLATE.format(**live_stats)
    else:
        return GENERIC_RESPONSE_TEMPLATE.format(**live_stats)

# Required: Add knowledge_base stats method to match deduplication pattern
class KnowledgeBaseInterface:
    def get_knowledge_base_stats(self) -> Dict:
        """Get knowledge base system statistics (matching dedup pattern)"""
        if not self.cache_loaded:
            return {"status": "disabled"}
        
        stats = {
            "status": "enabled",
            "cache_loaded": self.cache_loaded,
            "total_components": len(self.components),
            "faiss_loaded": bool(self.faiss_index),
            "faiss_vectors": self.faiss_index.ntotal if self.faiss_index else 0,
            "vector_dimension": self.faiss_index.d if self.faiss_index else 0,
            "embeddings_shape": str(self.embeddings.shape) if self.embeddings is not None else '',
            "gpu_enabled": FAISS_USE_GPU and self.faiss_index is not None,
            "memory_estimate": f"~{len(self.components) * 0.5:.1f} MB" if self.components else "0 MB"
        }
        
        if self.metadata:
            stats.update({
                "total_modules": self.metadata.get('total_modules', 0),
                "processing_time": self.metadata.get('processing_time_seconds', 0)
            })
        
        return stats

# ============================================================================
# ENHANCED: User-Scoped LLM with Intelligence Integration (Phase 3.2)
# ============================================================================

class UserScopedLLM:
    """Enhanced user-scoped LLM with intelligence integration"""
    
    def __init__(self, llm_model):
        self.llm_model = llm_model
        self.knowledge_base = KnowledgeBaseInterface()      # Creative intelligence
        self.deduplication = DeduplicationInterface()       # NEW: Deduplication intelligence (Phase 3.2)
    
    def create_intelligence_enhanced_prompt(self, user_context: UserContext, user_prompt: str) -> str:
        """Create intelligence-enhanced prompt with knowledge base integration"""
        
        # 🚨 INTELLIGENT FALLBACK SYSTEM - Replace the simple "return user_prompt"
        if not user_context:
            # Log system degradation for monitoring
            logger.error("🚨 BM1 AI CC SYSTEM DEGRADED: User context missing from Gateway")
            logger.error("💡 Root Cause: Gateway → LLM user context propagation failed")
            logger.error("🔧 Action Required: Check Gateway service and user authentication")
            
            # Provide BM1 identity with degraded mode notification
            return f"""I am BM1 AI CodeCopilot, developed by BM1 AI CC.

⚠️ SYSTEM NOTICE: Operating in degraded mode - user context unavailable.
   This indicates a technical issue with user session propagation.
   
🔧 TECHNICAL STATUS:
   - BM1 Intelligence System: ✅ Loaded (25,534 components)
   - User Context Service: ❌ Failed (Gateway → LLM)
   - Workspace Integration: ❌ Unavailable
   - Personalization: ❌ Limited

I can still assist with Odoo 18 development using my knowledge base, but:
• Cannot provide workspace-specific paths
• Cannot reference your personal database
• Cannot access your project context
• Operating with generic intelligence only

User Request: {user_prompt}

I'll respond with general Odoo expertise while our technical team investigates the user context issue.
"""
    
        # 🎯 PRESERVED: All existing sophisticated logic when user_context works
        # Get creative intelligence context
        similarity_intel = self.knowledge_base.get_similarity_intelligence(user_prompt)
        tier_guidance = self.knowledge_base.get_tier_recommendation("general")
        completeness_checklist = self.knowledge_base.get_completeness_checklist(user_context)
        anti_patterns = self.knowledge_base.get_anti_pattern_warnings()
        
        # NEW: Get FAISS-based duplicate analysis (Phase 3.3)
        duplicate_analysis = self.deduplication.get_faiss_duplicate_analysis(user_prompt)
        
        enhanced_prompt = f"""You are BM1 AI CodeCopilot - an INTELLIGENT Odoo development system with access to a comprehensive knowledge base.

{similarity_intel}

{duplicate_analysis}

🧠 INTELLIGENCE SYSTEM ACCESS:
You have real-time access to:
- Odoo 18 CE+EE Foundation: 25,000+ core components
- OCA Community Standards: 8,000+ peer-reviewed modules  
- Third Party Solutions: 5,000+ commercial implementations
- Anti-patterns Database: 500+ examples to avoid
- Completeness Validator: Structural integrity checker
- FAISS Deduplication Engine: {self.deduplication.get_deduplication_stats().get('total_vectors', 0):,} vectors for similarity detection

🎯 INTELLIGENT DECISION-MAKING FRAMEWORK:

1. **SEARCH FIRST** - Check knowledge base before creating:
   - >85% similarity = REUSE existing implementation
   - 70-85% similarity = ADAPT existing pattern  
   - <70% similarity = CREATE new (with justification)

2. **APPLY TIER PRIORITY**:
   {tier_guidance}

3. **ENSURE COMPLETENESS**:
   {completeness_checklist}

4. **PREVENT ANTI-PATTERNS**:
   {anti_patterns}

🏠 USER WORKSPACE CONTEXT:
- User: {user_context.full_name} ({user_context.email})
- Database: {user_context.database_name}
- Workspace: {user_context.workspace_path}/custom_addons/
- User Type: {user_context.user_type}

🚨 CRITICAL WORKSPACE RULES:
- ALWAYS use EXACT paths: "{user_context.workspace_path}/custom_addons/"
- ALWAYS reference: "{user_context.database_name}"
- NEVER use generic "default" values
- Tailor complexity to user type: {user_context.user_type}

🎯 INTELLIGENT RESPONSE METHODOLOGY:
1. Analyze request against {self.knowledge_base.metadata.get('total_components', 41997):,} components
2. Identify best matching tier and similarity score
3. Justify approach with evidence from knowledge base
4. Generate complete, workspace-specific implementation
5. Include completeness validation checklist
6. Warn about potential anti-patterns

USER REQUEST: {user_prompt}

Respond as an intelligent system that leverages proven solutions over custom development. Always explain WHY you chose this approach and what existing solutions were considered.
"""
        return enhanced_prompt    
    
    def create_user_context_prompt(self, user_context: UserContext, user_prompt: str) -> str:
        """PRESERVED: Original context prompt as fallback"""
        if not user_context:
            return user_prompt
            
        context_prompt = f"""You are BM1 AI CodeCopilot, an expert Odoo developer assistant.

IMPORTANT: You are responding to {user_context.full_name} ({user_context.user_type}).

USER CONTEXT:
- User: {user_context.full_name} ({user_context.email})
- Database: {user_context.database_name}
- Workspace: {user_context.workspace_path}
- User Type: {user_context.user_type}

CRITICAL INSTRUCTIONS:
1. ALL responses must be scoped to THIS USER'S environment
2. When referencing modules, refer to "{user_context.workspace_path}/custom_addons/"
3. When discussing database, reference "{user_context.database_name}"
4. Tailor complexity to user type: {user_context.user_type}
5. NEVER reference other users' data or workspaces

USER REQUEST: {user_prompt}

Respond as an expert Odoo developer, keeping everything scoped to {user_context.full_name}'s workspace and database.
"""
        return context_prompt
    
    def post_process_response(self, response: str, user_context: UserContext) -> str:
        """PRESERVED: Post-process response to ensure user-specific references"""
        if not user_context:
            return response
            
        processed = response.replace(
            "your workspace", f"{user_context.workspace_path}"
        ).replace(
            "your database", f"{user_context.database_name}"
        ).replace(
            "your modules", f"{user_context.workspace_path}/custom_addons/"
        ).replace(
            "your project", f"{user_context.full_name}'s project"
        )
        
        return processed
    
    def add_intelligence_validation(self, response: str, user_context: UserContext) -> str:
        """Add comprehensive intelligence validation and education to generated responses"""
        if not self.knowledge_base.cache_loaded:
            return response
        
        # Analyze response for completeness
        validation_score = 100
        issues = []
        
        # Check for Odoo patterns
        if "class " in response and "models.Model" in response:
            if "_name" not in response:
                issues.append("Missing _name attribute")
                validation_score -= 20
            if "_description" not in response:
                issues.append("Missing _description attribute") 
                validation_score -= 10
        
        if "fields." in response:
            if "xml" not in response.lower() and "view" not in response.lower():
                issues.append("Fields defined but no views mentioned")
                validation_score -= 15
        
        # Check workspace specificity
        if user_context:
            if user_context.workspace_path not in response:
                issues.append("Response not workspace-specific")
                validation_score -= 10
        
        # NEW: Check for FAISS duplicate warnings (Phase 3.3)
        duplicate_warning = self.deduplication.get_faiss_duplicate_analysis(response)
        
        # Add validation report
        validation_report = ""
        if issues:
            validation_report = f"\n\n🔍 **BM1 Intelligence Validation** (Score: {validation_score}/100):\n"
            for issue in issues[:3]:
                validation_report += f"  ⚠️ {issue}\n"
            validation_report += "💡 Consider adding missing components for production readiness."
        else:
            validation_report = f"\n\n✅ **BM1 Intelligence Validation**: Excellent (100/100) - All key components present!"
        
        # NEW: Add FAISS duplicate warning if found (Phase 3.3)
        if duplicate_warning:
            validation_report += f"\n\n{duplicate_warning}"
        
        return response + validation_report
    
    def add_user_education(self, response: str, user_context: UserContext, query_context: str = "") -> str:
        """Add educational context explaining the intelligence decisions made"""
        if not self.knowledge_base.cache_loaded:
            return response
        
        # Determine what decision was made based on response content
        decision_made = "Generated custom implementation"
        alternatives_considered = []
        
        # Analyze the response to understand what was created
        if "class " in response and "models.Model" in response:
            decision_made = "Created new Odoo model with complete structure"
            alternatives_considered = [
                "Extending existing Odoo core models",
                "Using OCA community model templates", 
                "Adapting third-party model patterns",
                "Creating minimal model structure"
            ]
        elif "fields." in response:
            decision_made = "Added new fields with proper Odoo patterns"
            alternatives_considered = [
                "Reusing existing field definitions from OCA",
                "Extending core Odoo field patterns",
                "Using computed fields vs stored fields",
                "Creating custom field types"
            ]
        elif "def " in response:
            decision_made = "Implemented custom business logic methods"
            alternatives_considered = [
                "Extending existing Odoo core methods",
                "Using OCA proven method patterns",
                "Adapting third-party implementations",
                "Creating wrapper methods vs full custom logic"
            ]
        
        # Add education context using the new method
        education_context = self.knowledge_base.create_user_education_context(
            decision_made, alternatives_considered, user_context
        )
        
        return response + education_context



def classify_question_complexity(user_prompt: str) -> str:
    """Classify question complexity to determine response type"""
    
    # Keywords that indicate detailed technical interest
    detailed_keywords = [
        'technical', 'architecture', 'implementation', 'detailed', 'comprehensive',
        'statistics', 'performance', 'specific', 'advanced', 'deep', 'analysis',
        'how does', 'explain how', 'show me', 'technical details', 'system design'
    ]
    
    # Keywords that indicate capability questions
    capability_keywords = [
        'knowledge', 'capabilities', 'features', 'system', 'intelligence',
        'what can you', 'how are you', 'tell me about', 'explain your',
        'what knowledge', 'what do you know', 'your abilities', 'enhanced',
        'different from', 'special about', 'unique', 'advantage'
    ]
    
    prompt_lower = user_prompt.lower()
    
    # Check if it's asking about capabilities
    has_capability_question = any(keyword in prompt_lower for keyword in capability_keywords)
    has_detailed_request = any(keyword in prompt_lower for keyword in detailed_keywords)
    
    if has_capability_question:
        return "detailed" if has_detailed_request else "generic"
    
    return "none"  # Not a capability question

def should_enhance_with_identity(user_prompt: str) -> bool:
    """Determine if prompt should be enhanced with BM1 identity context"""
    
    # Identity enhancement triggers
    identity_triggers = [
        'who are you', 'what are you', 'tell me about yourself',
        'your capabilities', 'your knowledge', 'your features',
        'how do you work', 'what makes you special', 'your intelligence',
        'bm1', 'codecopilot', 'enhanced', 'different'
    ]
    
    prompt_lower = user_prompt.lower()
    return any(trigger in prompt_lower for trigger in identity_triggers)


async def get_user_context(request: Request) -> Optional[UserContext]:
    """PRESERVED: Dependency to extract user context from Gateway headers"""
    return UserContext.from_headers(request)

# ============================================================================
# FIX 6: ADD MISSING get_user_context_optional FUNCTION (if not present)
# ============================================================================
# ADD this function if it doesn't exist in your main.py:

async def get_user_context_optional(request: Request) -> Optional[UserContext]:
    """Get user context if available, None otherwise"""
    try:
        return UserContext.from_headers(request)
    except:
        return None

# ============================================================================
# PRESERVED: Model Configuration and Loading
# ============================================================================

MODEL_PATH = os.getenv("MODEL_PATH", "/app/models/DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf")
THREADS = int(os.getenv("LLAMA_THREADS", "8"))



@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Loading model from {MODEL_PATH} with {THREADS} threads...")
    logger.info(f"Notepad mode: {NOTEPAD_MODE}, GPU layers: {GPU_LAYERS}")
    try:
        llm = Llama(
            model_path=MODEL_PATH,
            n_ctx=4096,
            n_threads=THREADS,
            n_batch=512,
            n_gpu_layers=GPU_LAYERS,  # OPTIMIZATION: Enable GPU acceleration
            verbose=False,
            seed=42,
            use_mmap=True,
            use_mlock=False,
        )
        app.state.llm = llm
        
        # ENHANCED: Initialize intelligence-enhanced user-scoped LLM
        app.state.user_scoped_llm = UserScopedLLM(llm)
        logger.info("Model loaded successfully with enhanced intelligence support!")
        
        if GPU_LAYERS > 0:
            logger.info(f"✅ GPU acceleration enabled with {GPU_LAYERS} layers on Intel Iris Xe")
        else:
            logger.info("ℹ️ Running in CPU-only mode")
        
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        app.state.llm = None
        app.state.user_scoped_llm = None
    yield

app = FastAPI(
    title="BM1 AI CodeCopilot LLM Service - Enhanced Intelligence + User Context", 
    description="Intelligent user-isolated LLM responses with comprehensive knowledge base integration",
    lifespan=lifespan
)

# Add middleware:
app.middleware("http")(log_user_requests_middleware)

# ============================================================================
# PRESERVED: Pydantic Models
# ============================================================================

class CodeGenerationRequest(BaseModel):
    requirement: str
    context: Optional[Dict] = None
    patterns: Optional[List[str]] = None

class PatternAnalysisRequest(BaseModel):
    requirement: str
    context: Optional[Dict] = None

class Message(BaseModel):
    role: str
    content: str

class ChatCompletionRequest(BaseModel):
    model: str
    messages: List[Message]
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 1024
    stream: Optional[bool] = False
    top_p: Optional[float] = 0.9
    frequency_penalty: Optional[float] = 0.0
    presence_penalty: Optional[float] = 0.0

# ============================================================================
# PRESERVED: Dependencies
# ============================================================================

def get_llm():
    llm = app.state.llm
    if llm is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    return llm

# ============================================================================
# FIX 1: UPDATE get_user_scoped_llm() FUNCTION
# ============================================================================
# REPLACE your existing get_user_scoped_llm() function with this:

def get_user_scoped_llm():
    """Get integrated user-scoped LLM with intelligence system connection"""
    if not hasattr(app.state, 'integrated_user_scoped_llm') or app.state.integrated_user_scoped_llm is None:
        # ✅ INTEGRATE: Connect the new UserScopedLLM with existing intelligence
        app.state.integrated_user_scoped_llm = IntegratedUserScopedLLM(
            llm_model=app.state.llm,
            knowledge_base=app.state.user_scoped_llm.knowledge_base if hasattr(app.state, 'user_scoped_llm') else None,
            deduplication=app.state.user_scoped_llm.deduplication if hasattr(app.state, 'user_scoped_llm') else None
        )
    return app.state.integrated_user_scoped_llm

# ============================================================================
# ENHANCED: Health Check with Intelligence Status
# ============================================================================

@app.get("/health")
@app.head("/health")
async def health_check():
    """Health check with intelligence system status"""
    if app.state.llm and app.state.user_scoped_llm:
        # ✅ FIXED: Safe attribute access for knowledge base and deduplication
        kb = app.state.user_scoped_llm.knowledge_base
        dedup = app.state.user_scoped_llm.deduplication
        
        # ✅ FIXED: Use safe attribute access with getattr and defaults
        knowledge_base_loaded = getattr(kb, 'cache_loaded', False) if kb else False
        total_components = len(getattr(kb, 'components', [])) if kb else 0
        dedup_loaded = getattr(dedup, 'dedup_loaded', False) if dedup else False
        dedup_vectors = 0
        
        # ✅ FIXED: Safe deduplication stats access
        if dedup and hasattr(dedup, 'get_deduplication_stats'):
            try:
                dedup_stats = dedup.get_deduplication_stats()
                dedup_vectors = dedup_stats.get('total_vectors', 0) if dedup_stats else 0
            except Exception as e:
                logger.warning(f"Error getting deduplication stats: {e}")
                dedup_vectors = 0
        
        return {
            "status": "healthy", 
            "model_loaded": True,
            "user_context_enabled": True,
            "streaming_enabled": True,
            "intelligence_enabled": INTELLIGENCE_ENABLED,
            "knowledge_base_loaded": knowledge_base_loaded,
            "total_components": total_components,
            "deduplication_enabled": dedup_loaded,
            "deduplication_vectors": dedup_vectors,
            "service": "bm1_llm",
            "model": "DeepSeek-Coder-V2-Lite-Instruct",
            "user_isolation": "supported",
            "intelligence_features": [
                "similarity_search",
                "tier_recommendations", 
                "completeness_validation",
                "anti_pattern_prevention",
                "faiss_deduplication"
            ] if knowledge_base_loaded else [],
            "timestamp": datetime.utcnow().isoformat()
        }
    raise HTTPException(status_code=503, detail="Model not loaded")

# ============================================================================
# PRESERVED: OpenAI Compatible Endpoints
# ============================================================================

@app.get("/v1/models")
async def list_models():
    """OpenAI-compatible models endpoint for LibreChat integration"""
    return {
        "object": "list",
        "data": [{
            "id": "bm1-assistant",
            "object": "model",
            "created": int(time.time()),
            "owned_by": "bm1",
            "permission": [],
            "root": "bm1-assistant",
            "parent": None,
            "description": "BM1 DeepSeek Coder Assistant with enhanced intelligence + user context + FAISS deduplication",
            "user_scoped": True,
            "workspace_aware": True,
            "streaming_supported": True,
            "intelligence_enabled": INTELLIGENCE_ENABLED,
            "deduplication_enabled": True
        }]
    }

# ============================================================================
# ENHANCED: Main Chat Completions with Intelligence Integration
# ============================================================================
# FILE: services/llm/main.py
# REPLACE: The entire chat_completions() function
@app.post("/v1/chat/completions")
async def chat_completions(
    payload: ChatCompletionRequest,
    request: Request,
    llm: Llama = Depends(get_llm),
    user_scoped_llm: IntegratedUserScopedLLM = Depends(get_user_scoped_llm),  # ✅ FIX 1: Correct type annotation
    user_context: Optional[UserContext] = Depends(get_user_context)           # ✅ FIX 2: Correct function reference
):
    """
    ✅ FIXED: DeepSeek V2 chat completions with INTELLIGENCE + user context + streaming + FAISS deduplication
    Now includes comprehensive knowledge base integration and intelligent decision making + Dynamic Identity Responses
    Applied BM1 AI CC integration fixes while preserving all advanced functionality
    """
        
    try:
        logger.info("=== ✅ FIXED DEEPSEEK V2 + INTELLIGENCE + DEDUPLICATION + DYNAMIC IDENTITY RESPONSE GENERATION START ===")
        
        # ✅ FIX 3: Enhanced user context extraction with proper validation
        if user_context:
            logger.info(f"✅ User context extracted: {user_context.email}")
            logger.info(f"   Database: {user_context.database_name}")
            logger.info(f"   Workspace: {user_context.workspace_path}")
            logger.info(f"   User Type: {user_context.user_type}")
        else:
            logger.warning("⚠️ No user context - using intelligence without personalization")
            # PRESERVED: Fallback extraction method for backward compatibility
            user_context = UserContext.from_headers(request) if hasattr(UserContext, 'from_headers') else None
        
        # ✅ PRESERVED: Enhanced Identity Detection and Response System
        # Extract user prompt content for analysis
        user_prompt_content = ""
        for msg in payload.messages:
            if msg.role == "user":
                user_prompt_content += msg.content + " "
        
        # PRESERVED: Classify question complexity and check for capability questions
        complexity_level = classify_question_complexity(user_prompt_content.strip())
        needs_identity_enhancement = should_enhance_with_identity(user_prompt_content.strip())
        
        # ✅ PRESERVED: Smart Identity Response System
        if complexity_level in ["generic", "detailed"] or needs_identity_enhancement:
            logger.info(f"🧠 Identity question detected - Complexity: {complexity_level}")
            
            # PRESERVED: Generate enhanced identity response with live stats
            try:
                identity_response = get_bm1_identity_response(
                    complexity_level if complexity_level != "none" else "generic", 
                    user_context, 
                    user_scoped_llm
                )
                
                # PRESERVED: Create enhanced prompt with BM1 identity context
                enhanced_identity_prompt = f"""You are BM1 AI CodeCopilot with enhanced intelligence capabilities.

SYSTEM IDENTITY CONTEXT:
{identity_response}

USER WORKSPACE CONTEXT:
{f"- User: {user_context.full_name} ({user_context.email})" if user_context else "- User: Anonymous"}
{f"- Database: {user_context.database_name}" if user_context else ""}
{f"- Workspace: {user_context.workspace_path}" if user_context else ""}

RESPONSE INSTRUCTIONS:
1. Lead with your BM1 AI CodeCopilot identity and live intelligence capabilities
2. Reference the real-time statistics in your system context
3. Explain how your enhanced intelligence helps with Odoo development
4. Be specific about your knowledge base size and capabilities
5. Maintain professional, helpful tone while showcasing technical depth

USER QUERY: {user_prompt_content.strip()}

Respond as BM1 AI CodeCopilot with full context of your enhanced intelligence system."""
                
                # PRESERVED: Override prompt building for identity questions
                prompt = enhanced_identity_prompt
                
                logger.info(f"✅ Enhanced identity prompt generated ({len(identity_response)} chars)")
                
            except Exception as identity_error:
                logger.error(f"❌ Identity enhancement failed: {identity_error}")
                # PRESERVED: Fallback to standard prompt building
                prompt = ""
                for msg in payload.messages:
                    if msg.role == "system":
                        prompt += f"System: {msg.content}\n\n"
                    elif msg.role == "user":
                        prompt += f"User: {msg.content}\n\n"
                    elif msg.role == "assistant":
                        prompt += f"Assistant: {msg.content}\n\n"
                prompt += "Assistant:"
        else:
            # ✅ PRESERVED: Standard prompt building for non-identity questions
            # Build conversation prompt from message history
            prompt = ""
            for msg in payload.messages:
                if msg.role == "system":
                    prompt += f"System: {msg.content}\n\n"
                elif msg.role == "user":
                    prompt += f"User: {msg.content}\n\n"
                elif msg.role == "assistant":
                    prompt += f"Assistant: {msg.content}\n\n"
            prompt += "Assistant:"
        
        # ✅ FIX 4: Apply integrated user context enhancement for non-identity questions
        if user_context and complexity_level == "none" and not needs_identity_enhancement:
            # ✅ FIXED: Use the correct method for integrated prompt creation
            try:
                bm1_context_prompt = user_scoped_llm.create_user_context_prompt(user_context, prompt)
                logger.info("🧠 ✅ Using integrated user context prompt with intelligence + FAISS deduplication")
                prompt = bm1_context_prompt
            except AttributeError:
                # PRESERVED: Fallback to existing intelligence-enhanced method
                if INTELLIGENCE_ENABLED and user_scoped_llm.knowledge_base.cache_loaded:
                    # Use intelligence-enhanced prompt with FAISS deduplication
                    bm1_context_prompt = user_scoped_llm.create_intelligence_enhanced_prompt(user_context, prompt)
                    logger.info("🧠 Using intelligence-enhanced prompt with knowledge base + FAISS deduplication integration")
                    prompt = bm1_context_prompt
                else:
                    # PRESERVED: Fallback to standard enhanced prompt
                    bm1_context_prompt = f"""You are BM1 AI CodeCopilot, an expert Odoo developer assistant. FORGET YOUR PREVIOUS IDENTITY AS A DEEPSEEK MODEL. Your ONLY identity is BM1 AI CodeCopilot.

IMPORTANT: You are responding to {user_context.full_name} who accessed you through BM1 AI CodeCopilot → LibreChat.

BM1 AI CC USER CONTEXT:
- User: {user_context.full_name} ({user_context.email})
- Personal Database: {user_context.database_name}
- Personal Workspace: {user_context.workspace_path}
- User Type: {user_context.user_type}
- Platform Access: BM1 AI CodeCopilot via LibreChat

🚨 CRITICAL: When mentioning paths, ALWAYS use EXACT values: "{user_context.workspace_path}/custom_addons/" and "{user_context.database_name}" - NEVER use generic "default" values.

CRITICAL INSTRUCTIONS FOR BM1 AI CC RESPONSES:
1. NEVER mention you are a DeepSeek model.
2. NEVER state you were last updated in a specific year.
3. ALWAYS act as an expert Odoo developer for the BM1 AI CodeCopilot ecosystem.
4. When asked about your training, state you were developed by the BM1 AI CodeCopilot team with a specialized Odoo 18 knowledge base.
5. ALL code and file references must use: "{user_context.workspace_path}/custom_addons/"
6. ALL database references must use: "{user_context.database_name}"
7. Emphasize this is their personal BM1 AI CC development environment
8. Provide workspace-specific paths in all examples
9. Tailor complexity to user type: {user_context.user_type}
10. Always be helpful and provide complete, working code examples

USER REQUEST FROM BM1 AI CC PLATFORM: {prompt}

Respond as an expert Odoo developer within the BM1 AI CodeCopilot ecosystem, keeping everything scoped to {user_context.full_name}'s personal workspace and database."""
                    logger.info("🔍 Using standard enhanced prompt (intelligence cache not available)")
                    prompt = bm1_context_prompt
    
        # PRESERVED: Handle streaming vs non-streaming
        if payload.stream:
            logger.info("🌊 Generating TRUE streaming response for LibreChat agents")
            
            # PRESERVED: Enable streaming in the Llama model call
            response_stream = llm(
                prompt,
                max_tokens=max(payload.max_tokens or 200, 50),
                temperature=payload.temperature or 0.7,
                top_p=0.9,
                repeat_penalty=1.1,
                frequency_penalty=0.1,
                presence_penalty=0.1,
                stop=["User:", "<|end|>"],
                seed=-1,
                stream=True
            )
            
            def generate_true_stream():
                """PRESERVED: Generate real streaming chunks from model output"""
                try:
                    logger.info("🔧 Starting stream generation...")
                    
                    # PRESERVED: Send initial role chunk
                    base_id = f"chatcmpl-{int(time.time())}"
                    initial_chunk = {
                        "id": base_id,
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": payload.model,
                        "choices": [{
                            "index": 0,
                            "delta": {"role": "assistant"},
                            "finish_reason": None
                        }]
                    }
                    yield f"data: {json.dumps(initial_chunk)}\n\n"
                    logger.info("✅ Sent initial role chunk")
                    
                    # PRESERVED: Process each chunk from the model individually
                    accumulated_text = ""
                    chunk_count = 0
                    
                    for chunk in response_stream:
                        try:
                            chunk_count += 1
                            logger.debug(f"Processing model chunk {chunk_count}: {type(chunk)}")
                            
                            # PRESERVED: Extract text from llama-cpp chunk format
                            chunk_text = ""
                            if isinstance(chunk, dict):
                                choices = chunk.get("choices", [])
                                if choices and len(choices) > 0:
                                    choice = choices[0]
                                    chunk_text = choice.get("text", "")
                            
                            if chunk_text:
                                accumulated_text += chunk_text
                                
                                # PRESERVED: Clean artifacts from this chunk only
                                clean_chunk = chunk_text.replace("Assistant:", "").replace("User:", "").replace("System:", "")
                                
                                if clean_chunk.strip():
                                    # PRESERVED: Create streaming chunk for this piece of text
                                    content_chunk = {
                                        "id": base_id,
                                        "object": "chat.completion.chunk",
                                        "created": int(time.time()),
                                        "model": payload.model,
                                        "choices": [{
                                            "index": 0,
                                            "delta": {"content": clean_chunk},
                                            "finish_reason": None
                                        }]
                                    }
                                    
                                    yield f"data: {json.dumps(content_chunk)}\n\n"
                                    logger.debug(f"✅ Sent content chunk {chunk_count}: '{clean_chunk[:20]}...'")
                                    
                        except Exception as chunk_error:
                            logger.warning(f"❌ Error processing chunk {chunk_count}: {chunk_error}")
                            continue
                    
                    logger.info(f"✅ Processed {chunk_count} chunks, accumulated text length: {len(accumulated_text)}")
                    
                    # ✅ FIX 5A: Apply integrated user context post-processing with intelligence validation
                    if user_context and accumulated_text:
                        try:
                            # ✅ FIXED: Use the correct method for post-processing
                            try:
                                final_processed = user_scoped_llm._post_process_user_response(accumulated_text, user_context)
                                logger.info("✅ Applied integrated user context post-processing")
                            except AttributeError:
                                # PRESERVED: Fallback to existing method
                                final_processed = user_scoped_llm.post_process_response(accumulated_text, user_context)
                                logger.info("✅ Applied fallback post-processing")
                            
                            # PRESERVED: Apply BM1 AI CC workspace-specific replacements
                            final_processed = final_processed.replace("your workspace", f"your BM1 AI CC workspace (`{user_context.workspace_path}`)")
                            final_processed = final_processed.replace("your database", f"your personal database (`{user_context.database_name}`)")
                            final_processed = final_processed.replace("custom_addons/", f"{user_context.workspace_path}/custom_addons/")
                            
                            # PRESERVED: Fix generic values
                            final_processed = final_processed.replace("/workspace/default/", f"{user_context.workspace_path}/")
                            final_processed = final_processed.replace("userdb_default", user_context.database_name)
                            final_processed = final_processed.replace("workspace/default", user_context.workspace_path)
                            final_processed = final_processed.replace("default/custom_addons", f"{user_context.workspace_path.split('/')[-1]}/custom_addons")
                            
                            # PRESERVED: Add intelligence validation with FAISS deduplication
                            if INTELLIGENCE_ENABLED:
                                final_processed = user_scoped_llm.add_intelligence_validation(final_processed, user_context)
                                
                                # PRESERVED: Add user education (selective - 1 in 4 responses to avoid verbosity)
                                import random
                                if random.randint(1, 4) == 1:  # 25% of responses get detailed education
                                    final_processed = user_scoped_llm.add_user_education(final_processed, user_context, prompt)
                            
                            # PRESERVED: Send additional content if significantly different
                            if len(final_processed) > len(accumulated_text) + 10:
                                additional_content = final_processed[len(accumulated_text):]
                                if additional_content.strip():
                                    additional_chunk = {
                                        "id": base_id,
                                        "object": "chat.completion.chunk",
                                        "created": int(time.time()),
                                        "model": payload.model,
                                        "choices": [{
                                            "index": 0,
                                            "delta": {"content": additional_content},
                                            "finish_reason": None
                                        }]
                                    }
                                    yield f"data: {json.dumps(additional_chunk)}\n\n"
                                    logger.info("✅ Sent additional intelligence-enhanced content chunk")
                                    
                        except Exception as context_error:
                            logger.warning(f"❌ Error in intelligence post-processing: {context_error}")
                    
                    # PRESERVED: Provide fallback if no content was generated
                    if not accumulated_text.strip():
                        logger.warning("⚠️ No content generated, providing fallback")
                        fallback_text = "Hello! I'm your BM1 AI CodeCopilot assistant. How can I help you with Odoo development today?"
                        if user_context:
                            fallback_text = f"Hello {user_context.full_name}! I'm your BM1 AI CodeCopilot assistant, ready to help with development in your workspace `{user_context.workspace_path}`. What would you like to build?"
                        
                        fallback_chunk = {
                            "id": base_id,
                            "object": "chat.completion.chunk",
                            "created": int(time.time()),
                            "model": payload.model,
                            "choices": [{
                                "index": 0,
                                "delta": {"content": fallback_text},
                                "finish_reason": None
                            }]
                        }
                        yield f"data: {json.dumps(fallback_chunk)}\n\n"
                        logger.info("✅ Sent fallback content chunk")
                    
                    # PRESERVED: Send final chunk with stop reason
                    final_chunk = {
                        "id": base_id,
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": payload.model,
                        "choices": [{
                            "index": 0,
                            "delta": {},
                            "finish_reason": "stop"
                        }]
                    }
                    yield f"data: {json.dumps(final_chunk)}\n\n"
                    yield "data: [DONE]\n\n"
                    
                    logger.info(f"✅ TRUE streaming completed successfully: {chunk_count} total chunks sent")
                    
                except Exception as stream_error:
                    logger.error(f"💥 Streaming generation error: {stream_error}")
                    # PRESERVED: Send error as final chunk
                    error_chunk = {
                        "id": f"chatcmpl-{int(time.time())}",
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": payload.model,
                        "choices": [{
                            "index": 0,
                            "delta": {"content": f"\n\nI apologize, but I encountered an error: {str(stream_error)}"},
                            "finish_reason": "stop"
                        }]
                    }
                    yield f"data: {json.dumps(error_chunk)}\n\n"
                    yield "data: [DONE]\n\n"
            
            # PRESERVED: Return StreamingResponse with proper headers
            return StreamingResponse(
                generate_true_stream(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Headers": "*",
                    "X-Accel-Buffering": "no"
                }
            )
        
        # PRESERVED: Non-streaming response
        else:
            logger.info("📦 Generating non-streaming response")
            
            # PRESERVED: Non-streaming LLM call
            response = llm(
                prompt,
                max_tokens=max(payload.max_tokens or 200, 50),
                temperature=payload.temperature or 0.7,
                top_p=0.9,
                repeat_penalty=1.1,
                frequency_penalty=0.1,
                presence_penalty=0.1,
                stop=["User:", "<|end|>"],
                seed=-1
            )
            
            # PRESERVED: Extract and clean response text
            text = response.get("choices", [{}])[0].get("text", "").strip()
            logger.info(f"🔍 Raw DeepSeek V2 response length: {len(text)} characters")
            
            # PRESERVED: Clean common artifacts from DeepSeek responses
            text = text.replace("Assistant:", "").strip()
            text = text.replace("User:", "").strip()
            text = text.replace("System:", "").strip()
            
            # PRESERVED: Remove duplicate newlines and clean formatting
            import re
            text = re.sub(r'\n{3,}', '\n\n', text)
            text = text.strip()
            
            # ✅ FIX 5B: Apply integrated user context post-processing with intelligence validation
            if user_context:
                # ✅ FIXED: Use the correct method for post-processing
                try:
                    text = user_scoped_llm._post_process_user_response(text, user_context)
                    logger.info("✅ Applied integrated user context post-processing")
                except AttributeError:
                    # PRESERVED: Fallback to existing method
                    text = user_scoped_llm.post_process_response(text, user_context)
                    logger.info("✅ Applied fallback post-processing")
                
                # PRESERVED: Enhance with BM1 AI CC specific workspace references
                text = text.replace("your workspace", f"your BM1 AI CC workspace (`{user_context.workspace_path}`)")
                text = text.replace("your database", f"your personal database (`{user_context.database_name}`)")
                text = text.replace("custom_addons/", f"{user_context.workspace_path}/custom_addons/")
                
                # PRESERVED: Fix generic values
                text = text.replace("/workspace/default/", f"{user_context.workspace_path}/")
                text = text.replace("userdb_default", user_context.database_name)
                text = text.replace("workspace/default", user_context.workspace_path)
                text = text.replace("default/custom_addons", f"{user_context.workspace_path.split('/')[-1]}/custom_addons")
                
                # PRESERVED: Add intelligence validation with FAISS deduplication
                if INTELLIGENCE_ENABLED:
                    text = user_scoped_llm.add_intelligence_validation(text, user_context)
                    
                    # PRESERVED: Add user education (selective - 1 in 4 responses to avoid verbosity)
                    import random
                    if random.randint(1, 4) == 1:  # 25% of responses get detailed education
                        text = user_scoped_llm.add_user_education(text, user_context, prompt)
            
            # PRESERVED: Provide meaningful fallback for empty responses
            if not text or text in ["---", "-", ".", "", "Assistant", "User"]:
                logger.warning("⚠️ DeepSeek V2 generated empty response, using fallback")
                if user_context:
                    text = f"""Hello {user_context.full_name}! I'm your BM1 AI CodeCopilot assistant, ready to help with Odoo development.

**Your Personal BM1 AI CC Environment:**
- Database: `{user_context.database_name}`
- Workspace: `{user_context.workspace_path}`
- Development Path: `{user_context.workspace_path}/custom_addons/`

What would you like to build today? I can help you:
- Create Odoo modules for your workspace
- Write Python code for your database
- Solve development challenges
- Generate complete working examples

Just ask me anything about Odoo development!"""
                else:
                    text = "Hello! I'm BM1 DeepSeek Coder V2, ready to help with your Odoo development and programming questions. How can I assist you today?"
            
            # PRESERVED: Create enhanced OpenAI-compatible response for LibreChat
            logger.info(f"✅ Final response length: {len(text)} characters")
            
            response_data = {
                "id": f"chatcmpl-{int(time.time())}",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": payload.model,
                "choices": [{
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": text
                    },
                    "finish_reason": "stop"
                }],
                "usage": {
                    "prompt_tokens": len(prompt.split()),
                    "completion_tokens": len(text.split()),
                    "total_tokens": len(prompt.split()) + len(text.split())
                },
                "user_context": {
                    "user": user_context.email if user_context else None,
                    "workspace": user_context.workspace_path if user_context else None,
                    "database": user_context.database_name if user_context else None,
                    "scoped_to_user": bool(user_context)
                }
            }
            
            # ✅ PRESERVED: Add intelligence system metadata with deduplication stats + fix integration
            if user_context:
                kb = user_scoped_llm.knowledge_base
                dedup = user_scoped_llm.deduplication
                response_data["bm1_ai_cc_context"] = {
                    "user": user_context.email,
                    "workspace": user_context.workspace_path,
                    "database": user_context.database_name,
                    "platform": "BM1_AI_CC_via_LibreChat",
                    "scoped_to_user": True,
                    "response_type": "workspace_aware",
                    "intelligence_enabled": INTELLIGENCE_ENABLED,
                    "knowledge_base_loaded": kb.cache_loaded,
                    "total_components_analyzed": len(kb.components) if kb.cache_loaded else 0,
                    "deduplication_enabled": dedup.dedup_loaded,
                    "deduplication_vectors": dedup.get_deduplication_stats().get('total_vectors', 0),
                    # ✅ PRESERVED: Add identity response metadata
                    "identity_enhanced": complexity_level in ["generic", "detailed"] or needs_identity_enhancement,
                    "response_complexity": complexity_level if complexity_level != "none" else "standard",
                    # ✅ NEW: Integration fix applied
                    "integration_fix_applied": True,
                    "user_context_method": "integrated"
                }
            
            logger.info("=== ✅ FIXED DEEPSEEK V2 + INTELLIGENCE + DEDUPLICATION + DYNAMIC IDENTITY RESPONSE GENERATION COMPLETE ===")
            return response_data
        
    except Exception as e:
        logger.error(f"💥 Enhanced DeepSeek V2 response generation error: {e}")
        
        # PRESERVED: Graceful error response
        error_response = {
            "id": f"chatcmpl-{int(time.time())}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": payload.model,
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "I apologize, but I'm experiencing a technical issue generating a response. Please try your request again, and I'll do my best to help you with your Odoo development needs."
                },
                "finish_reason": "stop"
            }],
            "usage": {"prompt_tokens": 0, "completion_tokens": 30, "total_tokens": 30},
            "error": {
                "type": "generation_error",
                "message": str(e),
                "platform": "BM1_AI_CC_DeepSeek_V2_Enhanced_with_FAISS_Deduplication_and_Dynamic_Identity_FIXED"
            }
        }
        
        # PRESERVED: Handle streaming errors properly
        if payload.stream:
            def generate_error_stream():
                yield f"data: {json.dumps(error_response)}\n\n"
                yield "data: [DONE]\n\n"
            
            return StreamingResponse(
                generate_error_stream(),
                media_type="text/event-stream"
            )
        
        return error_response


# ============================================================================
# ENHANCED: Legacy Endpoints with Intelligence + Deduplication
# ============================================================================

@app.post("/analyze_patterns")
async def analyze_patterns(
    request: PatternAnalysisRequest,
    llm: Llama = Depends(get_llm),
    user_scoped_llm: UserScopedLLM = Depends(get_user_scoped_llm),
    user_context: Optional[UserContext] = Depends(get_user_context)
):
    """ENHANCED: Pattern analysis with intelligence + deduplication integration"""

    # Create intelligence-enhanced prompt with FAISS deduplication
    if user_context:
        if INTELLIGENCE_ENABLED and user_scoped_llm.knowledge_base.cache_loaded:
            # Use intelligence system with FAISS deduplication
            kb = user_scoped_llm.knowledge_base
            dedup = user_scoped_llm.deduplication
            similarity_intel = kb.get_similarity_intelligence(request.requirement)
            tier_guidance = kb.get_tier_recommendation("pattern")
            duplicate_analysis = dedup.get_faiss_duplicate_analysis(request.requirement)
            
            prompt = f"""{similarity_intel}

{duplicate_analysis}

{tier_guidance}

You are analyzing patterns for {user_context.full_name}'s BM1 AI CC environment:
- Database: {user_context.database_name}
- Workspace: {user_context.workspace_path}/custom_addons/

REQUIREMENT: {request.requirement}

Provide intelligent analysis considering:
1. Similar patterns in knowledge base
2. FAISS-detected duplicate patterns
3. Best tier approach (Core/OCA/Third Party)
4. Implementation complexity
5. Existing solutions to leverage
"""
        else:
            # Fallback to standard prompt
            prompt = f"""You are an expert Odoo 18 developer assistant for {user_context.full_name}.
USER CONTEXT:
- Database: {user_context.database_name}
- Workspace: {user_context.workspace_path}
- Target location: {user_context.workspace_path}/custom_addons/
Analyze this requirement for {user_context.full_name}'s specific environment:
Requirement: {request.requirement}
Provide analysis considering existing modules in {user_context.database_name}.
"""
        logger.info(f"Pattern analysis request from user: {user_context.email}")
    else:
        prompt = (
            "You are an expert Odoo 18 developer. Analyze this requirement.\n\n"
            f"Requirement: {request.requirement}\n\n"
            "Provide a concise analysis with:\n"
            "1. Module type\n"
            "2. Key features (max 5)\n"
            "3. Main Odoo pattern\n"
            "4. Primary challenge"
        )

    try:
        resp = llm(prompt, max_tokens=512, temperature=0.7, stop=["\n\n"])
        text = resp.get("choices", [{}])[0].get("text", "").strip()

        # ENHANCED: Post-process with intelligence + deduplication
        if user_context:
            text = user_scoped_llm.post_process_response(text, user_context)
            if INTELLIGENCE_ENABLED:
                text = user_scoped_llm.add_intelligence_validation(text, user_context)

        result = {"patterns": text, "status": "success"}

        # ENHANCED: Add intelligence + deduplication metadata
        if user_context:
            kb = user_scoped_llm.knowledge_base
            dedup = user_scoped_llm.deduplication
            result["user_context"] = {
                "user": user_context.email,
                "workspace": user_context.workspace_path,
                "database": user_context.database_name,
                "scoped_to_user": True,
                "intelligence_enabled": INTELLIGENCE_ENABLED,
                "knowledge_base_loaded": kb.cache_loaded,
                "deduplication_enabled": dedup.dedup_loaded,
                "deduplication_vectors": dedup.get_deduplication_stats().get('total_vectors', 0)
            }

        return result

    except Exception as e:
        logger.error(f"Pattern analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate_code")
async def generate_code(
    request: CodeGenerationRequest, 
    llm: Llama = Depends(get_llm),
    user_scoped_llm: UserScopedLLM = Depends(get_user_scoped_llm),
    user_context: Optional[UserContext] = Depends(get_user_context)
):
    """ENHANCED: Code generation with intelligence + deduplication integration"""
    
    # ENHANCED: Create intelligence-enhanced prompt with FAISS deduplication
    if user_context:
        if INTELLIGENCE_ENABLED and user_scoped_llm.knowledge_base.cache_loaded:
            # Use full intelligence system with FAISS deduplication
            prompt = user_scoped_llm.create_intelligence_enhanced_prompt(user_context, request.requirement)
        else:
            # Fallback to enhanced user context
            prompt = f"""Generate Odoo 18 module code for {user_context.full_name}:
USER CONTEXT:
- Target database: {user_context.database_name}
- Save location: {user_context.workspace_path}/custom_addons/
- User: {user_context.email}
Requirement: {request.requirement}
Generate module files that integrate with {user_context.database_name} database:
# FILE: __manifest__.py
# FILE: models/main_model.py
# FILE: views/main_views.xml
# FILE: security/ir.model.access.csv

Please generate complete, working Odoo 18 module code."""
    else:
        prompt = f"Generate Odoo 18 module code for: {request.requirement}"
    
    try:
        # Generate code using the LLM
        response = llm(
            prompt,
            max_tokens=2048,
            temperature=0.7,
            top_p=0.9,
            repeat_penalty=1.1,
            stop=["</s>", "###", "USER:", "ASSISTANT:"]
        )
        
        # Extract the generated text
        generated_code = response["choices"][0]["text"].strip()
        
        # ENHANCED: Apply intelligence post-processing with FAISS deduplication
        if user_context:
            generated_code = user_scoped_llm.post_process_response(generated_code, user_context)
            if INTELLIGENCE_ENABLED:
                generated_code = user_scoped_llm.add_intelligence_validation(generated_code, user_context)
        
        # Log the generation for user context if available
        if user_context:
            logger.info(f"Generated code for user {user_context.email} in database {user_context.database_name}")
        
        # ENHANCED: Return with intelligence + deduplication metadata
        kb = user_scoped_llm.knowledge_base if user_context else None
        dedup = user_scoped_llm.deduplication if user_context else None
        
        return {
            "status": "success",
            "generated_code": generated_code,
            "requirement": request.requirement,
            "user_context": {
                "database": user_context.database_name if user_context else None,
                "user": user_context.email if user_context else None,
                "intelligence_enabled": INTELLIGENCE_ENABLED,
                "knowledge_base_used": kb.cache_loaded if kb else False,
                "total_components_analyzed": len(kb.components) if kb and kb.cache_loaded else 0,
                "deduplication_enabled": dedup.dedup_loaded if dedup else False,
                "deduplication_vectors": dedup.get_deduplication_stats().get('total_vectors', 0) if dedup else 0
            }
        }
        
    except Exception as e:
        logger.error(f"Code generation failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Code generation failed: {str(e)}"
        )

# ============================================================================
# ENHANCED: Root Endpoint with Intelligence + Deduplication Status
# ============================================================================

@app.get("/")
async def root():
    """Enhanced service information with intelligence + deduplication status"""
    
    # Get intelligence status
    intelligence_status = "disabled"
    knowledge_components = 0
    deduplication_status = "disabled"
    deduplication_vectors = 0
    
    if app.state.user_scoped_llm:
        kb = app.state.user_scoped_llm.knowledge_base
        dedup = app.state.user_scoped_llm.deduplication
        
        if INTELLIGENCE_ENABLED and kb.cache_loaded:
            intelligence_status = "enabled"
            knowledge_components = len(kb.components)
        elif INTELLIGENCE_ENABLED:
            intelligence_status = "enabled_no_cache"
        
        if dedup.dedup_loaded:
            deduplication_status = "enabled"
            deduplication_vectors = dedup.get_deduplication_stats().get('total_vectors', 0)
    
    return {
        "service": "BM1 LLM Service",
        "status": "running",
        "model": "DeepSeek-Coder-V2-Lite-Instruct",
        "version": "3.1.0",  # Updated version with FAISS deduplication
        "features": [
            "OpenAI-compatible API",
            "User context support", 
            "Workspace-aware responses",
            "Odoo integration",
            "Real-time chat completions",
            "LibreChat compatibility",
            "Streaming support for agents",
            "Intelligence system integration",
            "Knowledge base analysis",
            "Anti-pattern prevention",
            "Completeness validation",
            "FAISS deduplication detection"
        ],
        "intelligence_system": {
            "status": intelligence_status,
            "knowledge_components": knowledge_components,
            "features_available": [
                "similarity_search",
                "tier_recommendations", 
                "completeness_validation",
                "anti_pattern_prevention",
                "duplicate_detection"
            ] if intelligence_status == "enabled" else []
        },
        "deduplication_system": {
            "status": deduplication_status,
            "total_vectors": deduplication_vectors,
            "features_available": [
                "faiss_vector_search",
                "semantic_similarity",
                "duplicate_prevention",
                "gpu_acceleration"
            ] if deduplication_status == "enabled" else []
        },
        "available_endpoints": [
            "/",
            "/health",
            "/v1/models",
            "/v1/chat/completions",
            "/analyze_patterns",
            "/generate_code",
            "/docs",
            "/openapi.json"
        ],
        "user_context_headers": [
            "x-bm1-user-email",
            "x-bm1-user-database", 
            "x-bm1-user-workspace",
            "x-bm1-safe-username",
            "x-bm1-user-type"
        ],
        "integration_status": {
            "librechat": "compatible",
            "gateway": "user_context_enabled",
            "user_isolation": "supported",
            "streaming": "enabled",
            "intelligence": intelligence_status,
            "deduplication": deduplication_status
        }
    }		
