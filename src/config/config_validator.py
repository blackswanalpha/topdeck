#!/usr/bin/env python3
"""
TopDeck Configuration Validator
Comprehensive validation and testing for configuration components
"""

import os
import sys
import json
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
import logging

logger = logging.getLogger(__name__)

class ConfigurationValidator:
    """Comprehensive configuration validation and testing"""

    def __init__(self):
        self.home_dir = Path.home()
        self.config_dir = self.home_dir / '.config' / 'topdeck'
        self.data_dir = self.home_dir / '.local' / 'share' / 'topdeck'
        self.cache_dir = self.home_dir / '.cache' / 'topdeck'

        self.validation_results = []
        self.test_results = []

    def run_comprehensive_validation(self) -> Tuple[bool, List[str]]:
        """Run comprehensive configuration validation"""
        logger.info("🔍 Starting comprehensive configuration validation...")

        validation_tests = [
            ("Directory structure", self._validate_directory_structure),
            ("Configuration files", self._validate_configuration_files),
            ("System permissions", self._validate_system_permissions),
            ("Service files", self._validate_service_files),
            ("Desktop integration", self._validate_desktop_integration),
            ("Script files", self._validate_script_files),
            ("Database structure", self._validate_database_structure),
            ("Hardware detection", self._validate_hardware_detection),
            ("Network connectivity", self._validate_network_connectivity),
            ("Backup system", self._validate_backup_system)
        ]

        overall_success = True
        all_errors = []

        for test_name, test_func in validation_tests:
            try:
                logger.info(f"Running validation: {test_name}")
                success, errors = test_func()

                if success:
                    logger.info(f"✅ {test_name}: PASSED")
                    self.validation_results.append(f"✅ {test_name}: PASSED")
                else:
                    logger.warning(f"❌ {test_name}: FAILED")
                    self.validation_results.append(f"❌ {test_name}: FAILED")
                    all_errors.extend(errors)
                    overall_success = False

            except Exception as e:
                logger.error(f"❌ {test_name}: ERROR - {e}")
                self.validation_results.append(f"❌ {test_name}: ERROR - {e}")
                all_errors.append(f"{test_name}: {str(e)}")
                overall_success = False

        if overall_success:
            logger.info("🎉 All configuration validation tests passed!")
        else:
            logger.warning("⚠️ Some configuration validation tests failed")

        return overall_success, all_errors

    def _validate_directory_structure(self) -> Tuple[bool, List[str]]:
        """Validate directory structure"""
        errors = []
        required_dirs = [
            self.config_dir,
            self.data_dir,
            self.cache_dir,
            self.data_dir / 'databases',
            self.data_dir / 'backups',
            self.data_dir / 'templates',
            self.cache_dir / 'logs',
            self.config_dir / 'scripts'
        ]

        for directory in required_dirs:
            if not directory.exists():
                errors.append(f"Missing directory: {directory}")
            elif not directory.is_dir():
                errors.append(f"Not a directory: {directory}")
            elif not os.access(directory, os.R_OK | os.W_OK):
                errors.append(f"Insufficient permissions: {directory}")

        return len(errors) == 0, errors

    def _validate_configuration_files(self) -> Tuple[bool, List[str]]:
        """Validate configuration files"""
        errors = []

        # Check main configuration file
        main_config = self.config_dir / 'config.json'
        if main_config.exists():
            try:
                with open(main_config, 'r') as f:
                    config = json.load(f)

                # Validate structure
                required_sections = ['version', 'monitoring', 'ui', 'notifications']
                for section in required_sections:
                    if section not in config:
                        errors.append(f"Missing configuration section: {section}")

                # Validate monitoring section
                if 'monitoring' in config:
                    monitoring = config['monitoring']

                    # Check thresholds
                    if monitoring.get('disk_threshold_warning', 85) >= monitoring.get('disk_threshold_critical', 95):
                        errors.append("Disk warning threshold must be less than critical threshold")

                    if monitoring.get('memory_threshold_warning', 80) >= monitoring.get('memory_threshold_critical', 90):
                        errors.append("Memory warning threshold must be less than critical threshold")

                    # Check update interval
                    update_interval = monitoring.get('update_interval', 2000)
                    if not isinstance(update_interval, int) or update_interval < 1000:
                        errors.append("Update interval must be at least 1000ms")

            except json.JSONDecodeError as e:
                errors.append(f"Invalid JSON in main configuration: {e}")
            except Exception as e:
                errors.append(f"Error reading main configuration: {e}")
        else:
            errors.append("Main configuration file not found")

        return len(errors) == 0, errors

    def _validate_system_permissions(self) -> Tuple[bool, List[str]]:
        """Validate system permissions"""
        errors = []

        # Check if user is in required groups
        try:
            import grp
            user_groups = [g.gr_name for g in grp.getgrall() if os.getenv('USER') in g.gr_mem]

            recommended_groups = ['plugdev', 'dialout']
            for group in recommended_groups:
                if group not in user_groups:
                    errors.append(f"User not in recommended group: {group}")
        except Exception as e:
            errors.append(f"Could not check user groups: {e}")

        # Check access to system files
        system_files = [
            '/proc/meminfo',
            '/proc/cpuinfo',
            '/proc/loadavg',
            '/sys/class/power_supply',
            '/sys/class/net'
        ]

        for file_path in system_files:
            if not os.path.exists(file_path):
                errors.append(f"System file not accessible: {file_path}")
            elif not os.access(file_path, os.R_OK):
                errors.append(f"Cannot read system file: {file_path}")

        return len(errors) == 0, errors

    def _validate_service_files(self) -> Tuple[bool, List[str]]:
        """Validate systemd service files"""
        errors = []

        # Check user service file
        user_service_dir = self.home_dir / '.config' / 'systemd' / 'user'
        service_file = user_service_dir / 'topdeck.service'

        if service_file.exists():
            try:
                with open(service_file, 'r') as f:
                    content = f.read()

                # Check for required sections
                required_sections = ['[Unit]', '[Service]', '[Install]']
                for section in required_sections:
                    if section not in content:
                        errors.append(f"Missing section in service file: {section}")

                # Check for required fields
                required_fields = ['ExecStart=', 'Type=', 'WantedBy=']
                for field in required_fields:
                    if field not in content:
                        errors.append(f"Missing field in service file: {field}")

            except Exception as e:
                errors.append(f"Error reading service file: {e}")
        else:
            errors.append("User service file not found")

        return len(errors) == 0, errors

    def _validate_desktop_integration(self) -> Tuple[bool, List[str]]:
        """Validate desktop integration"""
        errors = []

        # Check desktop entry
        desktop_file = self.home_dir / '.local' / 'share' / 'applications' / 'topdeck.desktop'
        if desktop_file.exists():
            try:
                with open(desktop_file, 'r') as f:
                    content = f.read()

                # Check for required fields
                required_fields = ['[Desktop Entry]', 'Name=', 'Exec=', 'Type=Application']
                for field in required_fields:
                    if field not in content:
                        errors.append(f"Missing field in desktop entry: {field}")

            except Exception as e:
                errors.append(f"Error reading desktop entry: {e}")
        else:
            errors.append("Desktop entry file not found")

        # Check autostart entry
        autostart_file = self.home_dir / '.config' / 'autostart' / 'topdeck.desktop'
        if not autostart_file.exists():
            errors.append("Autostart entry not found")

        return len(errors) == 0, errors

    def _validate_script_files(self) -> Tuple[bool, List[str]]:
        """Validate system integration scripts"""
        errors = []

        script_dir = self.config_dir / 'scripts'
        required_scripts = [
            'network_monitor.sh',
            'power_manager.sh',
            'notifications.sh',
            'theme_integration.sh'
        ]

        for script_name in required_scripts:
            script_file = script_dir / script_name

            if not script_file.exists():
                errors.append(f"Missing script: {script_name}")
            elif not os.access(script_file, os.X_OK):
                errors.append(f"Script not executable: {script_name}")
            else:
                # Test script syntax
                try:
                    result = subprocess.run(['bash', '-n', str(script_file)],
                                          capture_output=True, text=True, timeout=5)
                    if result.returncode != 0:
                        errors.append(f"Script syntax error in {script_name}: {result.stderr}")
                except subprocess.TimeoutExpired:
                    errors.append(f"Script syntax check timed out: {script_name}")
                except Exception as e:
                    errors.append(f"Could not check script syntax for {script_name}: {e}")

        return len(errors) == 0, errors

    def _validate_database_structure(self) -> Tuple[bool, List[str]]:
        """Validate database structure"""
        errors = []

        db_dir = self.data_dir / 'databases'
        if not db_dir.exists():
            errors.append("Database directory not found")
            return False, errors

        # Check for database files
        expected_dbs = ['config.db', 'notes.db', 'monitoring.db']
        for db_name in expected_dbs:
            db_file = db_dir / db_name
            if not db_file.exists():
                errors.append(f"Database file not found: {db_name}")
            else:
                # Test database connectivity
                try:
                    import sqlite3
                    with sqlite3.connect(db_file) as conn:
                        # Test basic query
                        conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
                except Exception as e:
                    errors.append(f"Database connectivity error for {db_name}: {e}")

        return len(errors) == 0, errors

    def _validate_hardware_detection(self) -> Tuple[bool, List[str]]:
        """Validate hardware detection capabilities"""
        errors = []
        # Check for lm-sensors
        try:
            result = subprocess.run(['sensors'], capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                if "command not found" in result.stderr.lower():
                    errors.append("`lm-sensors` is not installed. Hardware sensor monitoring will be unavailable.")
                else:
                    errors.append(f"Error running `sensors` command: {result.stderr}")
        except FileNotFoundError:
            errors.append("`lm-sensors` is not installed or not in PATH. Hardware sensor monitoring will be unavailable.")
        except subprocess.TimeoutExpired:
            errors.append("`sensors` command timed out. Hardware sensor monitoring may be slow or non-functional.")
        except Exception as e:
            errors.append(f"An unexpected error occurred while checking for `sensors`: {e}")

        return len(errors) == 0, errors

    def _validate_network_connectivity(self) -> Tuple[bool, List[str]]:
        """Validate network connectivity and monitoring"""
        errors = []

        # Test basic network connectivity
        try:
            import socket
            socket.create_connection(("8.8.8.8", 53), timeout=3)
        except Exception as e:
            errors.append(f"Network connectivity test failed: {e}")

        # Test network interface detection
        try:
            net_dir = Path('/sys/class/net')
            if net_dir.exists():
                interfaces = [iface.name for iface in net_dir.iterdir() if iface.name != 'lo']
                if not interfaces:
                    errors.append("No network interfaces detected")
            else:
                errors.append("Network interface directory not accessible")
        except Exception as e:
            errors.append(f"Network interface detection failed: {e}")

        return len(errors) == 0, errors

    def _validate_backup_system(self) -> Tuple[bool, List[str]]:
        """Validate backup system functionality"""
        errors = []

        try:
            from .config_manager import ConfigurationManager
            config_manager = ConfigurationManager()

            # Test backup creation
            backup_path = config_manager.create_backup()
            if backup_path and backup_path.exists():
                # Test backup listing
                backups = config_manager.list_backups()
                if not backups:
                    errors.append("Backup listing failed")

                # Cleanup test backup
                backup_path.unlink()
            else:
                errors.append("Backup creation failed")

        except ImportError:
            errors.append("Configuration manager module not available")
        except Exception as e:
            errors.append(f"Backup system test failed: {e}")

        return len(errors) == 0, errors

    def run_integration_tests(self) -> Tuple[bool, List[str]]:
        """Run integration tests for configuration system"""
        logger.info("🧪 Starting configuration integration tests...")

        integration_tests = [
            ("Configuration lifecycle", self._test_configuration_lifecycle),
            ("Backup and restore", self._test_backup_restore),
            ("Template management", self._test_template_management),
            ("Service integration", self._test_service_integration),
            ("Script execution", self._test_script_execution),
            ("Hardware detection", self._test_hardware_detection_integration),
            ("CLI interface", self._test_cli_interface),
            ("Configuration migration", self._test_configuration_migration)
        ]

        overall_success = True
        all_errors = []

        for test_name, test_func in integration_tests:
            try:
                logger.info(f"Running integration test: {test_name}")
                success, errors = test_func()

                if success:
                    logger.info(f"✅ {test_name}: PASSED")
                    self.test_results.append(f"✅ {test_name}: PASSED")
                else:
                    logger.warning(f"❌ {test_name}: FAILED")
                    self.test_results.append(f"❌ {test_name}: FAILED")
                    all_errors.extend(errors)
                    overall_success = False

            except Exception as e:
                logger.error(f"❌ {test_name}: ERROR - {e}")
                self.test_results.append(f"❌ {test_name}: ERROR - {e}")
                all_errors.append(f"{test_name}: {str(e)}")
                overall_success = False

        if overall_success:
            logger.info("🎉 All integration tests passed!")
        else:
            logger.warning("⚠️ Some integration tests failed")

        return overall_success, all_errors

    def _test_configuration_lifecycle(self) -> Tuple[bool, List[str]]:
        """Test complete configuration lifecycle"""
        errors = []

        try:
            from .config_manager import ConfigurationManager
            config_manager = ConfigurationManager()

            # Test loading default configuration
            default_config = config_manager.get_default_configuration()
            if not default_config:
                errors.append("Failed to get default configuration")
                return False, errors

            # Test configuration validation
            is_valid, validation_errors = config_manager.validate_configuration(default_config)
            if not is_valid:
                errors.extend([f"Default config validation: {e}" for e in validation_errors])

            # Test saving configuration
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_config_file = Path(temp_dir) / 'test_config.json'

                # Save to temporary file
                if not config_manager.save_configuration(default_config, temp_config_file):
                    errors.append("Failed to save configuration")

                # Load from temporary file
                loaded_config = config_manager.load_configuration(temp_config_file)
                if loaded_config != default_config:
                    errors.append("Loaded configuration doesn't match saved configuration")

        except Exception as e:
            errors.append(f"Configuration lifecycle test error: {e}")

        return len(errors) == 0, errors

    def _test_backup_restore(self) -> Tuple[bool, List[str]]:
        """Test backup and restore functionality"""
        errors = []

        try:
            from .config_manager import ConfigurationManager
            config_manager = ConfigurationManager()

            # Create a test configuration
            test_config = config_manager.get_default_configuration()
            test_config['test_marker'] = 'backup_test'

            # Save test configuration
            if not config_manager.save_configuration(test_config):
                errors.append("Failed to save test configuration")
                return False, errors

            # Create backup
            backup_path = config_manager.create_backup()
            if not backup_path or not backup_path.exists():
                errors.append("Failed to create backup")
                return False, errors

            # Modify configuration
            modified_config = test_config.copy()
            modified_config['test_marker'] = 'modified'
            config_manager.save_configuration(modified_config)

            # Restore backup
            if not config_manager.restore_backup(backup_path):
                errors.append("Failed to restore backup")
            else:
                # Verify restoration
                restored_config = config_manager.load_configuration()
                if restored_config.get('test_marker') != 'backup_test':
                    errors.append("Backup restoration verification failed")

            # Cleanup
            if backup_path.exists():
                backup_path.unlink()

        except Exception as e:
            errors.append(f"Backup/restore test error: {e}")

        return len(errors) == 0, errors

    def _test_template_management(self) -> Tuple[bool, List[str]]:
        """Test template management functionality"""
        errors = []

        try:
            from .config_manager import ConfigurationManager
            config_manager = ConfigurationManager()

            # Create test template
            test_config = config_manager.get_default_configuration()
            test_config['template_test'] = True

            template_name = "Test Template"
            template_description = "Test template for validation"

            if not config_manager.create_template(template_name, template_description, test_config):
                errors.append("Failed to create template")
                return False, errors

            # List templates
            templates = config_manager.list_templates()
            test_template = None
            for template in templates:
                if template['name'] == template_name:
                    test_template = template
                    break

            if not test_template:
                errors.append("Created template not found in list")

            # Load template
            loaded_template = config_manager.load_template(template_name)
            if not loaded_template or not loaded_template.get('template_test'):
                errors.append("Failed to load template or template data incorrect")

            # Delete template
            if not config_manager.delete_template(template_name):
                errors.append("Failed to delete template")

        except Exception as e:
            errors.append(f"Template management test error: {e}")

        return len(errors) == 0, errors

    def _test_service_integration(self) -> Tuple[bool, List[str]]:
        """Test systemd service integration"""
        errors = []

        try:
            # Check if systemd is available
            result = subprocess.run(['systemctl', '--user', '--version'],
                                  capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                errors.append("systemd user services not available")
                return False, errors

            # Check service file exists
            service_file = self.home_dir / '.config' / 'systemd' / 'user' / 'topdeck.service'
            if not service_file.exists():
                errors.append("Service file not found")
                return False, errors

            # Test service file syntax
            result = subprocess.run(['systemd-analyze', 'verify', str(service_file)],
                                  capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                errors.append(f"Service file validation failed: {result.stderr}")

        except subprocess.TimeoutExpired:
            errors.append("Service integration test timed out")
        except Exception as e:
            errors.append(f"Service integration test error: {e}")

        return len(errors) == 0, errors

    def _test_script_execution(self) -> Tuple[bool, List[str]]:
        """Test system integration script execution"""
        errors = []

        script_dir = self.config_dir / 'scripts'
        test_scripts = [
            ('network_monitor.sh', 'test'),
            ('power_manager.sh', 'test'),
            ('notifications.sh', 'test'),
            ('theme_integration.sh', 'test')
        ]

        for script_name, test_arg in test_scripts:
            script_path = script_dir / script_name

            if not script_path.exists():
                errors.append(f"Script not found: {script_name}")
                continue

            try:
                result = subprocess.run([str(script_path), test_arg],
                                      capture_output=True, text=True, timeout=15)

                if result.returncode != 0:
                    errors.append(f"Script execution failed for {script_name}: {result.stderr}")

            except subprocess.TimeoutExpired:
                errors.append(f"Script execution timed out: {script_name}")
            except Exception as e:
                errors.append(f"Script execution error for {script_name}: {e}")

        return len(errors) == 0, errors

    def _test_hardware_detection_integration(self) -> Tuple[bool, List[str]]:
        """Test hardware detection integration"""
        errors = []

        try:
            from .hardware_setup import HardwareDetector
            detector = HardwareDetector()

            # Test comprehensive hardware detection
            hardware_info = detector.detect_all_hardware()

            # Verify basic hardware info is detected
            required_sections = ['cpu', 'memory', 'storage', 'network']
            for section in required_sections:
                if section not in hardware_info:
                    errors.append(f"Hardware detection missing section: {section}")
                elif not hardware_info[section]:
                    errors.append(f"Hardware detection empty for section: {section}")

            # Test hardware report generation
            report = detector.generate_hardware_report()
            if not report or len(report) < 100:
                errors.append("Hardware report generation failed or too short")

        except ImportError:
            errors.append("Hardware detection module not available")
        except Exception as e:
            errors.append(f"Hardware detection integration error: {e}")

        return len(errors) == 0, errors

    def _test_cli_interface(self) -> Tuple[bool, List[str]]:
        """Test CLI interface functionality"""
        errors = []

        try:
            # Test CLI help
            cli_script = Path(__file__).parent.parent.parent / 'topdeck-config-cli'
            if not cli_script.exists():
                errors.append("CLI script not found")
                return False, errors

            # Test CLI help command
            result = subprocess.run([str(cli_script), '--help'],
                                  capture_output=True, text=True, timeout=10)

            if result.returncode != 0:
                errors.append(f"CLI help command failed: {result.stderr}")
            elif 'usage:' not in result.stdout.lower():
                errors.append("CLI help output doesn't contain usage information")

        except subprocess.TimeoutExpired:
            errors.append("CLI interface test timed out")
        except Exception as e:
            errors.append(f"CLI interface test error: {e}")

        return len(errors) == 0, errors

    def _test_configuration_migration(self) -> Tuple[bool, List[str]]:
        """Test configuration migration functionality"""
        errors = []

        try:
            from .config_manager import ConfigurationManager
            config_manager = ConfigurationManager()

            # Create old version config
            old_config = {
                "version": "0.9.0",
                "monitoring": {
                    "update_interval": 2000,
                    "disk_threshold": 85,
                    "memory_threshold": 80
                },
                "ui": {
                    "use_dark_theme": True
                }
            }

            # Test migration
            if config_manager.migrate_configuration("0.9.0", "1.0.0"):
                # Verify migration worked
                migrated_config = config_manager.load_configuration()

                # Check version was updated
                if migrated_config.get('version') != '1.0.0':
                    errors.append("Configuration version not updated during migration")

                # Check new structure
                if 'database' not in migrated_config:
                    errors.append("Migration didn't add new database section")

            else:
                errors.append("Configuration migration failed")

        except Exception as e:
            errors.append(f"Configuration migration test error: {e}")

        return len(errors) == 0, errors

    def generate_validation_report(self) -> str:
        """Generate comprehensive validation report"""
        report = []
        report.append("=" * 80)
        report.append("TopDeck Configuration Validation Report")
        report.append("=" * 80)
        report.append(f"Generated: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")

        # Validation results
        if self.validation_results:
            report.append("📋 Validation Results:")
            report.append("-" * 40)
            for result in self.validation_results:
                report.append(f"  {result}")
            report.append("")

        # Test results
        if self.test_results:
            report.append("🧪 Integration Test Results:")
            report.append("-" * 40)
            for result in self.test_results:
                report.append(f"  {result}")
            report.append("")

        # Summary
        validation_passed = sum(1 for r in self.validation_results if "PASSED" in r)
        validation_total = len(self.validation_results)
        test_passed = sum(1 for r in self.test_results if "PASSED" in r)
        test_total = len(self.test_results)

        report.append("📊 Summary:")
        report.append("-" * 40)
        report.append(f"  Validation Tests: {validation_passed}/{validation_total} passed")
        report.append(f"  Integration Tests: {test_passed}/{test_total} passed")

        overall_success = (validation_passed == validation_total and test_passed == test_total)
        status = "✅ PASSED" if overall_success else "❌ FAILED"
        report.append(f"  Overall Status: {status}")

        report.append("")
        report.append("=" * 80)

        return "\n".join(report)


def main():
    """Main entry point for configuration validation"""
    import argparse

    parser = argparse.ArgumentParser(description="TopDeck Configuration Validator")
    parser.add_argument('--validation-only', action='store_true',
                       help='Run validation tests only')
    parser.add_argument('--integration-only', action='store_true',
                       help='Run integration tests only')
    parser.add_argument('--report', action='store_true',
                       help='Generate detailed report')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Enable verbose logging')

    args = parser.parse_args()

    # Setup logging
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG,
                          format='%(asctime)s - %(levelname)s - %(message)s')
    else:
        logging.basicConfig(level=logging.INFO,
                          format='%(levelname)s - %(message)s')

    validator = ConfigurationValidator()

    overall_success = True

    try:
        if not args.integration_only:
            # Run validation tests
            validation_success, validation_errors = validator.run_comprehensive_validation()
            if not validation_success:
                overall_success = False
                print("\n❌ Validation Errors:")
                for error in validation_errors:
                    print(f"  - {error}")

        if not args.validation_only:
            # Run integration tests
            integration_success, integration_errors = validator.run_integration_tests()
            if not integration_success:
                overall_success = False
                print("\n❌ Integration Test Errors:")
                for error in integration_errors:
                    print(f"  - {error}")

        if args.report:
            # Generate and display report
            report = validator.generate_validation_report()
            print("\n" + report)

        if overall_success:
            print("\n🎉 All tests passed successfully!")
        else:
            print("\n⚠️ Some tests failed. Check the output above for details.")

        sys.exit(0 if overall_success else 1)

    except KeyboardInterrupt:
        print("\nValidation cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Validation failed with error: {e}")
        print(f"❌ Validation failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
