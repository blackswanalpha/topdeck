"""Interactive chart components for disk usage visualization."""

import sys
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QComboBox, QPushButton, QFrame, QSizePolicy)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QFontMetrics

from core.logger import get_logger


class TimeRangeSelector(QWidget):
    """Widget for selecting time ranges for historical data."""
    
    range_changed = pyqtSignal(str, int)  # range_type, value
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = get_logger(self.__class__.__name__)
        self.init_ui()
    
    def init_ui(self):
        """Initialize the time range selector UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Time range selector
        self.range_combo = QComboBox()
        self.range_combo.addItems([
            "Last 6 Hours",
            "Last 24 Hours", 
            "Last 3 Days",
            "Last Week",
            "Last Month",
            "Last 3 Months"
        ])
        self.range_combo.setCurrentText("Last 24 Hours")
        self.range_combo.currentTextChanged.connect(self._on_range_changed)
        
        layout.addWidget(QLabel("Time Range:"))
        layout.addWidget(self.range_combo)
        layout.addStretch()
        
        # Refresh button
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self._on_refresh)
        layout.addWidget(self.refresh_btn)
    
    def _on_range_changed(self, range_text: str):
        """Handle time range selection change."""
        range_mapping = {
            "Last 6 Hours": ("hours", 6),
            "Last 24 Hours": ("hours", 24),
            "Last 3 Days": ("days", 3),
            "Last Week": ("days", 7),
            "Last Month": ("days", 30),
            "Last 3 Months": ("days", 90)
        }
        
        if range_text in range_mapping:
            range_type, value = range_mapping[range_text]
            self.range_changed.emit(range_type, value)
    
    def _on_refresh(self):
        """Handle refresh button click."""
        self._on_range_changed(self.range_combo.currentText())
    
    def get_current_range(self) -> Tuple[str, int]:
        """Get current selected range.
        
        Returns:
            Tuple of (range_type, value)
        """
        range_text = self.range_combo.currentText()
        range_mapping = {
            "Last 6 Hours": ("hours", 6),
            "Last 24 Hours": ("hours", 24),
            "Last 3 Days": ("days", 3),
            "Last Week": ("days", 7),
            "Last Month": ("days", 30),
            "Last 3 Months": ("days", 90)
        }
        return range_mapping.get(range_text, ("hours", 24))


class SimpleLineChart(QWidget):
    """Simple line chart widget for disk usage trends."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = get_logger(self.__class__.__name__)
        
        self.data_points = []  # List of (timestamp, value) tuples
        self.title = "Disk Usage Over Time"
        self.y_label = "Usage %"
        self.max_value = 100
        self.min_value = 0
        
        # Chart styling
        self.background_color = QColor(248, 249, 250)
        self.grid_color = QColor(220, 220, 220)
        self.line_color = QColor(52, 144, 220)
        self.text_color = QColor(33, 37, 41)
        
        self.setMinimumSize(400, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    
    def set_data(self, data_points: List[Tuple[datetime, float]], title: str = None, y_label: str = None):
        """Set chart data.
        
        Args:
            data_points: List of (timestamp, value) tuples
            title: Chart title
            y_label: Y-axis label
        """
        self.data_points = data_points
        if title:
            self.title = title
        if y_label:
            self.y_label = y_label
        
        # Calculate value range
        if data_points:
            values = [point[1] for point in data_points]
            self.min_value = max(0, min(values) - 5)
            self.max_value = min(100, max(values) + 5)
        
        self.update()
    
    def paintEvent(self, event):
        """Paint the chart."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Fill background
        painter.fillRect(self.rect(), self.background_color)
        
        if not self.data_points:
            # Draw "No Data" message
            painter.setPen(self.text_color)
            painter.setFont(QFont("Arial", 12))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No Data Available")
            return
        
        # Calculate chart area
        margin = 60
        chart_rect = self.rect().adjusted(margin, margin, -margin, -margin)
        
        # Draw title
        painter.setPen(self.text_color)
        painter.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        title_rect = self.rect().adjusted(0, 10, 0, -self.height() + 40)
        painter.drawText(title_rect, Qt.AlignmentFlag.AlignCenter, self.title)
        
        # Draw grid and axes
        self._draw_grid(painter, chart_rect)
        
        # Draw data line
        self._draw_data_line(painter, chart_rect)
        
        # Draw labels
        self._draw_labels(painter, chart_rect)
    
    def _draw_grid(self, painter: QPainter, chart_rect):
        """Draw chart grid and axes."""
        painter.setPen(QPen(self.grid_color, 1))
        
        # Vertical grid lines (time)
        for i in range(5):
            x = chart_rect.left() + (chart_rect.width() * i / 4)
            painter.drawLine(int(x), chart_rect.top(), int(x), chart_rect.bottom())
        
        # Horizontal grid lines (values)
        for i in range(6):
            y = chart_rect.top() + (chart_rect.height() * i / 5)
            painter.drawLine(chart_rect.left(), int(y), chart_rect.right(), int(y))
        
        # Draw axes
        painter.setPen(QPen(self.text_color, 2))
        painter.drawLine(chart_rect.bottomLeft(), chart_rect.bottomRight())  # X-axis
        painter.drawLine(chart_rect.bottomLeft(), chart_rect.topLeft())      # Y-axis
    
    def _draw_data_line(self, painter: QPainter, chart_rect):
        """Draw the data line."""
        if len(self.data_points) < 2:
            return
        
        painter.setPen(QPen(self.line_color, 3))
        
        # Calculate point positions
        points = []
        time_range = self.data_points[-1][0] - self.data_points[0][0]
        value_range = self.max_value - self.min_value
        
        for timestamp, value in self.data_points:
            # Calculate x position based on time
            time_offset = timestamp - self.data_points[0][0]
            x_ratio = time_offset.total_seconds() / time_range.total_seconds() if time_range.total_seconds() > 0 else 0
            x = chart_rect.left() + (chart_rect.width() * x_ratio)
            
            # Calculate y position based on value
            y_ratio = (value - self.min_value) / value_range if value_range > 0 else 0
            y = chart_rect.bottom() - (chart_rect.height() * y_ratio)
            
            points.append((int(x), int(y)))
        
        # Draw line segments
        for i in range(len(points) - 1):
            painter.drawLine(points[i][0], points[i][1], points[i+1][0], points[i+1][1])
        
        # Draw data points
        painter.setBrush(QBrush(self.line_color))
        for x, y in points:
            painter.drawEllipse(x - 3, y - 3, 6, 6)
    
    def _draw_labels(self, painter: QPainter, chart_rect):
        """Draw axis labels."""
        painter.setPen(self.text_color)
        painter.setFont(QFont("Arial", 9))
        
        # Y-axis labels (values)
        for i in range(6):
            value = self.min_value + (self.max_value - self.min_value) * (5 - i) / 5
            y = chart_rect.top() + (chart_rect.height() * i / 5)
            label_rect = self.rect().adjusted(0, int(y) - 10, chart_rect.left() - 5, int(y) + 10)
            painter.drawText(label_rect, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{value:.1f}")
        
        # X-axis labels (time)
        if self.data_points:
            for i in range(5):
                time_ratio = i / 4
                timestamp = self.data_points[0][0] + (self.data_points[-1][0] - self.data_points[0][0]) * time_ratio
                x = chart_rect.left() + (chart_rect.width() * i / 4)
                
                # Format timestamp based on range
                time_range = self.data_points[-1][0] - self.data_points[0][0]
                if time_range.days > 7:
                    time_str = timestamp.strftime("%m/%d")
                elif time_range.days > 1:
                    time_str = timestamp.strftime("%m/%d %H:%M")
                else:
                    time_str = timestamp.strftime("%H:%M")
                
                label_rect = self.rect().adjusted(int(x) - 30, chart_rect.bottom() + 5, int(x) + 30, self.height())
                painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignTop, time_str)
        
        # Y-axis label
        painter.save()
        painter.translate(20, chart_rect.center().y())
        painter.rotate(-90)
        painter.drawText(-50, -5, 100, 20, Qt.AlignmentFlag.AlignCenter, self.y_label)
        painter.restore()


class DiskUsageChart(QWidget):
    """Complete disk usage chart widget with time range selector."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = get_logger(self.__class__.__name__)
        self.init_ui()
        
        # Auto-refresh timer
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.refresh_data)
        self.refresh_timer.start(60000)  # Refresh every minute
    
    def init_ui(self):
        """Initialize the chart UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # Time range selector
        self.time_selector = TimeRangeSelector()
        self.time_selector.range_changed.connect(self.on_range_changed)
        layout.addWidget(self.time_selector)
        
        # Chart
        self.chart = SimpleLineChart()
        layout.addWidget(self.chart)
        
        # Status label
        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet("color: #6c757d; font-size: 12px;")
        layout.addWidget(self.status_label)
    
    def on_range_changed(self, range_type: str, value: int):
        """Handle time range change."""
        self.status_label.setText(f"Loading data for last {value} {range_type}...")
        self.refresh_data()
    
    def refresh_data(self):
        """Refresh chart data."""
        # This will be connected to the disk service
        self.status_label.setText("Data refreshed at " + datetime.now().strftime("%H:%M:%S"))
    
    def set_data(self, data_points: List[Tuple[datetime, float]], device_path: str = None):
        """Set chart data.
        
        Args:
            data_points: List of (timestamp, usage_percent) tuples
            device_path: Device path for the chart title
        """
        title = f"Disk Usage Trend"
        if device_path:
            title += f" - {device_path}"
        
        self.chart.set_data(data_points, title, "Usage %")
        self.status_label.setText(f"Showing {len(data_points)} data points")
    
    def clear_data(self):
        """Clear chart data."""
        self.chart.set_data([])
        self.status_label.setText("No data available")
