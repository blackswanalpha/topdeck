"""Settings manager for TopDeck disk usage monitoring."""

import os
import json
from typing import Dict, Any, Optional, Union, List
from pathlib import Path
from dataclasses import dataclass, asdict
from PyQt6.QtCore import QObject, pyqtSignal

from core.logger import get_logger


@dataclass
class DatabaseSettings:
    """Database configuration settings."""
    enabled: bool = True
    directory: str = ""  # Will be set to default if empty
    collection_interval_seconds: int = 300  # 5 minutes
    retention_detailed_days: int = 30
    retention_hourly_days: int = 365
    cleanup_interval_hours: int = 24
    aggregation_interval_hours: int = 1
    
    def __post_init__(self):
        if not self.directory:
            self.directory = os.path.expanduser('~/.topdeck/data')


@dataclass
class AlertSettings:
    """Alert configuration settings."""
    enabled: bool = True
    warning_threshold: float = 85.0
    critical_threshold: float = 95.0
    suppression_window_minutes: int = 15
    notifications_enabled: bool = True
    sound_enabled: bool = True
    desktop_notifications: bool = True
    auto_dismiss_warnings: bool = True
    auto_dismiss_after_minutes: int = 30


@dataclass
class UISettings:
    """UI configuration settings."""
    theme: str = "modern"  # modern, classic, dark
    refresh_interval_ms: int = 5000
    show_historical_data: bool = True
    show_io_stats: bool = True
    show_partition_details: bool = True
    chart_default_range: str = "Last 24 Hours"
    window_geometry: Optional[str] = None
    window_state: Optional[str] = None


@dataclass
class MonitoringSettings:
    """Monitoring configuration settings."""
    enabled_partitions: List[str] = None  # None means all partitions
    excluded_filesystems: List[str] = None
    minimum_partition_size_gb: float = 0.1
    check_interval_seconds: int = 60
    
    def __post_init__(self):
        if self.excluded_filesystems is None:
            self.excluded_filesystems = [
                'tmpfs', 'devtmpfs', 'squashfs', 'overlay', 
                'proc', 'sysfs', 'devpts', 'cgroup', 'cgroup2'
            ]


@dataclass
class ExportSettings:
    """Data export configuration settings."""
    default_format: str = "CSV"  # CSV, JSON, Excel
    default_range: str = "Last 24 Hours"
    include_io_stats: bool = True
    include_metadata: bool = True
    output_directory: str = ""  # Will be set to default if empty
    
    def __post_init__(self):
        if not self.output_directory:
            self.output_directory = os.path.expanduser('~/Downloads')


@dataclass
class TopDeckSettings:
    """Complete TopDeck settings configuration."""
    database: DatabaseSettings = None
    alerts: AlertSettings = None
    ui: UISettings = None
    monitoring: MonitoringSettings = None
    export: ExportSettings = None
    version: str = "1.0.0"
    
    def __post_init__(self):
        if self.database is None:
            self.database = DatabaseSettings()
        if self.alerts is None:
            self.alerts = AlertSettings()
        if self.ui is None:
            self.ui = UISettings()
        if self.monitoring is None:
            self.monitoring = MonitoringSettings()
        if self.export is None:
            self.export = ExportSettings()


class SettingsManager(QObject):
    """Manager for application settings and configuration."""
    
    # Signals
    settings_changed = pyqtSignal(str, object)  # section, new_value
    settings_loaded = pyqtSignal()
    settings_saved = pyqtSignal()
    
    def __init__(self, config_file: Optional[str] = None):
        super().__init__()
        self.logger = get_logger(self.__class__.__name__)
        
        # Configuration file path
        if config_file is None:
            config_dir = Path.home() / '.topdeck'
            config_dir.mkdir(exist_ok=True)
            config_file = config_dir / 'settings.json'
        
        self.config_file = Path(config_file)
        self.settings = TopDeckSettings()
        
        # Load settings
        self.load_settings()
        
        self.logger.info(f"SettingsManager initialized with config: {self.config_file}")
    
    def load_settings(self) -> bool:
        """Load settings from configuration file.
        
        Returns:
            True if settings were loaded successfully
        """
        try:
            if not self.config_file.exists():
                self.logger.info("Configuration file not found, using defaults")
                self.save_settings()  # Create default config file
                return True
            
            with open(self.config_file, 'r') as f:
                data = json.load(f)
            
            # Convert dict to settings objects
            self.settings = self._dict_to_settings(data)
            
            self.logger.info("Settings loaded successfully")
            self.settings_loaded.emit()
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to load settings: {e}")
            # Use defaults on error
            self.settings = TopDeckSettings()
            return False
    
    def save_settings(self) -> bool:
        """Save current settings to configuration file.
        
        Returns:
            True if settings were saved successfully
        """
        try:
            # Ensure config directory exists
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Convert settings to dict
            data = self._settings_to_dict(self.settings)
            
            # Write to file with pretty formatting
            with open(self.config_file, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            
            self.logger.info("Settings saved successfully")
            self.settings_saved.emit()
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to save settings: {e}")
            return False
    
    def get_database_settings(self) -> DatabaseSettings:
        """Get database settings."""
        return self.settings.database
    
    def set_database_settings(self, settings: DatabaseSettings) -> None:
        """Set database settings."""
        self.settings.database = settings
        self.settings_changed.emit('database', settings)
    
    def get_alert_settings(self) -> AlertSettings:
        """Get alert settings."""
        return self.settings.alerts
    
    def set_alert_settings(self, settings: AlertSettings) -> None:
        """Set alert settings."""
        self.settings.alerts = settings
        self.settings_changed.emit('alerts', settings)
    
    def get_ui_settings(self) -> UISettings:
        """Get UI settings."""
        return self.settings.ui
    
    def set_ui_settings(self, settings: UISettings) -> None:
        """Set UI settings."""
        self.settings.ui = settings
        self.settings_changed.emit('ui', settings)
    
    def get_monitoring_settings(self) -> MonitoringSettings:
        """Get monitoring settings."""
        return self.settings.monitoring
    
    def set_monitoring_settings(self, settings: MonitoringSettings) -> None:
        """Set monitoring settings."""
        self.settings.monitoring = settings
        self.settings_changed.emit('monitoring', settings)
    
    def get_export_settings(self) -> ExportSettings:
        """Get export settings."""
        return self.settings.export
    
    def set_export_settings(self, settings: ExportSettings) -> None:
        """Set export settings."""
        self.settings.export = settings
        self.settings_changed.emit('export', settings)
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """Get a specific setting value using dot notation.
        
        Args:
            key: Setting key in dot notation (e.g., 'database.enabled')
            default: Default value if setting not found
            
        Returns:
            Setting value or default
        """
        try:
            parts = key.split('.')
            value = self.settings
            
            for part in parts:
                if hasattr(value, part):
                    value = getattr(value, part)
                else:
                    return default
            
            return value
            
        except Exception as e:
            self.logger.error(f"Failed to get setting {key}: {e}")
            return default
    
    def set_setting(self, key: str, value: Any) -> bool:
        """Set a specific setting value using dot notation.
        
        Args:
            key: Setting key in dot notation (e.g., 'database.enabled')
            value: Value to set
            
        Returns:
            True if setting was set successfully
        """
        try:
            parts = key.split('.')
            if len(parts) < 2:
                return False
            
            # Navigate to parent object
            obj = self.settings
            for part in parts[:-1]:
                if hasattr(obj, part):
                    obj = getattr(obj, part)
                else:
                    return False
            
            # Set the value
            final_key = parts[-1]
            if hasattr(obj, final_key):
                setattr(obj, final_key, value)
                self.settings_changed.emit(parts[0], getattr(self.settings, parts[0]))
                return True
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to set setting {key}: {e}")
            return False
    
    def reset_to_defaults(self) -> None:
        """Reset all settings to defaults."""
        self.settings = TopDeckSettings()
        self.logger.info("Settings reset to defaults")
    
    def export_settings(self, file_path: str) -> bool:
        """Export settings to a file.
        
        Args:
            file_path: Path to export file
            
        Returns:
            True if export was successful
        """
        try:
            data = self._settings_to_dict(self.settings)
            
            with open(file_path, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            
            self.logger.info(f"Settings exported to: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to export settings: {e}")
            return False
    
    def import_settings(self, file_path: str) -> bool:
        """Import settings from a file.
        
        Args:
            file_path: Path to import file
            
        Returns:
            True if import was successful
        """
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            self.settings = self._dict_to_settings(data)
            
            self.logger.info(f"Settings imported from: {file_path}")
            self.settings_loaded.emit()
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to import settings: {e}")
            return False

    def _settings_to_dict(self, settings: TopDeckSettings) -> Dict[str, Any]:
        """Convert settings object to dictionary.

        Args:
            settings: Settings object to convert

        Returns:
            Dictionary representation of settings
        """
        try:
            return {
                'database': asdict(settings.database),
                'alerts': asdict(settings.alerts),
                'ui': asdict(settings.ui),
                'monitoring': asdict(settings.monitoring),
                'export': asdict(settings.export),
                'version': settings.version
            }
        except Exception as e:
            self.logger.error(f"Failed to convert settings to dict: {e}")
            return {}

    def _dict_to_settings(self, data: Dict[str, Any]) -> TopDeckSettings:
        """Convert dictionary to settings object.

        Args:
            data: Dictionary to convert

        Returns:
            Settings object
        """
        try:
            settings = TopDeckSettings()

            # Database settings
            if 'database' in data:
                db_data = data['database']
                settings.database = DatabaseSettings(**db_data)

            # Alert settings
            if 'alerts' in data:
                alert_data = data['alerts']
                settings.alerts = AlertSettings(**alert_data)

            # UI settings
            if 'ui' in data:
                ui_data = data['ui']
                settings.ui = UISettings(**ui_data)

            # Monitoring settings
            if 'monitoring' in data:
                monitoring_data = data['monitoring']
                settings.monitoring = MonitoringSettings(**monitoring_data)

            # Export settings
            if 'export' in data:
                export_data = data['export']
                settings.export = ExportSettings(**export_data)

            # Version
            if 'version' in data:
                settings.version = data['version']

            return settings

        except Exception as e:
            self.logger.error(f"Failed to convert dict to settings: {e}")
            return TopDeckSettings()

    def get_config_file_path(self) -> str:
        """Get the configuration file path.

        Returns:
            Path to configuration file
        """
        return str(self.config_file)

    def validate_settings(self) -> List[str]:
        """Validate current settings and return list of issues.

        Returns:
            List of validation error messages
        """
        issues = []

        try:
            # Validate database settings
            db = self.settings.database
            if db.collection_interval_seconds < 60:
                issues.append("Database collection interval must be at least 60 seconds")
            if db.retention_detailed_days < 1:
                issues.append("Database detailed retention must be at least 1 day")
            if db.retention_hourly_days < 7:
                issues.append("Database hourly retention must be at least 7 days")

            # Validate alert settings
            alerts = self.settings.alerts
            if not (0 <= alerts.warning_threshold <= 100):
                issues.append("Warning threshold must be between 0 and 100")
            if not (0 <= alerts.critical_threshold <= 100):
                issues.append("Critical threshold must be between 0 and 100")
            if alerts.warning_threshold >= alerts.critical_threshold:
                issues.append("Warning threshold must be less than critical threshold")

            # Validate UI settings
            ui = self.settings.ui
            if ui.refresh_interval_ms < 1000:
                issues.append("UI refresh interval must be at least 1000ms")

            # Validate monitoring settings
            monitoring = self.settings.monitoring
            if monitoring.check_interval_seconds < 30:
                issues.append("Monitoring check interval must be at least 30 seconds")
            if monitoring.minimum_partition_size_gb < 0:
                issues.append("Minimum partition size cannot be negative")

        except Exception as e:
            issues.append(f"Settings validation error: {e}")

        return issues

    def get_settings_summary(self) -> Dict[str, Any]:
        """Get a summary of current settings.

        Returns:
            Dictionary with settings summary
        """
        try:
            return {
                'config_file': str(self.config_file),
                'database_enabled': self.settings.database.enabled,
                'collection_interval': f"{self.settings.database.collection_interval_seconds}s",
                'alert_thresholds': f"{self.settings.alerts.warning_threshold}% / {self.settings.alerts.critical_threshold}%",
                'notifications_enabled': self.settings.alerts.notifications_enabled,
                'ui_theme': self.settings.ui.theme,
                'historical_data': self.settings.ui.show_historical_data,
                'monitoring_interval': f"{self.settings.monitoring.check_interval_seconds}s",
                'excluded_filesystems': len(self.settings.monitoring.excluded_filesystems),
                'version': self.settings.version
            }
        except Exception as e:
            self.logger.error(f"Failed to get settings summary: {e}")
            return {}


# Global settings manager instance
settings_manager = None

def get_settings_manager() -> Optional[SettingsManager]:
    """Get the global settings manager instance."""
    return settings_manager

def initialize_settings_manager(config_file: Optional[str] = None) -> SettingsManager:
    """Initialize the global settings manager."""
    global settings_manager
    if settings_manager is None:
        settings_manager = SettingsManager(config_file)
    return settings_manager
