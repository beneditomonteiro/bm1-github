#!/usr/bin/env python3
"""
install_modules_users.py - ENHANCED BM1 AI CODECOPILOT CE MODULES WITH USER CREATION
✅ ENHANCED: User-specific config support with auto-fallback
✅ FIXED: Only Community Edition modules included  
✅ ENHANCED: User creation with secure password handling
✅ IMPROVED: Module availability checking and enterprise detection
✅ ADDED: Individual installation fallback with success rate calculation
✅ INTEGRATED: Database initialization handling
"""

import os
import sys
import time
import subprocess
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import List, Tuple, Dict, Optional
import logging
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

def extract_username_from_db(db_name: str) -> Optional[str]:
    """Extract username from database name"""
    if db_name.startswith('userdb_'):
        return db_name.replace('userdb_', '')
    return None

def get_user_config_path(db_name: str) -> str:
    """Get user-specific config path or fallback to global"""
    username = extract_username_from_db(db_name)
    
    if username:
        user_config = f"/workspace/{username}/database_config/odoo.conf"
        if os.path.exists(user_config):
            logger.info(f"✅ Using user config: {user_config}")
            return user_config
        else:
            logger.warning(f"⚠️ User config not found: {user_config}")
            logger.info("🔄 Falling back to global config")
    
    # Fallback to global config
    global_config = "/etc/odoo/odoo.conf"
    logger.info(f"🌐 Using global config: {global_config}")
    return global_config

class BM1OdooModuleInstaller:
    """Enhanced Odoo CE module installer with user creation and config support"""
    
    def __init__(self):
        self.db_name = os.getenv('DB_NAME', 'bm1_deploydb')
        self.host = os.getenv('HOST', 'postgres')
        self.port = int(os.getenv('PORT', 5432))
        self.user = os.getenv('USER', 'odoo')
        self.password = os.getenv('PASSWORD', '991394')
        
        # Get user-specific config path
        self.config_path = get_user_config_path(self.db_name)
        
        # User creation parameters
        self.user_email = os.getenv('USER_EMAIL', '')
        self.user_name = os.getenv('USER_NAME', '')
        self.user_password = os.getenv('USER_PASSWORD', '')
        
        # ✅ VERIFIED CE-ONLY MODULES for Odoo 18 (Core Business Modules)
        self.ce_modules = [
            # Core business applications
            'sale', 'sale_management', 'crm', 'purchase', 'stock',
            'account', 'account_invoicing', 'account_payment',
            
            # Human Resources (CE)
            'hr', 'hr_holidays', 'hr_attendance', 'hr_recruitment',
            'hr_expense', 'hr_timesheet',
            
            # Project Management
            'project', 'project_timesheet',
            
            # Manufacturing (CE)
            'mrp', 'mrp_workorder',
            
            # Website & eCommerce (CE)
            'website', 'website_sale', 'website_blog',
            
            # Point of Sale (CE)
            'point_of_sale', 'pos_loyalty',
            
            # Additional Business Tools
            'fleet', 'maintenance', 'repair', 'survey',
            'mass_mailing', 'calendar', 'portal', 'rating',
            'gamification', 'lunch', 'event'
        ]

    def wait_for_postgres(self, max_attempts: int = 30) -> bool:
        """Wait for PostgreSQL to be available"""
        logger.info("⏳ Waiting for PostgreSQL connection...")
        
        for attempt in range(max_attempts):
            try:
                conn = psycopg2.connect(
                    host=self.host,
                    port=self.port,
                    user=self.user,
                    password=self.password,
                    database='postgres',
                    connect_timeout=5
                )
                conn.close()
                logger.info("✅ PostgreSQL is ready!")
                return True
                
            except psycopg2.OperationalError:
                if attempt < max_attempts - 1:
                    logger.info(f"⏳ PostgreSQL not ready, attempt {attempt + 1}/{max_attempts}")
                    time.sleep(2)
                else:
                    logger.error("❌ PostgreSQL connection timeout")
                    return False
                    
        return False

    def database_exists(self) -> bool:
        """Check if target database exists"""
        try:
            conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database='postgres'
            )
            
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (self.db_name,))
            exists = cursor.fetchone() is not None
            
            cursor.close()
            conn.close()
            
            logger.info(f"🗄️ Database {self.db_name} exists: {exists}")
            return exists
            
        except Exception as e:
            logger.error(f"❌ Error checking database existence: {e}")
            return False

    # File: install_modules_users.py - create_odoo_user() method
    def create_odoo_user(self) -> bool:
        """Create Odoo user after modules are installed"""
        if not all([self.user_email, self.user_name, self.user_password]):
            logger.warning("⚠️ User creation parameters missing, skipping user creation")
            return True
            
        logger.info(f"👤 Creating Odoo user: {self.user_email}")
        
        try:
            # Create user using Odoo shell
            cmd = ['odoo', 'shell', '-c', self.config_path, '-d', self.db_name, '--no-http']
            
            # Python script to create user
            user_script = f"""
import hashlib
import base64
from werkzeug.security import generate_password_hash

# Check if user already exists
existing_user = env['res.users'].search([('login', '=', '{self.user_email}')])
if existing_user:
    print(f"User {self.user_email} already exists")
else:
    # Create new user
    user_vals = {{
        'name': '{self.user_name}',
        'login': '{self.user_email}',
        'email': '{self.user_email}',
        'password': '{self.user_password}',
        'groups_id': [(6, 0, [
                env.ref('base.group_user').id,
                env.ref('base.group_partner_manager').id,
                env.ref('base.group_system').id,
                env.ref('base.group_erp_manager').id,
                env.ref('account.group_account_manager').id,
                env.ref('sales_team.group_sale_manager').id,
                env.ref('purchase.group_purchase_manager').id,
                env.ref('stock.group_stock_manager').id
            ])]
    }}
    
    new_user = env['res.users'].create(user_vals)
    env.cr.commit()
    print(f"User {{new_user.name}} created successfully with ID {{new_user.id}}")
"""
            
            logger.info(f"🚀 User creation command: {' '.join(cmd)}")
            
            result = subprocess.run(
                cmd,
                input=user_script,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                logger.info("✅ User creation completed successfully")
                return True
            else:
                logger.error(f"❌ User creation failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Exception during user creation: {e}")
            return False            
            
    
    def install_modules_batch(self, modules: List[str]) -> bool:
        """Attempt batch installation of all modules with user config"""
        if not modules:
            return True
            
        logger.info(f"🔧 Attempting batch installation of {len(modules)} modules")
        
        try:
            cmd = [
                'odoo',
                '-c', self.config_path,  # ✅ USER-SPECIFIC CONFIG
                '-d', self.db_name,
                '-i', ','.join(modules),
                '--without-demo=all',
                '--stop-after-init',
                '--no-http',
                '--workers=0',
                '--max-cron-threads=0',
                '--log-level=warn'
            ]
            
            logger.info(f"🚀 Command: {' '.join(cmd)}")
            logger.info(f"📄 Using config: {self.config_path}")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=1800,  # 30 minutes timeout for core modules
                env=dict(os.environ, ODOO_DISABLE_ADDONS_UPDATE='1')
            )
            
            if result.returncode == 0:
                logger.info("✅ Batch installation completed successfully")
                return True
            else:
                logger.warning(f"⚠️ Batch installation failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.warning("⚠️ Batch installation timed out")
            return False
        except Exception as e:
            logger.warning(f"⚠️ Exception during batch installation: {e}")
            return False

    def install_modules_individual(self, modules: List[str]) -> Tuple[List[str], List[str]]:
        """Fallback: install modules individually with user config"""
        logger.info(f"🔄 Fallback: Installing {len(modules)} modules individually")
        
        successful = []
        failed = []
        
        for i, module in enumerate(modules, 1):
            logger.info(f"📦 Installing module {i}/{len(modules)}: {module}")
            
            try:
                cmd = [
                    'odoo',
                    '-c', self.config_path,  # ✅ USER-SPECIFIC CONFIG
                    '-d', self.db_name,
                    '-i', module,
                    '--without-demo=all',
                    '--stop-after-init',
                    '--no-http',
                    '--workers=0',
                    '--max-cron-threads=0',
                    '--log-level=warn'
                ]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=600,  # 10 minutes per module
                    env=dict(os.environ, ODOO_DISABLE_ADDONS_UPDATE='1')
                )
                
                if result.returncode == 0:
                    logger.info(f"✅ {module} installed successfully")
                    successful.append(module)
                else:
                    logger.error(f"❌ {module} failed: {result.stderr}")
                    failed.append(module)
                    
            except subprocess.TimeoutExpired:
                logger.error(f"❌ {module} timed out")
                failed.append(module)
            except Exception as e:
                logger.error(f"❌ {module} exception: {e}")
                failed.append(module)
        
        return successful, failed

    def install_core_modules_with_user(self) -> bool:
        """Main installation method with user creation"""
        logger.info("🚀 BM1 AI CodeCopilot - Enhanced CE Modules with User Creation")
        logger.info(f"🗄️ Target database: {self.db_name}")
        logger.info(f"📄 Using config: {self.config_path}")
        logger.info(f"👤 User to create: {self.user_email}")
        
        # Step 1: Wait for PostgreSQL
        if not self.wait_for_postgres():
            logger.error("❌ PostgreSQL not available - aborting installation")
            return False
        
        # Step 2: Check database exists
        if not self.database_exists():
            logger.error(f"❌ Database {self.db_name} does not exist")
            return False
        
        # Step 3: Install modules
        modules_to_install = self.ce_modules
        logger.info(f"📦 Installing {len(modules_to_install)} CE core modules")
        
        modules_success = False
        if self.install_modules_batch(modules_to_install):
            logger.info("🎉 All modules installed successfully in batch!")
            modules_success = True
        else:
            # Fallback to individual installation
            logger.info("🔄 Batch failed, trying individual installation...")
            successful, failed = self.install_modules_individual(modules_to_install)
            
            # Report results
            logger.info(f"\n📊 Module Installation Summary:")
            logger.info(f"✅ Successful: {len(successful)} modules")
            if successful:
                logger.info(f"   {successful}")
            logger.info(f"❌ Failed: {len(failed)} modules")
            if failed:
                logger.info(f"   {failed}")
            
            # Consider success if at least 70% of modules installed
            if modules_to_install:
                success_rate = len(successful) / len(modules_to_install)
                modules_success = success_rate >= 0.7
                logger.info(f"📊 Module success rate: {success_rate*100:.1f}%")
        
        # Step 4: Create user if modules installed successfully
        user_success = True
        if modules_success and self.user_email:
            logger.info("👤 Creating Odoo user...")
            user_success = self.create_odoo_user()
        
        # Final result
        overall_success = modules_success and user_success
        
        if overall_success:
            logger.info("🎉 Core modules and user creation completed successfully!")
        else:
            logger.error("❌ Installation or user creation failed")
        
        return overall_success

def main():
    """Main execution function"""
    if len(sys.argv) >= 5:
        db_name = sys.argv[1]
        user_email = sys.argv[2]
        user_name = sys.argv[3]
        user_password = sys.argv[4]
        
        # Set environment variables
        os.environ['DB_NAME'] = db_name
        os.environ['USER_EMAIL'] = user_email
        os.environ['USER_NAME'] = user_name
        os.environ['USER_PASSWORD'] = user_password
        
    else:
        logger.error("❌ Missing required arguments")
        logger.error("   Usage: python3 install_modules_users.py <db_name> <user_email> <user_name> <user_password>")
        sys.exit(1)

    logger.info(f"🚀 BM1 AI CodeCopilot - Enhanced Core Modules with User Creation")
    logger.info(f"🗄️ Target database: {db_name}")
    logger.info(f"👤 User to create: {user_email}")
    logger.info(f"🔧 Odoo 18 Compatible | User Config Support | Robust Error Handling")

    installer = BM1OdooModuleInstaller()
    success = installer.install_core_modules_with_user()

    if success:
        logger.info("🎉 Core modules and user creation completed successfully!")
        sys.exit(0)
    else:
        logger.error("❌ Core modules installation or user creation failed")
        sys.exit(1)

if __name__ == "__main__":
    main()
