# LibreChat → LLM Connection Debugging Guide
# Run these commands to identify the exact failure point

echo "🔍 BM1 AI CC - LibreChat Connection Diagnostic"
echo "============================================="

echo "1️⃣ Testing LLM Service Direct Connection..."
curl -s -X GET http://localhost:8001/health | jq . || echo "❌ LLM service not reachable on port 8001"

echo "2️⃣ Testing LLM Service from inside LibreChat container..."
docker exec bm1_librechat curl -s http://llm:8001/health || echo "❌ LLM not reachable from LibreChat"

echo "3️⃣ Testing Gateway LLM Proxy..."
curl -s -X GET http://localhost:8000/llm/v1/models | jq . || echo "❌ Gateway LLM proxy not working"

echo "4️⃣ Testing LibreChat Models Endpoint..."
curl -s -X GET http://localhost:3001/api/models | jq . || echo "❌ LibreChat models endpoint failed"

echo "5️⃣ Checking Docker Network Connectivity..."
docker exec bm1_librechat ping -c 2 llm || echo "❌ Network connectivity issue"

echo "6️⃣ Checking LLM Service Logs..."
echo "Recent LLM service logs:"
docker logs bm1_llm --tail 10

echo "7️⃣ Checking LibreChat Logs..."
echo "Recent LibreChat logs:"
docker logs bm1_librechat --tail 10

echo "8️⃣ Testing Simple Chat Completion..."
curl -s -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "bm1-assistant",
    "messages": [{"role": "user", "content": "test"}],
    "stream": false,
    "max_tokens": 10
  }' | jq . || echo "❌ Direct LLM chat completion failed"

echo "✅ Diagnostic complete. Check the output above for issues."
