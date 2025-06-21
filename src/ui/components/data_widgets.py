"""Data visualization widgets for disk usage monitoring."""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QTableWidget, QTableWidgetItem, QHeaderView,
                            QFrame, QScrollArea, QGridLayout, QPushButton,
                            QProgressBar, QGroupBox)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QColor, QPalette

from core.logger import get_logger


class AlertsWidget(QWidget):
    """Widget for displaying disk usage alerts."""
    
    alert_acknowledged = pyqtSignal(dict)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = get_logger(self.__class__.__name__)
        self.alerts = []
        self.init_ui()
    
    def init_ui(self):
        """Initialize the alerts UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Header
        header_layout = QHBoxLayout()
        self.title_label = QLabel("Disk Usage Alerts")
        self.title_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        header_layout.addWidget(self.title_label)
        
        self.count_label = QLabel("0 alerts")
        self.count_label.setStyleSheet("color: #6c757d;")
        header_layout.addWidget(self.count_label)
        header_layout.addStretch()
        
        layout.addLayout(header_layout)
        
        # Alerts container
        self.alerts_scroll = QScrollArea()
        self.alerts_scroll.setWidgetResizable(True)
        self.alerts_scroll.setMaximumHeight(200)
        
        self.alerts_container = QWidget()
        self.alerts_layout = QVBoxLayout(self.alerts_container)
        self.alerts_layout.setContentsMargins(0, 0, 0, 0)
        
        self.alerts_scroll.setWidget(self.alerts_container)
        layout.addWidget(self.alerts_scroll)
        
        # No alerts message
        self.no_alerts_label = QLabel("No alerts")
        self.no_alerts_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.no_alerts_label.setStyleSheet("color: #28a745; font-style: italic; padding: 20px;")
        layout.addWidget(self.no_alerts_label)
        
        self.update_display()
    
    def set_alerts(self, alerts: List[Dict[str, Any]]):
        """Set the alerts to display.
        
        Args:
            alerts: List of alert dictionaries
        """
        self.alerts = alerts
        self.update_display()
    
    def update_display(self):
        """Update the alerts display."""
        # Clear existing alerts
        for i in reversed(range(self.alerts_layout.count())):
            child = self.alerts_layout.takeAt(i)
            if child.widget():
                child.widget().deleteLater()
        
        # Update count
        self.count_label.setText(f"{len(self.alerts)} alerts")
        
        if not self.alerts:
            self.no_alerts_label.show()
            self.alerts_scroll.hide()
            return
        
        self.no_alerts_label.hide()
        self.alerts_scroll.show()
        
        # Add alert widgets
        for alert in self.alerts:
            alert_widget = self._create_alert_widget(alert)
            self.alerts_layout.addWidget(alert_widget)
        
        self.alerts_layout.addStretch()
    
    def _create_alert_widget(self, alert: Dict[str, Any]) -> QWidget:
        """Create a widget for a single alert.
        
        Args:
            alert: Alert dictionary
            
        Returns:
            Alert widget
        """
        widget = QFrame()
        widget.setFrameStyle(QFrame.Shape.Box)
        
        # Set background color based on severity
        if alert.get('severity') == 'critical':
            widget.setStyleSheet("""
                QFrame { 
                    background-color: #f8d7da; 
                    border: 1px solid #f5c6cb; 
                    border-radius: 4px; 
                    padding: 8px; 
                    margin: 2px;
                }
            """)
        else:
            widget.setStyleSheet("""
                QFrame { 
                    background-color: #fff3cd; 
                    border: 1px solid #ffeaa7; 
                    border-radius: 4px; 
                    padding: 8px; 
                    margin: 2px;
                }
            """)
        
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        
        # Alert header
        header_layout = QHBoxLayout()
        
        severity_label = QLabel(alert.get('severity', 'warning').upper())
        severity_label.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        if alert.get('severity') == 'critical':
            severity_label.setStyleSheet("color: #721c24;")
        else:
            severity_label.setStyleSheet("color: #856404;")
        header_layout.addWidget(severity_label)
        
        header_layout.addStretch()
        
        timestamp = alert.get('timestamp', '')
        if timestamp:
            try:
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                time_str = dt.strftime("%H:%M:%S")
            except:
                time_str = timestamp
            time_label = QLabel(time_str)
            time_label.setStyleSheet("color: #6c757d; font-size: 11px;")
            header_layout.addWidget(time_label)
        
        layout.addLayout(header_layout)
        
        # Alert message
        message = f"{alert.get('device_path', 'Unknown')} ({alert.get('mount_point', 'Unknown')})"
        message += f" is {alert.get('usage_percent', 0):.1f}% full"
        message += f" ({alert.get('used_gb', 0):.1f}GB / {alert.get('total_gb', 0):.1f}GB)"
        
        message_label = QLabel(message)
        message_label.setWordWrap(True)
        message_label.setStyleSheet("font-size: 12px; margin: 4px 0;")
        layout.addWidget(message_label)
        
        return widget


class HistoricalDataTable(QWidget):
    """Table widget for displaying historical disk usage data."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = get_logger(self.__class__.__name__)
        self.init_ui()
    
    def init_ui(self):
        """Initialize the table UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Table
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSortingEnabled(True)
        
        # Set headers
        headers = ["Timestamp", "Device", "Mount Point", "Usage %", "Used (GB)", "Free (GB)", "Total (GB)"]
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        
        # Configure header
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)  # Timestamp
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)  # Device
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)           # Mount Point
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)  # Usage %
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)  # Used
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)  # Free
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)  # Total
        
        layout.addWidget(self.table)
    
    def set_data(self, data: List[Dict[str, Any]]):
        """Set table data.
        
        Args:
            data: List of historical data records
        """
        self.table.setRowCount(len(data))
        
        for row, record in enumerate(data):
            # Timestamp
            timestamp = record.get('timestamp', '')
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    timestamp_str = dt.strftime("%Y-%m-%d %H:%M:%S")
                except:
                    timestamp_str = timestamp
            else:
                timestamp_str = ''
            self.table.setItem(row, 0, QTableWidgetItem(timestamp_str))
            
            # Device
            device = record.get('device_path', record.get('device', ''))
            self.table.setItem(row, 1, QTableWidgetItem(device))
            
            # Mount Point
            mount_point = record.get('mount_point', record.get('mountpoint', ''))
            self.table.setItem(row, 2, QTableWidgetItem(mount_point))
            
            # Usage %
            usage_percent = record.get('usage_percent', 0)
            usage_item = QTableWidgetItem(f"{usage_percent:.1f}%")
            usage_item.setData(Qt.ItemDataRole.UserRole, usage_percent)
            
            # Color code based on usage
            if usage_percent >= 95:
                usage_item.setBackground(QColor(248, 215, 218))  # Red
            elif usage_percent >= 85:
                usage_item.setBackground(QColor(255, 243, 205))  # Yellow
            
            self.table.setItem(row, 3, usage_item)
            
            # Used (GB)
            used_bytes = record.get('used_bytes', 0)
            used_gb = used_bytes / (1024**3) if used_bytes else 0
            self.table.setItem(row, 4, QTableWidgetItem(f"{used_gb:.2f}"))
            
            # Free (GB)
            free_bytes = record.get('free_bytes', 0)
            free_gb = free_bytes / (1024**3) if free_bytes else 0
            self.table.setItem(row, 5, QTableWidgetItem(f"{free_gb:.2f}"))
            
            # Total (GB)
            total_bytes = record.get('total_bytes', 0)
            total_gb = total_bytes / (1024**3) if total_bytes else 0
            self.table.setItem(row, 6, QTableWidgetItem(f"{total_gb:.2f}"))
    
    def clear_data(self):
        """Clear table data."""
        self.table.setRowCount(0)


class SummaryStatsWidget(QWidget):
    """Widget for displaying summary statistics."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = get_logger(self.__class__.__name__)
        self.init_ui()
    
    def init_ui(self):
        """Initialize the summary stats UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Title
        title = QLabel("Summary Statistics")
        title.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Stats grid
        self.stats_group = QGroupBox()
        self.stats_layout = QGridLayout(self.stats_group)
        layout.addWidget(self.stats_group)
        
        # Initialize stat labels
        self.stat_labels = {}
        self._create_stat_row(0, "Total Partitions:", "total_partitions")
        self._create_stat_row(1, "Average Usage:", "avg_usage")
        self._create_stat_row(2, "Highest Usage:", "max_usage")
        self._create_stat_row(3, "Total Capacity:", "total_capacity")
        self._create_stat_row(4, "Total Used:", "total_used")
        self._create_stat_row(5, "Total Free:", "total_free")
        
        layout.addStretch()
    
    def _create_stat_row(self, row: int, label_text: str, key: str):
        """Create a statistics row.
        
        Args:
            row: Row number
            label_text: Label text
            key: Key for the stat value
        """
        label = QLabel(label_text)
        label.setFont(QFont("Arial", 10))
        self.stats_layout.addWidget(label, row, 0)
        
        value_label = QLabel("--")
        value_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        value_label.setStyleSheet("color: #007bff;")
        self.stats_layout.addWidget(value_label, row, 1)
        
        self.stat_labels[key] = value_label
    
    def update_stats(self, data: List[Dict[str, Any]]):
        """Update statistics from data.
        
        Args:
            data: List of disk usage records
        """
        if not data:
            for label in self.stat_labels.values():
                label.setText("--")
            return
        
        # Calculate statistics
        partitions = set()
        usage_percentages = []
        total_capacity = 0
        total_used = 0
        total_free = 0
        
        for record in data:
            device = record.get('device_path', record.get('device', ''))
            mount_point = record.get('mount_point', record.get('mountpoint', ''))
            partitions.add(f"{device}:{mount_point}")
            
            usage_percent = record.get('usage_percent', 0)
            usage_percentages.append(usage_percent)
            
            total_bytes = record.get('total_bytes', 0)
            used_bytes = record.get('used_bytes', 0)
            free_bytes = record.get('free_bytes', 0)
            
            total_capacity += total_bytes
            total_used += used_bytes
            total_free += free_bytes
        
        # Update labels
        self.stat_labels['total_partitions'].setText(str(len(partitions)))
        
        if usage_percentages:
            avg_usage = sum(usage_percentages) / len(usage_percentages)
            max_usage = max(usage_percentages)
            self.stat_labels['avg_usage'].setText(f"{avg_usage:.1f}%")
            self.stat_labels['max_usage'].setText(f"{max_usage:.1f}%")
        else:
            self.stat_labels['avg_usage'].setText("--")
            self.stat_labels['max_usage'].setText("--")
        
        # Convert bytes to GB
        self.stat_labels['total_capacity'].setText(f"{total_capacity / (1024**3):.1f} GB")
        self.stat_labels['total_used'].setText(f"{total_used / (1024**3):.1f} GB")
        self.stat_labels['total_free'].setText(f"{total_free / (1024**3):.1f} GB")
