#!/bin/sh
set -e

echo "🚀 Starting LibreChat BM1 AI CodeCopilot..."

# Wait for MongoDB to be ready
echo "⏳ Waiting for MongoDB connection..."
until nc -z mongo 27017; do
  echo "MongoDB not ready, waiting..."
  sleep 2
done
echo "✅ MongoDB is ready!"

# Wait for Redis to be ready
echo "⏳ Waiting for Redis connection..."
until redis-cli -h redis -p 6379 -a ${REDIS_PASSWORD} ping > /dev/null 2>&1; do
  echo "Redis not ready, waiting..."
  sleep 2
done
echo "✅ Redis is ready!"

# Debug environment variables
echo "🔍 Debug: AUTO_CREATE_ADMIN=${AUTO_CREATE_ADMIN}"
echo "🔍 Debug: ADMIN_EMAIL=${ADMIN_EMAIL}"

# Start LibreChat in background to initialize database schema
echo "🎯 Starting LibreChat backend..."
npm run backend &
LIBRECHAT_PID=$!

# Wait for LibreChat to be ready
echo "⏳ Waiting for LibreChat to initialize..."
sleep 10

# Create admin user with proper module-alias setup
if [ "$AUTO_CREATE_ADMIN" = "true" ]; then
  echo "🔄 Creating admin user with module-alias support..."
  
  node -e "
  // Set up module-alias like the main server does
  const path = require('path');
  require('module-alias')({ base: path.resolve(__dirname, 'api') });
  
  const { User } = require('~/db/models');
  const { connectDb } = require('~/db');
  const bcrypt = require('bcryptjs');
  
  connectDb().then(async () => {
    try {
      const existingUser = await User.findOne({ email: process.env.ADMIN_EMAIL });
      if (!existingUser) {
        console.log('🚀 Creating admin user...');
        const hashedPassword = await bcrypt.hash(process.env.ADMIN_PASSWORD, 12);
        const adminUser = new User({
          name: process.env.ADMIN_NAME || 'BM1 Admin',
          email: process.env.ADMIN_EMAIL,
          password: hashedPassword,
          emailVerified: true,
          role: 'ADMIN'
        });
        await adminUser.save();
        console.log('✅ Admin user created successfully!');
        console.log('📧 Email:', process.env.ADMIN_EMAIL);
      } else {
        console.log('ℹ️ Admin user already exists');
      }
    } catch (error) {
      console.error('❌ Error creating admin user:', error.message);
    }
    process.exit(0);
  }).catch(err => {
    console.error('❌ Database connection error:', err.message);
    process.exit(0);
  });
  " && echo "✅ Admin user setup completed!" || echo "⚠️ Admin user creation failed, but LibreChat is running"
fi

# Keep LibreChat running in foreground
wait $LIBRECHAT_PID
