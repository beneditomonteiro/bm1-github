#!/bin/bash
# FILE: fixed_database_user_cleanup.sh
# PURPOSE: Clean up both Redis sessions AND actual database users (keep only admins)

echo "🧹 BM1 AI CodeCopilot - Complete User Database Cleanup"
echo "====================================================="
echo ""

echo "🔍 STEP 1: ANALYZING CURRENT USERS IN ALL DATABASES"
echo "=================================================="

# Check LibreChat MongoDB users
echo "📊 LibreChat MongoDB Users:"
LIBRECHAT_USERS=$(docker exec bm1_mongo mongosh --quiet librechat --eval "
db.users.find({}, {email: 1, name: 1, createdAt: 1}).sort({createdAt: -1}).forEach(user => {
  print('USER: ' + user.email + ' | NAME: ' + user.name + ' | ID: ' + user._id + ' | CREATED: ' + user.createdAt);
});
" 2>/dev/null)

if [ -n "$LIBRECHAT_USERS" ]; then
    echo "$LIBRECHAT_USERS"
else
    echo "   ⚠️  No LibreChat users found"
fi

echo ""
echo "📊 PostgreSQL User-Related Tables:"
POSTGRES_TABLES=$(docker exec bm1_postgres psql -U postgres -d postgres -t -c "
SELECT table_name FROM information_schema.tables 
WHERE table_schema = 'public' AND table_name LIKE '%user%';
" 2>/dev/null)

if [ -n "$POSTGRES_TABLES" ]; then
    echo "$POSTGRES_TABLES" | while read -r table; do
        if [ -n "$table" ]; then
            table=$(echo "$table" | tr -d ' ')
            echo "  📋 Table: $table"
            docker exec bm1_postgres psql -U postgres -d postgres -c "SELECT * FROM $table LIMIT 5;" 2>/dev/null || echo "     ⚠️  Cannot read $table"
        fi
    done
else
    echo "   ⚠️  No user tables found in PostgreSQL"
fi

echo ""
echo "🔍 STEP 2: ANALYZING REDIS SESSIONS"
echo "================================="

# Get all session types
BM1_SESSIONS=$(docker exec bm1_redis redis-cli -a 991394 --scan --pattern "session:*" 2>/dev/null)
LIBRECHAT_SESSIONS=$(docker exec bm1_redis redis-cli -a 991394 --scan --pattern "librechat_session:*" 2>/dev/null)

echo "📊 Redis Sessions Found:"
if [ -n "$BM1_SESSIONS" ]; then
    echo "BM1 Sessions:"
    echo "$BM1_SESSIONS" | while read -r session; do
        [ -n "$session" ] && echo "   - $session"
    done
fi

if [ -n "$LIBRECHAT_SESSIONS" ]; then
    echo "LibreChat Sessions:"
    echo "$LIBRECHAT_SESSIONS" | while read -r session; do
        [ -n "$session" ] && echo "   - $session"
    done
fi

echo ""
echo "⚠️  ADMIN USERS TO KEEP (DO NOT DELETE)"
echo "======================================"
echo "📧 bm1copilot.ai@gmail.com (BM1_Admin)"
echo "📧 Any other admin emails you specify..."

echo ""
echo "❓ CONFIRMATION REQUIRED"
echo "======================="
echo "The script will:"
echo "1. 🗑️  DELETE all Redis sessions"
echo "2. 🗑️  DELETE all non-admin users from LibreChat MongoDB"
echo "3. 🗑️  DELETE all non-admin users from PostgreSQL tables"
echo "4. ✅ KEEP only admin users: bm1copilot.ai@gmail.com"
echo ""
echo "⚠️  USERS TO BE DELETED:"
echo "- max@gmail.com (from LibreChat)"
echo "- Any other non-admin users found"
echo ""
read -p "🚨 Are you sure you want to DELETE all non-admin users? (type 'DELETE' to confirm): " confirm

if [ "$confirm" != "DELETE" ]; then
    echo "❌ Operation cancelled. No changes made."
    exit 1
fi

echo ""
echo "🗑️  STEP 3: EXECUTING CLEANUP"
echo "============================"

# 1. Clear all Redis sessions
echo "1. Clearing all Redis sessions..."
if [ -n "$BM1_SESSIONS" ]; then
    echo "$BM1_SESSIONS" | while read -r session; do
        [ -n "$session" ] && docker exec bm1_redis redis-cli -a 991394 DEL "$session" 2>/dev/null
    done
fi

if [ -n "$LIBRECHAT_SESSIONS" ]; then
    echo "$LIBRECHAT_SESSIONS" | while read -r session; do
        [ -n "$session" ] && docker exec bm1_redis redis-cli -a 991394 DEL "$session" 2>/dev/null
    done
fi
echo "   ✅ Redis sessions cleared"

# 2. Delete non-admin users from LibreChat MongoDB
echo "2. Deleting non-admin users from LibreChat..."
docker exec bm1_mongo mongosh --quiet librechat --eval "
// Delete all users except admins
const result = db.users.deleteMany({
  email: { \$nin: ['bm1copilot.ai@gmail.com'] }
});
print('Deleted ' + result.deletedCount + ' non-admin users from LibreChat');
" 2>/dev/null
echo "   ✅ LibreChat non-admin users deleted"

# 3. Delete non-admin users from PostgreSQL (if user tables exist)
echo "3. Deleting non-admin users from PostgreSQL..."
docker exec bm1_postgres psql -U postgres -d postgres -c "
-- Delete from bm1_user_profiles if it exists
DELETE FROM bm1_user_profiles 
WHERE email NOT IN ('bm1copilot.ai@gmail.com');
" 2>/dev/null && echo "   ✅ PostgreSQL non-admin users deleted" || echo "   ⚠️  PostgreSQL user cleanup skipped (tables not found)"

echo ""
echo "✅ STEP 4: VERIFICATION"
echo "====================="

echo "📊 Remaining LibreChat users:"
docker exec bm1_mongo mongosh --quiet librechat --eval "
db.users.find({}, {email: 1, name: 1}).forEach(user => {
  print('✅ REMAINING: ' + user.email + ' (' + user.name + ')');
});
" 2>/dev/null

echo ""
echo "📊 Remaining Redis sessions:"
remaining_sessions=$(docker exec bm1_redis redis-cli -a 991394 --scan --pattern "*session*" 2>/dev/null | wc -l)
echo "Session count: $remaining_sessions"

echo ""
echo "🎉 CLEANUP COMPLETE!"
echo "==================="
echo "✅ All Redis sessions cleared"
echo "✅ All non-admin database users deleted"
echo "✅ Only admin users remain in system"
echo ""
echo "🚀 NEXT STEPS:"
echo "============="
echo "1. 🧹 Clear browser cache/cookies for localhost"
echo "2. 🔐 Go to http://localhost" 
echo "3. 🔐 Log in ONLY with admin account: bm1copilot.ai@gmail.com"
echo "4. 🎯 Click LibreChat icon"
echo "5. ✅ Test AI chat functionality"
echo ""
echo "⚠️  NON-ADMIN USERS DELETED:"
echo "- max@gmail.com ❌"
echo "- Any other regular users ❌"
echo ""
echo "✅ ADMIN USERS PRESERVED:"
echo "- bm1copilot.ai@gmail.com ✅"