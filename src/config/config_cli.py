#!/usr/bin/env python3
"""
TopDeck Configuration CLI Interface
Command-line interface for ongoing configuration management
"""

import sys
import json
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

from .config_manager import ConfigurationManager
from .topdeck_config import TopDeckConfigurator
from .hardware_setup import HardwareDetector

logger = logging.getLogger(__name__)

class TopDeckConfigCLI:
    """Command-line interface for TopDeck configuration management"""
    
    def __init__(self):
        self.config_manager = ConfigurationManager()
        self.configurator = TopDeckConfigurator()
        self.hardware_detector = HardwareDetector()
    
    def show_current_config(self):
        """Display current configuration"""
        config = self.config_manager.load_configuration()
        
        print("=" * 60)
        print("TopDeck Current Configuration")
        print("=" * 60)
        
        # Version
        print(f"Version: {config.get('version', 'Unknown')}")
        print()
        
        # Monitoring settings
        monitoring = config.get('monitoring', {})
        print("📊 Monitoring Settings:")
        print(f"  Update Interval: {monitoring.get('update_interval', 2000)}ms")
        print(f"  Disk Warning Threshold: {monitoring.get('disk_threshold_warning', 85)}%")
        print(f"  Memory Warning Threshold: {monitoring.get('memory_threshold_warning', 80)}%")
        print(f"  CPU Warning Threshold: {monitoring.get('cpu_threshold_warning', 80)}%")
        print(f"  Sensors Enabled: {monitoring.get('enable_sensors', False)}")
        print(f"  GPU Monitoring: {monitoring.get('enable_gpu_monitoring', False)}")
        print(f"  Battery Monitoring: {monitoring.get('enable_battery_monitoring', False)}")
        print()
        
        # UI settings
        ui = config.get('ui', {})
        print("🎨 UI Settings:")
        print(f"  Theme: {ui.get('theme', 'modern')}")
        print(f"  Startup View: {ui.get('startup_view', 'dashboard')}")
        print(f"  Show Splash: {ui.get('show_splash', True)}")
        print(f"  Minimize to Tray: {ui.get('minimize_to_tray', True)}")
        print(f"  Animations: {ui.get('enable_animations', True)}")
        print()
        
        # Notification settings
        notifications = config.get('notifications', {})
        print("🔔 Notification Settings:")
        print(f"  Desktop Notifications: {notifications.get('enable_desktop_notifications', True)}")
        print(f"  Sound Alerts: {notifications.get('enable_sound_alerts', True)}")
        print(f"  Timeout: {notifications.get('notification_timeout', 5000)}ms")
        print(f"  Alert Channels: {', '.join(notifications.get('alert_channels', ['desktop', 'log']))}")
        print()
        
        # Service settings
        services = config.get('services', {})
        print("⚙️ Service Settings:")
        print(f"  Auto-start: {services.get('auto_start_monitoring', True)}")
        print(f"  Background Service: {services.get('enable_background_service', False)}")
        print()
        
        print("=" * 60)
    
    def set_config_value(self, section: str, key: str, value: str):
        """Set a configuration value"""
        config = self.config_manager.load_configuration()
        
        # Parse value based on type
        parsed_value = self._parse_config_value(value)
        
        # Ensure section exists
        if section not in config:
            config[section] = {}
        
        # Set value
        config[section][key] = parsed_value
        
        # Validate and save
        is_valid, errors = self.config_manager.validate_configuration(config)
        if not is_valid:
            print(f"❌ Configuration validation failed:")
            for error in errors:
                print(f"   {error}")
            return False
        
        if self.config_manager.save_configuration(config):
            print(f"✅ Configuration updated: {section}.{key} = {parsed_value}")
            return True
        else:
            print(f"❌ Failed to save configuration")
            return False
    
    def _parse_config_value(self, value: str) -> Any:
        """Parse configuration value from string"""
        # Try to parse as JSON first
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            pass
        
        # Try boolean
        if value.lower() in ['true', 'false']:
            return value.lower() == 'true'
        
        # Try integer
        try:
            return int(value)
        except ValueError:
            pass
        
        # Try float
        try:
            return float(value)
        except ValueError:
            pass
        
        # Return as string
        return value
    
    def list_backups(self):
        """List available configuration backups"""
        backups = self.config_manager.list_backups()
        
        if not backups:
            print("No configuration backups found.")
            return
        
        print("📁 Available Configuration Backups:")
        print("-" * 60)
        
        for backup in backups:
            size_mb = backup['size'] / (1024 * 1024)
            compressed_str = " (compressed)" if backup['compressed'] else ""
            print(f"  {backup['name']}{compressed_str}")
            print(f"    Created: {backup['created'].strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"    Size: {size_mb:.2f} MB")
            print()
    
    def restore_backup(self, backup_name: str):
        """Restore configuration from backup"""
        backup_dir = self.config_manager.backup_dir
        
        # Find backup file
        backup_file = None
        for pattern in [f"{backup_name}", f"*{backup_name}*"]:
            matches = list(backup_dir.glob(pattern))
            if matches:
                backup_file = matches[0]
                break
        
        if not backup_file:
            print(f"❌ Backup '{backup_name}' not found")
            return False
        
        if self.config_manager.restore_backup(backup_file):
            print(f"✅ Configuration restored from {backup_file.name}")
            return True
        else:
            print(f"❌ Failed to restore backup")
            return False
    
    def list_templates(self):
        """List available configuration templates"""
        templates = self.config_manager.list_templates()
        
        if not templates:
            print("No configuration templates found.")
            return
        
        print("📋 Available Configuration Templates:")
        print("-" * 60)
        
        for template in templates:
            print(f"  {template['name']}")
            print(f"    Description: {template['description']}")
            print(f"    Created: {template['created']}")
            print(f"    Version: {template['version']}")
            print()
    
    def apply_template(self, template_name: str):
        """Apply a configuration template"""
        template_config = self.config_manager.load_template(template_name)
        
        if not template_config:
            print(f"❌ Template '{template_name}' not found")
            return False
        
        # Create backup before applying template
        self.config_manager.create_backup()
        
        if self.config_manager.save_configuration(template_config):
            print(f"✅ Template '{template_name}' applied successfully")
            return True
        else:
            print(f"❌ Failed to apply template")
            return False
    
    def export_config(self, export_file: str, include_system: bool = False):
        """Export configuration to file"""
        export_path = Path(export_file)
        
        if self.config_manager.export_configuration(export_path, include_system):
            print(f"✅ Configuration exported to {export_path}")
            return True
        else:
            print(f"❌ Failed to export configuration")
            return False
    
    def import_config(self, import_file: str, validate_system: bool = True):
        """Import configuration from file"""
        import_path = Path(import_file)
        
        if not import_path.exists():
            print(f"❌ Import file '{import_file}' not found")
            return False
        
        if self.config_manager.import_configuration(import_path, validate_system):
            print(f"✅ Configuration imported from {import_path}")
            return True
        else:
            print(f"❌ Failed to import configuration")
            return False
    
    def reset_config(self):
        """Reset configuration to defaults"""
        print("⚠️ This will reset all configuration to defaults.")
        response = input("Are you sure? (y/N): ")
        
        if response.lower() != 'y':
            print("Reset cancelled.")
            return False
        
        if self.config_manager.reset_to_defaults():
            print("✅ Configuration reset to defaults")
            return True
        else:
            print("❌ Failed to reset configuration")
            return False
    
    def validate_config(self):
        """Validate current configuration"""
        config = self.config_manager.load_configuration()
        is_valid, errors = self.config_manager.validate_configuration(config)
        
        if is_valid:
            print("✅ Configuration is valid")
            return True
        else:
            print("❌ Configuration validation failed:")
            for error in errors:
                print(f"   {error}")
            return False
    
    def show_system_info(self):
        """Display system information"""
        print("🔍 Detecting system information...")
        system_info = self.configurator.detect_system_info()
        
        print("=" * 60)
        print("System Information")
        print("=" * 60)
        
        print(f"Distribution: {system_info.get('distribution', 'Unknown')}")
        print(f"Version: {system_info.get('version', 'Unknown')}")
        print(f"Architecture: {system_info.get('architecture', 'Unknown')}")
        print(f"Desktop Environment: {system_info.get('desktop_environment', 'Unknown')}")
        print(f"Init System: {system_info.get('init_system', 'Unknown')}")
        print(f"Package Manager: {system_info.get('package_manager', 'Unknown')}")
        print(f"Has Sudo: {system_info.get('has_sudo', False)}")
        
        # Hardware info
        print("\n🖥️ Hardware Information:")
        hardware_info = system_info.get('hardware', {})
        print(f"CPU Cores: {hardware_info.get('cpu_cores', 'Unknown')}")
        print(f"Memory (GB): {hardware_info.get('memory_gb', 'Unknown')}")
        print(f"Has Battery: {hardware_info.get('has_battery', False)}")
        print(f"GPU Present: {hardware_info.get('gpu_present', False)}")
        print(f"Sensors Available: {hardware_info.get('sensors_available', False)}")
        
        print("=" * 60)


def create_cli_parser() -> argparse.ArgumentParser:
    """Create command line argument parser"""
    parser = argparse.ArgumentParser(
        description="TopDeck Configuration CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  topdeck-config-cli show                           # Show current configuration
  topdeck-config-cli set monitoring update_interval 1000  # Set update interval
  topdeck-config-cli set ui theme dark              # Set dark theme
  topdeck-config-cli backup list                    # List backups
  topdeck-config-cli backup restore backup_20231201 # Restore backup
  topdeck-config-cli template list                  # List templates
  topdeck-config-cli template apply "Gaming Setup" # Apply template
  topdeck-config-cli export config.json            # Export configuration
  topdeck-config-cli import config.json            # Import configuration
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Show command
    subparsers.add_parser('show', help='Show current configuration')
    
    # Set command
    set_parser = subparsers.add_parser('set', help='Set configuration value')
    set_parser.add_argument('section', help='Configuration section')
    set_parser.add_argument('key', help='Configuration key')
    set_parser.add_argument('value', help='Configuration value')
    
    # Backup commands
    backup_parser = subparsers.add_parser('backup', help='Backup management')
    backup_subparsers = backup_parser.add_subparsers(dest='backup_action')
    backup_subparsers.add_parser('list', help='List available backups')
    restore_parser = backup_subparsers.add_parser('restore', help='Restore from backup')
    restore_parser.add_argument('backup_name', help='Backup name to restore')
    
    # Template commands
    template_parser = subparsers.add_parser('template', help='Template management')
    template_subparsers = template_parser.add_subparsers(dest='template_action')
    template_subparsers.add_parser('list', help='List available templates')
    apply_parser = template_subparsers.add_parser('apply', help='Apply template')
    apply_parser.add_argument('template_name', help='Template name to apply')
    
    # Export command
    export_parser = subparsers.add_parser('export', help='Export configuration')
    export_parser.add_argument('file', help='Export file path')
    export_parser.add_argument('--include-system', action='store_true', 
                              help='Include system information')
    
    # Import command
    import_parser = subparsers.add_parser('import', help='Import configuration')
    import_parser.add_argument('file', help='Import file path')
    import_parser.add_argument('--no-validate', action='store_true',
                              help='Skip system compatibility validation')
    
    # Other commands
    subparsers.add_parser('reset', help='Reset configuration to defaults')
    subparsers.add_parser('validate', help='Validate current configuration')
    subparsers.add_parser('system', help='Show system information')
    
    # Global options
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Enable verbose logging')
    
    return parser


def main():
    """Main entry point for configuration CLI"""
    parser = create_cli_parser()
    args = parser.parse_args()
    
    # Setup logging
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.WARNING)
    
    cli = TopDeckConfigCLI()
    
    try:
        if args.command == 'show':
            cli.show_current_config()
        
        elif args.command == 'set':
            success = cli.set_config_value(args.section, args.key, args.value)
            sys.exit(0 if success else 1)
        
        elif args.command == 'backup':
            if args.backup_action == 'list':
                cli.list_backups()
            elif args.backup_action == 'restore':
                success = cli.restore_backup(args.backup_name)
                sys.exit(0 if success else 1)
        
        elif args.command == 'template':
            if args.template_action == 'list':
                cli.list_templates()
            elif args.template_action == 'apply':
                success = cli.apply_template(args.template_name)
                sys.exit(0 if success else 1)
        
        elif args.command == 'export':
            success = cli.export_config(args.file, args.include_system)
            sys.exit(0 if success else 1)
        
        elif args.command == 'import':
            success = cli.import_config(args.file, not args.no_validate)
            sys.exit(0 if success else 1)
        
        elif args.command == 'reset':
            success = cli.reset_config()
            sys.exit(0 if success else 1)
        
        elif args.command == 'validate':
            success = cli.validate_config()
            sys.exit(0 if success else 1)
        
        elif args.command == 'system':
            cli.show_system_info()
        
        else:
            parser.print_help()
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"CLI operation failed: {e}")
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
