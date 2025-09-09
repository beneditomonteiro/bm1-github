#!/bin/bash
# LibreChat Connection Diagnostic
# ============================================================================

echo "🔍 LibreChat Connection Diagnostic"
echo "=================================="

# ============================================================================
# 1. Test the exact chain LibreChat is trying to use
# ============================================================================
echo "1. Testing LibreChat → Gateway → LLM chain..."

echo "1.1 Test Gateway models endpoint (what LibreChat calls on startup):"
curl -f http://localhost:8000/llm/v1/models || echo "❌ Gateway models endpoint failed"

echo ""
echo "1.2 Test from LibreChat container perspective:"
docker exec bm1_librechat curl -f http://gateway:8000/llm/v1/models || echo "❌ LibreChat → Gateway models failed"

echo ""
echo "1.3 Test LLM service directly:"
curl -f http://localhost:8001/v1/models || echo "❌ LLM service models failed"

# ============================================================================
# 2. Check LibreChat startup and model fetching
# ============================================================================
echo ""
echo "2. LibreChat Model Fetching Analysis..."

echo "2.1 Check LibreChat logs for model fetch attempts:"
docker logs bm1_librechat | grep -E "(models|fetch|BM1|DeepSeek|error|failed)" | tail -10

echo ""
echo "2.2 Check LibreChat logs for connection errors:"
docker logs bm1_librechat | grep -E "(connection|timeout|refused|404|422|500)" | tail -5

# ============================================================================
# 3. Test LibreChat configuration loading
# ============================================================================
echo ""
echo "3. LibreChat Configuration Analysis..."

echo "3.1 Verify LibreChat config file:"
docker exec bm1_librechat cat /app/librechat.yaml | head -15

echo ""
echo "3.2 Check if LibreChat can resolve gateway hostname:"
docker exec bm1_librechat nslookup gateway || echo "❌ Cannot resolve gateway hostname"

# ============================================================================
# 4. Network connectivity tests
# ============================================================================
echo ""
echo "4. Network Connectivity Tests..."

echo "4.1 Check Docker network:"
docker network ls | grep bm1

echo ""
echo "4.2 Test LibreChat → Gateway basic connectivity:"
docker exec bm1_librechat curl -f http://gateway:8000/health || echo "❌ LibreChat cannot reach Gateway health"

echo ""
echo "4.3 Test Gateway → LLM basic connectivity:"
docker exec bm1_gateway curl -f http://llm:8001/health || echo "❌ Gateway cannot reach LLM health"

# ============================================================================
# 5. Check for specific errors in Gateway
# ============================================================================
echo ""
echo "5. Gateway Error Analysis..."

echo "5.1 Check Gateway logs for LibreChat requests:"
docker logs bm1_gateway | grep -E "(llm/v1|models|completions)" | tail -5

echo ""
echo "5.2 Check Gateway logs for errors:"
docker logs bm1_gateway | grep -E "(error|failed|exception)" | tail -5

# ============================================================================
# 6. Manual model fetch test
# ============================================================================
echo ""
echo "6. Manual Model Fetch Test..."

echo "6.1 Test exact LibreChat request format:"
curl -X GET http://localhost:8000/llm/v1/models \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  || echo "❌ Manual model fetch failed"

echo ""
echo "6.2 Test LibreChat chat completions format:"
curl -X POST http://localhost:8000/llm/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "bm1-assistant",
    "messages": [{"role": "user", "content": "test"}],
    "max_tokens": 10
  }' || echo "❌ Manual chat completions failed"

# ============================================================================
# 7. Summary and next steps
# ============================================================================
echo ""
echo "🎯 DIAGNOSTIC SUMMARY"
echo "===================="
echo ""
echo "Check the results above for failures:"
echo ""
echo "Common issues:"
echo "❌ Gateway models endpoint not responding → Check Gateway LLM proxy"
echo "❌ LibreChat cannot reach Gateway → Check Docker network"
echo "❌ Configuration not loaded → Check librechat.yaml"
echo "❌ Model fetch timeout → Check LLM service"
echo ""
echo "If LibreChat UI shows no models/icons, the models endpoint is failing."
