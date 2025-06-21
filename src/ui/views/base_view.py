"""Base view class for all UI views."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame
from PyQt6.QtCore import pyqtSignal, QTimer
from PyQt6.QtGui import QFont

from core.logger import get_logger


class BaseViewMeta(type(QWidget), type(ABC)):
    """Metaclass to resolve conflict between QWidget and ABC."""
    pass


class BaseView(QWidget, ABC, metaclass=BaseViewMeta):
    """Abstract base class for all views in the application."""
    
    # Signals
    refresh_requested = pyqtSignal()
    action_requested = pyqtSignal(str, dict)  # action_name, parameters
    
    def __init__(self, title: str, parent: Optional[QWidget] = None):
        """Initialize base view.
        
        Args:
            title: View title
            parent: Parent widget
        """
        super().__init__(parent)
        self.title = title
        self.logger = get_logger(self.__class__.__name__)
        self._data: Optional[Dict[str, Any]] = None
        self._auto_refresh = True
        self._refresh_timer = QTimer()
        self._refresh_timer.timeout.connect(self.refresh_requested.emit)
        
        self._setup_ui()
        self._setup_connections()
    
    def _setup_ui(self) -> None:
        """Setup the basic UI structure."""
        # Main layout
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(15)
        
        # Header section
        self._create_header()
        
        # Content area (to be implemented by subclasses)
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.addWidget(self.content_widget)
        
        # Initialize UI components
        self.init_ui()
    
    def _create_header(self) -> None:
        """Create the header section with title and controls."""
        header_frame = QFrame()
        header_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(15, 10, 15, 10)
        
        # Title
        self.title_label = QLabel(self.title)
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        self.title_label.setFont(title_font)
        header_layout.addWidget(self.title_label)
        
        header_layout.addStretch()
        
        # Refresh button
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_requested.emit)
        header_layout.addWidget(self.refresh_button)
        
        self.main_layout.addWidget(header_frame)
    
    def _setup_connections(self) -> None:
        """Setup signal connections."""
        pass
    
    @abstractmethod
    def init_ui(self) -> None:
        """Initialize the view-specific UI components.
        
        This method should be implemented by subclasses to create
        their specific UI elements.
        """
        pass
    
    @abstractmethod
    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new data.
        
        Args:
            data: New data to display
        """
        pass
    
    def set_data(self, data: Dict[str, Any]) -> None:
        """Set the view data and update display.
        
        Args:
            data: Data to set
        """
        self._data = data
        self.update_data(data)
    
    def get_data(self) -> Optional[Dict[str, Any]]:
        """Get the current view data.
        
        Returns:
            Current data or None if no data set
        """
        return self._data
    
    def set_auto_refresh(self, enabled: bool, interval: int = 5000) -> None:
        """Enable or disable auto-refresh.
        
        Args:
            enabled: Whether to enable auto-refresh
            interval: Refresh interval in milliseconds
        """
        self._auto_refresh = enabled
        if enabled:
            self._refresh_timer.start(interval)
        else:
            self._refresh_timer.stop()
    
    def is_auto_refresh_enabled(self) -> bool:
        """Check if auto-refresh is enabled.
        
        Returns:
            True if auto-refresh is enabled, False otherwise
        """
        return self._auto_refresh
    
    def show_error(self, message: str) -> None:
        """Show an error message in the view.
        
        Args:
            message: Error message to display
        """
        # This can be overridden by subclasses for custom error display
        self.logger.error(f"View error: {message}")
    
    def show_info(self, message: str) -> None:
        """Show an info message in the view.
        
        Args:
            message: Info message to display
        """
        # This can be overridden by subclasses for custom info display
        self.logger.info(f"View info: {message}")
    
    def get_title(self) -> str:
        """Get the view title.
        
        Returns:
            View title
        """
        return self.title
    
    def set_title(self, title: str) -> None:
        """Set the view title.
        
        Args:
            title: New title
        """
        self.title = title
        self.title_label.setText(title)


class ViewManager:
    """Manages view instances and their lifecycle."""
    
    def __init__(self):
        """Initialize view manager."""
        self.logger = get_logger(self.__class__.__name__)
        self._views: Dict[str, BaseView] = {}
        self._current_view: Optional[str] = None
    
    def register_view(self, name: str, view: BaseView) -> None:
        """Register a view with the manager.

        Args:
            name: View name
            view: View instance
        """
        self._views[name] = view
        self.logger.info(f"Registered view: {name}")
    
    def get_view(self, name: str) -> Optional[BaseView]:
        """Get a view by name.
        
        Args:
            name: View name
            
        Returns:
            View instance or None if not found
        """
        return self._views.get(name)
    
    def get_all_views(self) -> Dict[str, BaseView]:
        """Get all registered views.
        
        Returns:
            Dictionary of view name to view instance
        """
        return self._views.copy()
    
    def set_current_view(self, name: str) -> bool:
        """Set the current active view.
        
        Args:
            name: View name
            
        Returns:
            True if view was set, False if view not found
        """
        if name in self._views:
            self._current_view = name
            return True
        return False
    
    def get_current_view(self) -> Optional[BaseView]:
        """Get the current active view.
        
        Returns:
            Current view instance or None
        """
        if self._current_view:
            return self._views.get(self._current_view)
        return None


# Global view manager instance
view_manager = ViewManager()
