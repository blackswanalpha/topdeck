"""Settings framework for TopDeck configuration management."""

import json
from abc import abstractmethod
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
from typing import Dict, List, Any, Optional, Callable, Union, Type
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit,
    QSpinBox, QDoubleSpinBox, QCheckBox, QComboBox, QSlider, QTextEdit,
    QPushButton, QGroupBox, QTabWidget, QScrollArea, QFrame
)
from PyQt6.QtCore import QObject, pyqtSignal, Qt
from PyQt6.QtGui import QFont

from core.logger import get_logger
from core.config_manager import config


class SettingType(Enum):
    """Setting input types."""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    CHOICE = "choice"
    RANGE = "range"
    COLOR = "color"
    FILE_PATH = "file_path"
    DIRECTORY_PATH = "directory_path"
    PASSWORD = "password"
    TEXT_AREA = "text_area"


class SettingScope(Enum):
    """Setting scopes."""
    APPLICATION = "application"
    USER_INTERFACE = "user_interface"
    MONITORING = "monitoring"
    NOTIFICATIONS = "notifications"
    PLUGINS = "plugins"
    ADVANCED = "advanced"


@dataclass
class SettingDefinition:
    """Setting definition with metadata."""
    key: str
    name: str
    description: str
    setting_type: SettingType
    scope: SettingScope
    default_value: Any
    current_value: Any = None
    choices: List[Any] = None
    min_value: Union[int, float] = None
    max_value: Union[int, float] = None
    step: Union[int, float] = None
    validator: Optional[Callable] = None
    requires_restart: bool = False
    advanced: bool = False
    readonly: bool = False
    
    def __post_init__(self):
        if self.current_value is None:
            self.current_value = self.default_value
        if self.choices is None:
            self.choices = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'key': self.key,
            'name': self.name,
            'description': self.description,
            'setting_type': self.setting_type.value,
            'scope': self.scope.value,
            'default_value': self.default_value,
            'current_value': self.current_value,
            'choices': self.choices,
            'min_value': self.min_value,
            'max_value': self.max_value,
            'step': self.step,
            'requires_restart': self.requires_restart,
            'advanced': self.advanced,
            'readonly': self.readonly
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SettingDefinition':
        """Create from dictionary."""
        return cls(
            key=data['key'],
            name=data['name'],
            description=data['description'],
            setting_type=SettingType(data['setting_type']),
            scope=SettingScope(data['scope']),
            default_value=data['default_value'],
            current_value=data.get('current_value'),
            choices=data.get('choices', []),
            min_value=data.get('min_value'),
            max_value=data.get('max_value'),
            step=data.get('step'),
            requires_restart=data.get('requires_restart', False),
            advanced=data.get('advanced', False),
            readonly=data.get('readonly', False)
        )
    
    def validate(self, value: Any) -> bool:
        """Validate setting value.
        
        Args:
            value: Value to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Type validation
            if self.setting_type == SettingType.INTEGER:
                if not isinstance(value, int):
                    return False
                if self.min_value is not None and value < self.min_value:
                    return False
                if self.max_value is not None and value > self.max_value:
                    return False
            
            elif self.setting_type == SettingType.FLOAT:
                if not isinstance(value, (int, float)):
                    return False
                if self.min_value is not None and value < self.min_value:
                    return False
                if self.max_value is not None and value > self.max_value:
                    return False
            
            elif self.setting_type == SettingType.BOOLEAN:
                if not isinstance(value, bool):
                    return False
            
            elif self.setting_type == SettingType.CHOICE:
                if value not in self.choices:
                    return False
            
            elif self.setting_type == SettingType.STRING:
                if not isinstance(value, str):
                    return False
            
            # Custom validator
            if self.validator and not self.validator(value):
                return False
            
            return True
            
        except Exception:
            return False


class SettingWidget(QWidget):
    """Base class for setting input widgets."""
    
    # Signals
    value_changed = pyqtSignal(object)  # new_value
    
    def __init__(self, setting: SettingDefinition, parent=None):
        """Initialize setting widget.
        
        Args:
            setting: Setting definition
            parent: Parent widget
        """
        super().__init__(parent)
        self.setting = setting
        self.logger = get_logger(f"SettingWidget.{setting.key}")
        
        self._setup_ui()
        self._connect_signals()
        self.set_value(setting.current_value)
    
    @abstractmethod
    def _setup_ui(self) -> None:
        """Setup widget UI."""
        pass
    
    @abstractmethod
    def _connect_signals(self) -> None:
        """Connect widget signals."""
        pass
    
    @abstractmethod
    def get_value(self) -> Any:
        """Get current widget value."""
        pass
    
    @abstractmethod
    def set_value(self, value: Any) -> None:
        """Set widget value."""
        pass
    
    def _emit_value_changed(self) -> None:
        """Emit value changed signal."""
        try:
            value = self.get_value()
            if self.setting.validate(value):
                self.value_changed.emit(value)
            else:
                self.logger.warning(f"Invalid value for {self.setting.key}: {value}")
        except Exception as e:
            self.logger.error(f"Error emitting value change: {e}")


class StringSettingWidget(SettingWidget):
    """Widget for string settings."""
    
    def _setup_ui(self) -> None:
        """Setup string input UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        if self.setting.setting_type == SettingType.PASSWORD:
            self.input = QLineEdit()
            self.input.setEchoMode(QLineEdit.EchoMode.Password)
        elif self.setting.setting_type == SettingType.TEXT_AREA:
            self.input = QTextEdit()
            self.input.setMaximumHeight(100)
        else:
            self.input = QLineEdit()
        
        layout.addWidget(self.input)
    
    def _connect_signals(self) -> None:
        """Connect input signals."""
        if isinstance(self.input, QLineEdit):
            self.input.textChanged.connect(self._emit_value_changed)
        elif isinstance(self.input, QTextEdit):
            self.input.textChanged.connect(self._emit_value_changed)
    
    def get_value(self) -> str:
        """Get current string value."""
        if isinstance(self.input, QLineEdit):
            return self.input.text()
        elif isinstance(self.input, QTextEdit):
            return self.input.toPlainText()
        return ""
    
    def set_value(self, value: Any) -> None:
        """Set string value."""
        str_value = str(value) if value is not None else ""
        if isinstance(self.input, QLineEdit):
            self.input.setText(str_value)
        elif isinstance(self.input, QTextEdit):
            self.input.setPlainText(str_value)


class NumberSettingWidget(SettingWidget):
    """Widget for numeric settings."""
    
    def _setup_ui(self) -> None:
        """Setup numeric input UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        if self.setting.setting_type == SettingType.INTEGER:
            self.input = QSpinBox()
            if self.setting.min_value is not None:
                self.input.setMinimum(int(self.setting.min_value))
            if self.setting.max_value is not None:
                self.input.setMaximum(int(self.setting.max_value))
            if self.setting.step is not None:
                self.input.setSingleStep(int(self.setting.step))
        else:  # FLOAT
            self.input = QDoubleSpinBox()
            if self.setting.min_value is not None:
                self.input.setMinimum(float(self.setting.min_value))
            if self.setting.max_value is not None:
                self.input.setMaximum(float(self.setting.max_value))
            if self.setting.step is not None:
                self.input.setSingleStep(float(self.setting.step))
            self.input.setDecimals(2)
        
        layout.addWidget(self.input)
    
    def _connect_signals(self) -> None:
        """Connect input signals."""
        self.input.valueChanged.connect(self._emit_value_changed)
    
    def get_value(self) -> Union[int, float]:
        """Get current numeric value."""
        return self.input.value()
    
    def set_value(self, value: Any) -> None:
        """Set numeric value."""
        if value is not None:
            self.input.setValue(value)


class BooleanSettingWidget(SettingWidget):
    """Widget for boolean settings."""
    
    def _setup_ui(self) -> None:
        """Setup boolean input UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.input = QCheckBox()
        layout.addWidget(self.input)
    
    def _connect_signals(self) -> None:
        """Connect input signals."""
        self.input.toggled.connect(self._emit_value_changed)
    
    def get_value(self) -> bool:
        """Get current boolean value."""
        return self.input.isChecked()
    
    def set_value(self, value: Any) -> None:
        """Set boolean value."""
        if value is not None:
            self.input.setChecked(bool(value))


class ChoiceSettingWidget(SettingWidget):
    """Widget for choice settings."""
    
    def _setup_ui(self) -> None:
        """Setup choice input UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.input = QComboBox()
        for choice in self.setting.choices:
            self.input.addItem(str(choice), choice)
        
        layout.addWidget(self.input)
    
    def _connect_signals(self) -> None:
        """Connect input signals."""
        self.input.currentTextChanged.connect(self._emit_value_changed)
    
    def get_value(self) -> Any:
        """Get current choice value."""
        return self.input.currentData()
    
    def set_value(self, value: Any) -> None:
        """Set choice value."""
        if value is not None:
            index = self.input.findData(value)
            if index >= 0:
                self.input.setCurrentIndex(index)


class RangeSettingWidget(SettingWidget):
    """Widget for range settings."""
    
    def _setup_ui(self) -> None:
        """Setup range input UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.slider = QSlider(Qt.Orientation.Horizontal)
        if self.setting.min_value is not None:
            self.slider.setMinimum(int(self.setting.min_value))
        if self.setting.max_value is not None:
            self.slider.setMaximum(int(self.setting.max_value))
        if self.setting.step is not None:
            self.slider.setSingleStep(int(self.setting.step))
        
        self.value_label = QLabel("0")
        self.value_label.setMinimumWidth(50)
        
        layout.addWidget(self.slider)
        layout.addWidget(self.value_label)
    
    def _connect_signals(self) -> None:
        """Connect input signals."""
        self.slider.valueChanged.connect(self._on_slider_changed)
    
    def _on_slider_changed(self, value: int) -> None:
        """Handle slider value change."""
        self.value_label.setText(str(value))
        self._emit_value_changed()
    
    def get_value(self) -> int:
        """Get current range value."""
        return self.slider.value()
    
    def set_value(self, value: Any) -> None:
        """Set range value."""
        if value is not None:
            self.slider.setValue(int(value))
            self.value_label.setText(str(value))


class SettingsManager(QObject):
    """Manager for application settings."""
    
    # Signals
    setting_changed = pyqtSignal(str, object)  # key, new_value
    settings_loaded = pyqtSignal()
    settings_saved = pyqtSignal()
    
    def __init__(self):
        """Initialize settings manager."""
        super().__init__()
        self.logger = get_logger(self.__class__.__name__)
        
        # Settings storage
        self.settings: Dict[str, SettingDefinition] = {}
        self.settings_by_scope: Dict[SettingScope, List[SettingDefinition]] = {}
        
        # Initialize default settings
        self._initialize_default_settings()
        
        # Load current values from config
        self._load_current_values()
    
    def register_setting(self, setting: SettingDefinition) -> None:
        """Register a setting definition.
        
        Args:
            setting: Setting definition to register
        """
        self.settings[setting.key] = setting
        
        # Add to scope mapping
        if setting.scope not in self.settings_by_scope:
            self.settings_by_scope[setting.scope] = []
        self.settings_by_scope[setting.scope].append(setting)
        
        self.logger.debug(f"Registered setting: {setting.key}")
    
    def get_setting(self, key: str) -> Optional[SettingDefinition]:
        """Get setting definition by key.
        
        Args:
            key: Setting key
            
        Returns:
            Setting definition or None if not found
        """
        return self.settings.get(key)
    
    def get_settings_by_scope(self, scope: SettingScope) -> List[SettingDefinition]:
        """Get all settings for a scope.
        
        Args:
            scope: Setting scope
            
        Returns:
            List of settings in scope
        """
        return self.settings_by_scope.get(scope, [])
    
    def get_value(self, key: str, default: Any = None) -> Any:
        """Get setting value.
        
        Args:
            key: Setting key
            default: Default value if not found
            
        Returns:
            Setting value
        """
        setting = self.settings.get(key)
        if setting:
            return setting.current_value
        return default
    
    def set_value(self, key: str, value: Any, save: bool = True) -> bool:
        """Set setting value.
        
        Args:
            key: Setting key
            value: New value
            save: Whether to save to config immediately
            
        Returns:
            True if value was set successfully, False otherwise
        """
        setting = self.settings.get(key)
        if not setting:
            self.logger.warning(f"Setting not found: {key}")
            return False
        
        if setting.readonly:
            self.logger.warning(f"Setting is readonly: {key}")
            return False
        
        if not setting.validate(value):
            self.logger.warning(f"Invalid value for {key}: {value}")
            return False
        
        # Update setting
        old_value = setting.current_value
        setting.current_value = value
        
        # Update config
        config.set(key, value)
        
        if save:
            config.save()
        
        # Emit signal
        self.setting_changed.emit(key, value)
        
        self.logger.info(f"Setting changed: {key} = {value} (was {old_value})")
        return True
    
    def reset_to_default(self, key: str) -> bool:
        """Reset setting to default value.
        
        Args:
            key: Setting key
            
        Returns:
            True if reset successfully, False otherwise
        """
        setting = self.settings.get(key)
        if not setting:
            return False
        
        return self.set_value(key, setting.default_value)
    
    def reset_all_to_defaults(self) -> None:
        """Reset all settings to default values."""
        for key in self.settings:
            self.reset_to_default(key)
    
    def export_settings(self, file_path: str) -> bool:
        """Export settings to file.
        
        Args:
            file_path: Export file path
            
        Returns:
            True if exported successfully, False otherwise
        """
        try:
            export_data = {
                'settings': {key: setting.to_dict() for key, setting in self.settings.items()},
                'export_time': datetime.now().isoformat(),
                'version': '1.0.0'
            }
            
            with open(file_path, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            self.logger.info(f"Settings exported to: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error exporting settings: {e}")
            return False
    
    def import_settings(self, file_path: str) -> bool:
        """Import settings from file.
        
        Args:
            file_path: Import file path
            
        Returns:
            True if imported successfully, False otherwise
        """
        try:
            with open(file_path, 'r') as f:
                import_data = json.load(f)
            
            settings_data = import_data.get('settings', {})
            
            for key, setting_dict in settings_data.items():
                if key in self.settings:
                    value = setting_dict.get('current_value')
                    if value is not None:
                        self.set_value(key, value, save=False)
            
            # Save all changes
            config.save()
            
            self.logger.info(f"Settings imported from: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error importing settings: {e}")
            return False

    def _initialize_default_settings(self) -> None:
        """Initialize default application settings."""
        # Application settings
        self.register_setting(SettingDefinition(
            key="app.name",
            name="Application Name",
            description="Name of the application",
            setting_type=SettingType.STRING,
            scope=SettingScope.APPLICATION,
            default_value="TopDeck",
            readonly=True
        ))

        self.register_setting(SettingDefinition(
            key="app.theme",
            name="Theme",
            description="Application theme",
            setting_type=SettingType.CHOICE,
            scope=SettingScope.USER_INTERFACE,
            default_value="default",
            choices=["default", "dark", "light", "blue"]
        ))

        # UI settings
        self.register_setting(SettingDefinition(
            key="ui.sidebar_width",
            name="Sidebar Width",
            description="Width of the sidebar in pixels",
            setting_type=SettingType.INTEGER,
            scope=SettingScope.USER_INTERFACE,
            default_value=200,
            min_value=150,
            max_value=400
        ))

        self.register_setting(SettingDefinition(
            key="ui.auto_refresh",
            name="Auto Refresh",
            description="Automatically refresh data",
            setting_type=SettingType.BOOLEAN,
            scope=SettingScope.USER_INTERFACE,
            default_value=True
        ))

        self.register_setting(SettingDefinition(
            key="ui.show_notifications",
            name="Show Notifications",
            description="Show system notifications",
            setting_type=SettingType.BOOLEAN,
            scope=SettingScope.USER_INTERFACE,
            default_value=True
        ))

        # Monitoring settings
        self.register_setting(SettingDefinition(
            key="monitoring.refresh_intervals.disk",
            name="Disk Refresh Interval",
            description="Disk monitoring refresh interval in milliseconds",
            setting_type=SettingType.INTEGER,
            scope=SettingScope.MONITORING,
            default_value=5000,
            min_value=1000,
            max_value=60000,
            step=1000
        ))

        self.register_setting(SettingDefinition(
            key="monitoring.refresh_intervals.processes",
            name="Process Refresh Interval",
            description="Process monitoring refresh interval in milliseconds",
            setting_type=SettingType.INTEGER,
            scope=SettingScope.MONITORING,
            default_value=2000,
            min_value=500,
            max_value=30000,
            step=500
        ))

        self.register_setting(SettingDefinition(
            key="monitoring.refresh_intervals.network",
            name="Network Refresh Interval",
            description="Network monitoring refresh interval in milliseconds",
            setting_type=SettingType.INTEGER,
            scope=SettingScope.MONITORING,
            default_value=1000,
            min_value=500,
            max_value=10000,
            step=500
        ))

        self.register_setting(SettingDefinition(
            key="monitoring.alert_thresholds.cpu_percent",
            name="CPU Alert Threshold",
            description="CPU usage percentage threshold for alerts",
            setting_type=SettingType.RANGE,
            scope=SettingScope.MONITORING,
            default_value=80,
            min_value=50,
            max_value=95,
            step=5
        ))

        self.register_setting(SettingDefinition(
            key="monitoring.alert_thresholds.memory_percent",
            name="Memory Alert Threshold",
            description="Memory usage percentage threshold for alerts",
            setting_type=SettingType.RANGE,
            scope=SettingScope.MONITORING,
            default_value=85,
            min_value=50,
            max_value=95,
            step=5
        ))

        # Notification settings
        self.register_setting(SettingDefinition(
            key="notifications.desktop.enabled",
            name="Desktop Notifications",
            description="Enable desktop notifications",
            setting_type=SettingType.BOOLEAN,
            scope=SettingScope.NOTIFICATIONS,
            default_value=True
        ))

        self.register_setting(SettingDefinition(
            key="notifications.sound.enabled",
            name="Sound Notifications",
            description="Enable sound notifications",
            setting_type=SettingType.BOOLEAN,
            scope=SettingScope.NOTIFICATIONS,
            default_value=True
        ))

        self.register_setting(SettingDefinition(
            key="notifications.email.enabled",
            name="Email Notifications",
            description="Enable email notifications",
            setting_type=SettingType.BOOLEAN,
            scope=SettingScope.NOTIFICATIONS,
            default_value=False
        ))

        # Plugin settings
        self.register_setting(SettingDefinition(
            key="plugins.enabled",
            name="Enable Plugins",
            description="Enable plugin system",
            setting_type=SettingType.BOOLEAN,
            scope=SettingScope.PLUGINS,
            default_value=True,
            requires_restart=True
        ))

        self.register_setting(SettingDefinition(
            key="plugins.auto_load",
            name="Auto-load Plugins",
            description="Automatically load enabled plugins on startup",
            setting_type=SettingType.BOOLEAN,
            scope=SettingScope.PLUGINS,
            default_value=True
        ))

        # Advanced settings
        self.register_setting(SettingDefinition(
            key="logging.level",
            name="Log Level",
            description="Application logging level",
            setting_type=SettingType.CHOICE,
            scope=SettingScope.ADVANCED,
            default_value="INFO",
            choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
            advanced=True,
            requires_restart=True
        ))

        self.register_setting(SettingDefinition(
            key="database.path",
            name="Database Path",
            description="Path to the notes database file",
            setting_type=SettingType.FILE_PATH,
            scope=SettingScope.ADVANCED,
            default_value="~/.local/share/topdeck/notes.db",
            advanced=True
        ))

    def _load_current_values(self) -> None:
        """Load current values from configuration."""
        for key, setting in self.settings.items():
            current_value = config.get(key, setting.default_value)
            setting.current_value = current_value


# Global settings manager instance
_settings_manager = None


def get_settings_manager() -> SettingsManager:
    """Get the global settings manager instance.

    Returns:
        SettingsManager instance
    """
    global _settings_manager
    if _settings_manager is None:
        _settings_manager = SettingsManager()
    return _settings_manager
