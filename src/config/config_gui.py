#!/usr/bin/env python3
"""
TopDeck Configuration GUI Interface
Graphical interface for ongoing configuration management
"""

import sys
import json
from pathlib import Path
from typing import Dict, List, Optional, Any

try:
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QLabel, QPushButton, QTabWidget, QGroupBox, QGridLayout,
        QSpinBox, QDoubleSpinBox, QComboBox, QCheckBox, QLineEdit,
        QTextEdit, QFileDialog, QMessageBox, QListWidget, QListWidgetItem,
        QSplitter, QFrame, QScrollArea, QProgressBar, QSlider
    )
    from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
    from PyQt6.QtGui import QFont, QIcon, QPalette, QColor
except ImportError:
    print("PyQt6 not available. Configuration GUI requires PyQt6.")
    sys.exit(1)

from .config_manager import ConfigurationManager
from .topdeck_config import TopDeckConfigurator

class ConfigurationGUI(QMainWindow):
    """Main configuration GUI window"""

    def __init__(self):
        super().__init__()
        self.config_manager = ConfigurationManager()
        self.configurator = TopDeckConfigurator()
        self.current_config = self.config_manager.load_configuration()

        self.init_ui()
        self.load_current_config()

    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("TopDeck Configuration")
        self.setGeometry(100, 100, 900, 700)

        # Apply modern styling
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QTabWidget::pane {
                border: 1px solid #c0c0c0;
                background-color: white;
            }
            QTabBar::tab {
                background-color: #e0e0e0;
                padding: 8px 16px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: white;
                border-bottom: 2px solid #3498db;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:pressed {
                background-color: #21618c;
            }
        """)

        # Create central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout()
        central_widget.setLayout(layout)

        # Create tab widget
        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)

        # Create tabs
        self.create_monitoring_tab()
        self.create_ui_tab()
        self.create_notifications_tab()
        self.create_services_tab()
        self.create_backup_tab()
        self.create_templates_tab()

        # Create button bar
        self.create_button_bar(layout)

    def create_monitoring_tab(self):
        """Create monitoring configuration tab"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)

        # Update interval
        interval_group = QGroupBox("Update Settings")
        interval_layout = QGridLayout()

        interval_layout.addWidget(QLabel("Update Interval (ms):"), 0, 0)
        self.update_interval = QSpinBox()
        self.update_interval.setRange(1000, 60000)
        self.update_interval.setSingleStep(1000)
        interval_layout.addWidget(self.update_interval, 0, 1)

        interval_group.setLayout(interval_layout)
        layout.addWidget(interval_group)

        # Thresholds
        threshold_group = QGroupBox("Alert Thresholds (%)")
        threshold_layout = QGridLayout()

        # Disk thresholds
        threshold_layout.addWidget(QLabel("Disk Warning:"), 0, 0)
        self.disk_warning = QDoubleSpinBox()
        self.disk_warning.setRange(0, 100)
        self.disk_warning.setSuffix("%")
        threshold_layout.addWidget(self.disk_warning, 0, 1)

        threshold_layout.addWidget(QLabel("Disk Critical:"), 0, 2)
        self.disk_critical = QDoubleSpinBox()
        self.disk_critical.setRange(0, 100)
        self.disk_critical.setSuffix("%")
        threshold_layout.addWidget(self.disk_critical, 0, 3)

        # Memory thresholds
        threshold_layout.addWidget(QLabel("Memory Warning:"), 1, 0)
        self.memory_warning = QDoubleSpinBox()
        self.memory_warning.setRange(0, 100)
        self.memory_warning.setSuffix("%")
        threshold_layout.addWidget(self.memory_warning, 1, 1)

        threshold_layout.addWidget(QLabel("Memory Critical:"), 1, 2)
        self.memory_critical = QDoubleSpinBox()
        self.memory_critical.setRange(0, 100)
        self.memory_critical.setSuffix("%")
        threshold_layout.addWidget(self.memory_critical, 1, 3)

        # CPU thresholds
        threshold_layout.addWidget(QLabel("CPU Warning:"), 2, 0)
        self.cpu_warning = QDoubleSpinBox()
        self.cpu_warning.setRange(0, 100)
        self.cpu_warning.setSuffix("%")
        threshold_layout.addWidget(self.cpu_warning, 2, 1)

        threshold_layout.addWidget(QLabel("CPU Critical:"), 2, 2)
        self.cpu_critical = QDoubleSpinBox()
        self.cpu_critical.setRange(0, 100)
        self.cpu_critical.setSuffix("%")
        threshold_layout.addWidget(self.cpu_critical, 2, 3)

        threshold_group.setLayout(threshold_layout)
        layout.addWidget(threshold_group)

        # Feature toggles
        features_group = QGroupBox("Monitoring Features")
        features_layout = QVBoxLayout()

        self.enable_sensors = QCheckBox("Enable Hardware Sensors")
        features_layout.addWidget(self.enable_sensors)

        self.enable_gpu = QCheckBox("Enable GPU Monitoring")
        features_layout.addWidget(self.enable_gpu)

        self.enable_battery = QCheckBox("Enable Battery Monitoring")
        features_layout.addWidget(self.enable_battery)

        features_group.setLayout(features_layout)
        layout.addWidget(features_group)

        layout.addStretch()
        self.tab_widget.addTab(tab, "📊 Monitoring")

    def create_ui_tab(self):
        """Create UI configuration tab"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)

        # Theme settings
        theme_group = QGroupBox("Appearance")
        theme_layout = QGridLayout()

        theme_layout.addWidget(QLabel("Theme:"), 0, 0)
        self.theme = QComboBox()
        self.theme.addItems(["modern", "dark", "light", "system"])
        theme_layout.addWidget(self.theme, 0, 1)

        theme_layout.addWidget(QLabel("Startup View:"), 1, 0)
        self.startup_view = QComboBox()
        self.startup_view.addItems(["dashboard", "disk_usage", "processes", "network"])
        theme_layout.addWidget(self.startup_view, 1, 1)

        theme_group.setLayout(theme_layout)
        layout.addWidget(theme_group)

        # Behavior settings
        behavior_group = QGroupBox("Behavior")
        behavior_layout = QVBoxLayout()

        self.show_splash = QCheckBox("Show Splash Screen on Startup")
        behavior_layout.addWidget(self.show_splash)

        self.minimize_tray = QCheckBox("Minimize to System Tray")
        behavior_layout.addWidget(self.minimize_tray)

        self.enable_animations = QCheckBox("Enable UI Animations")
        behavior_layout.addWidget(self.enable_animations)

        self.realtime_charts = QCheckBox("Update Charts in Real-time")
        behavior_layout.addWidget(self.realtime_charts)

        behavior_group.setLayout(behavior_layout)
        layout.addWidget(behavior_group)

        layout.addStretch()
        self.tab_widget.addTab(tab, "🎨 Interface")

    def create_notifications_tab(self):
        """Create notifications configuration tab"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)

        # Notification settings
        notification_group = QGroupBox("Notification Settings")
        notification_layout = QGridLayout()

        self.desktop_notifications = QCheckBox("Enable Desktop Notifications")
        notification_layout.addWidget(self.desktop_notifications, 0, 0, 1, 2)

        self.sound_alerts = QCheckBox("Enable Sound Alerts")
        notification_layout.addWidget(self.sound_alerts, 1, 0, 1, 2)

        notification_layout.addWidget(QLabel("Timeout (seconds):"), 2, 0)
        self.notification_timeout = QSpinBox()
        self.notification_timeout.setRange(1, 30)
        notification_layout.addWidget(self.notification_timeout, 2, 1)

        notification_group.setLayout(notification_layout)
        layout.addWidget(notification_group)

        # Alert channels
        channels_group = QGroupBox("Alert Channels")
        channels_layout = QVBoxLayout()

        self.alert_desktop = QCheckBox("Desktop Notifications")
        channels_layout.addWidget(self.alert_desktop)

        self.alert_log = QCheckBox("Log File")
        channels_layout.addWidget(self.alert_log)

        self.alert_email = QCheckBox("Email (if configured)")
        channels_layout.addWidget(self.alert_email)

        channels_group.setLayout(channels_layout)
        layout.addWidget(channels_group)

        layout.addStretch()
        self.tab_widget.addTab(tab, "🔔 Notifications")

    def create_services_tab(self):
        """Create services configuration tab"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)

        # Service settings
        service_group = QGroupBox("Service Settings")
        service_layout = QVBoxLayout()

        self.auto_start = QCheckBox("Start TopDeck automatically on login")
        service_layout.addWidget(self.auto_start)

        self.background_service = QCheckBox("Enable background monitoring service")
        service_layout.addWidget(self.background_service)

    def load_current_config(self):
        """Load current configuration into UI elements"""
        config = self.current_config

        # Monitoring settings
        monitoring = config.get('monitoring', {})
        self.update_interval.setValue(monitoring.get('update_interval', 2000))
        self.disk_warning.setValue(monitoring.get('disk_threshold_warning', 85))
        self.disk_critical.setValue(monitoring.get('disk_threshold_critical', 95))
        self.memory_warning.setValue(monitoring.get('memory_threshold_warning', 80))
        self.memory_critical.setValue(monitoring.get('memory_threshold_critical', 90))
        self.cpu_warning.setValue(monitoring.get('cpu_threshold_warning', 80))
        self.cpu_critical.setValue(monitoring.get('cpu_threshold_critical', 95))
        self.enable_sensors.setChecked(monitoring.get('enable_sensors', False))
        self.enable_gpu.setChecked(monitoring.get('enable_gpu_monitoring', False))
        self.enable_battery.setChecked(monitoring.get('enable_battery_monitoring', False))

        # UI settings
        ui = config.get('ui', {})
        self.theme.setCurrentText(ui.get('theme', 'modern'))
        self.startup_view.setCurrentText(ui.get('startup_view', 'dashboard'))
        self.show_splash.setChecked(ui.get('show_splash', True))
        self.minimize_tray.setChecked(ui.get('minimize_to_tray', True))
        self.enable_animations.setChecked(ui.get('enable_animations', True))
        self.realtime_charts.setChecked(ui.get('update_charts_realtime', True))

        # Notification settings
        notifications = config.get('notifications', {})
        self.desktop_notifications.setChecked(notifications.get('enable_desktop_notifications', True))
        self.sound_alerts.setChecked(notifications.get('enable_sound_alerts', True))
        self.notification_timeout.setValue(notifications.get('notification_timeout', 5000) // 1000)

        # Alert channels
        alert_channels = notifications.get('alert_channels', ['desktop', 'log'])
        self.alert_desktop.setChecked('desktop' in alert_channels)
        self.alert_log.setChecked('log' in alert_channels)
        self.alert_email.setChecked('email' in alert_channels)

        # Service settings
        services = config.get('services', {})
        self.auto_start.setChecked(services.get('auto_start_monitoring', True))
        self.background_service.setChecked(services.get('enable_background_service', False))

        # Database settings
        database = config.get('database', {})
        self.retention_days.setValue(database.get('retention_days', 30))
        self.backup_enabled.setChecked(database.get('backup_enabled', True))
        self.backup_interval.setValue(database.get('backup_interval_hours', 24))

        # Load backup and template lists
        self.refresh_backup_list()
        self.refresh_template_list()

    def get_config_from_ui(self) -> Dict:
        """Get configuration from UI elements"""
        # Build alert channels list
        alert_channels = []
        if self.alert_desktop.isChecked():
            alert_channels.append('desktop')
        if self.alert_log.isChecked():
            alert_channels.append('log')
        if self.alert_email.isChecked():
            alert_channels.append('email')

        config = {
            'version': self.current_config.get('version', '1.0.0'),
            'monitoring': {
                'update_interval': self.update_interval.value(),
                'disk_threshold_warning': self.disk_warning.value(),
                'disk_threshold_critical': self.disk_critical.value(),
                'memory_threshold_warning': self.memory_warning.value(),
                'memory_threshold_critical': self.memory_critical.value(),
                'cpu_threshold_warning': self.cpu_warning.value(),
                'cpu_threshold_critical': self.cpu_critical.value(),
                'enable_sensors': self.enable_sensors.isChecked(),
                'enable_gpu_monitoring': self.enable_gpu.isChecked(),
                'enable_battery_monitoring': self.enable_battery.isChecked()
            },
            'ui': {
                'theme': self.theme.currentText(),
                'startup_view': self.startup_view.currentText(),
                'show_splash': self.show_splash.isChecked(),
                'minimize_to_tray': self.minimize_tray.isChecked(),
                'enable_animations': self.enable_animations.isChecked(),
                'update_charts_realtime': self.realtime_charts.isChecked()
            },
            'notifications': {
                'enable_desktop_notifications': self.desktop_notifications.isChecked(),
                'enable_sound_alerts': self.sound_alerts.isChecked(),
                'notification_timeout': self.notification_timeout.value() * 1000,
                'alert_channels': alert_channels
            },
            'services': {
                'auto_start_monitoring': self.auto_start.isChecked(),
                'enable_background_service': self.background_service.isChecked()
            },
            'database': {
                'retention_days': self.retention_days.value(),
                'backup_enabled': self.backup_enabled.isChecked(),
                'backup_interval_hours': self.backup_interval.value()
            }
        }

        # Preserve other sections from current config
        for section in ['plugins']:
            if section in self.current_config:
                config[section] = self.current_config[section]

        return config

    def apply_changes(self):
        """Apply configuration changes"""
        config = self.get_config_from_ui()

        # Validate configuration
        is_valid, errors = self.config_manager.validate_configuration(config)
        if not is_valid:
            error_msg = "Configuration validation failed:\n\n" + "\n".join(errors)
            QMessageBox.critical(self, "Validation Error", error_msg)
            return

        # Save configuration
        if self.config_manager.save_configuration(config):
            QMessageBox.information(self, "Success", "Configuration saved successfully!")
            self.current_config = config
        else:
            QMessageBox.critical(self, "Error", "Failed to save configuration.")

    def validate_config(self):
        """Validate current configuration"""
        config = self.get_config_from_ui()
        is_valid, errors = self.config_manager.validate_configuration(config)

        if is_valid:
            QMessageBox.information(self, "Validation", "Configuration is valid!")
        else:
            error_msg = "Configuration validation failed:\n\n" + "\n".join(errors)
            QMessageBox.warning(self, "Validation Errors", error_msg)

    def reset_config(self):
        """Reset configuration to defaults"""
        reply = QMessageBox.question(self, "Reset Configuration",
                                    "This will reset all settings to defaults. Are you sure?",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if reply == QMessageBox.StandardButton.Yes:
            if self.config_manager.reset_to_defaults():
                self.current_config = self.config_manager.load_configuration()
                self.load_current_config()
                QMessageBox.information(self, "Success", "Configuration reset to defaults!")
            else:
                QMessageBox.critical(self, "Error", "Failed to reset configuration.")

    def refresh_backup_list(self):
        """Refresh the backup list"""
        self.backup_list.clear()
        backups = self.config_manager.list_backups()

        for backup in backups:
            item_text = f"{backup['name']} ({backup['created'].strftime('%Y-%m-%d %H:%M')})"
            if backup['compressed']:
                item_text += " [compressed]"

            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, backup)
            self.backup_list.addItem(item)

    def create_backup(self):
        """Create a new configuration backup"""
        backup_path = self.config_manager.create_backup()
        if backup_path:
            self.refresh_backup_list()
            QMessageBox.information(self, "Success", f"Backup created: {backup_path.name}")
        else:
            QMessageBox.critical(self, "Error", "Failed to create backup.")

    def restore_backup(self):
        """Restore selected backup"""
        current_item = self.backup_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "No Selection", "Please select a backup to restore.")
            return

        backup_data = current_item.data(Qt.ItemDataRole.UserRole)
        backup_file = backup_data['file']

        reply = QMessageBox.question(self, "Restore Backup",
                                    f"Restore configuration from {backup_data['name']}?",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if reply == QMessageBox.StandardButton.Yes:
            if self.config_manager.restore_backup(backup_file):
                self.current_config = self.config_manager.load_configuration()
                self.load_current_config()
                QMessageBox.information(self, "Success", "Configuration restored successfully!")
            else:
                QMessageBox.critical(self, "Error", "Failed to restore backup.")

    def delete_backup(self):
        """Delete selected backup"""
        current_item = self.backup_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "No Selection", "Please select a backup to delete.")
            return

        backup_data = current_item.data(Qt.ItemDataRole.UserRole)
        backup_file = backup_data['file']

        reply = QMessageBox.question(self, "Delete Backup",
                                    f"Delete backup {backup_data['name']}?",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if reply == QMessageBox.StandardButton.Yes:
            try:
                backup_file.unlink()
                self.refresh_backup_list()
                QMessageBox.information(self, "Success", "Backup deleted successfully!")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to delete backup: {e}")

    def export_config(self):
        """Export configuration to file"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Configuration", "topdeck_config.json",
            "JSON Files (*.json);;All Files (*)"
        )

        if file_path:
            if self.config_manager.export_configuration(Path(file_path), True):
                QMessageBox.information(self, "Success", f"Configuration exported to {file_path}")
            else:
                QMessageBox.critical(self, "Error", "Failed to export configuration.")

    def import_config(self):
        """Import configuration from file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Import Configuration", "",
            "JSON Files (*.json);;All Files (*)"
        )

        if file_path:
            reply = QMessageBox.question(self, "Import Configuration",
                                        "This will replace your current configuration. Continue?",
                                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

            if reply == QMessageBox.StandardButton.Yes:
                if self.config_manager.import_configuration(Path(file_path)):
                    self.current_config = self.config_manager.load_configuration()
                    self.load_current_config()
                    QMessageBox.information(self, "Success", "Configuration imported successfully!")
                else:
                    QMessageBox.critical(self, "Error", "Failed to import configuration.")

    def refresh_template_list(self):
        """Refresh the template list"""
        self.template_list.clear()
        templates = self.config_manager.list_templates()

        for template in templates:
            item_text = f"{template['name']} - {template['description']}"
            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, template)
            self.template_list.addItem(item)

    def apply_template(self):
        """Apply selected template"""
        current_item = self.template_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "No Selection", "Please select a template to apply.")
            return

        template_data = current_item.data(Qt.ItemDataRole.UserRole)
        template_name = template_data['name']

        reply = QMessageBox.question(self, "Apply Template",
                                    f"Apply template '{template_name}'? This will replace current settings.",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if reply == QMessageBox.StandardButton.Yes:
            template_config = self.config_manager.load_template(template_name)
            if template_config:
                if self.config_manager.save_configuration(template_config):
                    self.current_config = template_config
                    self.load_current_config()
                    QMessageBox.information(self, "Success", f"Template '{template_name}' applied!")
                else:
                    QMessageBox.critical(self, "Error", "Failed to apply template.")
            else:
                QMessageBox.critical(self, "Error", "Failed to load template.")

    def create_template(self):
        """Create template from current configuration"""
        from PyQt6.QtWidgets import QInputDialog

        name, ok = QInputDialog.getText(self, "Create Template", "Template name:")
        if not ok or not name.strip():
            return

        description, ok = QInputDialog.getText(self, "Create Template", "Template description:")
        if not ok:
            description = ""

        config = self.get_config_from_ui()
        if self.config_manager.create_template(name.strip(), description.strip(), config):
            self.refresh_template_list()
            QMessageBox.information(self, "Success", f"Template '{name}' created!")
        else:
            QMessageBox.critical(self, "Error", "Failed to create template.")

    def delete_template(self):
        """Delete selected template"""
        current_item = self.template_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "No Selection", "Please select a template to delete.")
            return

        template_data = current_item.data(Qt.ItemDataRole.UserRole)
        template_name = template_data['name']

        reply = QMessageBox.question(self, "Delete Template",
                                    f"Delete template '{template_name}'?",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if reply == QMessageBox.StandardButton.Yes:
            if self.config_manager.delete_template(template_name):
                self.refresh_template_list()
                QMessageBox.information(self, "Success", f"Template '{template_name}' deleted!")
            else:
                QMessageBox.critical(self, "Error", "Failed to delete template.")


def main():
    """Main entry point for configuration GUI"""
    app = QApplication(sys.argv)

    # Set application properties
    app.setApplicationName("TopDeck Configuration")
    app.setApplicationVersion("1.0.0")

    # Create and show GUI
    gui = ConfigurationGUI()
    gui.show()

    return app.exec()


if __name__ == '__main__':
    sys.exit(main())

        # Database settings
        database_group = QGroupBox("Database Settings")
        database_layout = QGridLayout()

        database_layout.addWidget(QLabel("Data Retention (days):"), 0, 0)
        self.retention_days = QSpinBox()
        self.retention_days.setRange(1, 365)
        database_layout.addWidget(self.retention_days, 0, 1)

        self.backup_enabled = QCheckBox("Enable automatic backups")
        database_layout.addWidget(self.backup_enabled, 1, 0, 1, 2)

        database_layout.addWidget(QLabel("Backup Interval (hours):"), 2, 0)
        self.backup_interval = QSpinBox()
        self.backup_interval.setRange(1, 168)
        database_layout.addWidget(self.backup_interval, 2, 1)

        database_group.setLayout(database_layout)
        layout.addWidget(database_group)

        layout.addStretch()
        self.tab_widget.addTab(tab, "⚙️ Services")

    def create_backup_tab(self):
        """Create backup management tab"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)

        # Backup list
        backup_group = QGroupBox("Configuration Backups")
        backup_layout = QVBoxLayout()

        self.backup_list = QListWidget()
        backup_layout.addWidget(self.backup_list)

        # Backup buttons
        backup_buttons = QHBoxLayout()

        self.create_backup_btn = QPushButton("Create Backup")
        self.create_backup_btn.clicked.connect(self.create_backup)
        backup_buttons.addWidget(self.create_backup_btn)

        self.restore_backup_btn = QPushButton("Restore Selected")
        self.restore_backup_btn.clicked.connect(self.restore_backup)
        backup_buttons.addWidget(self.restore_backup_btn)

        self.delete_backup_btn = QPushButton("Delete Selected")
        self.delete_backup_btn.clicked.connect(self.delete_backup)
        backup_buttons.addWidget(self.delete_backup_btn)

        backup_buttons.addStretch()
        backup_layout.addLayout(backup_buttons)

        backup_group.setLayout(backup_layout)
        layout.addWidget(backup_group)

        # Import/Export
        import_export_group = QGroupBox("Import/Export")
        import_export_layout = QHBoxLayout()

        self.export_btn = QPushButton("Export Configuration")
        self.export_btn.clicked.connect(self.export_config)
        import_export_layout.addWidget(self.export_btn)

        self.import_btn = QPushButton("Import Configuration")
        self.import_btn.clicked.connect(self.import_config)
        import_export_layout.addWidget(self.import_btn)

        import_export_layout.addStretch()
        import_export_group.setLayout(import_export_layout)
        layout.addWidget(import_export_group)

        self.tab_widget.addTab(tab, "💾 Backup")

    def create_templates_tab(self):
        """Create template management tab"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)

        # Template list
        template_group = QGroupBox("Configuration Templates")
        template_layout = QVBoxLayout()

        self.template_list = QListWidget()
        template_layout.addWidget(self.template_list)

        # Template buttons
        template_buttons = QHBoxLayout()

        self.apply_template_btn = QPushButton("Apply Selected")
        self.apply_template_btn.clicked.connect(self.apply_template)
        template_buttons.addWidget(self.apply_template_btn)

        self.create_template_btn = QPushButton("Create from Current")
        self.create_template_btn.clicked.connect(self.create_template)
        template_buttons.addWidget(self.create_template_btn)

        self.delete_template_btn = QPushButton("Delete Selected")
        self.delete_template_btn.clicked.connect(self.delete_template)
        template_buttons.addWidget(self.delete_template_btn)

        template_buttons.addStretch()
        template_layout.addLayout(template_buttons)

        template_group.setLayout(template_layout)
        layout.addWidget(template_group)

        self.tab_widget.addTab(tab, "📋 Templates")

    def create_button_bar(self, layout):
        """Create bottom button bar"""
        button_layout = QHBoxLayout()

        # Reset button
        self.reset_btn = QPushButton("Reset to Defaults")
        self.reset_btn.clicked.connect(self.reset_config)
        self.reset_btn.setStyleSheet("QPushButton { background-color: #e74c3c; }")
        button_layout.addWidget(self.reset_btn)

        # Validate button
        self.validate_btn = QPushButton("Validate Configuration")
        self.validate_btn.clicked.connect(self.validate_config)
        self.validate_btn.setStyleSheet("QPushButton { background-color: #f39c12; }")
        button_layout.addWidget(self.validate_btn)

        button_layout.addStretch()

        # Cancel and Apply buttons
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.close)
        self.cancel_btn.setStyleSheet("QPushButton { background-color: #95a5a6; }")
        button_layout.addWidget(self.cancel_btn)

        self.apply_btn = QPushButton("Apply Changes")
        self.apply_btn.clicked.connect(self.apply_changes)
        button_layout.addWidget(self.apply_btn)

        layout.addLayout(button_layout)
