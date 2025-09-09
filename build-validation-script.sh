#!/bin/bash

# BM1 Docker Build Validation and Fix Script
# This script diagnoses and fixes common Docker build issues

set -e

echo "🔍 BM1 Docker Build Validation Script"
echo "======================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    local color=$1
    local message=$2
    echo -e "${color}${message}${NC}"
}

# Check if we're in the right directory
if [ ! -f "docker-compose.yml" ]; then
    print_status $RED "❌ Error: docker-compose.yml not found. Please run from project root."
    exit 1
fi

print_status $GREEN "✅ Found docker-compose.yml"

# Phase 1: Validate Dockerfile existence and naming
echo
print_status $YELLOW "🔍 Phase 1: Validating Dockerfile naming consistency..."

declare -A expected_dockerfiles=(
    ["services/llm"]="Dockerfile.llm"
    ["services/rag"]="Dockerfile.rag"
    ["services/auditor"]="Dockerfile.auditor"
    ["services/gateway"]="Dockerfile.gateway"
    ["services/feedback"]="Dockerfile.feedback"
    ["services/user-manager"]="Dockerfile.user-manager"
    ["services/librechat"]="Dockerfile.librechat"
    ["odoo"]="Dockerfile.odoo"
    ["code-server"]="Dockerfile.code-server"
)

dockerfile_issues=0
for service_path in "${!expected_dockerfiles[@]}"; do
    dockerfile_name=${expected_dockerfiles[$service_path]}
    dockerfile_path="$service_path/$dockerfile_name"
    
    if [ -f "$dockerfile_path" ]; then
        print_status $GREEN "✅ Found: $dockerfile_path"
    else
        print_status $RED "❌ Missing: $dockerfile_path"
        dockerfile_issues=$((dockerfile_issues + 1))
        
        # Check if generic Dockerfile exists
        generic_path="$service_path/Dockerfile"
        if [ -f "$generic_path" ]; then
            print_status $YELLOW "   💡 Found generic Dockerfile at $generic_path"
            echo "   🔧 Suggest: mv $generic_path $dockerfile_path"
        fi
    fi
done

if [ $dockerfile_issues -gt 0 ]; then
    print_status $RED "❌ Found $dockerfile_issues Dockerfile naming issues"
    echo
    print_status $YELLOW "🔧 Auto-fix available. Would you like to run the fixes? (y/n)"
    read -r response
    if [[ "$response" =~ ^[Yy]$ ]]; then
        echo "🔧 Applying Dockerfile naming fixes..."
        
        # Auto-rename generic Dockerfiles
        for service_path in "${!expected_dockerfiles[@]}"; do
            dockerfile_name=${expected_dockerfiles[$service_path]}
            dockerfile_path="$service_path/$dockerfile_name"
            generic_path="$service_path/Dockerfile"
            
            if [ ! -f "$dockerfile_path" ] && [ -f "$generic_path" ]; then
                mv "$generic_path" "$dockerfile_path"
                print_status $GREEN "✅ Renamed: $generic_path → $dockerfile_path"
            fi
        done
    fi
else
    print_status $GREEN "✅ All Dockerfiles properly named"
fi

# Phase 2: Check for corrupted Dockerfiles
echo
print_status $YELLOW "🔍 Phase 2: Checking for corrupted Dockerfile content..."

corrupted_files=0
corrupted_file_list=()

# Use a pattern file to avoid shell quoting issues
BACKTICKS_PATTERN="$(printf "\`\`\`")"

for service_path in "${!expected_dockerfiles[@]}"; do
    dockerfile_name=${expected_dockerfiles[$service_path]}
    dockerfile_path="$service_path/$dockerfile_name"
    
    if [ -f "$dockerfile_path" ]; then
        # Check for markdown artifacts using grep with pattern
        if grep -q "$BACKTICKS_PATTERN" "$dockerfile_path" 2>/dev/null; then
            print_status $RED "❌ CORRUPTED: $dockerfile_path contains markdown artifacts"
            corrupted_files=$((corrupted_files + 1))
            corrupted_file_list+=("$dockerfile_path")
            
            # Show the problematic lines
            echo "   📝 Problematic lines:"
            grep -n "$BACKTICKS_PATTERN" "$dockerfile_path" 2>/dev/null | head -3 || echo "   (unable to show lines)"
        fi
        
        # Check for invalid HEALTHCHECK syntax
        if grep -q "HEALTHCHECK.*$BACKTICKS_PATTERN" "$dockerfile_path" 2>/dev/null; then
            print_status $RED "❌ INVALID HEALTHCHECK: $dockerfile_path"
            if [[ ! " ${corrupted_file_list[@]} " =~ " ${dockerfile_path} " ]]; then
                corrupted_file_list+=("$dockerfile_path")
                corrupted_files=$((corrupted_files + 1))
            fi
        fi
        
        # Check for corrupted port numbers
        if grep -q "localhost:$BACKTICKS_PATTERN" "$dockerfile_path" 2>/dev/null; then
            print_status $RED "❌ INVALID PORT: $dockerfile_path has corrupted port numbers"
            if [[ ! " ${corrupted_file_list[@]} " =~ " ${dockerfile_path} " ]]; then
                corrupted_file_list+=("$dockerfile_path")
                corrupted_files=$((corrupted_files + 1))
            fi
        fi
    fi
done

if [ $corrupted_files -gt 0 ]; then
    print_status $RED "❌ Found corruption in $corrupted_files Dockerfiles"
    echo
    print_status $YELLOW "📝 FILES THAT NEED MANUAL FIXING:"
    for file in "${corrupted_file_list[@]}"; do
        echo "   ⚠️  $file"
    done
    echo
    print_status $YELLOW "🔧 WHAT TO FIX:"
    echo "   1. Replace all \`\`\` with proper values"
    echo "   2. Fix HEALTHCHECK --interval=\`\`\` to --interval=30s"
    echo "   3. Fix http://localhost:\`\`\`0 to http://localhost:8000"
    echo "   4. Remove any markdown formatting artifacts"
else
    print_status $GREEN "✅ All Dockerfiles have valid syntax"
fi

# Phase 3: Test Docker connectivity
echo
print_status $YELLOW "🔍 Phase 3: Testing Docker registry connectivity..."

# Test basic Docker functionality
if ! docker version >/dev/null 2>&1; then
    print_status $RED "❌ Docker daemon not accessible"
    exit 1
fi

print_status $GREEN "✅ Docker daemon accessible"

# Test registry connectivity with timeout
echo "🌐 Testing registry connectivity..."
if timeout 10 docker pull hello-world:latest >/dev/null 2>&1; then
    print_status $GREEN "✅ Docker registry connectivity OK"
    # Cleanup test image
    docker rmi hello-world:latest >/dev/null 2>&1 || true
else
    print_status $RED "❌ Docker registry connectivity issues detected"
    print_status $YELLOW "   💡 Consider using offline build or check network"
fi

# Phase 4: Suggest build strategy
echo
print_status $YELLOW "🔍 Phase 4: Recommended build strategy..."

if [ $corrupted_files -gt 0 ]; then
    print_status $RED "⚠️  PRIORITY: Fix corrupted Dockerfiles first!"
    echo
    echo "Files to fix:"
    for file in "${corrupted_file_list[@]}"; do
        echo "  📝 $file"
    done
    echo
    echo "Then run: docker compose build --no-cache"
else
    echo "Based on the analysis, here is the recommended approach:"
    echo
    echo "1. 🏗️  Use staged building to avoid resource conflicts:"
    echo "   docker compose build postgres redis"
    echo "   docker compose build llm rag auditor"
    echo "   docker compose build gateway feedback"
    echo "   docker compose build librechat odoo"
    echo "   docker compose build code-server"
    echo
    echo "2. 🚀 Or try single service build first:"
    echo "   docker compose build gateway"
    echo
    echo "3. 🔄 If registry issues persist, try:"
    echo "   docker compose build --no-cache --pull"
fi

print_status $GREEN "🎯 Validation complete!"

# Summary
echo
print_status $YELLOW "📊 SUMMARY:"
echo "   Dockerfile naming issues: $dockerfile_issues"
echo "   Corrupted files: $corrupted_files"
if [ $corrupted_files -gt 0 ]; then
    echo "   ⚠️  Action required: Fix corrupted files listed above"
fi
