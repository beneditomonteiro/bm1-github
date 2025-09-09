#!/bin/bash
echo "=== Tracing Title Generation Request ==="

# Monitor all services simultaneously
{
  echo "=== LIBRECHAT LOGS ===" 
  docker logs bm1_librechat --tail 50
  echo -e "\n=== GATEWAY LOGS ==="
  docker logs bm1_gateway --tail 50  
  echo -e "\n=== LLM LOGS ==="
  docker logs bm1_llm --tail 50
} > title_trace_$(date +%s).log

echo "Trace saved to title_trace_$(date +%s).log"
