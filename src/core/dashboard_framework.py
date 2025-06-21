"""Dashboard framework for TopDeck system overview and widgets."""

import json
from abc import abstractmethod
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Any, Optional, Callable, Union
from pathlib import Path

from PyQt6.QtWidgets import QWidget, QFrame, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar
from PyQt6.QtCore import QObject, pyqtSignal, QTimer, Qt
from PyQt6.QtGui import QFont, QPainter, QPen, QBrush, QColor

from core.logger import get_logger
from core.config_manager import config


class WidgetSize(Enum):
    """Dashboard widget sizes."""
    SMALL = "small"      # 1x1 grid
    MEDIUM = "medium"    # 2x1 grid
    LARGE = "large"      # 2x2 grid
    WIDE = "wide"        # 3x1 grid
    TALL = "tall"        # 1x3 grid
    EXTRA_LARGE = "xl"   # 3x2 grid


class WidgetType(Enum):
    """Dashboard widget types."""
    METRIC = "metric"           # Single metric display
    CHART = "chart"            # Chart/graph widget
    STATUS = "status"          # Status indicator
    PROGRESS = "progress"      # Progress bar
    LIST = "list"              # List of items
    GAUGE = "gauge"            # Circular gauge
    SPARKLINE = "sparkline"    # Mini line chart
    CUSTOM = "custom"          # Custom widget


@dataclass
class WidgetConfig:
    """Dashboard widget configuration."""
    id: str
    title: str
    widget_type: WidgetType
    size: WidgetSize
    position: tuple  # (row, col)
    data_source: str  # Service or metric path
    refresh_interval: int = 5000  # milliseconds
    enabled: bool = True
    settings: Dict[str, Any] = None
    created_at: str = ""
    updated_at: str = ""
    
    def __post_init__(self):
        if self.settings is None:
            self.settings = {}
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            self.updated_at = self.created_at
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'title': self.title,
            'widget_type': self.widget_type.value,
            'size': self.size.value,
            'position': self.position,
            'data_source': self.data_source,
            'refresh_interval': self.refresh_interval,
            'enabled': self.enabled,
            'settings': self.settings,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'WidgetConfig':
        """Create from dictionary."""
        return cls(
            id=data['id'],
            title=data['title'],
            widget_type=WidgetType(data['widget_type']),
            size=WidgetSize(data['size']),
            position=tuple(data['position']),
            data_source=data['data_source'],
            refresh_interval=data.get('refresh_interval', 5000),
            enabled=data.get('enabled', True),
            settings=data.get('settings', {}),
            created_at=data.get('created_at', ''),
            updated_at=data.get('updated_at', '')
        )


@dataclass
class DashboardLayout:
    """Dashboard layout configuration."""
    id: str
    name: str
    description: str
    grid_rows: int = 6
    grid_cols: int = 4
    widgets: List[WidgetConfig] = None
    is_default: bool = False
    created_at: str = ""
    updated_at: str = ""
    
    def __post_init__(self):
        if self.widgets is None:
            self.widgets = []
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            self.updated_at = self.created_at
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'grid_rows': self.grid_rows,
            'grid_cols': self.grid_cols,
            'widgets': [w.to_dict() for w in self.widgets],
            'is_default': self.is_default,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DashboardLayout':
        """Create from dictionary."""
        return cls(
            id=data['id'],
            name=data['name'],
            description=data['description'],
            grid_rows=data.get('grid_rows', 6),
            grid_cols=data.get('grid_cols', 4),
            widgets=[WidgetConfig.from_dict(w) for w in data.get('widgets', [])],
            is_default=data.get('is_default', False),
            created_at=data.get('created_at', ''),
            updated_at=data.get('updated_at', '')
        )


class DashboardWidget(QFrame):
    """Base class for dashboard widgets."""
    
    # Signals
    data_updated = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)
    settings_changed = pyqtSignal(dict)
    
    def __init__(self, config: WidgetConfig, parent=None):
        """Initialize dashboard widget.
        
        Args:
            config: Widget configuration
            parent: Parent widget
        """
        super().__init__(parent)
        self.config = config
        self.logger = get_logger(f"DashboardWidget.{config.id}")
        self.current_data = {}
        
        # Setup widget appearance
        self._setup_widget()
        
        # Setup refresh timer
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.refresh_data)
        self.refresh_timer.start(config.refresh_interval)
    
    def _setup_widget(self) -> None:
        """Setup widget appearance and layout."""
        self.setFrameStyle(QFrame.Shape.StyledPanel)
        self.setStyleSheet("""
            QFrame {
                border: 1px solid #ccc;
                border-radius: 8px;
                background-color: white;
                margin: 2px;
            }
            QFrame:hover {
                border: 2px solid #0078d4;
            }
        """)
        
        # Main layout
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(8, 8, 8, 8)
        
        # Title
        self.title_label = QLabel(self.config.title)
        self.title_label.setFont(QFont("", 10, QFont.Weight.Bold))
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.main_layout.addWidget(self.title_label)
        
        # Content area
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.addWidget(self.content_widget)
        
        # Initialize widget-specific UI
        self.init_ui()
    
    @abstractmethod
    def init_ui(self) -> None:
        """Initialize widget-specific UI."""
        pass
    
    @abstractmethod
    def update_data(self, data: Dict[str, Any]) -> None:
        """Update widget with new data.
        
        Args:
            data: New data to display
        """
        pass
    
    @abstractmethod
    def refresh_data(self) -> None:
        """Refresh widget data from data source."""
        pass
    
    def get_size_hint(self) -> tuple:
        """Get widget size hint based on configuration.
        
        Returns:
            (width, height) size hint
        """
        size_map = {
            WidgetSize.SMALL: (200, 150),
            WidgetSize.MEDIUM: (400, 150),
            WidgetSize.LARGE: (400, 300),
            WidgetSize.WIDE: (600, 150),
            WidgetSize.TALL: (200, 450),
            WidgetSize.EXTRA_LARGE: (600, 300)
        }
        return size_map.get(self.config.size, (200, 150))
    
    def get_grid_span(self) -> tuple:
        """Get grid span for layout.
        
        Returns:
            (row_span, col_span) for grid layout
        """
        span_map = {
            WidgetSize.SMALL: (1, 1),
            WidgetSize.MEDIUM: (1, 2),
            WidgetSize.LARGE: (2, 2),
            WidgetSize.WIDE: (1, 3),
            WidgetSize.TALL: (3, 1),
            WidgetSize.EXTRA_LARGE: (2, 3)
        }
        return span_map.get(self.config.size, (1, 1))
    
    def update_config(self, new_config: WidgetConfig) -> None:
        """Update widget configuration.
        
        Args:
            new_config: New configuration
        """
        old_interval = self.config.refresh_interval
        self.config = new_config
        
        # Update title
        self.title_label.setText(new_config.title)
        
        # Update refresh interval if changed
        if new_config.refresh_interval != old_interval:
            self.refresh_timer.setInterval(new_config.refresh_interval)
        
        # Emit settings changed signal
        self.settings_changed.emit(new_config.settings)


class MetricWidget(DashboardWidget):
    """Widget for displaying a single metric value."""
    
    def init_ui(self) -> None:
        """Initialize metric widget UI."""
        # Value display
        self.value_label = QLabel("--")
        self.value_label.setFont(QFont("", 24, QFont.Weight.Bold))
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.value_label.setStyleSheet("color: #0078d4;")
        self.content_layout.addWidget(self.value_label)
        
        # Unit display
        self.unit_label = QLabel("")
        self.unit_label.setFont(QFont("", 10))
        self.unit_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.unit_label.setStyleSheet("color: #666;")
        self.content_layout.addWidget(self.unit_label)
        
        # Status indicator
        self.status_label = QLabel("")
        self.status_label.setFont(QFont("", 8))
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_layout.addWidget(self.status_label)
    
    def update_data(self, data: Dict[str, Any]) -> None:
        """Update metric widget with new data."""
        try:
            # Extract value from data using data source path
            value = self._extract_value(data, self.config.data_source)
            
            if value is not None:
                # Format value based on settings
                formatted_value = self._format_value(value)
                self.value_label.setText(formatted_value)
                
                # Update unit if specified
                unit = self.config.settings.get('unit', '')
                self.unit_label.setText(unit)
                
                # Update status based on thresholds
                self._update_status(value)
                
                self.current_data = {'value': value, 'formatted': formatted_value}
            else:
                self.value_label.setText("N/A")
                self.status_label.setText("No data")
                
        except Exception as e:
            self.logger.error(f"Error updating metric widget: {e}")
            self.value_label.setText("Error")
            self.error_occurred.emit(str(e))
    
    def refresh_data(self) -> None:
        """Refresh metric data from service."""
        try:
            from services.base_service import service_manager
            
            # Get service name from data source
            service_name = self.config.data_source.split('.')[0]
            service = service_manager.get_service(service_name)
            
            if service:
                data = service.get_data()
                if data:
                    self.update_data({service_name: data})
                    
        except Exception as e:
            self.logger.error(f"Error refreshing metric data: {e}")
            self.error_occurred.emit(str(e))
    
    def _extract_value(self, data: Dict[str, Any], path: str) -> Any:
        """Extract value from data using dot notation path."""
        try:
            parts = path.split('.')
            value = data
            
            for part in parts:
                if isinstance(value, dict) and part in value:
                    value = value[part]
                else:
                    return None
            
            return value
            
        except Exception:
            return None
    
    def _format_value(self, value: Any) -> str:
        """Format value for display."""
        try:
            if isinstance(value, (int, float)):
                precision = self.config.settings.get('precision', 1)
                if isinstance(value, float):
                    return f"{value:.{precision}f}"
                else:
                    return str(value)
            else:
                return str(value)
                
        except Exception:
            return str(value)
    
    def _update_status(self, value: Any) -> None:
        """Update status indicator based on thresholds."""
        try:
            if not isinstance(value, (int, float)):
                return
            
            warning_threshold = self.config.settings.get('warning_threshold')
            critical_threshold = self.config.settings.get('critical_threshold')
            
            if critical_threshold is not None and value >= critical_threshold:
                self.status_label.setText("CRITICAL")
                self.status_label.setStyleSheet("color: red; font-weight: bold;")
            elif warning_threshold is not None and value >= warning_threshold:
                self.status_label.setText("WARNING")
                self.status_label.setStyleSheet("color: orange; font-weight: bold;")
            else:
                self.status_label.setText("NORMAL")
                self.status_label.setStyleSheet("color: green;")
                
        except Exception:
            pass


class ProgressWidget(DashboardWidget):
    """Widget for displaying progress bars."""
    
    def init_ui(self) -> None:
        """Initialize progress widget UI."""
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.content_layout.addWidget(self.progress_bar)
        
        # Details label
        self.details_label = QLabel("")
        self.details_label.setFont(QFont("", 9))
        self.details_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_layout.addWidget(self.details_label)
    
    def update_data(self, data: Dict[str, Any]) -> None:
        """Update progress widget with new data."""
        try:
            # Extract value from data
            value = self._extract_value(data, self.config.data_source)
            
            if value is not None and isinstance(value, (int, float)):
                # Update progress bar
                self.progress_bar.setValue(int(value))
                
                # Update color based on value
                self._update_progress_color(value)
                
                # Update details
                details = self.config.settings.get('details_format', '{value}%')
                self.details_label.setText(details.format(value=value))
                
                self.current_data = {'value': value}
            else:
                self.progress_bar.setValue(0)
                self.details_label.setText("No data")
                
        except Exception as e:
            self.logger.error(f"Error updating progress widget: {e}")
            self.error_occurred.emit(str(e))
    
    def refresh_data(self) -> None:
        """Refresh progress data from service."""
        try:
            from services.base_service import service_manager
            
            service_name = self.config.data_source.split('.')[0]
            service = service_manager.get_service(service_name)
            
            if service:
                data = service.get_data()
                if data:
                    self.update_data({service_name: data})
                    
        except Exception as e:
            self.logger.error(f"Error refreshing progress data: {e}")
            self.error_occurred.emit(str(e))
    
    def _extract_value(self, data: Dict[str, Any], path: str) -> Any:
        """Extract value from data using dot notation path."""
        try:
            parts = path.split('.')
            value = data
            
            for part in parts:
                if isinstance(value, dict) and part in value:
                    value = value[part]
                else:
                    return None
            
            return value
            
        except Exception:
            return None
    
    def _update_progress_color(self, value: float) -> None:
        """Update progress bar color based on value."""
        try:
            if value >= 90:
                color = "#dc3545"  # Red
            elif value >= 75:
                color = "#fd7e14"  # Orange
            elif value >= 50:
                color = "#ffc107"  # Yellow
            else:
                color = "#28a745"  # Green
            
            self.progress_bar.setStyleSheet(f"""
                QProgressBar::chunk {{
                    background-color: {color};
                }}
            """)
            
        except Exception:
            pass
