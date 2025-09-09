#!/bin/bash
# Gateway Health Issue Diagnostic - The Real Problem
# ============================================================================

echo "🔍 Gateway Health Issue Diagnostic"
echo "=================================="

echo "Problem: Gateway is UNHEALTHY - causing LibreChat 404s"
echo ""

# ============================================================================
# 1. Gateway Health Check Details
# ============================================================================
echo "1. Gateway Health Check Analysis"
echo "==============================="

echo "Gateway container status:"
docker inspect bm1_gateway --format='{{.State.Health.Status}}'

echo ""
echo "Gateway health check logs:"
docker inspect bm1_gateway --format='{{range .State.Health.Log}}{{.Output}}{{end}}'

echo ""
echo "Gateway health check command:"
docker inspect bm1_gateway --format='{{.Config.Healthcheck.Test}}'

# ============================================================================
# 2. Gateway Service Startup Issues
# ============================================================================
echo ""
echo "2. Gateway Service Startup Analysis"
echo "==================================="

echo "Gateway application logs (startup):"
docker logs bm1_gateway --tail 50 | grep -E "(startup|error|exception|failed|unhealthy)"

echo ""
echo "Gateway process status inside container:"
docker exec bm1_gateway ps aux || echo "Cannot exec into container"

# ============================================================================
# 3. Gateway Port and Service Issues
# ============================================================================
echo ""
echo "3. Gateway Port and Service Analysis"
echo "==================================="

echo "Testing Gateway port 8000 inside container:"
docker exec bm1_gateway curl -f http://localhost:8000/health || echo "❌ Gateway not responding on port 8000"

echo ""
echo "Testing if Gateway app is actually running:"
docker exec bm1_gateway netstat -tlnp | grep 8000 || echo "❌ Nothing listening on port 8000"

# ============================================================================
# 4. Gateway Dependencies Issues
# ============================================================================
echo ""
echo "4. Gateway Dependencies Analysis"
echo "==============================="

echo "Can Gateway reach LLM service:"
docker exec bm1_gateway curl -f http://llm:8001/health || echo "❌ Gateway cannot reach LLM"

echo ""
echo "Can Gateway reach other services:"
docker exec bm1_gateway curl -f http://rag:8002/health || echo "❌ Gateway cannot reach RAG"
docker exec bm1_gateway curl -f http://auditor:8003/health || echo "❌ Gateway cannot reach Auditor"

# ============================================================================
# 5. SOLUTION RECOMMENDATIONS
# ============================================================================
echo ""
echo "🎯 SOLUTION RECOMMENDATIONS"
echo "=========================="
echo ""
echo "The Gateway health check is FAILING. Likely causes:"
echo "1. Gateway app crashed on startup"
echo "2. Gateway health check endpoint not working"
echo "3. Gateway dependencies not available"
echo "4. Gateway configuration issue"
echo ""
echo "To fix:"
echo "1. Check Gateway startup logs for errors"
echo "2. Verify Gateway main.py health endpoint"
echo "3. Restart Gateway service"
echo "4. Check Gateway dependencies are running"

# ============================================================================
# 6. Quick Fix Attempt
# ============================================================================
echo ""
echo "6. Quick Fix Attempt"
echo "==================="

echo "Restarting Gateway service..."
docker compose restart gateway

echo "Waiting for Gateway to start..."
sleep 15

echo "Testing Gateway health after restart:"
curl -f http://localhost:8000/health && echo "✅ Gateway health OK" || echo "❌ Gateway still unhealthy"
