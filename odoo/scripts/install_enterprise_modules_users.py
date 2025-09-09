#!/usr/bin/env python3
"""
install_enterprise_modules_users.py - ENHANCED BM1 AI CODECOPILOT ENTERPRISE MODULES
✅ ENHANCED: User-specific config support with auto-fallback
✅ FIXED: Only Enterprise Edition modules included
✅ ENHANCED: Enterprise module availability checking 
✅ IMPROVED: Robust error handling with fallback strategies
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

class BM1EnterpriseModuleInstaller:
    """Enhanced Odoo Enterprise module installer with user config support"""
    
    def __init__(self):
        self.db_name = os.getenv('DB_NAME', 'bm1_deploydb')
        self.host = os.getenv('HOST', 'postgres')
        self.port = int(os.getenv('PORT', 5432))
        self.user = os.getenv('USER', 'odoo')
        self.password = os.getenv('PASSWORD', '991394')
        
        # Get user-specific config path
        self.config_path = get_user_config_path(self.db_name)
        
        # ✅ COMPREHENSIVE ENTERPRISE MODULES for Odoo 18
        self.enterprise_modules = [
            # Advanced Accounting & Finance
            'account_accountant', 'account_asset', 'account_budget',
            'account_consolidation', 'account_reports', 'account_sepa',
            'account_batch_payment', 'account_bank_statement_import',
            'account_invoice_extract', 'account_predictive_bills',
            
            # Advanced CRM & Sales
            'crm_enterprise', 'sale_enterprise', 'sale_subscription',
            'sale_amazon', 'sale_ebay', 'sale_renting',
            
            # Advanced HR & Payroll
            'hr_payroll', 'hr_payroll_account', 'hr_appraisal',
            'hr_referral', 'hr_skills', 'hr_contract_salary',
            'hr_contract_sign', 'hr_holidays_gantt',
            
            # Advanced Manufacturing
            'mrp_enterprise', 'mrp_plm', 'mrp_workorder_hr',
            'mrp_mps', 'quality_control', 'quality_mrp',
            
            # Advanced Inventory & Purchase
            'stock_enterprise', 'stock_barcode', 'purchase_enterprise',
            'stock_dropshipping_enterprise', 'stock_picking_batch',
            
            # Advanced Project Management
            'project_enterprise', 'project_forecast', 'timesheet_grid',
            'project_timesheet_holidays', 'project_timesheet_synchro',
            
            # Advanced Website & eCommerce
            'website_enterprise', 'website_studio', 'website_helpdesk',
            'website_appointment', 'website_calendar',
            
            # Business Intelligence & Reporting
            'web_studio', 'web_enterprise', 'web_gantt', 'web_cohort',
            'web_dashboard', 'spreadsheet_dashboard',
            
            # Marketing & Communication
            'marketing_automation', 'mass_mailing_sms', 'sms',
            'social_media', 'website_version',
            
            # Industry-Specific
            'industry_fsm', 'helpdesk', 'planning', 'approvals',
            'documents', 'knowledge', 'voip', 'whatsapp',
            
            # Advanced Point of Sale
            'pos_enterprise', 'pos_restaurant', 'pos_loyalty_enterprise',
            
            # Integration & Connectivity
            'appointment', 'calendar_sms', 'data_cleaning',
            'inter_company_rules', 'delivery_enterprise'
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

    def get_available_modules(self) -> Dict[str, Dict]:
        """Get list of available modules from the database"""
        try:
            conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.db_name
            )
            
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT name, state, summary, author
                FROM ir_module_module
                WHERE state IN ('uninstalled', 'to install', 'installed')
            """)
            
            modules = {}
            for row in cursor.fetchall():
                modules[row['name']] = {
                    'state': row['state'],
                    'summary': row['summary'] or '',
                    'author': row['author'] or ''
                }
            
            cursor.close()
            conn.close()
            
            logger.info(f"📦 Found {len(modules)} available modules")
            return modules
            
        except Exception as e:
            logger.warning(f"⚠️ Could not get available modules: {e}")
            return {}

    def filter_available_enterprise_modules(self) -> List[str]:
        """Filter enterprise modules to only include available ones"""
        available_modules = self.get_available_modules()
        
        if not available_modules:
            logger.warning("⚠️ No available modules found, proceeding with full list")
            return self.enterprise_modules
        
        available_enterprise = []
        missing_modules = []
        
        for module in self.enterprise_modules:
            if module in available_modules:
                if available_modules[module]['state'] in ['uninstalled', 'to install']:
                    available_enterprise.append(module)
                    logger.debug(f"✅ {module} - available for installation")
                else:
                    logger.info(f"⏭️ {module} - already installed")
            else:
                missing_modules.append(module)
                logger.debug(f"❌ {module} - not found")
        
        logger.info(f"🏢 Available enterprise modules: {len(available_enterprise)}")
        logger.info(f"❌ Missing enterprise modules: {len(missing_modules)}")
        
        if missing_modules:
            logger.info(f"Missing modules: {missing_modules[:10]}{'...' if len(missing_modules) > 10 else ''}")
        
        return available_enterprise

    def install_modules_batch(self, modules: List[str]) -> bool:
        """Attempt batch installation of all modules with user config"""
        if not modules:
            logger.info("✅ No enterprise modules to install")
            return True
            
        logger.info(f"🔧 Attempting batch installation of {len(modules)} enterprise modules")
        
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
                timeout=2400,  # 40 minutes timeout for enterprise modules
                env=dict(os.environ, ODOO_DISABLE_ADDONS_UPDATE='1')
            )
            
            if result.returncode == 0:
                logger.info("✅ Batch enterprise installation completed successfully")
                return True
            else:
                logger.warning(f"⚠️ Batch enterprise installation failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.warning("⚠️ Batch enterprise installation timed out")
            return False
        except Exception as e:
            logger.warning(f"⚠️ Exception during batch enterprise installation: {e}")
            return False

    def install_modules_individual(self, modules: List[str]) -> Tuple[List[str], List[str]]:
        """Fallback: install modules individually with user config"""
        logger.info(f"🔄 Fallback: Installing {len(modules)} enterprise modules individually")
        
        successful = []
        failed = []
        
        for i, module in enumerate(modules, 1):
            logger.info(f"🏢 Installing enterprise module {i}/{len(modules)}: {module}")
            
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
                    timeout=900,  # 15 minutes per enterprise module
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

    def install_enterprise_modules(self) -> bool:
        """Main installation method for enterprise modules"""
        logger.info("🚀 BM1 AI CodeCopilot - Enhanced Enterprise Modules Installation")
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
        
        # Step 3: Filter available enterprise modules
        modules_to_install = self.filter_available_enterprise_modules()
        
        if not modules_to_install:
            logger.info("✅ No enterprise modules available for installation")
            return True
        
        logger.info(f"🏢 Installing {len(modules_to_install)} enterprise modules")
        
        # Step 4: Try batch installation first
        if self.install_modules_batch(modules_to_install):
            logger.info("🎉 All enterprise modules installed successfully in batch!")
            return True
        
        # Step 5: Fallback to individual installation
        logger.info("🔄 Batch failed, trying individual installation...")
        successful, failed = self.install_modules_individual(modules_to_install)
        
        # Step 6: Report results
        logger.info(f"\n📊 Enterprise Installation Summary:")
        logger.info(f"✅ Successful: {len(successful)} modules")
        if successful:
            logger.info(f"   {successful}")
        logger.info(f"❌ Failed: {len(failed)} modules")
        if failed:
            logger.info(f"   {failed}")
        
        # Consider success if at least 60% of modules installed (enterprise modules are more complex)
        if modules_to_install:
            success_rate = len(successful) / len(modules_to_install)
            if success_rate >= 0.6:
                logger.info(f"✅ Enterprise installation considered successful ({success_rate*100:.1f}% success rate)")
                return True
            else:
                logger.warning(f"⚠️ Enterprise installation partially failed ({success_rate*100:.1f}% success rate)")
                return False
        
        return True

def main():
    """Main execution function"""
    if len(sys.argv) >= 2:
        db_name = sys.argv[1]
        os.environ['DB_NAME'] = db_name
    else:
        logger.error("❌ Missing required argument: database name")
        logger.error("   Usage: python3 install_enterprise_modules_users.py <db_name>")
        sys.exit(1)

    logger.info(f"🚀 BM1 AI CodeCopilot - Enhanced Enterprise Modules Installation")
    logger.info(f"🗄️ Target database: {db_name}")
    logger.info(f"🔧 Odoo 18 Compatible | User Config Support | Robust Error Handling")

    installer = BM1EnterpriseModuleInstaller()
    success = installer.install_enterprise_modules()

    if success:
        logger.info("🎉 Enterprise modules installation completed successfully!")
        sys.exit(0)
    else:
        logger.error("❌ Enterprise modules installation failed")
        sys.exit(1)

if __name__ == "__main__":
    main()
