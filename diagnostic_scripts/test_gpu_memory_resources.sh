#!/bin/bash
# FILE: test_gpu_memory_resources.sh
# PURPOSE: GPU Memory & Resource Diagnostic for "Second Message Fails" Issue
# USAGE: chmod +x test_gpu_memory_resources.sh && ./test_gpu_memory_resources.sh

# Create output directory
mkdir -p diagnostic_reports
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
REPORT_FILE="diagnostic_reports/gpu_memory_diagnostic_${TIMESTAMP}.log"

# Function to log with timestamp
log_test() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$REPORT_FILE"
}

# Function to run test and capture output
run_test() {
    local test_name="$1"
    local test_command="$2"
    
    log_test "🔍 $test_name"
    log_test "Command: $test_command"
    
    if output=$(eval "$test_command" 2>&1); then
        log_test "✅ RESULT: $output"
    else
        log_test "❌ FAILED: $output"
    fi
    
    log_test "----------------------------------------"
}

# Start diagnostic
log_test "🔍 BM1 AI CC - GPU Memory & Resource Diagnostic"
log_test "============================================="
log_test "Purpose: Diagnose 'Second Message Fails' Issue"
log_test "Report saved to: $REPORT_FILE"
log_test ""

# Test 1: Overall System Resources
log_test "💻 SYSTEM RESOURCE CHECK"
log_test "========================"

run_test "System Memory Usage" \
    "free -h"

run_test "CPU Usage" \
    "top -bn1 | grep 'Cpu(s)'"

run_test "Disk Usage" \
    "df -h | grep -E '/$|/var|/tmp'"

# Test 2: GPU Information
log_test "🎮 GPU INFORMATION CHECK"
log_test "========================"

run_test "Intel GPU Information (if available)" \
    "intel_gpu_top -l 1 2>/dev/null || echo 'Intel GPU tools not available'"

run_test "GPU Memory via lshw" \
    "lshw -C display 2>/dev/null | grep -A 5 -B 5 'Iris Xe' || echo 'lshw not available or no Intel Iris Xe found'"

run_test "GPU Devices" \
    "ls -la /dev/dri/ 2>/dev/null || echo 'No GPU devices found in /dev/dri/'"

# Test 3: Docker Container Resources
log_test "🐳 DOCKER CONTAINER RESOURCES"
log_test "============================="

run_test "Docker Container Stats (1 sample)" \
    "docker stats --no-stream --format 'table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}'"

run_test "LLM Container Detailed Stats" \
    "docker exec bm1_llm ps aux | head -10 2>/dev/null || echo 'Cannot access LLM container processes'"

run_test "LLM Container Memory Info" \
    "docker exec bm1_llm cat /proc/meminfo | grep -E 'MemTotal|MemFree|MemAvailable' 2>/dev/null || echo 'Cannot access LLM container memory info'"

# Test 4: LLM Service Health and State
log_test "🤖 LLM SERVICE STATE CHECK"
log_test "==========================="

run_test "LLM Service Health Endpoint" \
    "curl -s -m 5 http://localhost:8001/health | jq . 2>/dev/null || curl -s -m 5 http://localhost:8001/health"

run_test "LLM Service Model Status" \
    "curl -s -m 5 http://localhost:8001/v1/models | jq . 2>/dev/null || curl -s -m 5 http://localhost:8001/v1/models"

# Test 5: Memory and GPU Error Patterns in Logs
log_test "📋 ERROR PATTERN ANALYSIS"
log_test "========================="

log_test "🔍 Checking LLM Logs for Memory Issues"
docker logs bm1_llm 2>&1 | grep -i "memory\|gpu\|vram\|oom\|allocation\|cuda" | tail -10 | tee -a "$REPORT_FILE"

log_test "🔍 Checking LLM Logs for Context Issues"
docker logs bm1_llm 2>&1 | grep -i "context\|token\|size\|limit\|exceed" | tail -10 | tee -a "$REPORT_FILE"

log_test "🔍 Checking LLM Logs for Model State Issues"
docker logs bm1_llm 2>&1 | grep -i "model\|load\|failed\|state\|error" | tail -10 | tee -a "$REPORT_FILE"

# Test 6: Interactive Message Test Simulation
log_test "💬 MESSAGE SEQUENCE SIMULATION"
log_test "==============================="

# Simulate the exact issue: first message works, second fails
log_test "🎯 Simulating 'First Message Works, Second Fails' Issue"

# First message test
log_test "📤 Sending First Test Message..."
first_msg_payload='{
    "model": "bm1-assistant",
    "messages": [{"role": "user", "content": "hello"}],
    "stream": false,
    "max_tokens": 50
}'

first_result=$(curl -s -m 30 -X POST http://localhost:8001/v1/chat/completions \
    -H "Content-Type: application/json" \
    -d "$first_msg_payload" 2>&1)

if echo "$first_result" | grep -q "choices"; then
    log_test "✅ First message: SUCCESS"
    log_test "Response preview: $(echo "$first_result" | jq -r '.choices[0].message.content' 2>/dev/null | head -c 100)..."
    
    # Wait a moment, then try second message
    log_test "⏳ Waiting 3 seconds before second message..."
    sleep 3
    
    # Second message test  
    log_test "📤 Sending Second Test Message..."
    second_msg_payload='{
        "model": "bm1-assistant",
        "messages": [
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "Hello! How can I help you today?"},
            {"role": "user", "content": "who trained you?"}
        ],
        "stream": false,
        "max_tokens": 50
    }'
    
    second_result=$(curl -s -m 30 -X POST http://localhost:8001/v1/chat/completions \
        -H "Content-Type: application/json" \
        -d "$second_msg_payload" 2>&1)
    
    if echo "$second_result" | grep -q "choices"; then
        log_test "✅ Second message: SUCCESS"
        log_test "Response preview: $(echo "$second_result" | jq -r '.choices[0].message.content' 2>/dev/null | head -c 100)..."
        log_test "🎉 ISSUE NOT REPRODUCED - Both messages worked!"
    else
        log_test "❌ Second message: FAILED"
        log_test "Error: $second_result"
        log_test "🎯 ISSUE REPRODUCED - Second message fails!"
    fi
    
else
    log_test "❌ First message: FAILED"
    log_test "Error: $first_result"
    log_test "🚨 Basic LLM communication is broken!"
fi

# Test 7: Resource Usage After Messages
log_test "📊 RESOURCE USAGE AFTER MESSAGE TESTS"
log_test "======================================"

run_test "Docker Stats After Message Tests" \
    "docker stats --no-stream bm1_llm --format 'table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}'"

run_test "LLM Container Processes After Tests" \
    "docker exec bm1_llm ps aux | grep -E 'python|llama|PID' 2>/dev/null || echo 'Cannot access process list'"

# Test 8: LibreChat Title Generation Issue
log_test "🏷️ LIBRECHAT TITLE GENERATION CHECK"
log_test "==================================="

log_test "🔍 Checking LibreChat logs for title generation issues"
docker logs bm1_librechat 2>&1 | grep -i "title\|timeout\|abort" | tail -10 | tee -a "$REPORT_FILE"

# Generate Summary and Recommendations
log_test ""
log_test "📋 DIAGNOSTIC SUMMARY & RECOMMENDATIONS"
log_test "======================================="

# Check for common patterns
if docker logs bm1_llm 2>&1 | grep -qi "memory"; then
    log_test "⚠️  MEMORY ISSUE DETECTED: Check LLM container memory allocation"
fi

if docker logs bm1_llm 2>&1 | grep -qi "gpu\|vram"; then
    log_test "⚠️  GPU ISSUE DETECTED: Check GPU memory management"
fi

if docker logs bm1_librechat 2>&1 | grep -qi "timeout"; then
    log_test "⚠️  TIMEOUT ISSUE DETECTED: Consider disabling title generation"
fi

log_test ""
log_test "🔧 RECOMMENDED FIXES (try in order):"
log_test "1. If GPU memory issues: docker-compose restart llm"
log_test "2. If title timeouts: Set titleConvo: false in librechat.yaml"
log_test "3. If general memory issues: Reduce model GPU layers"
log_test "4. If persistent issues: Check model file integrity"
log_test ""
log_test "📄 Full report saved to: $REPORT_FILE"

echo ""
echo "🎯 GPU/RESOURCE DIAGNOSTIC COMPLETE!"
echo "📄 Full report saved to: $REPORT_FILE"
echo "📄 To view report: cat $REPORT_FILE"
echo "📄 To view summary: tail -20 $REPORT_FILE"
