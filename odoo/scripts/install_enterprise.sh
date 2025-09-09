#!/bin/bash
set -e

echo "=== BM1 AI Assistant Enterprise Module Installation ==="
echo "This will install Enterprise modules on top of your Community installation"
echo ""

# Check if Community is running
if ! curl -s http://localhost:8018/web/health > /dev/null 2>&1; then
    echo "ERROR: Community Odoo is not running. Please start your BM1 AI Assistant first."
    echo "Run: docker compose up -d odoo"
    exit 1
fi

echo "Community installation detected. Proceeding with Enterprise installation..."

# Run Enterprise installation inside the container
docker compose exec odoo python3 /usr/local/bin/install_enterprise_modules.py

echo ""
echo "=== Enterprise Installation Complete ==="
echo "Your BM1 AI Assistant now has full Enterprise capabilities!"
echo "Access your enhanced system at: http://localhost:8018"
