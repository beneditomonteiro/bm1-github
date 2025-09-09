#!/bin/bash
echo "🏥 Checking service health..."

# Check each service
for service in postgres llm rag auditor gateway feedback librechat odoo nginx; do
    echo -n "$service: "
    if docker compose ps | grep -q "bm1_$service.*Up"; then
        echo "✅ Running"
    else
        echo "❌ Not running"
    fi
done

# Check endpoints
echo -e "\n🌐 Checking endpoints..."
curl -s http://localhost/api/health | jq . || echo "API Gateway not responding"
