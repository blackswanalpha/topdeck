"""Home dashboard view."""

from typing import Dict, Any
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
                            QLabel, QFrame, QProgressBar, QPushButton)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont

from ui.views.base_view import BaseView
from services.base_service import service_manager
from services.disk_service import DiskService
from services.process_service import ProcessService


class MetricCard(QFrame):
    """Widget for displaying a system metric."""
    
    def __init__(self, title: str, parent=None):
        """Initialize metric card.
        
        Args:
            title: Card title
            parent: Parent widget
        """
        super().__init__(parent)
        self.title = title
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Setup the card UI."""
        self.setFrameStyle(QFrame.Shape.StyledPanel)
        self.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)
        
        # Title
        title_label = QLabel(self.title)
        title_font = QFont()
        title_font.setPointSize(12)
        title_font.setBold(True)
        title_label.setFont(title_font)
        layout.addWidget(title_label)
        
        # Value
        self.value_label = QLabel("--")
        value_font = QFont()
        value_font.setPointSize(24)
        value_font.setBold(True)
        self.value_label.setFont(value_font)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.value_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        # Details
        self.details_label = QLabel("")
        self.details_label.setStyleSheet("color: #666; font-size: 11px;")
        self.details_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.details_label)
    
    def update_value(self, value: float, details: str = "", max_value: float = 100) -> None:
        """Update the card value.
        
        Args:
            value: Current value
            details: Additional details text
            max_value: Maximum value for progress bar
        """
        self.value_label.setText(f"{value:.1f}%")
        self.progress_bar.setValue(int(value))
        self.details_label.setText(details)
        
        # Color coding based on value
        if value >= 80:
            color = "#dc3545"  # Red
        elif value >= 60:
            color = "#fd7e14"  # Orange
        else:
            color = "#20c997"  # Green
        
        self.progress_bar.setStyleSheet(f"""
            QProgressBar::chunk {{
                background-color: {color};
            }}
        """)


class HomeView(BaseView):
    """Home dashboard view showing system overview."""
    
    def __init__(self, parent=None):
        """Initialize home view."""
        super().__init__("System Overview", parent)
        
        # Services
        self.disk_service = None
        self.process_service = None
        
        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self._update_metrics)
        self.update_timer.start(2000)  # Update every 2 seconds
        
        self._setup_services()
    
    def init_ui(self) -> None:
        """Initialize the home view UI."""
        # Metrics grid
        metrics_layout = QGridLayout()
        metrics_layout.setSpacing(20)
        
        # Create metric cards
        self.cpu_card = MetricCard("CPU Usage")
        self.memory_card = MetricCard("Memory Usage")
        self.disk_card = MetricCard("Disk Usage")
        self.network_card = MetricCard("Network")
        
        # Add cards to grid
        metrics_layout.addWidget(self.cpu_card, 0, 0)
        metrics_layout.addWidget(self.memory_card, 0, 1)
        metrics_layout.addWidget(self.disk_card, 1, 0)
        metrics_layout.addWidget(self.network_card, 1, 1)
        
        # Add metrics to content layout
        metrics_widget = QWidget()
        metrics_widget.setLayout(metrics_layout)
        self.content_layout.addWidget(metrics_widget)
        
        # Quick actions section
        self._create_quick_actions()
        
        # Recent activity section
        self._create_recent_activity()
        
        # Add stretch
        self.content_layout.addStretch()
    
    def _create_quick_actions(self) -> None:
        """Create quick actions section."""
        # Section title
        title_label = QLabel("Quick Actions")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        self.content_layout.addWidget(title_label)
        
        # Actions layout
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(10)
        
        # Action buttons
        actions = [
            ("Refresh All", self._refresh_all),
            ("Open Task Manager", self._open_task_manager),
            ("View Disk Usage", self._open_disk_view),
            ("System Info", self._show_system_info)
        ]
        
        for text, callback in actions:
            button = QPushButton(text)
            button.clicked.connect(callback)
            button.setMinimumHeight(40)
            actions_layout.addWidget(button)
        
        actions_widget = QWidget()
        actions_widget.setLayout(actions_layout)
        self.content_layout.addWidget(actions_widget)
    
    def _create_recent_activity(self) -> None:
        """Create recent activity section."""
        # Section title
        title_label = QLabel("System Status")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        self.content_layout.addWidget(title_label)
        
        # Status frame
        status_frame = QFrame()
        status_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        status_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        
        status_layout = QVBoxLayout(status_frame)
        
        self.status_label = QLabel("System monitoring active...")
        self.status_label.setStyleSheet("color: #28a745; font-weight: bold;")
        status_layout.addWidget(self.status_label)
        
        self.uptime_label = QLabel("Uptime: --")
        status_layout.addWidget(self.uptime_label)
        
        self.processes_label = QLabel("Processes: --")
        status_layout.addWidget(self.processes_label)
        
        self.content_layout.addWidget(status_frame)
    
    def _setup_services(self) -> None:
        """Setup required services."""
        # Get or create disk service
        self.disk_service = service_manager.get_service("disk")
        if not self.disk_service:
            self.disk_service = DiskService()
            service_manager.register_service("disk", self.disk_service)
        
        # Get or create process service
        self.process_service = service_manager.get_service("process")
        if not self.process_service:
            self.process_service = ProcessService()
            service_manager.register_service("process", self.process_service)
        
        # Start services
        self.disk_service.start()
        self.process_service.start()
    
    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new data."""
        # This view gets data from multiple services
        pass
    
    def _update_metrics(self) -> None:
        """Update all metric cards."""
        try:
            # Update CPU and Memory from process service
            if self.process_service:
                process_data = self.process_service.get_last_data()
                if process_data and 'system_stats' in process_data:
                    stats = process_data['system_stats']
                    
                    # CPU
                    cpu_percent = stats.get('cpu_percent', 0)
                    self.cpu_card.update_value(cpu_percent, f"{cpu_percent:.1f}% usage")
                    
                    # Memory
                    mem_percent = stats.get('memory_percent', 0)
                    mem_used = stats.get('memory_used_gb', 0)
                    mem_total = stats.get('memory_total_gb', 0)
                    self.memory_card.update_value(
                        mem_percent, 
                        f"{mem_used:.1f} GB / {mem_total:.1f} GB"
                    )
                    
                    # Process count
                    process_count = process_data.get('process_count', 0)
                    self.processes_label.setText(f"Processes: {process_count}")
            
            # Update Disk from disk service
            if self.disk_service:
                disk_data = self.disk_service.get_last_data()
                if disk_data:
                    total_usage = self.disk_service.get_total_disk_usage()
                    disk_percent = total_usage.get('total_percent', 0)
                    used_gb = total_usage.get('total_used_gb', 0)
                    total_gb = total_usage.get('total_size_gb', 0)
                    self.disk_card.update_value(
                        disk_percent,
                        f"{used_gb:.1f} GB / {total_gb:.1f} GB"
                    )
            
            # Network (placeholder for now)
            self.network_card.update_value(0, "No data available")
            
        except Exception as e:
            self.logger.error(f"Error updating metrics: {e}")
    
    def _refresh_all(self) -> None:
        """Refresh all data."""
        if self.disk_service:
            self.disk_service.refresh_now()
        if self.process_service:
            self.process_service.refresh_now()
        self.show_info("Refreshing all data...")
    
    def _open_task_manager(self) -> None:
        """Open task manager view."""
        self.action_requested.emit("switch_view", {"view": "processes"})
    
    def _open_disk_view(self) -> None:
        """Open disk usage view."""
        self.action_requested.emit("switch_view", {"view": "disk"})
    
    def _show_system_info(self) -> None:
        """Show system information."""
        self.show_info("System information feature coming soon!")
