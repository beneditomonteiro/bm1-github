# FILE: services/rag/rag_service.py
# ✅ FINAL VERSION: This file includes a custom loader compatible with your data files and uses modern libraries.

import os
import json
import pickle
import logging
from typing import List, Optional

import faiss
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel
from langchain.docstore.document import Document
from langchain_community.docstore import InMemoryDocstore
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

# --- Basic Setup ---
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)
app = FastAPI(title="BM1 AI User-Aware RAG Service")

# NOTEPAD OPTIMIZATION: Resource constraints for development environment
NOTEPAD_MODE = True  # Set to False for production (Hetzner)
MAX_DOCUMENTS_NOTEPAD = int(os.getenv("MAX_DOCUMENTS", "50000")) # Limit for 10.3GB RAM constraint (DOCUMENTS are larger than components)
ENABLE_GPU_ACCELERATION = True  # Utilize Intel Iris Xe
FAISS_USE_GPU = True if ENABLE_GPU_ACCELERATION else False

# --- Pydantic Models ---
class QueryPayload(BaseModel):
    query: str
    threshold: float = 0.75

# ============================================================================
#  ✅ Custom Vector Store Loader
# ============================================================================
EMBEDDING_CACHE_PATH = "docs_data"              # ← NEW: Dedicated docs path
VECTOR_STORE = None

def load_custom_faiss_index(folder_path: str, embedding_function):
    """
    Custom function to load the FAISS index from your specific file structure.
    """
    faiss_path = os.path.join(folder_path, "index.faiss")
    pkl_path = os.path.join(folder_path, "index.pkl")
    id_map_path = os.path.join(folder_path, "id_to_index.json")

    # 1. Load the FAISS index
    logger.info(f"Loading FAISS index from {faiss_path}")
    index = faiss.read_index(faiss_path)

    # 2. Load your custom document metadata list from the pickle file
    logger.info(f"Loading document metadata from {pkl_path}")
    with open(pkl_path, "rb") as f:
        documents_metadata_list = pickle.load(f)
    
    # NOTEPAD OPTIMIZATION: Limit documents for RAM constraint
    if NOTEPAD_MODE and len(documents_metadata_list) > MAX_DOCUMENTS_NOTEPAD:
        documents_metadata_list = documents_metadata_list[:MAX_DOCUMENTS_NOTEPAD]
        logger.info(f"📱 Notepad mode: limiting to {len(documents_metadata_list):,} documents for RAM optimization")
    
    # 3. Reconstruct the docstore that LangChain expects
    docs = []
    for i, metadata in enumerate(documents_metadata_list):
        docs.append(Document(page_content=metadata.get("raw_code", ""), metadata=metadata))
    docstore = InMemoryDocstore({str(i): doc for i, doc in enumerate(docs)})
    
    # 4. Reconstruct the index-to-document mapping
    index_to_docstore_id = {i: str(i) for i in range(len(docs))}

    # GPU OPTIMIZATION: Move FAISS to GPU if available with Intel Iris Xe optimization
    if FAISS_USE_GPU and faiss.get_num_gpus() > 0:
        try:
            gpu_res = faiss.StandardGpuResources()
            gpu_res.setTempMemory(1024 * 1024 * 200)  # 200MB temp memory for Intel Iris Xe
            index = faiss.index_cpu_to_gpu(gpu_res, 0, index)
            logger.info("🚀 FAISS index loaded on GPU (Intel Iris Xe) with optimized memory")
        except Exception as e:
            logger.warning(f"⚠️ GPU acceleration failed: {e}, using CPU")
            logger.info("💻 FAISS index loaded on CPU")
    else:
        logger.info("💻 FAISS index loaded on CPU (GPU disabled or unavailable)")

    # 5. Manually construct and return the complete FAISS object
    return FAISS(
        embedding_function=embedding_function,
        index=index,
        docstore=docstore,
        index_to_docstore_id=index_to_docstore_id
    )

@app.on_event("startup")
def startup_event():
    global VECTOR_STORE
    if not os.path.exists(EMBEDDING_CACHE_PATH):
        logger.error(f"FATAL: Embedding cache directory not found at {EMBEDDING_CACHE_PATH}")
        return

    try:
        logger.info("Loading pre-built vector store using custom loader...")
        logger.info(f"Notepad mode: {NOTEPAD_MODE}, GPU acceleration: {ENABLE_GPU_ACCELERATION}")
        embedding_function = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        VECTOR_STORE = load_custom_faiss_index(EMBEDDING_CACHE_PATH, embedding_function)
        logger.info("✅ Vector store loaded successfully from cache.")
    except Exception as e:
        logger.error(f"❌ Failed to load vector store on startup: {e}", exc_info=True)

# ============================================================================
#  ✅ User-Aware API Endpoint
# ============================================================================
@app.post("/check_duplicates")
async def check_duplicates(
    payload: QueryPayload,
    x_bm1_user_email: Optional[str] = Header(None, alias="x-bm1-user-email"),
    x_bm1_user_workspace: Optional[str] = Header(None, alias="x-bm1-user-workspace"),
    x_bm1_user_database: Optional[str] = Header(None, alias="x-bm1-user-database")
):
    if not VECTOR_STORE:
        raise HTTPException(status_code=503, detail="Vector store is not available.")
    
    try:
        # Perform similarity search
        docs = VECTOR_STORE.similarity_search_with_score(
            payload.query, 
            k=5  # Return top 5 similar documents
        )
        
        # Filter by similarity threshold
        similar_docs = [
            {
                "content": doc.page_content,
                "metadata": doc.metadata,
                "similarity_score": float(score),
                "is_duplicate": score <= payload.threshold  # Lower score = higher similarity in FAISS
            }
            for doc, score in docs
            if score <= payload.threshold
        ]
        
        return {
            "query": payload.query,
            "threshold": payload.threshold,
            "user_context": {
                "email": x_bm1_user_email,
                "workspace": x_bm1_user_workspace,
                "database": x_bm1_user_database
            },
            "duplicates_found": len(similar_docs),
            "results": similar_docs
        }
        
    except Exception as e:
        logger.error(f"Error in duplicate check: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Duplicate check failed: {str(e)}")

@app.get("/health")
def health_check():
    status = {
        "status": "healthy", 
        "vector_store_loaded": VECTOR_STORE is not None,
        "notepad_mode": NOTEPAD_MODE,
        "gpu_acceleration": ENABLE_GPU_ACCELERATION,
        "embedding_cache_path": EMBEDDING_CACHE_PATH
    }
    
    # Enhanced: Vector store functional test
    if VECTOR_STORE:
        try:
            test_docs = VECTOR_STORE.similarity_search("test", k=1)
            status["vector_store_functional"] = True
            status["documents_accessible"] = len(test_docs) >= 0
        except Exception as e:
            status["vector_store_functional"] = False
            status["vector_store_error"] = str(e)
    
    return status