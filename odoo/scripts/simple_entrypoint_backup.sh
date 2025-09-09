#!/bin/bash

# File: ./odoo/scripts/simple_entrypoint.sh
# Enhanced BM1 AI CodeCopilot Odoo with Auto-Config Creation

set -e

echo "🚀 BM1 AI CodeCopilot Odoo with User-Specific Auto-Config Creation"

# Function to generate user-specific odoo.conf
generate_user_config() {
    local username="$1"
    local db_name="$2"
    local config_path="$3"

    echo "🔧 Generating user config for: $username -> $config_path"

    # Ensure directory exists with proper permissions
    local config_dir=$(dirname "$config_path")
    if [[ ! -d "$config_dir" ]]; then
        mkdir -p "$config_dir"
        chmod 755 "$config_dir"
    fi

    # Extract database settings from environment or use defaults
    local db_host="${HOST:-postgres}"
    local db_port="${PORT:-5432}"

    echo "    -> DB Host: $db_host"
    echo "    -> DB Port: $db_port"
    echo "    -> DB Name: $db_name"
    echo "    -> DB User: userrole_$username"
    echo "    -> Log File: /workspace/$username/logs/odoo.log"
    echo "    -> Addons Path: CORE Odoo -> Community -> Enterprise -> User Custom"

    # Create user-specific odoo.conf with CORRECTED addons_path order
    cat > "$config_path" << EOF
[options]
# User-specific configuration for: $username
# Database: $db_name
# Generated: $(date)

# Database Configuration
db_host = $db_host
db_port = $db_port
db_user = userrole_$username
db_name = $db_name
db_password = userpass_$username

# ✅ ADD THIS LINE HERE:
init = False

# ✅ FIXED: Paths Configuration - CORE Odoo addons FIRST for icons/assets
addons_path = /mnt/extra-addons,/mnt/extra-addons/enterprise18_0617/addons,/workspace/$username/custom_addons,/workspace/$username/odoo_modules
data_dir = /var/lib/odoo
#data_dir = /workspace/$username/data
logfile = /workspace/$username/logs/odoo.log

# Security Configuration
admin_passwd = 991394
list_db = False
dbfilter = ^$db_name$

# Performance Configuration
workers = 2
limit_memory_hard = 1342177280
limit_memory_soft = 1073741824
limit_request = 8192
limit_time_cpu = 300
limit_time_real = 600

# Development Configuration
dev = reload,qweb,werkzeug,xml
log_level = info
log_handler = :INFO

# Web Configuration
xmlrpc_port = 8069
proxy_mode = True
x_frame_options = false

# Disable auto-updates for user instances
auto_reload = False
EOF

    # Set proper permissions
    chmod 644 "$config_path"
    echo "✅ User config created successfully: $config_path"
}

# Function to create user workspace structure
create_user_workspace() {
    local username="$1"
    local workspace_base="/workspace/$username"

    echo "🏗️ Creating workspace structure for: $username at $workspace_base"

    # Create necessary directories
    local directories=(
        "$workspace_base"
        "$workspace_base/database_config"
        "$workspace_base/custom_addons"
        "$workspace_base/odoo_modules"
        "$workspace_base/data"
        "$workspace_base/logs"
        "$workspace_base/backups"
        "$workspace_base/bm1_ai_projects"
    )

    for dir in "${directories[@]}"; do
        if [[ ! -d "$dir" ]]; then
            mkdir -p "$dir"
            echo "📁 Created: $dir"
        fi
    done

    # Use simpler chmod without hiding potential errors.
    chmod -R 755 "$workspace_base"
    echo "✅ Workspace structure ready: $workspace_base"
}

# Function to create user config if missing with auto-workspace creation
create_user_config_if_missing() {
    local username="$1"
    local db_name="$2"
    local config_path="/workspace/$username/database_config/odoo.conf"

    echo "🔍 Checking user config: $config_path"

    if [[ ! -f "$config_path" ]]; then
        echo "🚧 User config missing - auto-creating for: $username"
        create_user_workspace "$username"
        generate_user_config "$username" "$db_name" "$config_path"
        echo "🎉 Auto-config creation completed for: $username"
    else
        echo "✅ User config already exists: $config_path"
    fi

    echo "$config_path"
}

# Create dynamic global config in writable location
create_dynamic_global_config() {
    local global_config="/tmp/odoo_dynamic.conf"
    cat > "$global_config" << 'EOF'
[options]
# ✅ FIXED: Global config with CORE Odoo addons FIRST for icons/assets
addons_path = /mnt/extra-addons,/mnt/extra-addons/enterprise18_0617/addons
data_dir = /var/lib/odoo
admin_passwd = 991394

# ✅ ADD THIS LINE HERE:
init = False

db_host = postgres
db_port = 5432
db_user = odoo
db_password = 991394
log_level = info
logfile = /var/log/odoo/odoo.log
list_db = False
workers = 4
proxy_mode = True
x_frame_options = false
EOF
    chmod 644 "$global_config"
    echo "$global_config"
}

# Function to extract username from database name
extract_username_from_db() {
    local db_name="$1"
    if [[ "$db_name" =~ ^userdb_(.+)$ ]]; then
        echo "${BASH_REMATCH[1]}"
        return 0
    fi
    return 1
}

# Function to detect user database from environment and arguments
detect_user_database() {
    local user_db=""
    if [[ -n "$ODOO_USER_DB" ]]; then user_db="$ODOO_USER_DB"; fi
    if [[ -z "$user_db" && -n "$DB_NAME" ]]; then user_db="$DB_NAME"; fi
    if [[ -z "$user_db" ]]; then
        for arg in "$@"; do
            if [[ "$arg" =~ ^-d=(.+)$ ]] || [[ "$arg" =~ ^--database=(.+)$ ]]; then
                user_db="${BASH_REMATCH[1]}"; break
            fi
        done
    fi
    echo "$user_db"
}

# Enhanced start function with proper error handling
start_odoo() {
    local global_config
    global_config=$(create_dynamic_global_config)
    local user_db
    user_db=$(detect_user_database "$@")
    local config_file="$global_config"

    if [[ -n "$user_db" ]] && username=$(extract_username_from_db "$user_db"); then
        local user_config_path
        user_config_path=$(create_user_config_if_missing "$username" "$user_db")
        if [[ -f "$user_config_path" && -r "$user_config_path" ]]; then
            config_file="$user_config_path"
        fi
    fi

    echo "🚀 Starting Odoo with config: $config_file"
    if [[ ! -f "$config_file" ]]; then echo "❌ FATAL: Config file not found: $config_file"; exit 1; fi

    # FIX: Restore check for existing config flag to avoid overriding it.
    local config_param_found=false
    for arg in "$@"; do
        if [[ "$arg" =~ ^-c= ]] || [[ "$arg" =~ ^--config= ]]; then
            config_param_found=true
            break
        fi
    done

    # Start Odoo with appropriate config
    if [[ "$config_param_found" == "true" ]]; then
        exec odoo "$@"
    else
        exec odoo --config="$config_file" "$@"
    fi
}


# FIX: This block now only runs when the script is executed directly.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then

    # FIX: Restore the full if/elif/else to correctly handle Task, Server, and Passthrough modes.
    if declare -f "$1" > /dev/null; then
        echo "====================="
        echo "  🔧 TASK MODE 🔧"
        echo "====================="
        "$@"
    elif [[ "$1" == "odoo" ]] || [[ -z "$1" ]]; then
        echo "====================="
        echo "  🚀 SERVER MODE 🚀"
        echo "====================="
        if [[ "$1" == "odoo" ]]; then
            shift
        fi
        start_odoo "$@"
    else
        echo "====================="
        echo "  PASSTHROUGH MODE"
        echo "====================="
        exec "$@"
    fi
fi