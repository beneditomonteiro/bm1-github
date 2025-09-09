#!/bin/bash
echo "🚀 Deploying BM1 AI CodeCopilot..."

# Build images
docker compose build

# Start services
docker compose up -d

# Wait for services
echo "⏳ Waiting for services to start..."
sleep 30

# Check health
docker compose ps

echo "✅ Deployment complete!"
echo "Access dashboard at: http://localhost"
