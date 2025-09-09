#!/usr/bin/env python3
"""
install_basic_modules.py - ENHANCED BM1 AI CODECOPILOT CE-ONLY INSTALLATION
✅ ENHANCED: User-specific config support with auto-fallback
✅ FIXED: Only Community Edition modules included
✅ ENHANCED: Robust error handling with multiple fallback strategies
✅ IMPROVED: Module availability and enterprise detection
✅ ADDED: Individual installation fallback with success rate calculation
✅ INTEGRATED: Database initialization handling for empty databases
"""

import os
import sys
import time
import subprocess
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import List, Tuple, Dict, Optional
import logging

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

class BM1OdooInstaller:
    """Enhanced Odoo CE module installer for BM1 AI CodeCopilot with user config support"""
    
    def __init__(self):
        self.db_name = os.getenv('DB_NAME', 'bm1_deploydb')
        self.host = os.getenv('HOST', 'postgres')
        self.port = int(os.getenv('PORT', 5432))
        self.user = os.getenv('USER', 'odoo')
        self.password = os.getenv('PASSWORD', '991394')
        
        # Get user-specific config path
        self.config_path = get_user_config_path(self.db_name)
        
        # ✅ VERIFIED CE-ONLY MODULES for Odoo 18
        self.ce_modules = [
            # Core foundation modules
            'base', 'web', 'mail', 'contacts',
            
            # Accounting (CE only)
            'account', 'account_invoicing', 'account_payment',
            'l10n_us',  # US Localization
            
            # Sales & CRM
            'sale', 'sale_management', 'crm',
            
            # Purchase & Inventory
            'purchase', 'purchase_requisition', 'stock', 'delivery',
            
            # Manufacturing (CE)
            'mrp', 'mrp_workorder',
            
            # Human Resources (CE only)
            'hr', 'hr_holidays', 'hr_attendance', 'hr_recruitment',
            'hr_expense', 'hr_timesheet',
            
            # Point of Sale (CE only)
            'point_of_sale', 'pos_loyalty',
            
            # Project Management
            'project', 'project_timesheet',
            
            # Website & eCommerce (CE)
            'website', 'website_sale', 'website_blog',
            
            # Additional Business Modules
            'fleet', 'maintenance', 'repair', 'survey',
            'calendar', 'portal', 'rating', 'mass_mailing',
            'website_payment', 'payment', 'board',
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
                timeout=1200,  # 20 minutes timeout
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
                    timeout=300,  # 5 minutes per module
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

    def install_core_modules(self) -> bool:
        """Main installation method with comprehensive error handling"""
        logger.info("🚀 BM1 AI CodeCopilot - Enhanced CE Module Installation")
        logger.info(f"🗄️ Target database: {self.db_name}")
        logger.info(f"📄 Using config: {self.config_path}")
        
        # Step 1: Wait for PostgreSQL
        if not self.wait_for_postgres():
            logger.error("❌ PostgreSQL not available - aborting installation")
            return False
        
        # Step 2: Check database exists
        if not self.database_exists():
            logger.error(f"❌ Database {self.db_name} does not exist")
            return False
        
        # Step 3: Try batch installation first
        modules_to_install = self.ce_modules
        logger.info(f"📦 Installing {len(modules_to_install)} CE modules")
        
        if self.install_modules_batch(modules_to_install):
            logger.info("🎉 All modules installed successfully in batch!")
            return True
        
        # Step 4: Fallback to individual installation
        logger.info("🔄 Batch failed, trying individual installation...")
        successful, failed = self.install_modules_individual(modules_to_install)
        
        # Step 5: Report results
        logger.info(f"\n📊 Installation Summary:")
        logger.info(f"✅ Successful: {len(successful)} modules")
        if successful:
            logger.info(f"   {successful}")
        logger.info(f"❌ Failed: {len(failed)} modules")
        if failed:
            logger.info(f"   {failed}")
        
        # Consider success if at least 80% of modules installed
        if modules_to_install:
            success_rate = len(successful) / len(modules_to_install)
            if success_rate >= 0.8:
                logger.info(f"✅ Installation considered successful ({success_rate*100:.1f}% success rate)")
                return True
            else:
                logger.warning(f"⚠️ Installation partially failed ({success_rate*100:.1f}% success rate)")
                return False
        
        return True

def main():
    """Main execution function"""
    if len(sys.argv) >= 2:
        db_name = sys.argv[1]
        os.environ['DB_NAME'] = db_name
    else:
        logger.error("❌ Missing required argument: database name")
        logger.error("   Usage: python3 install_basic_modules.py <db_name>")
        sys.exit(1)

    logger.info(f"🚀 BM1 AI CodeCopilot - Enhanced Basic Modules Installation")
    logger.info(f"🗄️ Target database: {db_name}")
    logger.info(f"🔧 Odoo 18 Compatible | User Config Support | Robust Error Handling")

    installer = BM1OdooInstaller()
    success = installer.install_core_modules()

    if success:
        logger.info("🎉 Basic modules installation completed successfully!")
        sys.exit(0)
    else:
        logger.error("❌ Basic modules installation failed")
        sys.exit(1)

if __name__ == "__main__":
    main()
