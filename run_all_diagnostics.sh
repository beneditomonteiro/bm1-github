#!/bin/bash
# FILE: run_all_diagnostics.sh
# PURPOSE: Run all BM1 AI CC diagnostic tests and generate comprehensive report
# USAGE: chmod +x run_all_diagnostics.sh && ./run_all_diagnostics.sh

echo "🚀 BM1 AI CodeCopilot - Complete Diagnostic Suite"
echo "================================================="
echo ""

# Create diagnostic scripts directory
mkdir -p diagnostic_scripts

# Check if diagnostic scripts exist
if [ ! -f "diagnostic_scripts/test_bm1_aicc_connection.sh" ]; then
    echo "❌ Diagnostic scripts not found!"
    echo "Please save the diagnostic scripts to diagnostic_scripts/ directory:"
    echo "  - test_bm1_aicc_connection.sh"
    echo "  - test_gpu_memory_resources.sh"
    echo ""
    echo "Or run scripts individually if already created."
    exit 1
fi

# Make scripts executable
chmod +x diagnostic_scripts/*.sh

echo "📋 Running BM1 AI CodeCopilot System Connection Diagnostic..."
echo "==========================================================="
./diagnostic_scripts/test_bm1_aicc_connection.sh

echo ""
echo "📋 Running GPU/Memory Resource Diagnostic..."  
echo "==========================================="
./diagnostic_scripts/test_gpu_memory_resources.sh

echo ""
echo "📊 Generating Combined Summary Report..."
echo "======================================="

# Create combined summary
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
SUMMARY_FILE="diagnostic_reports/COMPLETE_DIAGNOSTIC_SUMMARY_${TIMESTAMP}.txt"

cat > "$SUMMARY_FILE" << EOF
BM1 AI CodeCopilot - Complete Diagnostic Summary
================================================
Generated: $(date)
Issue: Second LibreChat message fails after first succeeds
Testing: Complete BM1 AI CodeCopilot system connection paths

QUICK STATUS CHECK:
==================
EOF

# Add quick status
echo "Docker Services Status:" >> "$SUMMARY_FILE"
docker ps --format "table {{.Names}}\t{{.Status}}" --filter "name=bm1_" >> "$SUMMARY_FILE"

echo "" >> "$SUMMARY_FILE"
echo "Recent Error Patterns:" >> "$SUMMARY_FILE"
echo "=====================" >> "$SUMMARY_FILE"

# Check for key errors
echo "LLM Service Errors:" >> "$SUMMARY_FILE"
docker logs bm1_llm 2>&1 | grep -i "error\|failed\|timeout" | tail -5 >> "$SUMMARY_FILE"

echo "" >> "$SUMMARY_FILE"
echo "LibreChat Errors:" >> "$SUMMARY_FILE"
docker logs bm1_librechat 2>&1 | grep -i "error\|failed\|timeout" | tail -5 >> "$SUMMARY_FILE"

echo "" >> "$SUMMARY_FILE"
echo "DETAILED REPORTS:" >> "$SUMMARY_FILE"
echo "=================" >> "$SUMMARY_FILE"
echo "📄 BM1 AI CC System Connection: $(ls diagnostic_reports/bm1_aicc_connection_* | tail -1)" >> "$SUMMARY_FILE"
echo "📄 GPU/Memory Diagnostic: $(ls diagnostic_reports/gpu_memory_diagnostic_* | tail -1)" >> "$SUMMARY_FILE"

cat << EOF >> "$SUMMARY_FILE"

COMMON ISSUE PATTERNS & FIXES:
===============================
1. GPU Memory Exhaustion:
   - Symptom: First message works, second fails/times out
   - Fix: docker-compose restart llm
   
2. Title Generation Timeout:  
   - Symptom: LibreChat "Title generation timeout" in logs
   - Fix: Set titleConvo: false in librechat.yaml
   
3. Context Size Overflow:
   - Symptom: Token/context limit errors in LLM logs  
   - Fix: Reduce conversation history or increase context size
   
4. Network Connectivity:
   - Symptom: Connection refused errors
   - Fix: Check Docker network and service health

NEXT STEPS:
===========
1. Review detailed reports above
2. Identify specific error patterns
3. Apply recommended fixes
4. Re-run diagnostics to verify fix
5. Contact support with report files if issues persist

EOF

echo "✅ Complete diagnostic finished!"
echo ""
echo "📄 SUMMARY REPORT: $SUMMARY_FILE"
echo "📄 To view summary: cat $SUMMARY_FILE"
echo ""
echo "📁 All diagnostic files saved in: diagnostic_reports/"
echo "📁 To list all reports: ls -la diagnostic_reports/"
echo ""
echo "🔧 QUICK FIXES TO TRY:"
echo "1. Restart LLM service: docker-compose restart llm"  
echo "2. Disable title generation: Edit librechat.yaml, set titleConvo: false"
echo "3. Check the summary report for specific error patterns"
