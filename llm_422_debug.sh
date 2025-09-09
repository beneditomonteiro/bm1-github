#!/bin/bash
# LLM 422 Error Debug Guide
# ============================================================================

echo "🔍 LLM 422 Error Debug Guide"
echo "============================"

# ============================================================================
# 1. Test LibreChat → Gateway → LLM Chain
# ============================================================================
echo "1. Testing the request chain..."

echo "1.1 Test Gateway LLM proxy directly:"
curl -X POST http://localhost:8000/llm/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "bm1-assistant",
    "messages": [{"role": "user", "content": "test"}],
    "max_tokens": 50
  }'

echo ""
echo "1.2 Test LLM service directly (bypass Gateway):"
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "bm1-assistant", 
    "messages": [{"role": "user", "content": "test"}],
    "max_tokens": 50
  }'

# ============================================================================
# 2. Check LLM Service Logs for Detailed Error
# ============================================================================
echo ""
echo "2. Checking LLM service logs for 422 details..."
docker logs bm1_llm --tail 20 | grep -E "(422|error|validation|failed)"

# ============================================================================
# 3. Test LLM Service Validation
# ============================================================================
echo ""
echo "3. Testing LLM service request validation..."

echo "3.1 Test with minimal request:"
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "bm1-assistant",
    "messages": [{"role": "user", "content": "hello"}]
  }'

echo ""
echo "3.2 Test with invalid request (should get 422):"
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "invalid": "request"
  }'

# ============================================================================
# 4. Check LLM Service FastAPI Docs
# ============================================================================
echo ""
echo "4. Check LLM service API documentation:"
echo "Visit: http://localhost:8001/docs"
echo "This will show the exact request format expected"

# ============================================================================
# 5. Recommendations
# ============================================================================
echo ""
echo "🎯 DEBUG RECOMMENDATIONS"
echo "========================"
echo ""
echo "The 422 error means your LLM service is rejecting the request format."
echo ""
echo "Most likely causes:"
echo "1. Missing required fields in ChatCompletionRequest model"
echo "2. Type validation errors (strings vs numbers)"
echo "3. Pydantic model validation failures"
echo ""
echo "To fix:"
echo "1. Check the LLM service logs above for specific validation errors"
echo "2. Visit http://localhost:8001/docs to see the exact API schema"
echo "3. Compare LibreChat's request format with your LLM's expected format"
echo "4. Update your ChatCompletionRequest Pydantic model if needed"
