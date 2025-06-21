"""Main application window."""

from typing import Optional
from PyQt6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, 
                            QStackedWidget, QMenuBar, QStatusBar, QLabel,
                            QMessageBox, QApplication)
from PyQt6.QtCore import pyqtSignal, QTimer, Qt
from PyQt6.QtGui import QAction, QKeySequence

from ui.sidebar import Sidebar
from ui.views.base_view import BaseView, view_manager
from ui.views.home_view import HomeView
from ui.views.disk_view import DiskView
from ui.views.process_view import ProcessView
from ui.views.network_view import NetworkView
from ui.views.sensor_view import SensorView
from ui.views.power_view import PowerView
from ui.views.notes_view import NotesView
from ui.views.file_explorer_view import FileExplorerView
from ui.views.device_manager_view import DeviceManagerView
from ui.views.quick_actions_view import QuickActionsView
from ui.views.plugin_view import PluginView
from ui.views.alerts_view import AlertsView
from ui.views.dashboard_view import DashboardView
from ui.views.settings_view import SettingsView
from core.logger import get_logger
from core.config_manager import config
from services.base_service import service_manager


class MainWindow(QMainWindow):
    """Main application window."""
    
    # Signals
    closing = pyqtSignal()
    
    def __init__(self):
        """Initialize main window."""
        super().__init__()
        self.logger = get_logger(self.__class__.__name__)
        
        # Initialize components
        self.sidebar: Optional[Sidebar] = None
        self.content_stack: Optional[QStackedWidget] = None
        self.status_label: Optional[QLabel] = None
        
        self._setup_window()
        self._setup_ui()
        self._setup_menu()
        self._setup_status_bar()
        self._setup_views()
        self._setup_connections()
        
        # Start services
        self._start_services()
        
        # Select default view
        self.sidebar.select_item("home")
    
    def _setup_window(self) -> None:
        """Setup window properties."""
        self.setWindowTitle("TopDeck - System Monitor")
        
        # Get window configuration
        width = config.get('app.window.width', 1200)
        height = config.get('app.window.height', 800)
        min_width = config.get('app.window.min_width', 800)
        min_height = config.get('app.window.min_height', 600)
        
        self.resize(width, height)
        self.setMinimumSize(min_width, min_height)
        
        # Center window on screen
        self._center_window()
    
    def _center_window(self) -> None:
        """Center the window on the screen."""
        screen = QApplication.primaryScreen()
        if screen:
            screen_geometry = screen.availableGeometry()
            window_geometry = self.frameGeometry()
            center_point = screen_geometry.center()
            window_geometry.moveCenter(center_point)
            self.move(window_geometry.topLeft())
    
    def _setup_ui(self) -> None:
        """Setup the main UI layout."""
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Sidebar
        self.sidebar = Sidebar()
        main_layout.addWidget(self.sidebar)
        
        # Content area
        self.content_stack = QStackedWidget()
        main_layout.addWidget(self.content_stack)
    
    def _setup_menu(self) -> None:
        """Setup the menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        # Refresh action
        refresh_action = QAction("&Refresh", self)
        refresh_action.setShortcut(QKeySequence("F5"))
        refresh_action.triggered.connect(self._refresh_current_view)
        file_menu.addAction(refresh_action)
        
        file_menu.addSeparator()
        
        # Exit action
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut(QKeySequence("Ctrl+Q"))
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # View menu
        view_menu = menubar.addMenu("&View")
        
        # Toggle sidebar action
        toggle_sidebar_action = QAction("Toggle &Sidebar", self)
        toggle_sidebar_action.setShortcut(QKeySequence("Ctrl+B"))
        toggle_sidebar_action.triggered.connect(self._toggle_sidebar)
        view_menu.addAction(toggle_sidebar_action)
        
        # Help menu
        help_menu = menubar.addMenu("&Help")
        
        # About action
        about_action = QAction("&About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _setup_status_bar(self) -> None:
        """Setup the status bar."""
        status_bar = self.statusBar()
        
        # Status label
        self.status_label = QLabel("Ready")
        status_bar.addWidget(self.status_label)
        
        # Add permanent widgets to the right
        status_bar.addPermanentWidget(QLabel(f"TopDeck v{config.get('app.version', '1.0.0')}"))
    
    def _setup_views(self) -> None:
        """Setup and register all views."""
        # Create views
        views = [
            ("home", HomeView()),
            ("dashboard", DashboardView()),
            ("disk", DiskView()),
            ("processes", ProcessView()),
            ("network", NetworkView()),
            ("sensors", SensorView()),
            ("power", PowerView()),
            ("notes", NotesView()),
            ("explorer", FileExplorerView()),
            ("devices", DeviceManagerView()),
            ("actions", QuickActionsView()),
            ("plugins", PluginView()),
            ("alerts", AlertsView()),
            ("settings", SettingsView()),
            # Add more views as they are implemented
        ]
        
        # Register views and add to stack
        for name, view in views:
            view_manager.register_view(name, view)
            self.content_stack.addWidget(view)
            
            # Connect view signals
            view.refresh_requested.connect(lambda v=view: self._refresh_view(v))
            view.action_requested.connect(self._handle_view_action)

            # Connect quick actions view signals
            if hasattr(view, 'view_switch_requested'):
                view.view_switch_requested.connect(self.switch_view)
    
    def _setup_connections(self) -> None:
        """Setup signal connections."""
        # Sidebar connections
        if self.sidebar:
            self.sidebar.item_selected.connect(self._on_sidebar_selection)
    
    def _start_services(self) -> None:
        """Start all system monitoring services."""
        # Services will be started when views are created and need them
        self.logger.info("Services will be started on demand")
    
    def switch_view(self, view_name: str) -> None:
        """Switch to a specific view.

        Args:
            view_name: Name of the view to switch to
        """
        self._on_sidebar_selection(view_name)

        # Also update sidebar selection
        if self.sidebar:
            self.sidebar.select_item(view_name)

    def _on_sidebar_selection(self, item_name: str) -> None:
        """Handle sidebar item selection.

        Args:
            item_name: Name of selected item
        """
        view = view_manager.get_view(item_name)
        if view:
            # Find view index in stack
            for i in range(self.content_stack.count()):
                if self.content_stack.widget(i) == view:
                    self.content_stack.setCurrentIndex(i)
                    view_manager.set_current_view(item_name)
                    self.status_label.setText(f"Viewing: {view.get_title()}")
                    break
        else:
            self.logger.warning(f"View not found: {item_name}")
            self.status_label.setText(f"View not available: {item_name}")
    
    def _refresh_current_view(self) -> None:
        """Refresh the currently active view."""
        current_view = view_manager.get_current_view()
        if current_view:
            self._refresh_view(current_view)
    
    def _refresh_view(self, view: BaseView) -> None:
        """Refresh a specific view.
        
        Args:
            view: View to refresh
        """
        # This will trigger the view's refresh mechanism
        view.refresh_requested.emit()
        self.status_label.setText(f"Refreshing {view.get_title()}...")
        
        # Clear status after a delay
        QTimer.singleShot(2000, lambda: self.status_label.setText("Ready"))
    
    def _handle_view_action(self, action_name: str, parameters: dict) -> None:
        """Handle action requests from views.
        
        Args:
            action_name: Name of the action
            parameters: Action parameters
        """
        self.logger.info(f"View action: {action_name} with parameters: {parameters}")
        # Handle specific actions as needed
    
    def _toggle_sidebar(self) -> None:
        """Toggle sidebar collapsed state."""
        if self.sidebar:
            self.sidebar.set_collapsed(not self.sidebar.is_collapsed())
    
    def _show_about(self) -> None:
        """Show about dialog."""
        about_text = f"""
        <h2>TopDeck System Monitor</h2>
        <p>Version: {config.get('app.version', '1.0.0')}</p>
        <p>A comprehensive Linux desktop system monitoring application.</p>
        <p>Built with PyQt6 and Python.</p>
        """
        
        QMessageBox.about(self, "About TopDeck", about_text)
    
    def closeEvent(self, event) -> None:
        """Handle window close event."""
        self.logger.info("Application closing")
        
        # Stop all services
        service_manager.stop_all()
        
        # Emit closing signal
        self.closing.emit()
        
        # Save window geometry
        config.set('app.window.width', self.width())
        config.set('app.window.height', self.height())
        config.save()
        
        event.accept()
    
    def show_message(self, message: str, message_type: str = "info") -> None:
        """Show a message in the status bar.
        
        Args:
            message: Message to show
            message_type: Type of message (info, warning, error)
        """
        if self.status_label:
            self.status_label.setText(message)
            
            # Clear message after delay
            QTimer.singleShot(5000, lambda: self.status_label.setText("Ready"))
