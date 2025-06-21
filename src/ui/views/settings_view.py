"""Settings view for TopDeck configuration management."""

from typing import Dict, Any, List, Optional
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QTabWidget, QScrollArea,
    QGroupBox, QLabel, QPushButton, QCheckBox, QMessageBox, QFileDialog,
    QFrame, QSplitter, QTreeWidget, QTreeWidgetItem, QStackedWidget
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from ui.views.base_view import BaseView
from core.settings_framework import (
    get_settings_manager, SettingDefinition, SettingScope, SettingType,
    StringSettingWidget, NumberSettingWidget, BooleanSettingWidget,
    ChoiceSettingWidget, RangeSettingWidget
)


class SettingItemWidget(QWidget):
    """Widget for displaying a single setting."""
    
    # Signals
    value_changed = pyqtSignal(str, object)  # key, new_value
    
    def __init__(self, setting: SettingDefinition, parent=None):
        """Initialize setting item widget.
        
        Args:
            setting: Setting definition
            parent: Parent widget
        """
        super().__init__(parent)
        self.setting = setting
        self.input_widget = None
        
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self) -> None:
        """Setup setting item UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Setting header
        header_layout = QHBoxLayout()
        
        # Setting name
        name_label = QLabel(self.setting.name)
        name_label.setFont(QFont("", 10, QFont.Weight.Bold))
        header_layout.addWidget(name_label)
        
        # Restart required indicator
        if self.setting.requires_restart:
            restart_label = QLabel("(Restart Required)")
            restart_label.setStyleSheet("color: orange; font-style: italic;")
            header_layout.addWidget(restart_label)
        
        # Advanced indicator
        if self.setting.advanced:
            advanced_label = QLabel("(Advanced)")
            advanced_label.setStyleSheet("color: #666; font-style: italic;")
            header_layout.addWidget(advanced_label)
        
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Setting description
        if self.setting.description:
            desc_label = QLabel(self.setting.description)
            desc_label.setStyleSheet("color: #666; font-size: 9pt;")
            desc_label.setWordWrap(True)
            layout.addWidget(desc_label)
        
        # Setting input
        self.input_widget = self._create_input_widget()
        if self.input_widget:
            layout.addWidget(self.input_widget)
        
        # Default value info
        if self.setting.default_value is not None:
            default_label = QLabel(f"Default: {self.setting.default_value}")
            default_label.setStyleSheet("color: #999; font-size: 8pt;")
            layout.addWidget(default_label)
        
        # Separator
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("color: #ddd;")
        layout.addWidget(separator)
    
    def _create_input_widget(self) -> Optional[QWidget]:
        """Create appropriate input widget for setting type.
        
        Returns:
            Input widget or None
        """
        try:
            if self.setting.setting_type in [SettingType.STRING, SettingType.PASSWORD, 
                                            SettingType.TEXT_AREA, SettingType.FILE_PATH, 
                                            SettingType.DIRECTORY_PATH]:
                return StringSettingWidget(self.setting)
            
            elif self.setting.setting_type in [SettingType.INTEGER, SettingType.FLOAT]:
                return NumberSettingWidget(self.setting)
            
            elif self.setting.setting_type == SettingType.BOOLEAN:
                return BooleanSettingWidget(self.setting)
            
            elif self.setting.setting_type == SettingType.CHOICE:
                return ChoiceSettingWidget(self.setting)
            
            elif self.setting.setting_type == SettingType.RANGE:
                return RangeSettingWidget(self.setting)
            
            else:
                # Fallback to string widget
                return StringSettingWidget(self.setting)
                
        except Exception as e:
            print(f"Error creating input widget for {self.setting.key}: {e}")
            return None
    
    def _connect_signals(self) -> None:
        """Connect input widget signals."""
        if self.input_widget and hasattr(self.input_widget, 'value_changed'):
            self.input_widget.value_changed.connect(
                lambda value: self.value_changed.emit(self.setting.key, value)
            )
    
    def update_value(self, value: Any) -> None:
        """Update the displayed value.
        
        Args:
            value: New value to display
        """
        if self.input_widget and hasattr(self.input_widget, 'set_value'):
            self.input_widget.set_value(value)


class SettingsScopeWidget(QScrollArea):
    """Widget for displaying settings in a specific scope."""
    
    # Signals
    setting_changed = pyqtSignal(str, object)  # key, new_value
    
    def __init__(self, scope: SettingScope, parent=None):
        """Initialize settings scope widget.
        
        Args:
            scope: Settings scope
            parent: Parent widget
        """
        super().__init__(parent)
        self.scope = scope
        self.setting_widgets: Dict[str, SettingItemWidget] = {}
        
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Setup scope widget UI."""
        # Create scrollable content
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        # Configure scroll area
        self.setWidget(self.content_widget)
        self.setWidgetResizable(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    
    def load_settings(self, settings: List[SettingDefinition], show_advanced: bool = False) -> None:
        """Load settings for this scope.
        
        Args:
            settings: List of settings to display
            show_advanced: Whether to show advanced settings
        """
        # Clear existing widgets
        self._clear_settings()
        
        # Filter settings
        filtered_settings = []
        for setting in settings:
            if setting.scope == self.scope:
                if not setting.advanced or show_advanced:
                    filtered_settings.append(setting)
        
        # Sort settings by name
        filtered_settings.sort(key=lambda s: s.name)
        
        # Create setting widgets
        for setting in filtered_settings:
            setting_widget = SettingItemWidget(setting)
            setting_widget.value_changed.connect(self.setting_changed.emit)
            
            self.setting_widgets[setting.key] = setting_widget
            self.content_layout.addWidget(setting_widget)
        
        # Add stretch at the end
        self.content_layout.addStretch()
    
    def update_setting_value(self, key: str, value: Any) -> None:
        """Update a setting value.
        
        Args:
            key: Setting key
            value: New value
        """
        if key in self.setting_widgets:
            self.setting_widgets[key].update_value(value)
    
    def _clear_settings(self) -> None:
        """Clear all setting widgets."""
        # Remove widgets from layout
        for i in reversed(range(self.content_layout.count())):
            item = self.content_layout.itemAt(i)
            if item:
                widget = item.widget()
                if widget:
                    widget.setParent(None)
        
        # Clear widget references
        self.setting_widgets.clear()


class SettingsView(BaseView):
    """Settings view for TopDeck configuration management."""
    
    def __init__(self, parent=None):
        """Initialize settings view."""
        # Initialize components
        self.settings_manager = None
        self.scope_widgets: Dict[SettingScope, SettingsScopeWidget] = {}
        self.show_advanced = False
        
        # Call parent init
        super().__init__("Settings", parent)
        
        self._setup_settings_manager()
        self._connect_signals()
    
    def init_ui(self) -> None:
        """Initialize the settings UI."""
        # Create main layout
        main_layout = QVBoxLayout()
        
        # Toolbar
        self._create_toolbar(main_layout)
        
        # Create tab widget for different setting scopes
        self.tab_widget = QTabWidget()
        
        # Create tabs for each scope
        scope_info = [
            (SettingScope.APPLICATION, "Application", "🏠"),
            (SettingScope.USER_INTERFACE, "Interface", "🎨"),
            (SettingScope.MONITORING, "Monitoring", "📊"),
            (SettingScope.NOTIFICATIONS, "Notifications", "🔔"),
            (SettingScope.PLUGINS, "Plugins", "🔌"),
            (SettingScope.ADVANCED, "Advanced", "⚙️")
        ]
        
        for scope, name, icon in scope_info:
            scope_widget = SettingsScopeWidget(scope)
            scope_widget.setting_changed.connect(self._on_setting_changed)
            
            self.scope_widgets[scope] = scope_widget
            self.tab_widget.addTab(scope_widget, f"{icon} {name}")
        
        main_layout.addWidget(self.tab_widget)
        
        # Create container widget
        container = QWidget()
        container.setLayout(main_layout)
        self.content_layout.addWidget(container)
        
        # Load settings
        self._load_all_settings()
    
    def _create_toolbar(self, parent_layout: QVBoxLayout) -> None:
        """Create settings toolbar.
        
        Args:
            parent_layout: Parent layout to add toolbar to
        """
        toolbar_layout = QHBoxLayout()
        
        # Advanced settings toggle
        self.advanced_check = QCheckBox("Show Advanced Settings")
        self.advanced_check.toggled.connect(self._toggle_advanced_settings)
        toolbar_layout.addWidget(self.advanced_check)
        
        toolbar_layout.addStretch()
        
        # Action buttons
        reset_btn = QPushButton("🔄 Reset to Defaults")
        reset_btn.clicked.connect(self._reset_to_defaults)
        toolbar_layout.addWidget(reset_btn)
        
        export_btn = QPushButton("📤 Export Settings")
        export_btn.clicked.connect(self._export_settings)
        toolbar_layout.addWidget(export_btn)
        
        import_btn = QPushButton("📥 Import Settings")
        import_btn.clicked.connect(self._import_settings)
        toolbar_layout.addWidget(import_btn)
        
        # Add toolbar to parent layout
        toolbar_widget = QWidget()
        toolbar_widget.setLayout(toolbar_layout)
        parent_layout.addWidget(toolbar_widget)
    
    def _setup_settings_manager(self) -> None:
        """Setup the settings manager."""
        self.settings_manager = get_settings_manager()
    
    def _connect_signals(self) -> None:
        """Connect settings manager signals."""
        if self.settings_manager:
            self.settings_manager.setting_changed.connect(self._on_setting_updated)
    
    def _load_all_settings(self) -> None:
        """Load all settings into scope widgets."""
        if not self.settings_manager:
            return
        
        # Get all settings
        all_settings = list(self.settings_manager.settings.values())
        
        # Load settings for each scope
        for scope, scope_widget in self.scope_widgets.items():
            scope_widget.load_settings(all_settings, self.show_advanced)
    
    def _on_setting_changed(self, key: str, value: Any) -> None:
        """Handle setting value change.
        
        Args:
            key: Setting key
            value: New value
        """
        if self.settings_manager:
            if self.settings_manager.set_value(key, value):
                # Check if restart is required
                setting = self.settings_manager.get_setting(key)
                if setting and setting.requires_restart:
                    self.show_info(f"Setting '{setting.name}' changed. Restart required to take effect.")
                else:
                    self.show_info(f"Setting '{key}' updated")
            else:
                self.show_error(f"Failed to update setting '{key}'")
    
    def _on_setting_updated(self, key: str, value: Any) -> None:
        """Handle setting update from settings manager.
        
        Args:
            key: Setting key
            value: New value
        """
        # Update the appropriate scope widget
        setting = self.settings_manager.get_setting(key)
        if setting and setting.scope in self.scope_widgets:
            self.scope_widgets[setting.scope].update_setting_value(key, value)
    
    def _toggle_advanced_settings(self, show_advanced: bool) -> None:
        """Toggle advanced settings visibility.
        
        Args:
            show_advanced: Whether to show advanced settings
        """
        self.show_advanced = show_advanced
        self._load_all_settings()
    
    def _reset_to_defaults(self) -> None:
        """Reset all settings to default values."""
        reply = QMessageBox.question(
            self,
            "Reset Settings",
            "Are you sure you want to reset all settings to their default values?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if self.settings_manager:
                self.settings_manager.reset_all_to_defaults()
                self.show_info("All settings reset to defaults")
    
    def _export_settings(self) -> None:
        """Export settings to file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Settings",
            "topdeck_settings.json",
            "JSON Files (*.json);;All Files (*)"
        )
        
        if file_path and self.settings_manager:
            if self.settings_manager.export_settings(file_path):
                self.show_info(f"Settings exported to: {file_path}")
            else:
                self.show_error("Failed to export settings")
    
    def _import_settings(self) -> None:
        """Import settings from file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Settings",
            "",
            "JSON Files (*.json);;All Files (*)"
        )

        if file_path and self.settings_manager:
            reply = QMessageBox.question(
                self,
                "Import Settings",
                "Importing settings will overwrite current values. Continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                if self.settings_manager.import_settings(file_path):
                    self.show_info(f"Settings imported from: {file_path}")
                    self._load_all_settings()  # Reload UI
                else:
                    self.show_error("Failed to import settings")

    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new data.

        Args:
            data: New data to display (not used for settings view)
        """
        # Settings view doesn't need to update with external data
        # It manages its own data through the settings manager
        pass
