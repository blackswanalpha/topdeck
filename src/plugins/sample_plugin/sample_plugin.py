"""Sample plugin for TopDeck demonstrating plugin framework capabilities."""

import sys
import platform
import psutil
from datetime import datetime
from typing import Dict, Any

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit,
    QGroupBox, QGridLayout, QProgressBar, QFrame
)
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QFont

# Import plugin framework (adjust path as needed)
sys.path.append('../../core')
from plugin_framework import ViewPlugin, PluginInfo


class SamplePluginWidget(QWidget):
    """Main widget for the sample plugin."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize sample plugin widget.
        
        Args:
            config: Plugin configuration
        """
        super().__init__()
        self.config = config or {}
        self._setup_ui()
        self._setup_timer()
        self._update_data()
    
    def _setup_ui(self) -> None:
        """Setup the plugin UI."""
        layout = QVBoxLayout(self)
        
        # Header
        header_label = QLabel("Sample Plugin")
        header_label.setFont(QFont("", 16, QFont.Weight.Bold))
        header_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(header_label)
        
        # Custom message
        custom_message = self.config.get('custom_message', 'Hello from Sample Plugin!')
        message_label = QLabel(custom_message)
        message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        message_label.setStyleSheet("color: #0057D8; font-size: 14px; margin: 10px;")
        layout.addWidget(message_label)
        
        # System information section
        self.system_group = QGroupBox("System Information")
        system_layout = QGridLayout(self.system_group)
        
        # System info labels
        self.os_label = QLabel("OS: Loading...")
        self.hostname_label = QLabel("Hostname: Loading...")
        self.uptime_label = QLabel("Uptime: Loading...")
        self.cpu_label = QLabel("CPU Usage: Loading...")
        self.memory_label = QLabel("Memory Usage: Loading...")
        
        system_layout.addWidget(self.os_label, 0, 0)
        system_layout.addWidget(self.hostname_label, 0, 1)
        system_layout.addWidget(self.uptime_label, 1, 0)
        system_layout.addWidget(self.cpu_label, 1, 1)
        system_layout.addWidget(self.memory_label, 2, 0, 1, 2)
        
        layout.addWidget(self.system_group)
        
        # Progress bars section
        if self.config.get('show_details', True):
            self.progress_group = QGroupBox("Resource Usage")
            progress_layout = QVBoxLayout(self.progress_group)
            
            # CPU progress bar
            cpu_layout = QHBoxLayout()
            cpu_layout.addWidget(QLabel("CPU:"))
            self.cpu_progress = QProgressBar()
            self.cpu_progress.setRange(0, 100)
            cpu_layout.addWidget(self.cpu_progress)
            progress_layout.addLayout(cpu_layout)
            
            # Memory progress bar
            memory_layout = QHBoxLayout()
            memory_layout.addWidget(QLabel("Memory:"))
            self.memory_progress = QProgressBar()
            self.memory_progress.setRange(0, 100)
            memory_layout.addWidget(self.memory_progress)
            progress_layout.addLayout(memory_layout)
            
            layout.addWidget(self.progress_group)
        
        # Plugin info section
        info_group = QGroupBox("Plugin Information")
        info_layout = QVBoxLayout(info_group)
        
        info_text = QTextEdit()
        info_text.setReadOnly(True)
        info_text.setMaximumHeight(100)
        info_text.setPlainText(
            "This is a sample plugin demonstrating the TopDeck plugin framework.\n"
            "It shows system information and resource usage in real-time.\n"
            "The plugin can be configured through the plugin manager."
        )
        info_layout.addWidget(info_text)
        
        layout.addWidget(info_group)
        
        # Control buttons
        buttons_layout = QHBoxLayout()
        
        refresh_button = QPushButton("Refresh Now")
        refresh_button.clicked.connect(self._update_data)
        buttons_layout.addWidget(refresh_button)
        
        buttons_layout.addStretch()
        
        config_info = QLabel(f"Refresh: {self.config.get('refresh_interval', 5000)}ms")
        config_info.setStyleSheet("color: gray; font-size: 12px;")
        buttons_layout.addWidget(config_info)
        
        layout.addLayout(buttons_layout)
        
        layout.addStretch()
    
    def _setup_timer(self) -> None:
        """Setup refresh timer."""
        self.timer = QTimer()
        self.timer.timeout.connect(self._update_data)
        
        # Get refresh interval from config
        interval = self.config.get('refresh_interval', 5000)
        self.timer.start(interval)
    
    def _update_data(self) -> None:
        """Update system data."""
        try:
            # System information
            self.os_label.setText(f"OS: {platform.system()} {platform.release()}")
            self.hostname_label.setText(f"Hostname: {platform.node()}")
            
            # Uptime
            boot_time = psutil.boot_time()
            uptime_seconds = datetime.now().timestamp() - boot_time
            uptime_hours = int(uptime_seconds // 3600)
            uptime_minutes = int((uptime_seconds % 3600) // 60)
            self.uptime_label.setText(f"Uptime: {uptime_hours}h {uptime_minutes}m")
            
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=0.1)
            self.cpu_label.setText(f"CPU Usage: {cpu_percent:.1f}%")
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            memory_gb = memory.used / (1024**3)
            total_gb = memory.total / (1024**3)
            self.memory_label.setText(f"Memory: {memory_gb:.1f}/{total_gb:.1f} GB ({memory_percent:.1f}%)")
            
            # Update progress bars if they exist
            if hasattr(self, 'cpu_progress'):
                self.cpu_progress.setValue(int(cpu_percent))
            
            if hasattr(self, 'memory_progress'):
                self.memory_progress.setValue(int(memory_percent))
                
        except Exception as e:
            print(f"Error updating sample plugin data: {e}")
    
    def update_config(self, config: Dict[str, Any]) -> None:
        """Update plugin configuration.
        
        Args:
            config: New configuration
        """
        self.config = config
        
        # Update timer interval
        interval = config.get('refresh_interval', 5000)
        if hasattr(self, 'timer'):
            self.timer.setInterval(interval)


class Plugin(ViewPlugin):
    """Sample plugin implementation."""
    
    def __init__(self, plugin_info: PluginInfo):
        """Initialize sample plugin.
        
        Args:
            plugin_info: Plugin information
        """
        super().__init__(plugin_info)
        self.widget = None
    
    def initialize(self) -> bool:
        """Initialize the plugin.
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            self.logger.info("Initializing sample plugin")
            
            # Create widget with current configuration
            self.widget = SamplePluginWidget(self.get_config())
            
            self.logger.info("Sample plugin initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error initializing sample plugin: {e}")
            return False
    
    def cleanup(self) -> bool:
        """Cleanup plugin resources.
        
        Returns:
            True if cleanup successful, False otherwise
        """
        try:
            self.logger.info("Cleaning up sample plugin")
            
            if self.widget:
                # Stop timer if it exists
                if hasattr(self.widget, 'timer'):
                    self.widget.timer.stop()
                
                # Clean up widget
                self.widget.deleteLater()
                self.widget = None
            
            self.logger.info("Sample plugin cleaned up successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error cleaning up sample plugin: {e}")
            return False
    
    def get_view(self) -> QWidget:
        """Get the view widget.
        
        Returns:
            View widget instance
        """
        return self.widget
    
    def get_view_name(self) -> str:
        """Get the view name for registration.
        
        Returns:
            View name
        """
        return "sample_plugin"
    
    def set_config(self, config_data: Dict[str, Any]) -> None:
        """Set plugin configuration.
        
        Args:
            config_data: Configuration data
        """
        super().set_config(config_data)
        
        # Update widget configuration
        if self.widget:
            self.widget.update_config(config_data)
    
    def activate(self) -> bool:
        """Activate the plugin.
        
        Returns:
            True if activation successful, False otherwise
        """
        self.logger.info("Sample plugin activated")
        return True
    
    def deactivate(self) -> bool:
        """Deactivate the plugin.
        
        Returns:
            True if deactivation successful, False otherwise
        """
        self.logger.info("Sample plugin deactivated")
        return True
