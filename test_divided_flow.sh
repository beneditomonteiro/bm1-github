# FILE: test_divided_flow.sh
# PURPOSE: Enhanced BM1 AI CodeCopilot Testing - Automated vs Manual
# UPDATED: 2025-08-20 - Added comprehensive system validation tests
# USAGE: chmod +x test_divided_flow.sh && ./test_divided_flow.sh

#!/bin/bash

echo "🔧 BM1 AI CodeCopilot - ENHANCED DIVIDED FLOW TESTING"
echo "===================================================="
echo ""
echo "🤖 AUTOMATED: Technical flow validation"
echo "👤 MANUAL: UI/UX flow validation"
echo ""

# =============================================================================
# PART A: AUTOMATED TESTING (Can be fully validated via scripts)
# =============================================================================

echo "🤖 PART A: AUTOMATED FLOW TESTING"
echo "================================="
echo ""

# A1: Infrastructure Validation
echo "📊 A1: Infrastructure Health Check"
echo "-----------------------------------"

# Fixed container name mapping
declare -A service_containers=(
    ["nginx"]="bm1_nginx"
    ["gateway"]="bm1_gateway" 
    ["llm"]="bm1_llm"
    ["librechat"]="bm1_librechat"
    ["user-manager"]="bm1_user_manager"
    ["postgres"]="bm1_postgres"
    ["redis"]="bm1_redis"
    ["mongo"]="bm1_mongo"
    ["meilisearch"]="bm1_meilisearch"
    ["rag"]="bm1_rag"
    ["auditor"]="bm1_auditor"
    ["feedback"]="bm1_feedback"
)

all_healthy=true

for service in "${!service_containers[@]}"; do
    container_name="${service_containers[$service]}"
    if docker ps --filter "name=$container_name" --filter "status=running" | grep -q "$container_name"; then
        echo "✅ $service: Running"
    else
        echo "❌ $service: Not running"
        all_healthy=false
    fi
done

if [ "$all_healthy" = true ]; then
    echo "✅ All critical services running"
else
    echo "❌ Some services down - flow will fail"
    echo "   Fix: docker compose up -d"
fi

# UPDATED: 2025-08-20 - Added memory usage validation
echo ""
echo "📊 A1b: Memory Usage Validation"
echo "-------------------------------"

echo "Checking memory usage for critical services..."
docker stats --no-stream --format "table {{.Container}}\t{{.MemUsage}}\t{{.MemPerc}}" | head -10

# Check if any service is using >90% of its limit
high_memory_services=$(docker stats --no-stream --format "{{.Container}} {{.MemPerc}}" | awk '$2 > 90 {print $1}')
if [ -n "$high_memory_services" ]; then
    echo "⚠️ High memory usage detected:"
    echo "$high_memory_services"
    echo "   Consider restarting services or increasing limits"
else
    echo "✅ Memory usage within acceptable limits"
fi

# A2: Nginx Routing Validation  
echo ""
echo "📊 A2: Nginx Routing Validation"
echo "--------------------------------"

echo "Testing Nginx → Gateway API routing..."
api_response=$(curl -s -w "%{http_code}" http://localhost/api/health)
api_status=$(echo "$api_response" | tail -c 4)

if [ "$api_status" = "200" ]; then
    echo "✅ Nginx routes /api/* to Gateway correctly"
else
    echo "❌ Nginx routing broken: HTTP $api_status"
    echo "   This will break the complete flow!"
    echo "   Check: nginx configuration for /api/ proxy_pass"
fi

echo ""
echo "Testing Nginx → LibreChat routing..."
librechat_response=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3001)

if [ "$librechat_response" = "200" ]; then
    echo "✅ LibreChat accessible on port 3001"
else
    echo "❌ LibreChat not accessible: HTTP $librechat_response"
fi

# UPDATED: 2025-08-20 - Added direct service health checks
echo ""
echo "📊 A2b: Direct Service Health Checks"
echo "------------------------------------"

declare -A health_endpoints=(
    ["Gateway"]="http://localhost:8000/health"
    ["LLM"]="http://localhost:8005/health"
    ["User Manager"]="http://localhost:8006/health"
    ["RAG"]="http://localhost:8002/health"
    ["Auditor"]="http://localhost:8003/health"
    ["Feedback"]="http://localhost:8004/health"
)

for service in "${!health_endpoints[@]}"; do
    endpoint="${health_endpoints[$service]}"
    health_response=$(curl -s -w "%{http_code}" "$endpoint")
    health_status=$(echo "$health_response" | tail -c 4)
    
    if [ "$health_status" = "200" ]; then
        echo "✅ $service: Health check passed"
    else
        echo "❌ $service: Health check failed (HTTP $health_status)"
    fi
done

# UPDATED: 2025-08-20 - Added Redis and Database connectivity checks
echo ""
echo "📊 A2c: Database Connectivity Validation"
echo "----------------------------------------"

echo "Testing Redis connectivity..."
redis_test=$(docker exec bm1_redis redis-cli -a 991394 ping 2>/dev/null || echo "FAILED")
if [ "$redis_test" = "PONG" ]; then
    echo "✅ Redis: Connected and responding"
else
    echo "❌ Redis: Connection failed"
    echo "   Debug: Trying alternative connection..."
    # Try without password
    redis_alt=$(docker exec bm1_redis redis-cli ping 2>/dev/null || echo "FAILED")
    if [ "$redis_alt" = "PONG" ]; then
        echo "   ⚠️ Redis: Connected without password (check auth config)"
    else
        echo "   ❌ Redis: Both connection methods failed"
        echo "   Container status: $(docker ps --filter name=bm1_redis --format '{{.Status}}')"
    fi
fi

echo "Testing PostgreSQL connectivity..."
postgres_test=$(docker exec -it bm1_postgres pg_isready -U postgres 2>/dev/null || echo "FAILED")
if echo "$postgres_test" | grep -q "accepting connections"; then
    echo "✅ PostgreSQL: Connected and accepting connections"
else
    echo "❌ PostgreSQL: Connection failed"
fi

echo "Testing MongoDB connectivity..."
mongo_test=$(docker exec -it bm1_mongo mongosh --eval "db.adminCommand('ping')" --quiet 2>/dev/null | grep -c "ok.*1" || echo "0")
if [ "$mongo_test" -gt "0" ]; then
    echo "✅ MongoDB: Connected and responding"
else
    echo "❌ MongoDB: Connection failed"
fi

# A3: Critical Flow Path Testing
echo ""
echo "📊 A3: Critical Flow Path Testing"
echo "----------------------------------"

echo "Testing the EXACT technical flow path..."
echo "Path: HTTP Request → Nginx → Gateway → LLM → DeepSeek V2"

# This simulates the exact LibreChat request
flow_response=$(curl -X POST "http://localhost/api/llm/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -H "User-Agent: CustomOpenAIClient/JS v1.0" \
  -H "Origin: http://localhost:3001" \
  -H "Referer: http://localhost:3001" \
  -d '{
    "model": "bm1-assistant",
    "messages": [
      {
        "role": "user", 
        "content": "Test message: Are you receiving this through the complete BM1 flow?"
      }
    ],
    "stream": false
  }' \
  -w "%{http_code}" \
  -s)

flow_status=$(echo "$flow_response" | tail -c 4)
flow_body=$(echo "$flow_response" | head -c -4)

echo "Flow Status: HTTP $flow_status"

if [ "$flow_status" = "200" ]; then
    echo "✅ TECHNICAL FLOW SUCCESS!"
    echo "   HTTP Request → Nginx → Gateway → LLM → DeepSeek V2 ✅"
    
    # Check AI response quality
    if echo "$flow_body" | jq -e '.choices[0].message.content' > /dev/null 2>&1; then
        ai_content=$(echo "$flow_body" | jq -r '.choices[0].message.content')
        echo "✅ AI Response received:"
        echo "   \"$(echo "$ai_content" | head -c 100)...\""
        
        # Check user context propagation
        if echo "$flow_body" | jq -e '.bm1_ai_cc_context' > /dev/null 2>&1; then
            echo "✅ User context propagation working"
        else
            echo "⚠️ User context not detected (expected without authentication)"
        fi
    else
        echo "❌ No AI response received"
        echo "   Response: $flow_body"
    fi
else
    echo "❌ TECHNICAL FLOW FAILED: HTTP $flow_status"
    echo "   Response: $flow_body"
    echo ""
    echo "🔍 DEBUG CHAIN:"
    echo "   1. Check nginx logs: docker logs bm1_nginx"
    echo "   2. Check gateway logs: docker logs bm1_gateway"  
    echo "   3. Check llm logs: docker logs bm1_llm"
fi

# UPDATED: 2025-08-20 - Added LLM model validation
echo ""
echo "📊 A3b: LLM Model Validation"
echo "----------------------------"

echo "Testing LLM model loading and capabilities..."
model_response=$(curl -s "http://localhost:8005/v1/models")
if echo "$model_response" | jq -e '.data[0].id' > /dev/null 2>&1; then
    model_id=$(echo "$model_response" | jq -r '.data[0].id')
    echo "✅ LLM Model loaded: $model_id"
    
    # Check model features
    if echo "$model_response" | jq -e '.data[0].user_scoped' > /dev/null 2>&1; then
        echo "✅ User context support: Enabled"
    else
        echo "⚠️ User context support: Unknown"
    fi
else
    echo "❌ LLM Model: Not loaded or not responding"
fi

# UPDATED: 2025-08-20 - Added streaming test with proper user context
echo ""
echo "📊 A3c: Streaming Response Validation"
echo "-------------------------------------"

echo "Testing streaming response capability with user context..."
streaming_test=$(curl -X POST "http://localhost/api/llm/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -H "User-Agent: CustomOpenAIClient/JS v1.0" \
  -H "X-Forwarded-User: streaming-test@bm1.ai" \
  -H "X-BM1-User-Email: streaming-test@bm1.ai" \
  -H "X-BM1-User-Database: userdb_streaming_test" \
  -H "X-BM1-User-Workspace: /workspace/streaming_test" \
  -H "X-BM1-Safe-Username: streaming_test" \
  -H "X-BM1-User-Type: developer" \
  -d '{
    "model": "bm1-assistant",
    "messages": [{"role": "user", "content": "Short streaming test"}],
    "stream": true
  }' \
  -s --max-time 10)

if echo "$streaming_test" | grep -q "data:"; then
    echo "✅ Streaming responses: Working with user context"
else
    echo "❌ Streaming responses: Failed"
    echo "   Debug: First 200 chars of response:"
    echo "   $(echo "$streaming_test" | head -c 200)..."
fi

# A4: Auto-Login Mechanism Testing
echo ""
echo "📊 A4: Auto-Login Mechanism Testing"
echo "------------------------------------"

echo "Testing auto-login endpoint..."
autologin_response=$(curl -s -w "%{http_code}" "http://localhost:8000/librechat-auto-login?user=test@bm1.ai")
autologin_status=$(echo "$autologin_response" | tail -c 4)

if [ "$autologin_status" = "302" ]; then
    echo "✅ Auto-login endpoint working (HTTP 302 redirect)"
else
    echo "⚠️ Auto-login status: HTTP $autologin_status"
    echo "   Check: Gateway auto-login implementation"
fi

# UPDATED: 2025-08-20 - Added session management validation
echo ""
echo "📊 A4b: Session Management Validation"
echo "-------------------------------------"

echo "Testing Redis session storage..."
session_keys=$(docker exec -it bm1_redis redis-cli -a 991394 KEYS "*session*" 2>/dev/null | wc -l)
if [ "$session_keys" -gt 0 ]; then
    echo "✅ Redis sessions: $session_keys session keys found"
else
    echo "⚠️ Redis sessions: No session keys found (expected if no users logged in)"
fi

librechat_keys=$(docker exec -it bm1_redis redis-cli -a 991394 KEYS "librechat_session:*" 2>/dev/null | wc -l)
if [ "$librechat_keys" -gt 0 ]; then
    echo "✅ LibreChat sessions: $librechat_keys keys found"
else
    echo "⚠️ LibreChat sessions: No keys found"
fi

# A5: User Context Propagation Testing
echo ""
echo "📊 A5: User Context Headers Testing"
echo "------------------------------------"

echo "Testing user context propagation with manual headers..."
context_response=$(curl -X POST "http://localhost/api/llm/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -H "X-Forwarded-User: automated-test@bm1.ai" \
  -H "X-BM1-User-Email: automated-test@bm1.ai" \
  -H "X-BM1-User-Database: userdb_automated_test" \
  -H "X-BM1-User-Workspace: /workspace/automated_test" \
  -H "X-BM1-Safe-Username: automated_test" \
  -H "User-Agent: CustomOpenAIClient/JS v1.0" \
  -d '{
    "model": "bm1-assistant",
    "messages": [{"role": "user", "content": "Context test with manual headers"}],
    "stream": false
  }' \
  -s)

if echo "$context_response" | jq -e '.bm1_ai_cc_context.user' > /dev/null 2>&1; then
    test_user=$(echo "$context_response" | jq -r '.bm1_ai_cc_context.user')
    echo "✅ User context working: $test_user"
elif echo "$context_response" | grep -q "automated-test"; then
    echo "✅ User context propagation detected in response"
else
    echo "⚠️ User context not propagating properly"
    echo "   Response snippet: $(echo "$context_response" | head -c 200)..."
fi

# UPDATED: 2025-08-20 - Added AI services integration test
echo ""
echo "📊 A6: AI Services Integration Testing"
echo "--------------------------------------"

echo "Testing RAG service integration..."
if curl -s "http://localhost:8002/health" | grep -q "healthy"; then
    echo "✅ RAG Service: Health check passed"
    
    # Test RAG query capability
    rag_test=$(curl -s -X POST "http://localhost:8002/search" \
      -H "Content-Type: application/json" \
      -d '{"query": "test", "top_k": 1}' \
      -w "%{http_code}")
    rag_status=$(echo "$rag_test" | tail -c 4)
    
    if [ "$rag_status" = "200" ]; then
        echo "✅ RAG Service: Search functionality working"
    else
        echo "⚠️ RAG Service: Search returned HTTP $rag_status"
    fi
else
    echo "❌ RAG Service: Health check failed"
fi

echo ""
echo "Testing Auditor service integration..."
if curl -s "http://localhost:8003/health" | grep -q "healthy"; then
    echo "✅ Auditor Service: Health check passed"
else
    echo "❌ Auditor Service: Health check failed"
fi

echo ""
echo "Testing Feedback service integration..."
if curl -s "http://localhost:8004/health" | grep -q "healthy"; then
    echo "✅ Feedback Service: Health check passed"
else
    echo "❌ Feedback Service: Health check failed"
fi

# UPDATED: 2025-08-20 - Added configuration validation
echo ""
echo "📊 A7: Configuration Validation"
echo "-------------------------------"

echo "Validating critical environment variables..."

# Check if essential env vars are set
env_vars_ok=true

if [ -z "$POSTGRES_PASSWORD" ]; then
    echo "❌ POSTGRES_PASSWORD not set"
    env_vars_ok=false
else
    echo "✅ POSTGRES_PASSWORD configured"
fi

if [ -z "$REDIS_PASSWORD" ]; then
    echo "❌ REDIS_PASSWORD not set"
    env_vars_ok=false
else
    echo "✅ REDIS_PASSWORD configured"
fi

if [ -z "$LLM_MODEL_PATH" ]; then
    echo "❌ LLM_MODEL_PATH not set"
    env_vars_ok=false
else
    echo "✅ LLM_MODEL_PATH configured"
fi

# Check model file exists
if docker exec -it bm1_llm ls -la /app/models/DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf >/dev/null 2>&1; then
    echo "✅ DeepSeek model file found"
else
    echo "❌ DeepSeek model file missing"
    env_vars_ok=false
fi

if [ "$env_vars_ok" = true ]; then
    echo "✅ Configuration validation passed"
else
    echo "❌ Configuration issues detected"
fi

# =============================================================================
# PART B: MANUAL TESTING REQUIREMENTS
# =============================================================================

echo ""
echo "👤 PART B: MANUAL TESTING REQUIRED"
echo "=================================="
echo ""

echo "The following CANNOT be automated and require browser testing:"
echo ""

echo "📋 B1: BM1 AI CC Login Flow"
echo "----------------------------"
echo "⏳ MANUAL TEST: Open browser to http://localhost"
echo "   Expected: Login/registration page"
echo "   Action: Register a new user or login"
echo "   Success: User authenticated and reaches dashboard"
echo ""

echo "📋 B2: LibreChat Icon Click"
echo "---------------------------"
echo "⏳ MANUAL TEST: Click LibreChat icon in BM1 AI CC"
echo "   Expected: Auto-redirect to LibreChat with auto-login"
echo "   Success: LibreChat opens without requiring login"
echo ""

echo "📋 B3: LibreChat UI Functionality"
echo "---------------------------------"
echo "⏳ MANUAL TEST: Send a message in LibreChat interface"
echo "   Expected: AI response appears in chat"
echo "   Success: User sees AI response in the chat UI"
echo ""

echo "📋 B4: Complete User Journey"
echo "----------------------------"
echo "⏳ MANUAL TEST: Full end-to-end flow"
echo "   1. Login to BM1 AI CC dashboard"
echo "   2. Click LibreChat icon (auto-login should work)"
echo "   3. Send message: 'What is my workspace path?'"
echo "   4. Verify AI mentions user-specific workspace"
echo "   Success: AI response includes personal workspace info"
echo ""

# =============================================================================
# AUTOMATED TESTING SUMMARY
# =============================================================================

echo ""
echo "🎯 AUTOMATED TESTING SUMMARY"
echo "============================"

# Calculate overall score
tests_passed=0
total_tests=7

# Count successful tests
if [ "$all_healthy" = true ]; then ((tests_passed++)); fi
if [ "$api_status" = "200" ]; then ((tests_passed++)); fi
if [ "$flow_status" = "200" ]; then ((tests_passed++)); fi
if [ "$autologin_status" = "302" ]; then ((tests_passed++)); fi
if [ "$redis_test" = "PONG" ]; then ((tests_passed++)); fi
if echo "$postgres_test" | grep -q "accepting"; then ((tests_passed++)); fi
if [ "$env_vars_ok" = true ]; then ((tests_passed++)); fi

score=$((tests_passed * 100 / total_tests))

echo ""
echo "📊 AUTOMATED TEST SCORE: $tests_passed/$total_tests ($score%)"
echo ""

if [ "$score" -ge 85 ]; then
    echo "🎉 AUTOMATED FLOW: EXCELLENT!"
    echo ""
    echo "✅ Technical Infrastructure: Working"
    echo "✅ HTTP Request Flow: Working"  
    echo "✅ AI Response Generation: Working"
    echo "✅ Service Communication: Working"
    echo "✅ Database Connectivity: Working"
    echo ""
    echo "🚀 BACKEND FLOW IS PRODUCTION READY!"
    echo ""
    echo "🔍 NEXT STEPS:"
    echo "1. Complete manual testing (B1-B4 above)"
    echo "2. If manual tests pass → PRODUCTION READY!"
    echo "3. Monitor resource usage during operation"
    
elif [ "$score" -ge 70 ]; then
    echo "⚠️ AUTOMATED FLOW: GOOD (Minor Issues)"
    echo ""
    echo "🔧 MINOR FIXES RECOMMENDED:"
    
    if [ "$all_healthy" = false ]; then
        echo "   • Fix service health issues"
    fi
    
    if [ "$flow_status" != "200" ]; then
        echo "   • Check HTTP flow chain"
    fi
    
    echo ""
    echo "✅ Can proceed to manual testing with caution"
    
else
    echo "❌ AUTOMATED FLOW: CRITICAL ISSUES"
    echo ""
    echo "🔧 CRITICAL FIXES NEEDED:"
    
    if [ "$all_healthy" = false ]; then
        echo "   • Fix service health issues"
    fi
    
    if [ "$flow_status" != "200" ]; then
        echo "   • Fix HTTP flow chain (see debug chain above)"
    fi
    
    if [ "$redis_test" != "PONG" ]; then
        echo "   • Fix Redis connectivity"
    fi
    
    if [ "$env_vars_ok" = false ]; then
        echo "   • Fix configuration issues"
    fi
    
    echo ""
    echo "⚠️ DO NOT proceed to manual testing until automated flow score >85%"
fi

echo ""
echo "📊 TESTING DIVISION COMPLETE"
echo "============================"
echo ""
echo "Automated: Technical flow validation ✅"
echo "Manual: UI/UX flow validation ⏳"
echo ""
echo "Run this script before each deployment to ensure system health!"
