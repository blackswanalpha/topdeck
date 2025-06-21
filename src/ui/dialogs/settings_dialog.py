"""Settings dialog for TopDeck configuration."""

from typing import Dict, Any, Optional
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTabWidget,
                            QWidget, QLabel, QSpinBox, QDoubleSpinBox, QCheckBox,
                            QComboBox, QLineEdit, QPushButton, QGroupBox,
                            QGridLayout, QFileDialog, QMessageBox, QTextEdit,
                            QFormLayout, QSlider, QFrame)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from core.logger import get_logger
from core.settings_manager import (SettingsManager, DatabaseSettings, AlertSettings,
                                 UISettings, MonitoringSettings, ExportSettings)


class DatabaseSettingsWidget(QWidget):
    """Widget for database settings configuration."""
    
    def __init__(self, settings: DatabaseSettings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.init_ui()
    
    def init_ui(self):
        """Initialize database settings UI."""
        layout = QFormLayout(self)
        
        # Enable database
        self.enabled_cb = QCheckBox("Enable database storage")
        self.enabled_cb.setChecked(self.settings.enabled)
        layout.addRow("Database:", self.enabled_cb)
        
        # Database directory
        dir_layout = QHBoxLayout()
        self.directory_edit = QLineEdit(self.settings.directory)
        self.directory_edit.setPlaceholderText("Database directory path")
        dir_layout.addWidget(self.directory_edit)
        
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_directory)
        dir_layout.addWidget(browse_btn)
        
        layout.addRow("Directory:", dir_layout)
        
        # Collection interval
        self.collection_interval = QSpinBox()
        self.collection_interval.setRange(60, 3600)  # 1 minute to 1 hour
        self.collection_interval.setSuffix(" seconds")
        self.collection_interval.setValue(self.settings.collection_interval_seconds)
        layout.addRow("Collection Interval:", self.collection_interval)
        
        # Retention settings
        retention_group = QGroupBox("Data Retention")
        retention_layout = QFormLayout(retention_group)
        
        self.detailed_retention = QSpinBox()
        self.detailed_retention.setRange(1, 365)
        self.detailed_retention.setSuffix(" days")
        self.detailed_retention.setValue(self.settings.retention_detailed_days)
        retention_layout.addRow("Detailed Data:", self.detailed_retention)
        
        self.hourly_retention = QSpinBox()
        self.hourly_retention.setRange(7, 3650)  # 1 week to 10 years
        self.hourly_retention.setSuffix(" days")
        self.hourly_retention.setValue(self.settings.retention_hourly_days)
        retention_layout.addRow("Hourly Data:", self.hourly_retention)
        
        layout.addRow(retention_group)
        
        # Maintenance intervals
        maintenance_group = QGroupBox("Maintenance")
        maintenance_layout = QFormLayout(maintenance_group)
        
        self.cleanup_interval = QSpinBox()
        self.cleanup_interval.setRange(1, 168)  # 1 hour to 1 week
        self.cleanup_interval.setSuffix(" hours")
        self.cleanup_interval.setValue(self.settings.cleanup_interval_hours)
        maintenance_layout.addRow("Cleanup Interval:", self.cleanup_interval)
        
        self.aggregation_interval = QSpinBox()
        self.aggregation_interval.setRange(1, 24)
        self.aggregation_interval.setSuffix(" hours")
        self.aggregation_interval.setValue(self.settings.aggregation_interval_hours)
        maintenance_layout.addRow("Aggregation Interval:", self.aggregation_interval)
        
        layout.addRow(maintenance_group)
    
    def browse_directory(self):
        """Browse for database directory."""
        directory = QFileDialog.getExistingDirectory(
            self, "Select Database Directory", self.directory_edit.text()
        )
        if directory:
            self.directory_edit.setText(directory)
    
    def get_settings(self) -> DatabaseSettings:
        """Get current settings from UI."""
        return DatabaseSettings(
            enabled=self.enabled_cb.isChecked(),
            directory=self.directory_edit.text(),
            collection_interval_seconds=self.collection_interval.value(),
            retention_detailed_days=self.detailed_retention.value(),
            retention_hourly_days=self.hourly_retention.value(),
            cleanup_interval_hours=self.cleanup_interval.value(),
            aggregation_interval_hours=self.aggregation_interval.value()
        )


class AlertSettingsWidget(QWidget):
    """Widget for alert settings configuration."""
    
    def __init__(self, settings: AlertSettings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.init_ui()
    
    def init_ui(self):
        """Initialize alert settings UI."""
        layout = QFormLayout(self)
        
        # Enable alerts
        self.enabled_cb = QCheckBox("Enable disk usage alerts")
        self.enabled_cb.setChecked(self.settings.enabled)
        layout.addRow("Alerts:", self.enabled_cb)
        
        # Thresholds
        thresholds_group = QGroupBox("Usage Thresholds")
        thresholds_layout = QFormLayout(thresholds_group)
        
        self.warning_threshold = QDoubleSpinBox()
        self.warning_threshold.setRange(0.0, 100.0)
        self.warning_threshold.setSuffix("%")
        self.warning_threshold.setValue(self.settings.warning_threshold)
        thresholds_layout.addRow("Warning:", self.warning_threshold)
        
        self.critical_threshold = QDoubleSpinBox()
        self.critical_threshold.setRange(0.0, 100.0)
        self.critical_threshold.setSuffix("%")
        self.critical_threshold.setValue(self.settings.critical_threshold)
        thresholds_layout.addRow("Critical:", self.critical_threshold)
        
        layout.addRow(thresholds_group)
        
        # Suppression
        self.suppression_window = QSpinBox()
        self.suppression_window.setRange(1, 120)
        self.suppression_window.setSuffix(" minutes")
        self.suppression_window.setValue(self.settings.suppression_window_minutes)
        layout.addRow("Suppression Window:", self.suppression_window)
        
        # Notifications
        notifications_group = QGroupBox("Notifications")
        notifications_layout = QVBoxLayout(notifications_group)
        
        self.notifications_enabled = QCheckBox("Enable notifications")
        self.notifications_enabled.setChecked(self.settings.notifications_enabled)
        notifications_layout.addWidget(self.notifications_enabled)
        
        self.sound_enabled = QCheckBox("Enable sound alerts")
        self.sound_enabled.setChecked(self.settings.sound_enabled)
        notifications_layout.addWidget(self.sound_enabled)
        
        self.desktop_notifications = QCheckBox("Enable desktop notifications")
        self.desktop_notifications.setChecked(self.settings.desktop_notifications)
        notifications_layout.addWidget(self.desktop_notifications)
        
        layout.addRow(notifications_group)
        
        # Auto-dismiss
        autodismiss_group = QGroupBox("Auto-dismiss")
        autodismiss_layout = QFormLayout(autodismiss_group)
        
        self.auto_dismiss_warnings = QCheckBox("Auto-dismiss warning alerts")
        self.auto_dismiss_warnings.setChecked(self.settings.auto_dismiss_warnings)
        autodismiss_layout.addRow(self.auto_dismiss_warnings)
        
        self.auto_dismiss_after = QSpinBox()
        self.auto_dismiss_after.setRange(1, 1440)  # 1 minute to 24 hours
        self.auto_dismiss_after.setSuffix(" minutes")
        self.auto_dismiss_after.setValue(self.settings.auto_dismiss_after_minutes)
        autodismiss_layout.addRow("Dismiss After:", self.auto_dismiss_after)
        
        layout.addRow(autodismiss_group)
    
    def get_settings(self) -> AlertSettings:
        """Get current settings from UI."""
        return AlertSettings(
            enabled=self.enabled_cb.isChecked(),
            warning_threshold=self.warning_threshold.value(),
            critical_threshold=self.critical_threshold.value(),
            suppression_window_minutes=self.suppression_window.value(),
            notifications_enabled=self.notifications_enabled.isChecked(),
            sound_enabled=self.sound_enabled.isChecked(),
            desktop_notifications=self.desktop_notifications.isChecked(),
            auto_dismiss_warnings=self.auto_dismiss_warnings.isChecked(),
            auto_dismiss_after_minutes=self.auto_dismiss_after.value()
        )


class UISettingsWidget(QWidget):
    """Widget for UI settings configuration."""
    
    def __init__(self, settings: UISettings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI settings UI."""
        layout = QFormLayout(self)
        
        # Theme
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["modern", "classic", "dark"])
        self.theme_combo.setCurrentText(self.settings.theme)
        layout.addRow("Theme:", self.theme_combo)
        
        # Refresh interval
        self.refresh_interval = QSpinBox()
        self.refresh_interval.setRange(1000, 60000)  # 1 second to 1 minute
        self.refresh_interval.setSuffix(" ms")
        self.refresh_interval.setValue(self.settings.refresh_interval_ms)
        layout.addRow("Refresh Interval:", self.refresh_interval)
        
        # Features
        features_group = QGroupBox("Features")
        features_layout = QVBoxLayout(features_group)
        
        self.show_historical = QCheckBox("Show historical data")
        self.show_historical.setChecked(self.settings.show_historical_data)
        features_layout.addWidget(self.show_historical)
        
        self.show_io_stats = QCheckBox("Show I/O statistics")
        self.show_io_stats.setChecked(self.settings.show_io_stats)
        features_layout.addWidget(self.show_io_stats)
        
        self.show_partition_details = QCheckBox("Show partition details")
        self.show_partition_details.setChecked(self.settings.show_partition_details)
        features_layout.addWidget(self.show_partition_details)
        
        layout.addRow(features_group)
        
        # Default chart range
        self.chart_range = QComboBox()
        self.chart_range.addItems([
            "Last 6 Hours", "Last 24 Hours", "Last 3 Days",
            "Last Week", "Last Month", "Last 3 Months"
        ])
        self.chart_range.setCurrentText(self.settings.chart_default_range)
        layout.addRow("Default Chart Range:", self.chart_range)
    
    def get_settings(self) -> UISettings:
        """Get current settings from UI."""
        return UISettings(
            theme=self.theme_combo.currentText(),
            refresh_interval_ms=self.refresh_interval.value(),
            show_historical_data=self.show_historical.isChecked(),
            show_io_stats=self.show_io_stats.isChecked(),
            show_partition_details=self.show_partition_details.isChecked(),
            chart_default_range=self.chart_range.currentText(),
            window_geometry=self.settings.window_geometry,
            window_state=self.settings.window_state
        )


class SettingsDialog(QDialog):
    """Main settings dialog."""
    
    settings_applied = pyqtSignal()
    
    def __init__(self, settings_manager: SettingsManager, parent=None):
        super().__init__(parent)
        self.settings_manager = settings_manager
        self.logger = get_logger(self.__class__.__name__)
        
        self.setWindowTitle("TopDeck Settings")
        self.setModal(True)
        self.resize(600, 500)
        
        self.init_ui()
        self.load_current_settings()
    
    def init_ui(self):
        """Initialize settings dialog UI."""
        layout = QVBoxLayout(self)
        
        # Tab widget
        self.tab_widget = QTabWidget()
        
        # Database tab
        self.db_widget = DatabaseSettingsWidget(self.settings_manager.get_database_settings())
        self.tab_widget.addTab(self.db_widget, "Database")
        
        # Alerts tab
        self.alerts_widget = AlertSettingsWidget(self.settings_manager.get_alert_settings())
        self.tab_widget.addTab(self.alerts_widget, "Alerts")
        
        # UI tab
        self.ui_widget = UISettingsWidget(self.settings_manager.get_ui_settings())
        self.tab_widget.addTab(self.ui_widget, "Interface")
        
        layout.addWidget(self.tab_widget)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        # Import/Export buttons
        import_btn = QPushButton("Import...")
        import_btn.clicked.connect(self.import_settings)
        button_layout.addWidget(import_btn)
        
        export_btn = QPushButton("Export...")
        export_btn.clicked.connect(self.export_settings)
        button_layout.addWidget(export_btn)
        
        button_layout.addStretch()
        
        # Reset button
        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.clicked.connect(self.reset_settings)
        button_layout.addWidget(reset_btn)
        
        # OK/Cancel buttons
        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.accept_settings)
        button_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
    
    def load_current_settings(self):
        """Load current settings into UI."""
        # Settings are loaded in widget constructors
        pass
    
    def accept_settings(self):
        """Apply settings and close dialog."""
        try:
            # Get settings from widgets
            db_settings = self.db_widget.get_settings()
            alert_settings = self.alerts_widget.get_settings()
            ui_settings = self.ui_widget.get_settings()
            
            # Validate settings
            temp_manager = SettingsManager()
            temp_manager.set_database_settings(db_settings)
            temp_manager.set_alert_settings(alert_settings)
            temp_manager.set_ui_settings(ui_settings)
            
            issues = temp_manager.validate_settings()
            if issues:
                QMessageBox.warning(self, "Settings Validation", 
                                  "Settings validation failed:\n\n" + "\n".join(issues))
                return
            
            # Apply settings
            self.settings_manager.set_database_settings(db_settings)
            self.settings_manager.set_alert_settings(alert_settings)
            self.settings_manager.set_ui_settings(ui_settings)
            
            # Save settings
            if self.settings_manager.save_settings():
                self.settings_applied.emit()
                self.accept()
            else:
                QMessageBox.critical(self, "Error", "Failed to save settings.")
                
        except Exception as e:
            self.logger.error(f"Failed to apply settings: {e}")
            QMessageBox.critical(self, "Error", f"Failed to apply settings: {e}")
    
    def reset_settings(self):
        """Reset settings to defaults."""
        reply = QMessageBox.question(
            self, "Reset Settings",
            "Are you sure you want to reset all settings to defaults?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.settings_manager.reset_to_defaults()
            self.close()
            # Reopen dialog with default settings
            new_dialog = SettingsDialog(self.settings_manager, self.parent())
            new_dialog.exec()
    
    def import_settings(self):
        """Import settings from file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Import Settings", "", "JSON Files (*.json)"
        )
        
        if file_path:
            if self.settings_manager.import_settings(file_path):
                QMessageBox.information(self, "Success", "Settings imported successfully.")
                self.close()
                # Reopen dialog with imported settings
                new_dialog = SettingsDialog(self.settings_manager, self.parent())
                new_dialog.exec()
            else:
                QMessageBox.critical(self, "Error", "Failed to import settings.")
    
    def export_settings(self):
        """Export settings to file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Settings", "topdeck_settings.json", "JSON Files (*.json)"
        )
        
        if file_path:
            if self.settings_manager.export_settings(file_path):
                QMessageBox.information(self, "Success", f"Settings exported to {file_path}")
            else:
                QMessageBox.critical(self, "Error", "Failed to export settings.")
