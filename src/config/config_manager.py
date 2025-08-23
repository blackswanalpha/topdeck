#!/usr/bin/env python3
"""
TopDeck Configuration Management System
Handles configuration validation, backup/restore, migration, and template management
"""

import os
import sys
import json
import shutil
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import logging

logger = logging.getLogger(__name__)

class ConfigurationManager:
    """Comprehensive configuration management for TopDeck"""

    def __init__(self):
        self.home_dir = Path.home()
        self.config_dir = self.home_dir / '.config' / 'topdeck'
        self.data_dir = self.home_dir / '.local' / 'share' / 'topdeck'
        self.backup_dir = self.data_dir / 'backups'
        self.templates_dir = self.data_dir / 'templates'

        # Configuration files
        self.main_config_file = self.config_dir / 'config.json'
        self.user_config_file = self.config_dir / 'user.json'
        self.system_config_file = self.config_dir / 'system.json'

        # Schema for validation
        self.config_schema = self._load_config_schema()

        # Ensure directories exist
        self._ensure_directories()

    def _ensure_directories(self):
        """Ensure all necessary directories exist"""
        directories = [
            self.config_dir,
            self.data_dir,
            self.backup_dir,
            self.templates_dir
        ]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

    def _load_config_schema(self) -> Dict:
        """Load configuration schema for validation"""
        return {
            "type": "object",
            "required": ["version", "monitoring", "ui", "notifications"],
            "properties": {
                "version": {"type": "string"},
                "monitoring": {
                    "type": "object",
                    "required": ["update_interval"],
                    "properties": {
                        "update_interval": {"type": "integer", "minimum": 1000, "maximum": 60000},
                        "disk_threshold_warning": {"type": "number", "minimum": 0, "maximum": 100},
                        "disk_threshold_critical": {"type": "number", "minimum": 0, "maximum": 100},
                        "memory_threshold_warning": {"type": "number", "minimum": 0, "maximum": 100},
                        "memory_threshold_critical": {"type": "number", "minimum": 0, "maximum": 100},
                        "cpu_threshold_warning": {"type": "number", "minimum": 0, "maximum": 100},
                        "cpu_threshold_critical": {"type": "number", "minimum": 0, "maximum": 100},
                        "enable_sensors": {"type": "boolean"},
                        "enable_gpu_monitoring": {"type": "boolean"},
                        "enable_battery_monitoring": {"type": "boolean"}
                    }
                },
                "ui": {
                    "type": "object",
                    "properties": {
                        "theme": {"type": "string", "enum": ["modern", "dark", "light", "system"]},
                        "startup_view": {"type": "string"},
                        "show_splash": {"type": "boolean"},
                        "minimize_to_tray": {"type": "boolean"},
                        "enable_animations": {"type": "boolean"},
                        "update_charts_realtime": {"type": "boolean"}
                    }
                },
                "notifications": {
                    "type": "object",
                    "properties": {
                        "enable_desktop_notifications": {"type": "boolean"},
                        "enable_sound_alerts": {"type": "boolean"},
                        "notification_timeout": {"type": "integer", "minimum": 1000, "maximum": 30000},
                        "alert_channels": {"type": "array", "items": {"type": "string"}}
                    }
                },
                "services": {
                    "type": "object",
                    "properties": {
                        "auto_start_monitoring": {"type": "boolean"},
                        "enable_background_service": {"type": "boolean"},
                        "service_update_interval": {"type": "integer", "minimum": 1000}
                    }
                },
                "plugins": {
                    "type": "object",
                    "properties": {
                        "auto_load": {"type": "boolean"},
                        "plugin_directories": {"type": "array", "items": {"type": "string"}}
                    }
                },
                "database": {
                    "type": "object",
                    "properties": {
                        "retention_days": {"type": "integer", "minimum": 1, "maximum": 365},
                        "backup_enabled": {"type": "boolean"},
                        "backup_interval_hours": {"type": "integer", "minimum": 1, "maximum": 168}
                    }
                }
            }
        }

    def validate_configuration(self, config: Dict) -> Tuple[bool, List[str]]:
        """Validate configuration against schema"""
        errors = []

        try:
            # Basic structure validation
            if not isinstance(config, dict):
                errors.append("Configuration must be a JSON object")
                return False, errors

            # Check required fields
            required_fields = self.config_schema.get("required", [])
            for field in required_fields:
                if field not in config:
                    errors.append(f"Missing required field: {field}")

            # Validate monitoring section
            if "monitoring" in config:
                monitoring = config["monitoring"]

                # Check thresholds
                warning_disk = monitoring.get("disk_threshold_warning", 85)
                critical_disk = monitoring.get("disk_threshold_critical", 95)
                if warning_disk >= critical_disk:
                    errors.append("Disk warning threshold must be less than critical threshold")

                warning_memory = monitoring.get("memory_threshold_warning", 80)
                critical_memory = monitoring.get("memory_threshold_critical", 90)
                if warning_memory >= critical_memory:
                    errors.append("Memory warning threshold must be less than critical threshold")

                warning_cpu = monitoring.get("cpu_threshold_warning", 80)
                critical_cpu = monitoring.get("cpu_threshold_critical", 95)
                if warning_cpu >= critical_cpu:
                    errors.append("CPU warning threshold must be less than critical threshold")

                # Check update interval
                update_interval = monitoring.get("update_interval", 2000)
                if not isinstance(update_interval, int) or update_interval < 1000:
                    errors.append("Update interval must be at least 1000ms")

            # Validate UI section
            if "ui" in config:
                ui = config["ui"]

                # Check theme
                theme = ui.get("theme", "modern")
                valid_themes = ["modern", "dark", "light", "system"]
                if theme not in valid_themes:
                    errors.append(f"Invalid theme: {theme}. Must be one of {valid_themes}")

            # Validate notifications section
            if "notifications" in config:
                notifications = config["notifications"]

                # Check timeout
                timeout = notifications.get("notification_timeout", 5000)
                if not isinstance(timeout, int) or timeout < 1000 or timeout > 30000:
                    errors.append("Notification timeout must be between 1000 and 30000ms")

            # Validate database section
            if "database" in config:
                database = config["database"]

                # Check retention days
                retention = database.get("retention_days", 30)
                if not isinstance(retention, int) or retention < 1 or retention > 365:
                    errors.append("Database retention must be between 1 and 365 days")

            return len(errors) == 0, errors

        except Exception as e:
            errors.append(f"Validation error: {str(e)}")
            return False, errors

    def load_configuration(self, config_file: Optional[Path] = None) -> Dict:
        """Load configuration from file"""
        if config_file is None:
            config_file = self.main_config_file

        try:
            if config_file.exists():
                with open(config_file, 'r') as f:
                    config = json.load(f)

                # Validate loaded configuration
                is_valid, errors = self.validate_configuration(config)
                if not is_valid:
                    logger.warning(f"Configuration validation errors: {errors}")
                    # Return default config if validation fails
                    return self.get_default_configuration()

                return config
            else:
                logger.info("Configuration file not found, using defaults")
                return self.get_default_configuration()

        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            return self.get_default_configuration()

    def save_configuration(self, config: Dict, config_file: Optional[Path] = None) -> bool:
        """Save configuration to file"""
        if config_file is None:
            config_file = self.main_config_file

        try:
            # Validate before saving
            is_valid, errors = self.validate_configuration(config)
            if not is_valid:
                logger.error(f"Cannot save invalid configuration: {errors}")
                return False

            # Create backup before saving
            if config_file.exists():
                self.create_backup(config_file)

            # Save configuration
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)

            logger.info(f"Configuration saved to {config_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
            return False

    def get_default_configuration(self) -> Dict:
        """Get default configuration"""
        return {
            "version": "1.0.0",
            "monitoring": {
                "update_interval": 2000,
                "disk_threshold_warning": 85.0,
                "disk_threshold_critical": 95.0,
                "memory_threshold_warning": 80.0,
                "memory_threshold_critical": 90.0,
                "cpu_threshold_warning": 80.0,
                "cpu_threshold_critical": 95.0,
                "enable_sensors": False,
                "enable_gpu_monitoring": False,
                "enable_battery_monitoring": False
            },
            "ui": {
                "theme": "modern",
                "startup_view": "dashboard",
                "show_splash": True,
                "minimize_to_tray": True,
                "enable_animations": True,
                "update_charts_realtime": True
            },
            "notifications": {
                "enable_desktop_notifications": True,
                "enable_sound_alerts": True,
                "notification_timeout": 5000,
                "alert_channels": ["desktop", "log"]
            },
            "services": {
                "auto_start_monitoring": True,
                "enable_background_service": False,
                "service_update_interval": 5000
            },
            "plugins": {
                "auto_load": True,
                "plugin_directories": [
                    str(self.data_dir / 'plugins'),
                    '/usr/share/topdeck/plugins'
                ]
            },
            "database": {
                "retention_days": 30,
                "backup_enabled": True,
                "backup_interval_hours": 24
            }
        }

    def create_backup(self, config_file: Optional[Path] = None) -> Optional[Path]:
        """Create backup of configuration"""
        if config_file is None:
            config_file = self.main_config_file

        if not config_file.exists():
            logger.warning(f"Configuration file {config_file} does not exist")
            return None

        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_name = f"{config_file.stem}_backup_{timestamp}.json"
            backup_path = self.backup_dir / backup_name

            shutil.copy2(config_file, backup_path)

            # Compress old backups
            self._compress_old_backups()

            logger.info(f"Configuration backup created: {backup_path}")
            return backup_path

        except Exception as e:
            logger.error(f"Failed to create backup: {e}")
            return None

    def _compress_old_backups(self):
        """Compress old backup files to save space"""
        try:
            import gzip

            # Find backups older than 7 days
            cutoff_date = datetime.now() - timedelta(days=7)

            for backup_file in self.backup_dir.glob('*_backup_*.json'):
                if backup_file.stat().st_mtime < cutoff_date.timestamp():
                    # Compress the backup
                    compressed_file = backup_file.with_suffix('.json.gz')

                    with open(backup_file, 'rb') as f_in:
                        with gzip.open(compressed_file, 'wb') as f_out:
                            shutil.copyfileobj(f_in, f_out)

                    # Remove original
                    backup_file.unlink()
                    logger.debug(f"Compressed backup: {compressed_file}")

            # Remove very old compressed backups (older than 30 days)
            old_cutoff = datetime.now() - timedelta(days=30)
            for compressed_file in self.backup_dir.glob('*.json.gz'):
                if compressed_file.stat().st_mtime < old_cutoff.timestamp():
                    compressed_file.unlink()
                    logger.debug(f"Removed old backup: {compressed_file}")

        except Exception as e:
            logger.warning(f"Failed to compress old backups: {e}")

    def list_backups(self) -> List[Dict]:
        """List available configuration backups"""
        backups = []

        try:
            # List JSON backups
            for backup_file in self.backup_dir.glob('*_backup_*.json'):
                stat = backup_file.stat()
                backups.append({
                    'file': backup_file,
                    'name': backup_file.name,
                    'size': stat.st_size,
                    'created': datetime.fromtimestamp(stat.st_mtime),
                    'compressed': False
                })

            # List compressed backups
            for backup_file in self.backup_dir.glob('*_backup_*.json.gz'):
                stat = backup_file.stat()
                backups.append({
                    'file': backup_file,
                    'name': backup_file.name,
                    'size': stat.st_size,
                    'created': datetime.fromtimestamp(stat.st_mtime),
                    'compressed': True
                })

            # Sort by creation date (newest first)
            backups.sort(key=lambda x: x['created'], reverse=True)

        except Exception as e:
            logger.error(f"Failed to list backups: {e}")

        return backups

    def restore_backup(self, backup_path: Path) -> bool:
        """Restore configuration from a backup"""
        if not backup_path.exists():
            logger.error(f"Backup file {backup_path} not found")
            return False

        try:
            # Create a backup of the current config before restoring
            if self.main_config_file.exists():
                self.create_backup()

            if backup_path.suffix == '.gz':
                # Decompress and restore
                import gzip
                with gzip.open(backup_path, 'rb') as f_in:
                    with open(self.main_config_file, 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
            else:
                # Direct copy
                shutil.copy2(backup_path, self.main_config_file)

            logger.info(f"Configuration restored from {backup_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to restore backup: {e}")
            return False

    def migrate_configuration(self, old_version: str, new_version: str) -> bool:
        """Migrate configuration between versions"""
        try:
            config = self.load_configuration()

            # Create backup before migration
            self.create_backup()

            # Perform version-specific migrations
            if old_version == "0.9.0" and new_version == "1.0.0":
                config = self._migrate_0_9_to_1_0(config)

            # Update version
            config["version"] = new_version

            # Save migrated configuration
            return self.save_configuration(config)

        except Exception as e:
            logger.error(f"Configuration migration failed: {e}")
            return False

    def _migrate_0_9_to_1_0(self, config: Dict) -> Dict:
        """Migrate configuration from version 0.9.0 to 1.0.0"""
        # Example migration logic

        # Add new fields with defaults
        if "database" not in config:
            config["database"] = {
                "retention_days": 30,
                "backup_enabled": True,
                "backup_interval_hours": 24
            }

        # Rename old fields
        if "ui" in config:
            ui = config["ui"]
            if "use_dark_theme" in ui:
                ui["theme"] = "dark" if ui.pop("use_dark_theme") else "light"

        # Update threshold format
        if "monitoring" in config:
            monitoring = config["monitoring"]
            for threshold_key in ["disk_threshold", "memory_threshold", "cpu_threshold"]:
                if threshold_key in monitoring:
                    old_value = monitoring.pop(threshold_key)
                    monitoring[f"{threshold_key}_warning"] = old_value
                    monitoring[f"{threshold_key}_critical"] = old_value + 10

        return config

    def create_template(self, name: str, description: str, config: Dict) -> bool:
        """Create a configuration template"""
        try:
            # Validate configuration
            is_valid, errors = self.validate_configuration(config)
            if not is_valid:
                logger.error(f"Cannot create template with invalid configuration: {errors}")
                return False

            template_data = {
                "name": name,
                "description": description,
                "created": datetime.now().isoformat(),
                "version": "1.0.0",
                "config": config
            }

            template_file = self.templates_dir / f"{name.lower().replace(' ', '_')}.json"

            with open(template_file, 'w') as f:
                json.dump(template_data, f, indent=2)

            logger.info(f"Template '{name}' created: {template_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to create template: {e}")
            return False

    def load_template(self, template_name: str) -> Optional[Dict]:
        """Load a configuration template"""
        try:
            template_file = self.templates_dir / f"{template_name.lower().replace(' ', '_')}.json"

            if not template_file.exists():
                logger.error(f"Template '{template_name}' not found")
                return None

            with open(template_file, 'r') as f:
                template_data = json.load(f)

            return template_data.get("config")

        except Exception as e:
            logger.error(f"Failed to load template: {e}")
            return None

    def list_templates(self) -> List[Dict]:
        """List available configuration templates"""
        templates = []

        try:
            for template_file in self.templates_dir.glob('*.json'):
                with open(template_file, 'r') as f:
                    template_data = json.load(f)

                templates.append({
                    'file': template_file,
                    'name': template_data.get('name', template_file.stem),
                    'description': template_data.get('description', 'No description'),
                    'created': template_data.get('created', 'Unknown'),
                    'version': template_data.get('version', 'Unknown')
                })

            # Sort by name
            templates.sort(key=lambda x: x['name'])

        except Exception as e:
            logger.error(f"Failed to list templates: {e}")

        return templates

    def delete_template(self, template_name: str) -> bool:
        """Delete a configuration template"""
        try:
            template_file = self.templates_dir / f"{template_name.lower().replace(' ', '_')}.json"

            if not template_file.exists():
                logger.error(f"Template '{template_name}' not found")
                return False

            template_file.unlink()
            logger.info(f"Template '{template_name}' deleted")
            return True

        except Exception as e:
            logger.error(f"Failed to delete template: {e}")
            return False

    def export_configuration(self, export_file: Path, include_system_info: bool = False) -> bool:
        """Export configuration to file"""
        try:
            config = self.load_configuration()

            export_data = {
                "export_info": {
                    "exported_at": datetime.now().isoformat(),
                    "topdeck_version": "1.0.0",
                    "export_version": "1.0"
                },
                "configuration": config
            }

            if include_system_info:
                # Add system information for context
                from .topdeck_config import TopDeckConfigurator
                configurator = TopDeckConfigurator()
                system_info = configurator.detect_system_info()
                export_data["system_info"] = system_info

            with open(export_file, 'w') as f:
                json.dump(export_data, f, indent=2)

            logger.info(f"Configuration exported to {export_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to export configuration: {e}")
            return False

    def import_configuration(self, import_file: Path, validate_system: bool = True) -> bool:
        """Import configuration from file"""
        try:
            if not import_file.exists():
                logger.error(f"Import file {import_file} does not exist")
                return False

            with open(import_file, 'r') as f:
                import_data = json.load(f)

            # Extract configuration
            if "configuration" in import_data:
                config = import_data["configuration"]
            else:
                # Assume the file is a direct configuration
                config = import_data

            # Validate configuration
            is_valid, errors = self.validate_configuration(config)
            if not is_valid:
                logger.error(f"Imported configuration is invalid: {errors}")
                return False

            # System compatibility check
            if validate_system and "system_info" in import_data:
                if not self._check_system_compatibility(import_data["system_info"]):
                    logger.warning("Imported configuration may not be compatible with this system")

            # Create backup before importing
            self.create_backup()

            # Save imported configuration
            return self.save_configuration(config)

        except Exception as e:
            logger.error(f"Failed to import configuration: {e}")
            return False

    def _check_system_compatibility(self, import_system_info: Dict) -> bool:
        """Check if imported configuration is compatible with current system"""
        try:
            from .topdeck_config import TopDeckConfigurator
            configurator = TopDeckConfigurator()
            current_system = configurator.detect_system_info()

            # Check critical compatibility factors
            compatibility_checks = [
                # Architecture compatibility
                current_system.get('architecture') == import_system_info.get('architecture'),
                # Desktop environment compatibility
                current_system.get('desktop_environment') == import_system_info.get('desktop_environment'),
                # Basic hardware compatibility (sensors, GPU, etc.)
                current_system.get('sensors_available') == import_system_info.get('sensors_available')
            ]

            # Return True if most checks pass
            return sum(compatibility_checks) >= len(compatibility_checks) * 0.7

        except Exception as e:
            logger.warning(f"System compatibility check failed: {e}")
            return True  # Assume compatible if check fails

    def get_configuration_hash(self, config: Optional[Dict] = None) -> str:
        """Get hash of configuration for change detection"""
        if config is None:
            config = self.load_configuration()

        try:
            # Create a normalized JSON string
            config_str = json.dumps(config, sort_keys=True, separators=(',', ':'))

            # Generate SHA-256 hash
            return hashlib.sha256(config_str.encode()).hexdigest()

        except Exception as e:
            logger.error(f"Failed to generate configuration hash: {e}")
            return ""

    def reset_to_defaults(self) -> bool:
        """Reset configuration to defaults"""
        try:
            # Create backup before reset
            self.create_backup()

            # Get default configuration
            default_config = self.get_default_configuration()

            # Save default configuration
            return self.save_configuration(default_config)

        except Exception as e:
            logger.error(f"Failed to reset configuration: {e}")
            return False
