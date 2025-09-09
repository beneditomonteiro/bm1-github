#!/usr/bin/env python3
"""
install_modules.py - ENHANCED BM1 AI CODECOPILOT CE-ONLY INSTALLATION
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

class BM1OdooInstaller:
    """Enhanced Odoo CE module installer for BM1 AI CodeCopilot"""
    
    def __init__(self):
        self.db_name = os.getenv('DB_NAME', 'bm1_deploydb')
        self.host = os.getenv('HOST', 'postgres')
        self.port = int(os.getenv('PORT', 5432))
        self.user = os.getenv('USER', 'odoo')
        self.password = os.getenv('PASSWORD', '991394')
        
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
        
        # ✅ COMPREHENSIVE ENTERPRISE MODULE DETECTION
        self.enterprise_modules = {
            'account_accountant', 'account_budget', 'account_consolidation',
            'account_reports', 'enterprise_theme', 'l10n_us_reports',
            'web_enterprise', 'website_enterprise', 'hr_payroll', 
            'hr_payroll_account', 'pos_restaurant', 'pos_discount',
            'pos_preparation_display', 'helpdesk', 'stock_barcode',
            'web_cohort', 'mrp_plm', 'mrp_quality', 'quality_control',
            'documents', 'approvals', 'sign', 'voip', 'social',
            'planning', 'website_studio', 'studio', 'web_studio'
        }

    def wait_for_postgres(self, max_retries: int = 30) -> bool:
        """Enhanced PostgreSQL readiness check with detailed logging"""
        logger.info(f"🔍 Waiting for PostgreSQL at {self.host}:{self.port}")
        
        for attempt in range(max_retries):
            try:
                conn = psycopg2.connect(
                    host=self.host,
                    port=self.port,
                    database='postgres',
                    user=self.user,
                    password=self.password,
                    connect_timeout=5
                )
                conn.close()
                logger.info("✅ PostgreSQL is ready!")
                return True
            except psycopg2.OperationalError as e:
                if attempt < max_retries - 1:
                    logger.info(f"⏳ PostgreSQL not ready, attempt {attempt + 1}/{max_retries}")
                    time.sleep(2)
                else:
                    logger.error(f"❌ Failed to connect to PostgreSQL: {e}")
        
        return False

    def database_exists(self) -> bool:
        """Check if target database exists"""
        try:
            with psycopg2.connect(
                host=self.host, port=self.port, database='postgres',
                user=self.user, password=self.password
            ) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (self.db_name,))
                    exists = cursor.fetchone() is not None
                    logger.info(f"📋 Database {self.db_name} exists: {exists}")
                    return exists
        except Exception as e:
            logger.error(f"❌ Error checking database existence: {e}")
            return False

    def database_has_odoo_structure(self) -> bool:
        """Check if database has Odoo table structure"""
        try:
            with psycopg2.connect(
                host=self.host, port=self.port, database=self.db_name,
                user=self.user, password=self.password
            ) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT EXISTS (
                            SELECT 1 FROM information_schema.tables 
                            WHERE table_name = 'ir_module_module'
                        )
                    """)
                    has_structure = cursor.fetchone()[0]
                    logger.info(f"📊 Database has Odoo structure: {has_structure}")
                    return has_structure
        except Exception as e:
            logger.error(f"❌ Error checking database structure: {e}")
            return False

    def initialize_empty_database(self) -> bool:
        """Initialize empty database with base Odoo structure"""
        logger.info("🔧 Initializing empty database with Odoo base structure...")
        
        try:
            cmd = [
                'odoo',
                '-d', self.db_name,
                '-i', 'base',
                '--without-demo=all',
                '--stop-after-init',
                '--no-http',
                '--workers=0',
                '--max-cron-threads=0'
            ]
            
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                timeout=300,
                env=dict(os.environ, ODOO_DISABLE_ADDONS_UPDATE='1')
            )
            
            if result.returncode == 0:
                logger.info("✅ Database initialized successfully with base structure")
                return True
            else:
                logger.error(f"❌ Database initialization failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("❌ Database initialization timed out")
            return False
        except Exception as e:
            logger.error(f"❌ Exception during database initialization: {e}")
            return False

    def get_available_modules(self) -> Dict[str, Dict]:
        """Get all available modules with their metadata - Odoo 18 compatible"""
        try:
            with psycopg2.connect(
                host=self.host, port=self.port, database=self.db_name,
                user=self.user, password=self.password
            ) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    # ✅ FIXED: Odoo 18 compatible query without 'installable' column
                    cursor.execute("""
                        SELECT name, state, category_id, summary
                        FROM ir_module_module
                        WHERE state IN ('uninstalled', 'to install', 'installed')
                        ORDER BY name
                    """)
                    modules = {}
                    for row in cursor.fetchall():
                        modules[row['name']] = {
                            'state': row['state'],
                            'category_id': row['category_id'],
                            'summary': row['summary'] or ''
                        }
                    logger.info(f"📦 Found {len(modules)} available modules")
                    return modules
        except Exception as e:
            logger.error(f"❌ Error fetching available modules: {e}")
            return {}

    def get_installed_modules(self) -> List[str]:
        """Get list of already installed modules - Odoo 18 compatible"""
        try:
            with psycopg2.connect(
                host=self.host, port=self.port, database=self.db_name,
                user=self.user, password=self.password
            ) as conn:
                with conn.cursor() as cursor:
                    # ✅ Odoo 18 compatible query for installed modules
                    cursor.execute("""
                        SELECT name 
                        FROM ir_module_module 
                        WHERE state = 'installed'
                        ORDER BY name
                    """)
                    installed_modules = [row[0] for row in cursor.fetchall()]
                    logger.info(f"📋 Found {len(installed_modules)} installed modules")
                    return installed_modules
        except Exception as e:
            logger.error(f"❌ Error fetching installed modules: {e}")
            return []

    
    def is_enterprise_module(self, module_name: str, module_info: Dict) -> bool:
        """Enhanced enterprise detection with robust type safety and CE whitelist override"""
        try:
            # ✅ CE WHITELIST: Prevents false positives for known Community Edition modules
            ce_whitelist = {
                'base', 'web', 'mail', 'contacts', 'website',  # ← website is CE!
                'account', 'account_payment', 'l10n_us',
                'sale', 'sale_management', 'crm',
                'purchase', 'purchase_requisition', 'stock', 'delivery',
                'mrp', 'mrp_workorder',
                'hr', 'hr_holidays', 'hr_attendance', 'hr_recruitment', 'hr_expense', 'hr_timesheet',
                'point_of_sale', 'pos_loyalty',
                'project', 'website_sale', 'website_blog', 'website_payment',
                'fleet', 'maintenance', 'repair', 'survey', 'calendar',
                'portal', 'rating', 'mass_mailing', 'payment',
                'board', 'gamification', 'lunch', 'event'
            }
            
            # If module is in CE whitelist, it's definitely NOT Enterprise
            if module_name in ce_whitelist:
                return False
            
            # Check if module is in the known enterprise modules list
            if hasattr(self, 'enterprise_modules') and module_name in self.enterprise_modules:
                return True
            
            # Safely extract and process the summary field
            summary = module_info.get('summary', '')
            
            # Handle different data types for summary field
            if isinstance(summary, dict):
                # If summary is a dict, try to extract text from common keys
                summary = summary.get('description', '') or summary.get('text', '') or str(summary)
            elif summary is None:
                summary = ''
            elif not isinstance(summary, str):
                # Convert other types to string
                summary = str(summary)
            
            # Convert to lowercase for case-insensitive matching
            summary_lower = summary.lower()
            
            # Define enterprise keywords
            enterprise_keywords = ['enterprise', 'advanced', 'professional', 'premium']
            
            # Check if any enterprise keyword is present in the summary
            return any(keyword in summary_lower for keyword in enterprise_keywords)
            
        except Exception as e:
            # Log the error for debugging but don't crash the installation
            logger.warning(f"⚠️ Error checking enterprise status for {module_name}: {e}")
            return False


    def filter_ce_modules(self, available_modules: Dict, installed_modules: List[str]) -> Tuple[List[str], List[str], List[str]]:
        """Filter modules to only include installable CE modules - Odoo 18 compatible with robust error handling"""
        valid_modules = []
        skipped_modules = []
        enterprise_modules = []

        for module in self.ce_modules:
            try:
                # Skip already installed modules
                if module in installed_modules:
                    continue

                # Check if module is available in the database
                if module not in available_modules:
                    skipped_modules.append(f"{module} (not available)")
                    continue

                # Safely get module info with type checking
                module_info = available_modules.get(module, {})
                if not isinstance(module_info, dict):
                    skipped_modules.append(f"{module} (invalid module metadata)")
                    continue

                # Safely check for enterprise module
                try:
                    if self.is_enterprise_module(module, module_info):
                        enterprise_modules.append(module)
                        continue
                except Exception as e:
                    # Log warning but continue processing as CE module
                    logger.warning(f"⚠️ Error checking enterprise status for {module}: {e}")

                # Safely extract and validate state
                state = module_info.get('state')
                if not isinstance(state, str):
                    skipped_modules.append(f"{module} (invalid state type: {type(state)})")
                    continue

                # Check if module can be installed (Odoo 18 compatible states)
                if state.lower() in ['uninstalled', 'to install']:
                    valid_modules.append(module)
                else:
                    skipped_modules.append(f"{module} (state: {state})")

            except Exception as e:
                # Catch any unexpected errors for this module and continue
                logger.error(f"❌ Error processing module {module}: {e}")
                skipped_modules.append(f"{module} (processing error: {str(e)})")
                continue

        return valid_modules, skipped_modules, enterprise_modules

   

    def install_modules_batch(self, modules: List[str]) -> bool:
        """Attempt batch installation of all modules"""
        if not modules:
            return True
            
        logger.info(f"🔧 Attempting batch installation of {len(modules)} modules")
        
        try:
            cmd = [
                'odoo',
                '-d', self.db_name,
                '-i', ','.join(modules),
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
        """Fallback: install modules individually"""
        logger.info(f"🔄 Fallback: Installing {len(modules)} modules individually")
        
        successful = []
        failed = []
        
        for i, module in enumerate(modules, 1):
            logger.info(f"📦 Installing module {i}/{len(modules)}: {module}")
            
            try:
                cmd = [
                    'odoo',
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
        
        # Step 1: Wait for PostgreSQL
        if not self.wait_for_postgres():
            logger.error("❌ PostgreSQL not available - aborting installation")
            return False
        
        # Step 2: Check database exists
        if not self.database_exists():
            logger.error(f"❌ Database {self.db_name} does not exist")
            return False
        
        # Step 3: Check/Initialize database structure
        if not self.database_has_odoo_structure():
            logger.warning("⚠️ Database lacks Odoo structure - initializing...")
            if not self.initialize_empty_database():
                logger.error("❌ Failed to initialize database structure")
                return False
        
        # Step 4: Get module information
        available_modules = self.get_available_modules()
        if not available_modules:
            logger.error("❌ No available modules found")
            return False
            
        installed_modules = self.get_installed_modules()
        
        # Step 5: Filter CE modules
        valid_modules, skipped_modules, enterprise_modules = self.filter_ce_modules(
            available_modules, installed_modules
        )
        
        # Step 6: Report analysis
        logger.info(f"📊 Module Analysis:")
        logger.info(f"  ✅ Valid CE modules to install: {len(valid_modules)}")
        logger.info(f"  ⚠️ Skipped modules: {len(skipped_modules)}")
        logger.info(f"  🏢 Enterprise modules (excluded): {len(enterprise_modules)}")
        
        if valid_modules:
            logger.info(f"  📦 Modules to install: {valid_modules}")
        if skipped_modules:
            logger.info(f"  ⏭️ Skipped: {skipped_modules}")
        if enterprise_modules:
            logger.info(f"  🏢 Enterprise excluded: {enterprise_modules}")
        
        if not valid_modules:
            logger.info("✅ No new CE modules to install - all up to date")
            return True
        
        # Step 7: Attempt installation
        # Try batch first, fallback to individual
        if self.install_modules_batch(valid_modules):
            logger.info("🎉 All CE modules installed successfully via batch installation")
            return True
        
        logger.info("🔄 Batch installation failed - trying individual installation")
        successful, failed = self.install_modules_individual(valid_modules)
        
        # Step 8: Evaluate results
        success_rate = len(successful) / len(valid_modules) if valid_modules else 1
        
        logger.info(f"📊 Installation Summary:")
        logger.info(f"  ✅ Successful: {len(successful)} modules")
        logger.info(f"  ❌ Failed: {len(failed)} modules")
        logger.info(f"  📈 Success rate: {success_rate:.1%}")
        
        if successful:
            logger.info(f"  🎯 Installed: {successful}")
        if failed:
            logger.info(f"  💥 Failed: {failed}")
        
        # Consider 70%+ success rate as acceptable
        if success_rate >= 0.7:
            logger.info(f"✅ Installation considered successful ({success_rate:.1%} success rate)")
            return True
        else:
            logger.error(f"❌ Installation failed (only {success_rate:.1%} success rate)")
            return False


def main():
    """Main entry point"""
    installer = BM1OdooInstaller()
    
    try:
        success = installer.install_core_modules()
        
        if success:
            logger.info("🎉 BM1 AI CodeCopilot CE Communinty modules installation completed successfully!")
            sys.exit(0)
        else:
            logger.error("❌ BM1 AI CodeCopilot CE module installation failed")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.warning("⚠️ Installation interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"💥 Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
