"""Dashboard view for TopDeck system overview."""

from typing import Dict, Any, List, Optional
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QScrollArea, QFrame, QSplitter, QTabWidget, QGroupBox,
    QMessageBox, QDialog, QDialogButtonBox, QFormLayout, QLineEdit,
    QSpinBox, QTextEdit, QCheckBox
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QPixmap, QIcon

from ui.views.base_view import BaseView
from services.base_service import service_manager
from services.dashboard_service import DashboardService
from core.dashboard_framework import (
    DashboardWidget, MetricWidget, ProgressWidget, WidgetConfig,
    WidgetType, WidgetSize, DashboardLayout
)


class DashboardGridWidget(QScrollArea):
    """Widget for displaying dashboard in a grid layout."""
    
    # Signals
    widget_selected = pyqtSignal(str)  # widget_id
    widget_edit_requested = pyqtSignal(str)  # widget_id
    widget_remove_requested = pyqtSignal(str)  # widget_id
    
    def __init__(self, parent=None):
        """Initialize dashboard grid widget."""
        super().__init__(parent)
        self.current_layout: Optional[DashboardLayout] = None
        self.widgets: Dict[str, DashboardWidget] = {}
        
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Setup grid UI."""
        # Create scrollable content
        self.content_widget = QWidget()
        self.grid_layout = QGridLayout(self.content_widget)
        self.grid_layout.setSpacing(10)
        
        # Configure scroll area
        self.setWidget(self.content_widget)
        self.setWidgetResizable(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    
    def set_layout(self, layout: DashboardLayout) -> None:
        """Set the dashboard layout.
        
        Args:
            layout: Dashboard layout to display
        """
        self.current_layout = layout
        self._rebuild_grid()
    
    def update_widget_data(self, widget_data: Dict[str, Dict[str, Any]]) -> None:
        """Update widget data.
        
        Args:
            widget_data: Widget data dictionary
        """
        for widget_id, data in widget_data.items():
            if widget_id in self.widgets:
                self.widgets[widget_id].update_data(data)
    
    def _rebuild_grid(self) -> None:
        """Rebuild the grid layout."""
        # Clear existing widgets
        self._clear_grid()
        
        if not self.current_layout:
            return
        
        # Add widgets to grid
        for widget_config in self.current_layout.widgets:
            if widget_config.enabled:
                self._add_widget_to_grid(widget_config)
    
    def _clear_grid(self) -> None:
        """Clear all widgets from grid."""
        # Remove widgets from layout
        for i in reversed(range(self.grid_layout.count())):
            item = self.grid_layout.itemAt(i)
            if item:
                widget = item.widget()
                if widget:
                    widget.setParent(None)
        
        # Clear widget references
        self.widgets.clear()
    
    def _add_widget_to_grid(self, widget_config: WidgetConfig) -> None:
        """Add a widget to the grid.
        
        Args:
            widget_config: Widget configuration
        """
        try:
            # Create widget based on type
            widget = self._create_widget(widget_config)
            if not widget:
                return
            
            # Store widget reference
            self.widgets[widget_config.id] = widget
            
            # Get grid position and span
            row, col = widget_config.position
            row_span, col_span = widget.get_grid_span()
            
            # Add to grid layout
            self.grid_layout.addWidget(widget, row, col, row_span, col_span)
            
            # Connect widget signals
            widget.error_occurred.connect(
                lambda msg, wid=widget_config.id: self._on_widget_error(wid, msg)
            )
            
        except Exception as e:
            print(f"Error adding widget to grid: {e}")
    
    def _create_widget(self, widget_config: WidgetConfig) -> Optional[DashboardWidget]:
        """Create a dashboard widget.
        
        Args:
            widget_config: Widget configuration
            
        Returns:
            Dashboard widget instance or None
        """
        try:
            if widget_config.widget_type == WidgetType.METRIC:
                return MetricWidget(widget_config)
            elif widget_config.widget_type == WidgetType.PROGRESS:
                return ProgressWidget(widget_config)
            else:
                # For other types, create a basic metric widget
                return MetricWidget(widget_config)
                
        except Exception as e:
            print(f"Error creating widget: {e}")
            return None
    
    def _on_widget_error(self, widget_id: str, error_message: str) -> None:
        """Handle widget error.
        
        Args:
            widget_id: Widget ID
            error_message: Error message
        """
        print(f"Widget {widget_id} error: {error_message}")


class DashboardControlPanel(QWidget):
    """Control panel for dashboard management."""
    
    # Signals
    layout_changed = pyqtSignal(str)  # layout_id
    create_layout_requested = pyqtSignal()
    edit_layout_requested = pyqtSignal(str)  # layout_id
    delete_layout_requested = pyqtSignal(str)  # layout_id
    add_widget_requested = pyqtSignal()
    
    def __init__(self, parent=None):
        """Initialize dashboard control panel."""
        super().__init__(parent)
        self.current_layouts: List[Dict[str, Any]] = []
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Setup control panel UI."""
        layout = QVBoxLayout(self)
        
        # Layout selection
        layout_group = QGroupBox("Dashboard Layout")
        layout_group_layout = QVBoxLayout(layout_group)
        
        # Layout selector
        selector_layout = QHBoxLayout()
        
        self.layout_combo = QComboBox()
        self.layout_combo.currentTextChanged.connect(self._on_layout_changed)
        selector_layout.addWidget(QLabel("Layout:"))
        selector_layout.addWidget(self.layout_combo)
        
        layout_group_layout.addLayout(selector_layout)
        
        # Layout management buttons
        buttons_layout = QHBoxLayout()
        
        create_btn = QPushButton("➕ Create")
        create_btn.clicked.connect(self.create_layout_requested.emit)
        buttons_layout.addWidget(create_btn)
        
        edit_btn = QPushButton("✏️ Edit")
        edit_btn.clicked.connect(self._edit_current_layout)
        buttons_layout.addWidget(edit_btn)
        
        delete_btn = QPushButton("🗑️ Delete")
        delete_btn.clicked.connect(self._delete_current_layout)
        buttons_layout.addWidget(delete_btn)
        
        layout_group_layout.addLayout(buttons_layout)
        layout.addWidget(layout_group)
        
        # Widget management
        widget_group = QGroupBox("Widgets")
        widget_group_layout = QVBoxLayout(widget_group)
        
        add_widget_btn = QPushButton("➕ Add Widget")
        add_widget_btn.clicked.connect(self.add_widget_requested.emit)
        widget_group_layout.addWidget(add_widget_btn)
        
        layout.addWidget(widget_group)
        
        # Statistics
        stats_group = QGroupBox("Statistics")
        stats_layout = QVBoxLayout(stats_group)
        
        self.stats_label = QLabel("No data")
        stats_layout.addWidget(self.stats_label)
        
        layout.addWidget(stats_group)
        
        layout.addStretch()
    
    def update_layouts(self, layouts: List[Dict[str, Any]], current_layout_id: str = None) -> None:
        """Update available layouts.
        
        Args:
            layouts: List of layout data
            current_layout_id: Current layout ID
        """
        self.current_layouts = layouts
        
        # Update combo box
        self.layout_combo.blockSignals(True)
        self.layout_combo.clear()
        
        for layout in layouts:
            self.layout_combo.addItem(layout['name'], layout['id'])
        
        # Set current layout
        if current_layout_id:
            index = self.layout_combo.findData(current_layout_id)
            if index >= 0:
                self.layout_combo.setCurrentIndex(index)
        
        self.layout_combo.blockSignals(False)
    
    def update_statistics(self, stats: Dict[str, Any]) -> None:
        """Update statistics display.
        
        Args:
            stats: Statistics data
        """
        stats_text = f"""
Total Layouts: {stats.get('total_layouts', 0)}
Total Widgets: {stats.get('total_widgets', 0)}
Active Widgets: {stats.get('active_widgets', 0)}
Data Sources: {stats.get('data_sources', 0)}
        """.strip()
        
        self.stats_label.setText(stats_text)
    
    def _on_layout_changed(self, layout_name: str) -> None:
        """Handle layout selection change."""
        layout_id = self.layout_combo.currentData()
        if layout_id:
            self.layout_changed.emit(layout_id)
    
    def _edit_current_layout(self) -> None:
        """Edit current layout."""
        layout_id = self.layout_combo.currentData()
        if layout_id:
            self.edit_layout_requested.emit(layout_id)
    
    def _delete_current_layout(self) -> None:
        """Delete current layout."""
        layout_id = self.layout_combo.currentData()
        if layout_id:
            # Find layout name for confirmation
            layout_name = "Unknown"
            for layout in self.current_layouts:
                if layout['id'] == layout_id:
                    layout_name = layout['name']
                    break
            
            reply = QMessageBox.question(
                self,
                "Delete Layout",
                f"Are you sure you want to delete the layout '{layout_name}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self.delete_layout_requested.emit(layout_id)


class DashboardView(BaseView):
    """Dashboard view for TopDeck system overview."""
    
    def __init__(self, parent=None):
        """Initialize dashboard view."""
        # Initialize components
        self.dashboard_service = None
        self.grid_widget = None
        self.control_panel = None
        self.current_data = {}
        
        # Call parent init
        super().__init__("Dashboard", parent)
        
        self._setup_service()
        self._connect_signals()
    
    def init_ui(self) -> None:
        """Initialize the dashboard UI."""
        # Create main splitter
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel - dashboard grid
        self.grid_widget = DashboardGridWidget()
        main_splitter.addWidget(self.grid_widget)
        
        # Right panel - control panel
        self.control_panel = DashboardControlPanel()
        self.control_panel.setMaximumWidth(300)
        main_splitter.addWidget(self.control_panel)
        
        # Set splitter proportions
        main_splitter.setSizes([800, 300])
        
        self.content_layout.addWidget(main_splitter)
        
        # Toolbar
        self._create_toolbar()
    
    def _create_toolbar(self) -> None:
        """Create toolbar with dashboard actions."""
        toolbar_layout = QHBoxLayout()
        
        # Refresh button
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self._refresh_dashboard)
        toolbar_layout.addWidget(refresh_btn)
        
        # Fullscreen button
        fullscreen_btn = QPushButton("🔍 Fullscreen")
        fullscreen_btn.clicked.connect(self._toggle_fullscreen)
        toolbar_layout.addWidget(fullscreen_btn)
        
        toolbar_layout.addStretch()
        
        # Auto-refresh toggle
        self.auto_refresh_check = QCheckBox("Auto-refresh")
        self.auto_refresh_check.setChecked(True)
        toolbar_layout.addWidget(self.auto_refresh_check)
        
        # Add to main layout
        toolbar_widget = QWidget()
        toolbar_widget.setLayout(toolbar_layout)
        self.content_layout.insertWidget(0, toolbar_widget)
    
    def _setup_service(self) -> None:
        """Setup the dashboard service."""
        self.dashboard_service = service_manager.get_service("dashboard")
        if not self.dashboard_service:
            self.dashboard_service = DashboardService()
            service_manager.register_service("dashboard", self.dashboard_service)
        
        # Start service
        self.dashboard_service.start()
    
    def _connect_signals(self) -> None:
        """Connect service and widget signals."""
        if self.dashboard_service:
            self.dashboard_service.data_updated.connect(self.update_data)
            self.dashboard_service.error_occurred.connect(self.show_error)
        
        # Connect control panel signals
        if self.control_panel:
            self.control_panel.layout_changed.connect(self._change_layout)
            self.control_panel.create_layout_requested.connect(self._create_layout)
            self.control_panel.edit_layout_requested.connect(self._edit_layout)
            self.control_panel.delete_layout_requested.connect(self._delete_layout)
            self.control_panel.add_widget_requested.connect(self._add_widget)
    
    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new dashboard data."""
        if not data:
            return
        
        self.current_data = data
        
        # Update control panel
        if self.control_panel:
            layouts = data.get('all_layouts', [])
            current_layout = data.get('current_layout')
            current_layout_id = current_layout['id'] if current_layout else None
            
            self.control_panel.update_layouts(layouts, current_layout_id)
            self.control_panel.update_statistics(data.get('statistics', {}))
        
        # Update grid widget
        if self.grid_widget and current_layout:
            from core.dashboard_framework import DashboardLayout
            layout = DashboardLayout.from_dict(current_layout)
            self.grid_widget.set_layout(layout)
            
            # Update widget data
            widget_data = data.get('widget_data', {})
            self.grid_widget.update_widget_data(widget_data)
    
    def _change_layout(self, layout_id: str) -> None:
        """Change current layout."""
        if self.dashboard_service:
            if self.dashboard_service.set_current_layout(layout_id):
                self.show_info("Layout changed")
            else:
                self.show_error("Failed to change layout")
    
    def _create_layout(self) -> None:
        """Create a new layout."""
        # TODO: Implement layout creation dialog
        self.show_info("Layout creation dialog not yet implemented")
    
    def _edit_layout(self, layout_id: str) -> None:
        """Edit a layout."""
        # TODO: Implement layout editing dialog
        self.show_info(f"Layout editing dialog not yet implemented for layout: {layout_id}")
    
    def _delete_layout(self, layout_id: str) -> None:
        """Delete a layout."""
        if self.dashboard_service:
            if self.dashboard_service.delete_layout(layout_id):
                self.show_info("Layout deleted")
            else:
                self.show_error("Failed to delete layout")
    
    def _add_widget(self) -> None:
        """Add a new widget."""
        # TODO: Implement widget creation dialog
        self.show_info("Widget creation dialog not yet implemented")
    
    def _refresh_dashboard(self) -> None:
        """Refresh dashboard data."""
        if self.dashboard_service:
            self.dashboard_service.refresh_now()
    
    def _toggle_fullscreen(self) -> None:
        """Toggle fullscreen mode."""
        # TODO: Implement fullscreen mode
        self.show_info("Fullscreen mode not yet implemented")
