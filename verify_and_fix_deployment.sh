#!/bin/bash
# Verify and Fix LLM Service Deployment
# ============================================================================

echo "🔍 Verifying LLM Service Deployment"
echo "===================================="

# ============================================================================
# 1. Check if the file was actually updated
# ============================================================================
echo "1. Checking current LLM service file..."

echo "1.1 Looking for the fix in the file:"
grep -n "logger.debug.*Request without user context headers" services/llm/main.py || echo "❌ Fix not found in file"

echo ""
echo "1.2 Looking for old error logging:"
grep -n "logger.error.*Missing user context headers" services/llm/main.py && echo "❌ Old error logging still present" || echo "✅ Old error logging removed"

echo ""
echo "1.3 Checking return type of from_headers method:"
grep -A 5 "def from_headers" services/llm/main.py | grep "Optional" && echo "✅ Optional return type found" || echo "❌ Return type not updated"

# ============================================================================
# 2. Force container rebuild to ensure new code is used
# ============================================================================
echo ""
echo "2. Force rebuilding LLM container with new code..."

echo "2.1 Stopping LLM container..."
docker compose stop llm

echo "2.2 Removing LLM container to force rebuild..."
docker compose rm -f llm

echo "2.3 Rebuilding LLM container with no cache..."
docker compose build --no-cache llm

echo "2.4 Starting LLM container..."
docker compose up -d llm

echo "2.5 Waiting for LLM service to start..."
sleep 15

# ============================================================================
# 3. Test the fix
# ============================================================================
echo ""
echo "3. Testing the fix..."

echo "3.1 Check LLM service is running:"
docker ps | grep llm

echo ""
echo "3.2 Test LLM health:"
curl -f http://localhost:8001/health && echo "✅ LLM health OK" || echo "❌ LLM health failed"

echo ""
echo "3.3 Test Gateway → LLM proxy:"
curl -f http://localhost:8000/llm/health && echo "✅ Gateway LLM proxy OK" || echo "❌ Gateway LLM proxy failed"

echo ""
echo "3.4 Check LLM logs for fix verification:"
echo "Looking for DEBUG logs instead of ERROR logs..."
docker logs bm1_llm --tail 10 | grep -E "(DEBUG|ERROR).*user context headers"

# ============================================================================
# 4. Test LibreChat integration
# ============================================================================
echo ""
echo "4. Testing LibreChat integration..."

echo "4.1 Test simple chat completion (should work now):"
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "bm1-assistant",
    "messages": [{"role": "user", "content": "Hello"}],
    "max_tokens": 20
  }' || echo "❌ Direct LLM test failed"

echo ""
echo "4.2 Test through Gateway:"
curl -X POST http://localhost:8000/llm/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "bm1-assistant", 
    "messages": [{"role": "user", "content": "Hello"}],
    "max_tokens": 20
  }' || echo "❌ Gateway LLM test failed"

# ============================================================================
# 5. Final verification
# ============================================================================
echo ""
echo "5. Final verification..."

echo "5.1 Check for 422 errors in recent logs:"
docker logs bm1_llm --tail 20 | grep "422" && echo "❌ Still getting 422 errors" || echo "✅ No 422 errors found"

echo ""
echo "5.2 Restart LibreChat to test end-to-end:"
docker compose restart librechat
sleep 10

echo ""
echo "5.3 Check LibreChat logs for success:"
docker logs bm1_librechat --tail 10 | grep -E "(error|success|model)"

echo ""
echo "🎯 SUMMARY"
echo "=========="
echo "If you still see ERROR logs instead of DEBUG logs, the file wasn't updated properly."
echo "If you see 422 errors, the old code is still running."
echo "If LibreChat works without errors, the fix is successful!"
