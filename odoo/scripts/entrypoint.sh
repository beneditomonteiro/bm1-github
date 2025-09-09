#!/bin/bash
set -e

# Wait for PostgreSQL to be ready
echo "Waiting for PostgreSQL to be ready..."
until pg_isready -h ${HOST:-postgres} -U ${USER:-postgres} -d postgres; do
    echo "PostgreSQL is not ready yet. Waiting..."
    sleep 2
done

echo "PostgreSQL is ready!"

# Install core modules if needed
echo "Checking and installing core modules..."
python3 /usr/local/bin/install_modules.py


# Install Enterprise modules automatically after Community installation
echo "Checking and installing Enterprise modules..."
python3 /usr/local/bin/install_enterprise_modules.py

# Start Odoo normally
echo "Starting Odoo..."
exec "$@"
EOF

# Make executable
chmod +x entrypoint.sh