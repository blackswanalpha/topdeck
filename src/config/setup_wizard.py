#!/usr/bin/env python3
"""
TopDeck First-Run Setup Wizard
GUI-based onboarding process with system capability detection and optimal settings configuration
"""

import sys
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any

try:
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QLabel, QPushButton, QProgressBar, QStackedWidget, QCheckBox,
        QComboBox, QSpinBox, QSlider, QTextEdit, QGroupBox, QGridLayout,
        QScrollArea, QFrame, QButtonGroup, QRadioButton, QLineEdit,
        QMessageBox, QSplashScreen
    )
    from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QPropertyAnimation, QEasingCurve
    from PyQt6.QtGui import QFont, QPixmap, QPalette, QColor, QIcon
except ImportError:
    print("PyQt6 not available. Setup wizard requires PyQt6.")
    sys.exit(1)

from .topdeck_config import TopDeckConfigurator
from .hardware_setup import HardwareDetector

logger = logging.getLogger(__name__)

class SetupWizardWorker(QThread):
    """Background worker for setup tasks"""

    progress_updated = pyqtSignal(int, str)
    task_completed = pyqtSignal(str, bool, str)
    all_completed = pyqtSignal(bool)

    def __init__(self, tasks: List[Dict]):
        super().__init__()
        self.tasks = tasks
        self.configurator = TopDeckConfigurator()
        self.hardware_detector = HardwareDetector()

    def run(self):
        """Execute setup tasks"""
        total_tasks = len(self.tasks)
        completed_tasks = 0
        overall_success = True

        for i, task in enumerate(self.tasks):
            task_name = task['name']
            task_func = task['function']

            self.progress_updated.emit(
                int((i / total_tasks) * 100),
                f"Executing: {task_name}"
            )

            try:
                success = task_func()
                completed_tasks += 1

                if success:
                    self.task_completed.emit(task_name, True, "Completed successfully")
                else:
                    self.task_completed.emit(task_name, False, "Completed with warnings")
                    overall_success = False

            except Exception as e:
                self.task_completed.emit(task_name, False, f"Failed: {str(e)}")
                overall_success = False

            self.progress_updated.emit(
                int(((i + 1) / total_tasks) * 100),
                f"Completed: {task_name}"
            )

        self.all_completed.emit(overall_success)

class WelcomePage(QWidget):
    """Welcome page of the setup wizard"""

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(40, 40, 40, 40)

        # Title
        title = QLabel("Welcome to TopDeck!")
        title.setFont(QFont("Arial", 24, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #2c3e50; margin-bottom: 20px;")

        # Subtitle
        subtitle = QLabel("Linux Desktop System Monitor")
        subtitle.setFont(QFont("Arial", 16))
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #7f8c8d; margin-bottom: 30px;")

        # Description
        description = QLabel("""
This setup wizard will help you configure TopDeck for optimal performance on your system.

We'll detect your hardware capabilities, configure monitoring services, and set up
desktop integration to ensure TopDeck works perfectly with your Linux environment.

The process typically takes 2-3 minutes and includes:
• Hardware detection and sensor configuration
• System service setup and permissions
• Desktop environment integration
• Performance optimization based on your system
        """)
        description.setFont(QFont("Arial", 12))
        description.setWordWrap(True)
        description.setStyleSheet("color: #34495e; line-height: 1.6; padding: 20px;")

        # Features list
        features_group = QGroupBox("What TopDeck Offers:")
        features_layout = QGridLayout()

        features = [
            ("🖥️", "Real-time System Monitoring", "CPU, memory, disk, network, sensors"),
            ("📊", "Modern User Interface", "Clean, responsive PyQt6 interface"),
            ("🔧", "Productivity Tools", "Notes, file explorer, device manager"),
            ("🔌", "Plugin Framework", "Extensible architecture for customization"),
            ("⚡", "Smart Alerts", "Configurable notifications and thresholds"),
            ("💾", "Data Persistence", "Historical data and user preferences")
        ]

        for i, (icon, title, desc) in enumerate(features):
            row = i // 2
            col = (i % 2) * 3

            icon_label = QLabel(icon)
            icon_label.setFont(QFont("Arial", 16))
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            title_label = QLabel(title)
            title_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))

            desc_label = QLabel(desc)
            desc_label.setFont(QFont("Arial", 9))
            desc_label.setStyleSheet("color: #7f8c8d;")

            features_layout.addWidget(icon_label, row, col)
            features_layout.addWidget(title_label, row, col + 1)
            features_layout.addWidget(desc_label, row, col + 2)

        features_group.setLayout(features_layout)
        features_group.setStyleSheet("""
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
        """)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(description)
        layout.addWidget(features_group)
        layout.addStretch()

        self.setLayout(layout)

class SystemDetectionPage(QWidget):
    """System detection and hardware analysis page"""

    detection_completed = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.hardware_detector = HardwareDetector()
        self.system_info = {}
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(40, 40, 40, 40)

        # Title
        title = QLabel("System Detection")
        title.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #2c3e50; margin-bottom: 20px;")

        # Description
        description = QLabel("Analyzing your system hardware and capabilities...")
        description.setFont(QFont("Arial", 12))
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        description.setStyleSheet("color: #7f8c8d; margin-bottom: 30px;")

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                text-align: center;
                font-weight: bold;
            }
            QProgressBar::chunk {
                background-color: #3498db;
                border-radius: 6px;
            }
        """)

        # Status label
        self.status_label = QLabel("Preparing system detection...")
        self.status_label.setFont(QFont("Arial", 10))
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("color: #7f8c8d;")

        # Results area (initially hidden)
        self.results_area = QScrollArea()
        self.results_widget = QWidget()
        self.results_layout = QVBoxLayout()
        self.results_widget.setLayout(self.results_layout)
        self.results_area.setWidget(self.results_widget)
        self.results_area.setWidgetResizable(True)
        self.results_area.hide()

        layout.addWidget(title)
        layout.addWidget(description)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.status_label)
        layout.addWidget(self.results_area)
        layout.addStretch()

        self.setLayout(layout)

    def start_detection(self):
        """Start the hardware detection process"""
        self.detection_thread = QThread()
        self.detection_worker = self.hardware_detector

        # Move worker to thread
        self.detection_worker.moveToThread(self.detection_thread)

        # Connect signals
        self.detection_thread.started.connect(self.run_detection)
        self.detection_thread.finished.connect(self.detection_completed_handler)

        # Start detection
        self.detection_thread.start()

    def run_detection(self):
        """Run hardware detection in background"""
        detection_steps = [
            ("Detecting CPU information...", lambda: self.hardware_detector._detect_cpu()),
            ("Analyzing memory configuration...", lambda: self.hardware_detector._detect_memory()),
            ("Scanning storage devices...", lambda: self.hardware_detector._detect_storage()),
            ("Detecting network hardware...", lambda: self.hardware_detector._detect_network_hardware()),
            ("Analyzing GPU configuration...", lambda: self.hardware_detector._detect_gpu_detailed()),
            ("Checking hardware sensors...", lambda: self.hardware_detector._detect_sensors()),
            ("Detecting power management...", lambda: self.hardware_detector._detect_power_management()),
            ("Scanning USB devices...", lambda: self.hardware_detector._detect_usb_devices()),
            ("Checking audio devices...", lambda: self.hardware_detector._detect_audio_devices())
        ]

        total_steps = len(detection_steps)

        for i, (status_text, detection_func) in enumerate(detection_steps):
            self.status_label.setText(status_text)
            self.progress_bar.setValue(int((i / total_steps) * 100))

            try:
                result = detection_func()
                # Store results in system_info
                if 'cpu' not in self.system_info:
                    self.system_info = {}

                # Map results to system_info structure
                if i == 0:
                    self.system_info['cpu'] = result
                elif i == 1:
                    self.system_info['memory'] = result
                elif i == 2:
                    self.system_info['storage'] = result
                elif i == 3:
                    self.system_info['network'] = result
                elif i == 4:
                    self.system_info['gpu'] = result
                elif i == 5:
                    self.system_info['sensors'] = result

class ConfigurationPage(QWidget):
    """Configuration options page"""

    def __init__(self, system_info: Dict):
        super().__init__()
        self.system_info = system_info
        self.config_options = {}
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(40, 40, 40, 40)

        # Title
        title = QLabel("Configuration Options")
        title.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #2c3e50; margin-bottom: 20px;")

        # Description
        description = QLabel("Customize TopDeck settings based on your system capabilities and preferences.")
        description.setFont(QFont("Arial", 12))
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        description.setStyleSheet("color: #7f8c8d; margin-bottom: 30px;")

        # Scroll area for options
        scroll_area = QScrollArea()
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout()

        # Monitoring Options
        monitoring_group = self.create_monitoring_options()
        scroll_layout.addWidget(monitoring_group)

        # UI Options
        ui_group = self.create_ui_options()
        scroll_layout.addWidget(ui_group)

        # Service Options
        service_group = self.create_service_options()
        scroll_layout.addWidget(service_group)

        # Notification Options
        notification_group = self.create_notification_options()
        scroll_layout.addWidget(notification_group)

        scroll_widget.setLayout(scroll_layout)
        scroll_area.setWidget(scroll_widget)
        scroll_area.setWidgetResizable(True)

        layout.addWidget(title)
        layout.addWidget(description)
        layout.addWidget(scroll_area)

        self.setLayout(layout)

    def create_monitoring_options(self) -> QGroupBox:
        """Create monitoring configuration options"""
        group = QGroupBox("Monitoring Settings")
        layout = QGridLayout()

        # Update interval
        layout.addWidget(QLabel("Update Interval:"), 0, 0)
        self.update_interval = QComboBox()
        self.update_interval.addItems(["1 second", "2 seconds", "5 seconds", "10 seconds"])
        self.update_interval.setCurrentText("2 seconds")
        layout.addWidget(self.update_interval, 0, 1)

        # Enable sensors
        self.enable_sensors = QCheckBox("Enable Hardware Sensors")
        sensors_available = self.system_info.get('sensors', {}).get('lm_sensors_available', False)
        self.enable_sensors.setChecked(sensors_available)
        self.enable_sensors.setEnabled(sensors_available)
        layout.addWidget(self.enable_sensors, 1, 0, 1, 2)

        # Enable GPU monitoring
        self.enable_gpu = QCheckBox("Enable GPU Monitoring")
        gpu_available = self.system_info.get('gpu', {}).get('total_cards', 0) > 0
        self.enable_gpu.setChecked(gpu_available)
        self.enable_gpu.setEnabled(gpu_available)
        layout.addWidget(self.enable_gpu, 2, 0, 1, 2)

        # Enable battery monitoring
        self.enable_battery = QCheckBox("Enable Battery Monitoring")
        battery_available = self.system_info.get('power', {}).get('has_battery', False)
        self.enable_battery.setChecked(battery_available)
        self.enable_battery.setEnabled(battery_available)
        layout.addWidget(self.enable_battery, 3, 0, 1, 2)

        # Disk threshold
        layout.addWidget(QLabel("Disk Usage Warning (%):"), 4, 0)
        self.disk_threshold = QSpinBox()
        self.disk_threshold.setRange(50, 95)
        self.disk_threshold.setValue(85)
        layout.addWidget(self.disk_threshold, 4, 1)

        # Memory threshold
        layout.addWidget(QLabel("Memory Usage Warning (%):"), 5, 0)
        self.memory_threshold = QSpinBox()
        self.memory_threshold.setRange(50, 95)
        self.memory_threshold.setValue(80)
        layout.addWidget(self.memory_threshold, 5, 1)

        group.setLayout(layout)
        return group

    def create_ui_options(self) -> QGroupBox:
        """Create UI configuration options"""
        group = QGroupBox("User Interface")
        layout = QGridLayout()

        # Theme selection
        layout.addWidget(QLabel("Theme:"), 0, 0)
        self.theme = QComboBox()
        self.theme.addItems(["Modern", "Dark", "Light", "System"])
        self.theme.setCurrentText("Modern")
        layout.addWidget(self.theme, 0, 1)

        # Startup view
        layout.addWidget(QLabel("Startup View:"), 1, 0)
        self.startup_view = QComboBox()
        self.startup_view.addItems(["Dashboard", "Disk Usage", "Processes", "Network"])
        layout.addWidget(self.startup_view, 1, 1)

        # Show splash screen
        self.show_splash = QCheckBox("Show Splash Screen on Startup")
        self.show_splash.setChecked(True)
        layout.addWidget(self.show_splash, 2, 0, 1, 2)

        # Minimize to tray
        self.minimize_tray = QCheckBox("Minimize to System Tray")
        self.minimize_tray.setChecked(True)
        layout.addWidget(self.minimize_tray, 3, 0, 1, 2)

        # Enable animations
        self.enable_animations = QCheckBox("Enable UI Animations")
        # Disable animations on low-end systems
        memory_gb = self.system_info.get('memory', {}).get('total_gb', 4)
        self.enable_animations.setChecked(memory_gb >= 2)
        layout.addWidget(self.enable_animations, 4, 0, 1, 2)

        group.setLayout(layout)
        return group

    def create_service_options(self) -> QGroupBox:
        """Create service configuration options"""
        group = QGroupBox("System Integration")
        layout = QGridLayout()

        # Auto-start monitoring
        self.auto_start = QCheckBox("Start TopDeck automatically on login")
        self.auto_start.setChecked(True)
        layout.addWidget(self.auto_start, 0, 0, 1, 2)

        # Background service
        self.background_service = QCheckBox("Enable background monitoring service")
        self.background_service.setChecked(False)
        layout.addWidget(self.background_service, 1, 0, 1, 2)

        # Desktop integration
        self.desktop_integration = QCheckBox("Install desktop menu entries and file associations")
        self.desktop_integration.setChecked(True)
        layout.addWidget(self.desktop_integration, 2, 0, 1, 2)

        # System permissions
        self.setup_permissions = QCheckBox("Configure system permissions for hardware access")
        self.setup_permissions.setChecked(True)
        layout.addWidget(self.setup_permissions, 3, 0, 1, 2)

        group.setLayout(layout)
        return group

    def create_notification_options(self) -> QGroupBox:
        """Create notification configuration options"""
        group = QGroupBox("Notifications & Alerts")
        layout = QGridLayout()

        # Desktop notifications
        self.desktop_notifications = QCheckBox("Enable desktop notifications")
        self.desktop_notifications.setChecked(True)
        layout.addWidget(self.desktop_notifications, 0, 0, 1, 2)

        # Sound alerts
        self.sound_alerts = QCheckBox("Enable sound alerts")
        self.sound_alerts.setChecked(True)
        layout.addWidget(self.sound_alerts, 1, 0, 1, 2)

        # Notification timeout
        layout.addWidget(QLabel("Notification Timeout (seconds):"), 2, 0)
        self.notification_timeout = QSpinBox()
        self.notification_timeout.setRange(1, 30)
        self.notification_timeout.setValue(5)
        layout.addWidget(self.notification_timeout, 2, 1)

        # Alert channels
        layout.addWidget(QLabel("Alert Channels:"), 3, 0)
        self.alert_channels = QComboBox()
        self.alert_channels.addItems(["Desktop + Log", "Desktop Only", "Log Only", "None"])
        layout.addWidget(self.alert_channels, 3, 1)

        group.setLayout(layout)
        return group

    def get_configuration(self) -> Dict:
        """Get the current configuration settings"""
        # Map update interval
        interval_map = {"1 second": 1000, "2 seconds": 2000, "5 seconds": 5000, "10 seconds": 10000}

        config = {
            'monitoring': {
                'update_interval': interval_map.get(self.update_interval.currentText(), 2000),
                'disk_threshold_warning': self.disk_threshold.value(),
                'memory_threshold_warning': self.memory_threshold.value(),
                'enable_sensors': self.enable_sensors.isChecked(),
                'enable_gpu_monitoring': self.enable_gpu.isChecked(),
                'enable_battery_monitoring': self.enable_battery.isChecked()
            },
            'ui': {
                'theme': self.theme.currentText().lower(),
                'startup_view': self.startup_view.currentText().lower().replace(' ', '_'),
                'show_splash': self.show_splash.isChecked(),
                'minimize_to_tray': self.minimize_tray.isChecked(),
                'enable_animations': self.enable_animations.isChecked()
            },
            'services': {
                'auto_start_monitoring': self.auto_start.isChecked(),
                'enable_background_service': self.background_service.isChecked(),
                'desktop_integration': self.desktop_integration.isChecked(),
                'setup_permissions': self.setup_permissions.isChecked()
            },
            'notifications': {
                'enable_desktop_notifications': self.desktop_notifications.isChecked(),
                'enable_sound_alerts': self.sound_alerts.isChecked(),
                'notification_timeout': self.notification_timeout.value() * 1000,
                'alert_channels': self.alert_channels.currentText().lower().replace(' + ', ',').replace(' ', '_').split(',')
            }
        }

        return config


class ExecutionPage(QWidget):
    """Configuration execution page"""

    setup_completed = pyqtSignal(bool)

    def __init__(self, config: Dict, system_info: Dict):
        super().__init__()
        self.config = config
        self.system_info = system_info
        self.setup_tasks = []
        self.init_ui()
        self.prepare_tasks()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(40, 40, 40, 40)

        # Title
        title = QLabel("Setting Up TopDeck")
        title.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #2c3e50; margin-bottom: 20px;")

        # Description
        description = QLabel("Applying your configuration and setting up TopDeck...")
        description.setFont(QFont("Arial", 12))
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        description.setStyleSheet("color: #7f8c8d; margin-bottom: 30px;")

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                text-align: center;
                font-weight: bold;
                height: 25px;
            }
            QProgressBar::chunk {
                background-color: #27ae60;
                border-radius: 6px;
            }
        """)

        # Status label
        self.status_label = QLabel("Preparing setup tasks...")
        self.status_label.setFont(QFont("Arial", 10))
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("color: #7f8c8d;")

        # Task list
        self.task_list = QTextEdit()
        self.task_list.setReadOnly(True)
        self.task_list.setMaximumHeight(200)
        self.task_list.setStyleSheet("""
            QTextEdit {
                border: 1px solid #bdc3c7;
                border-radius: 6px;
                background-color: #f8f9fa;
                font-family: monospace;
                font-size: 10px;
            }
        """)

        layout.addWidget(title)
        layout.addWidget(description)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.status_label)
        layout.addWidget(QLabel("Setup Progress:"))
        layout.addWidget(self.task_list)
        layout.addStretch()

        self.setLayout(layout)

    def prepare_tasks(self):
        """Prepare setup tasks based on configuration"""
        configurator = TopDeckConfigurator()
        hardware_detector = HardwareDetector()

        # Set system info
        configurator.system_info = self.system_info
        hardware_detector.hardware_info = self.system_info

        self.setup_tasks = [
            {
                'name': 'Create directories',
                'function': configurator.create_directories
            },
            {
                'name': 'Generate configuration',
                'function': lambda: self.generate_and_save_config(configurator)
            }
        ]

        # Add conditional tasks based on configuration
        if self.config.get('services', {}).get('setup_permissions', True):
            self.setup_tasks.append({
                'name': 'Setup permissions',
                'function': configurator.setup_permissions
            })

        if self.config.get('services', {}).get('desktop_integration', True):
            self.setup_tasks.append({
                'name': 'Desktop integration',
                'function': configurator.setup_desktop_integration
            })

        if self.config.get('monitoring', {}).get('enable_sensors', False):
            self.setup_tasks.append({
                'name': 'Configure sensors',
                'function': hardware_detector.setup_sensor_monitoring
            })

        if self.config.get('monitoring', {}).get('enable_gpu_monitoring', False):
            self.setup_tasks.append({
                'name': 'Configure GPU monitoring',
                'function': hardware_detector.setup_gpu_monitoring
            })

        self.setup_tasks.extend([
            {
                'name': 'Install system service',
                'function': configurator.install_system_service
            },
            {
                'name': 'Initialize databases',
                'function': configurator._initialize_databases
            }
        ])

    def generate_and_save_config(self, configurator) -> bool:
        """Generate and save configuration with user preferences"""
        try:
            # Start with default config
            default_config = configurator.generate_default_config()

            # Merge with user preferences
            merged_config = self.merge_configurations(default_config, self.config)

            # Save merged configuration
            configurator.config_data = merged_config
            return configurator.save_config(merged_config)
        except Exception as e:
            logger.error(f"Failed to generate and save config: {e}")
            return False

    def merge_configurations(self, default: Dict, user: Dict) -> Dict:
        """Merge user configuration with defaults"""
        merged = default.copy()

        # Deep merge user preferences
        for section, settings in user.items():
            if section in merged:
                if isinstance(settings, dict):
                    merged[section].update(settings)
                else:
                    merged[section] = settings
            else:
                merged[section] = settings

        return merged

    def start_setup(self):
        """Start the setup process"""
        self.worker = SetupWizardWorker(self.setup_tasks)

        # Connect signals
        self.worker.progress_updated.connect(self.update_progress)
        self.worker.task_completed.connect(self.task_completed)
        self.worker.all_completed.connect(self.setup_finished)

        # Start worker
        self.worker.start()

    def update_progress(self, progress: int, status: str):
        """Update progress bar and status"""
        self.progress_bar.setValue(progress)
        self.status_label.setText(status)

    def task_completed(self, task_name: str, success: bool, message: str):
        """Handle task completion"""
        status_icon = "✅" if success else "❌"
        self.task_list.append(f"{status_icon} {task_name}: {message}")

    def setup_finished(self, success: bool):
        """Handle setup completion"""
        if success:
            self.status_label.setText("Setup completed successfully!")
            self.task_list.append("\n🎉 TopDeck setup completed successfully!")
        else:
            self.status_label.setText("Setup completed with some errors")
            self.task_list.append("\n⚠️ Setup completed with some errors. Check the log for details.")

        self.setup_completed.emit(success)


class CompletionPage(QWidget):
    """Setup completion page"""

    def __init__(self, success: bool):
        super().__init__()
        self.success = success
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(30)
        layout.setContentsMargins(40, 40, 40, 40)

        # Success/failure icon and title
        if self.success:
            icon = QLabel("🎉")
            icon.setFont(QFont("Arial", 48))
            icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

            title = QLabel("Setup Complete!")
            title.setFont(QFont("Arial", 24, QFont.Weight.Bold))
            title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            title.setStyleSheet("color: #27ae60; margin-bottom: 20px;")

            message = QLabel("""
TopDeck has been successfully configured and is ready to use!

Your system monitoring application is now set up with:
• Optimized settings for your hardware
• Desktop integration and system services
• Configured monitoring thresholds and alerts
• Hardware sensor and GPU monitoring (if available)

You can now start using TopDeck to monitor your system performance.
            """)
        else:
            icon = QLabel("⚠️")
            icon.setFont(QFont("Arial", 48))
            icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

            title = QLabel("Setup Completed with Issues")
            title.setFont(QFont("Arial", 24, QFont.Weight.Bold))
            title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            title.setStyleSheet("color: #e74c3c; margin-bottom: 20px;")

            message = QLabel("""
TopDeck setup completed but some components may not be fully configured.

This is usually due to:
• Missing system permissions (try running with sudo)
• Unavailable hardware features
• Missing system dependencies

TopDeck will still work, but some features may be limited.
Check the setup log for details and consider running the configuration again.
            """)

        message.setFont(QFont("Arial", 12))
        message.setWordWrap(True)
        message.setStyleSheet("color: #34495e; line-height: 1.6; padding: 20px;")

        # Next steps
        next_steps = QGroupBox("Next Steps:")
        next_layout = QVBoxLayout()

        steps = [
            "1. Launch TopDeck from your application menu or run 'topdeck' in terminal",
            "2. Explore the different monitoring views (Dashboard, Disk, Processes, Network)",
            "3. Customize settings in the Settings panel",
            "4. Set up custom alerts and notifications",
            "5. Try the productivity features (Notes, File Explorer, Quick Actions)"
        ]

        for step in steps:
            step_label = QLabel(step)
            step_label.setFont(QFont("Arial", 11))
            step_label.setStyleSheet("color: #2c3e50; margin: 5px 0;")
            next_layout.addWidget(step_label)

        next_steps.setLayout(next_layout)
        next_steps.setStyleSheet("""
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
        """)

        # Action buttons
        button_layout = QHBoxLayout()

        self.launch_button = QPushButton("Launch TopDeck")
        self.launch_button.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        self.launch_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 12px 24px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)

        self.close_button = QPushButton("Close Setup")
        self.close_button.setFont(QFont("Arial", 12))
        self.close_button.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                border: none;
                padding: 12px 24px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)

        button_layout.addStretch()
        button_layout.addWidget(self.launch_button)
        button_layout.addWidget(self.close_button)
        button_layout.addStretch()

        layout.addWidget(icon)
        layout.addWidget(title)
        layout.addWidget(message)
        layout.addWidget(next_steps)
        layout.addStretch()
        layout.addLayout(button_layout)

        self.setLayout(layout)


class TopDeckSetupWizard(QMainWindow):
    """Main setup wizard window"""

    def __init__(self):
        super().__init__()
        self.system_info = {}
        self.user_config = {}
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("TopDeck Setup Wizard")
        self.setFixedSize(800, 600)
        self.center_window()

        # Apply modern styling
        self.setStyleSheet("""
            QMainWindow {
                background-color: #ffffff;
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
        """)

        # Create central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout()
        central_widget.setLayout(layout)

        # Create stacked widget for pages
        self.stacked_widget = QStackedWidget()

        # Create pages
        self.welcome_page = WelcomePage()
        self.detection_page = SystemDetectionPage()
        self.config_page = None  # Will be created after detection
        self.execution_page = None  # Will be created after configuration
        self.completion_page = None  # Will be created after execution

        # Add initial pages
        self.stacked_widget.addWidget(self.welcome_page)
        self.stacked_widget.addWidget(self.detection_page)

        # Navigation buttons
        button_layout = QHBoxLayout()

        self.back_button = QPushButton("Back")
        self.back_button.setEnabled(False)
        self.back_button.clicked.connect(self.go_back)

        self.next_button = QPushButton("Next")
        self.next_button.clicked.connect(self.go_next)

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.close)

        button_layout.addWidget(self.cancel_button)
        button_layout.addStretch()
        button_layout.addWidget(self.back_button)
        button_layout.addWidget(self.next_button)

        # Add to main layout
        layout.addWidget(self.stacked_widget)
        layout.addLayout(button_layout)

        # Connect signals
        self.detection_page.detection_completed.connect(self.on_detection_completed)

        # Style buttons
        self.style_buttons()

    def center_window(self):
        """Center the window on screen"""
        screen = QApplication.primaryScreen().geometry()
        window = self.geometry()
        x = (screen.width() - window.width()) // 2
        y = (screen.height() - window.height()) // 2
        self.move(x, y)

    def style_buttons(self):
        """Apply styling to navigation buttons"""
        button_style = """
            QPushButton {
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
                min-width: 80px;
            }
        """

        self.back_button.setStyleSheet(button_style + """
            QPushButton {
                background-color: #95a5a6;
                color: white;
                border: none;
            }
            QPushButton:hover:enabled {
                background-color: #7f8c8d;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
                color: #7f8c8d;
            }
        """)

        self.next_button.setStyleSheet(button_style + """
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)

        self.cancel_button.setStyleSheet(button_style + """
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)

    def go_next(self):
        """Navigate to next page"""
        current_index = self.stacked_widget.currentIndex()

        if current_index == 0:  # Welcome -> Detection
            self.stacked_widget.setCurrentIndex(1)
            self.back_button.setEnabled(True)
            self.next_button.setText("Next")
            self.next_button.setEnabled(False)

            # Start detection
            QTimer.singleShot(500, self.detection_page.start_detection)

        elif current_index == 1:  # Detection -> Configuration
            if self.config_page:
                self.stacked_widget.setCurrentIndex(2)
                self.next_button.setText("Start Setup")

        elif current_index == 2:  # Configuration -> Execution
            self.user_config = self.config_page.get_configuration()

            # Create execution page
            self.execution_page = ExecutionPage(self.user_config, self.system_info)
            self.execution_page.setup_completed.connect(self.on_setup_completed)
            self.stacked_widget.addWidget(self.execution_page)

            self.stacked_widget.setCurrentIndex(3)
            self.back_button.setEnabled(False)
            self.next_button.setEnabled(False)
            self.next_button.setText("Finish")

            # Start setup
            QTimer.singleShot(500, self.execution_page.start_setup)

        elif current_index == 4:  # Completion -> Close
            self.close()

    def go_back(self):
        """Navigate to previous page"""
        current_index = self.stacked_widget.currentIndex()

        if current_index > 0:
            self.stacked_widget.setCurrentIndex(current_index - 1)

            if current_index == 1:  # Back to welcome
                self.back_button.setEnabled(False)

            self.next_button.setEnabled(True)
            self.next_button.setText("Next")

    def on_detection_completed(self, system_info: Dict):
        """Handle completion of system detection"""
        self.system_info = system_info

        # Create configuration page
        self.config_page = ConfigurationPage(system_info)
        self.stacked_widget.addWidget(self.config_page)

        # Enable next button
        self.next_button.setEnabled(True)

    def on_setup_completed(self, success: bool):
        """Handle completion of setup process"""
        # Create completion page
        self.completion_page = CompletionPage(success)
        self.completion_page.launch_button.clicked.connect(self.launch_topdeck)
        self.completion_page.close_button.clicked.connect(self.close)

        self.stacked_widget.addWidget(self.completion_page)
        self.stacked_widget.setCurrentIndex(4)

        # Update navigation
        self.next_button.setEnabled(True)
        self.next_button.setText("Finish")

    def launch_topdeck(self):
        """Launch TopDeck application"""
        try:
            import subprocess
            subprocess.Popen(['topdeck'], start_new_session=True)
            self.close()
        except Exception as e:
            QMessageBox.warning(self, "Launch Error",
                              f"Could not launch TopDeck: {e}\n\n"
                              "You can start TopDeck manually from the application menu or by running 'topdeck' in terminal.")


def main():
    """Main entry point for setup wizard"""
    app = QApplication(sys.argv)

    # Set application properties
    app.setApplicationName("TopDeck Setup Wizard")
    app.setApplicationVersion("1.0.0")

    # Create and show wizard
    wizard = TopDeckSetupWizard()
    wizard.show()

    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
                logger.warning(f"Detection step {i} failed: {e}")

            # Small delay for visual feedback
            QThread.msleep(200)

        self.progress_bar.setValue(100)
        self.status_label.setText("Hardware detection completed!")

        # Complete detection
        self.detection_thread.quit()

    def detection_completed_handler(self):
        """Handle completion of hardware detection"""
        self.show_detection_results()
        self.detection_completed.emit(self.system_info)

    def show_detection_results(self):
        """Display detection results"""
        # Clear previous results
        for i in reversed(range(self.results_layout.count())):
            self.results_layout.itemAt(i).widget().setParent(None)

        # Create results summary
        summary_group = QGroupBox("Detection Summary")
        summary_layout = QGridLayout()

        # CPU
        cpu = self.system_info.get('cpu', {})
        summary_layout.addWidget(QLabel("🖥️ CPU:"), 0, 0)
        summary_layout.addWidget(QLabel(f"{cpu.get('model', 'Unknown')} ({cpu.get('cores', 'Unknown')} cores)"), 0, 1)

        # Memory
        memory = self.system_info.get('memory', {})
        summary_layout.addWidget(QLabel("💾 Memory:"), 1, 0)
        summary_layout.addWidget(QLabel(f"{memory.get('total_gb', 'Unknown')} GB {memory.get('type', '')}"), 1, 1)

        # GPU
        gpu = self.system_info.get('gpu', {})
        summary_layout.addWidget(QLabel("🎮 GPU:"), 2, 0)
        gpu_text = f"{gpu.get('total_cards', 0)} card(s)"
        if gpu.get('nvidia', {}).get('present'):
            gpu_text += " (NVIDIA)"
        elif gpu.get('amd', {}).get('present'):
            gpu_text += " (AMD)"
        elif gpu.get('intel', {}).get('present'):
            gpu_text += " (Intel)"
        summary_layout.addWidget(QLabel(gpu_text), 2, 1)

        # Sensors
        sensors = self.system_info.get('sensors', {})
        summary_layout.addWidget(QLabel("🌡️ Sensors:"), 3, 0)
        sensor_text = "Available" if sensors.get('lm_sensors_available') else "Limited"
        summary_layout.addWidget(QLabel(sensor_text), 3, 1)

        # Power
        power = self.system_info.get('power', {})
        summary_layout.addWidget(QLabel("🔋 Power:"), 4, 0)
        power_text = "Laptop" if power.get('has_battery') else "Desktop"
        summary_layout.addWidget(QLabel(power_text), 4, 1)

        summary_group.setLayout(summary_layout)
        self.results_layout.addWidget(summary_group)

        # Show results area
        self.results_area.show()
