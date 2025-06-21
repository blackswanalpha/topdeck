"""Plugin management view for TopDeck."""

from typing import Dict, Any, List, Optional
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QComboBox, QLineEdit, QTextEdit, QCheckBox, QGroupBox,
    QSplitter, QHeaderView, QMessageBox, QDialog, QDialogButtonBox, QFormLayout,
    QFileDialog, QProgressBar, QFrame, QScrollArea, QTreeWidget, QTreeWidgetItem
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QPixmap

from ui.views.base_view import BaseView
from services.base_service import service_manager
from services.plugin_service import PluginService
from core.plugin_framework import PluginState, PluginType


class PluginInfoWidget(QWidget):
    """Widget for displaying detailed plugin information."""
    
    def __init__(self, parent=None):
        """Initialize plugin info widget."""
        super().__init__(parent)
        self._setup_ui()
        self.current_plugin = None
    
    def _setup_ui(self) -> None:
        """Setup plugin info UI."""
        layout = QVBoxLayout(self)
        
        # Header
        self.header_label = QLabel("Plugin Information")
        self.header_label.setFont(QFont("", 12, QFont.Weight.Bold))
        self.header_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.header_label)
        
        # Plugin info section
        self.info_frame = QFrame()
        self.info_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        info_layout = QVBoxLayout(self.info_frame)
        
        self.plugin_name_label = QLabel("No plugin selected")
        self.plugin_name_label.setFont(QFont("", 10, QFont.Weight.Bold))
        self.plugin_name_label.setWordWrap(True)
        info_layout.addWidget(self.plugin_name_label)
        
        self.plugin_status_label = QLabel("")
        self.plugin_status_label.setWordWrap(True)
        info_layout.addWidget(self.plugin_status_label)
        
        layout.addWidget(self.info_frame)
        
        # Description section
        desc_label = QLabel("Description")
        desc_label.setFont(QFont("", 10, QFont.Weight.Bold))
        layout.addWidget(desc_label)
        
        self.description_text = QTextEdit()
        self.description_text.setReadOnly(True)
        self.description_text.setMaximumHeight(100)
        layout.addWidget(self.description_text)
        
        # Details section
        details_label = QLabel("Details")
        details_label.setFont(QFont("", 10, QFont.Weight.Bold))
        layout.addWidget(details_label)
        
        self.details_text = QTextEdit()
        self.details_text.setReadOnly(True)
        self.details_text.setMaximumHeight(150)
        layout.addWidget(self.details_text)
        
        # Action buttons
        buttons_layout = QHBoxLayout()
        
        self.load_button = QPushButton("Load")
        self.load_button.clicked.connect(self._load_plugin)
        self.load_button.setEnabled(False)
        buttons_layout.addWidget(self.load_button)
        
        self.unload_button = QPushButton("Unload")
        self.unload_button.clicked.connect(self._unload_plugin)
        self.unload_button.setEnabled(False)
        buttons_layout.addWidget(self.unload_button)
        
        self.enable_button = QPushButton("Enable")
        self.enable_button.clicked.connect(self._toggle_enable)
        self.enable_button.setEnabled(False)
        buttons_layout.addWidget(self.enable_button)
        
        self.config_button = QPushButton("Configure")
        self.config_button.clicked.connect(self._configure_plugin)
        self.config_button.setEnabled(False)
        buttons_layout.addWidget(self.config_button)
        
        buttons_layout.addStretch()
        layout.addLayout(buttons_layout)
        
        layout.addStretch()
    
    def show_plugin(self, plugin_data: Dict[str, Any]) -> None:
        """Show plugin information.
        
        Args:
            plugin_data: Plugin data dictionary
        """
        self.current_plugin = plugin_data
        
        # Update header
        self.header_label.setText(f"Plugin: {plugin_data['name']}")
        
        # Update plugin info
        self.plugin_name_label.setText(f"{plugin_data['name']} v{plugin_data['version']}")
        
        state = plugin_data['state']
        state_colors = {
            'unloaded': 'gray',
            'loading': 'orange',
            'loaded': 'blue',
            'active': 'green',
            'error': 'red',
            'disabled': 'gray'
        }
        
        state_color = state_colors.get(state, 'gray')
        status_text = f"<span style='color: {state_color}'>● {state.title()}</span>"
        status_text += f" | Type: {plugin_data['plugin_type'].title()}"
        status_text += f" | Author: {plugin_data['author']}"
        
        if plugin_data.get('load_time'):
            load_time = plugin_data['load_time'][:19].replace('T', ' ')
            status_text += f" | Loaded: {load_time}"
        
        self.plugin_status_label.setText(status_text)
        
        # Update description
        self.description_text.setPlainText(plugin_data.get('description', 'No description available'))
        
        # Update details
        details_text = []
        details_text.append(f"ID: {plugin_data['id']}")
        details_text.append(f"Version: {plugin_data['version']}")
        details_text.append(f"Type: {plugin_data['plugin_type']}")
        details_text.append(f"Author: {plugin_data['author']}")
        
        if plugin_data.get('license'):
            details_text.append(f"License: {plugin_data['license']}")
        
        if plugin_data.get('homepage'):
            details_text.append(f"Homepage: {plugin_data['homepage']}")
        
        if plugin_data.get('dependencies'):
            deps = ', '.join(plugin_data['dependencies'])
            details_text.append(f"Dependencies: {deps}")
        
        if plugin_data.get('tags'):
            tags = ', '.join(plugin_data['tags'])
            details_text.append(f"Tags: {tags}")
        
        if plugin_data.get('error_message'):
            details_text.append(f"Error: {plugin_data['error_message']}")
        
        self.details_text.setPlainText('\n'.join(details_text))
        
        # Update buttons
        self._update_buttons(plugin_data)
    
    def clear_plugin(self) -> None:
        """Clear the plugin display."""
        self.current_plugin = None
        self.header_label.setText("Plugin Information")
        self.plugin_name_label.setText("No plugin selected")
        self.plugin_status_label.setText("")
        self.description_text.clear()
        self.details_text.clear()
        self._update_buttons(None)
    
    def _update_buttons(self, plugin_data: Optional[Dict[str, Any]]) -> None:
        """Update button states based on plugin data."""
        if not plugin_data:
            self.load_button.setEnabled(False)
            self.unload_button.setEnabled(False)
            self.enable_button.setEnabled(False)
            self.config_button.setEnabled(False)
            return
        
        state = plugin_data['state']
        enabled = plugin_data.get('enabled', True)
        
        # Load/Unload buttons
        self.load_button.setEnabled(state == 'unloaded' and enabled)
        self.unload_button.setEnabled(state in ['loaded', 'active', 'error'])
        
        # Enable/Disable button
        self.enable_button.setEnabled(True)
        self.enable_button.setText("Disable" if enabled else "Enable")
        
        # Configure button
        self.config_button.setEnabled(state in ['loaded', 'active'])
    
    def _load_plugin(self) -> None:
        """Load the current plugin."""
        if self.current_plugin:
            self.parent().load_plugin_requested.emit(self.current_plugin['id'])
    
    def _unload_plugin(self) -> None:
        """Unload the current plugin."""
        if self.current_plugin:
            self.parent().unload_plugin_requested.emit(self.current_plugin['id'])
    
    def _toggle_enable(self) -> None:
        """Toggle plugin enabled state."""
        if self.current_plugin:
            enabled = self.current_plugin.get('enabled', True)
            if enabled:
                self.parent().disable_plugin_requested.emit(self.current_plugin['id'])
            else:
                self.parent().enable_plugin_requested.emit(self.current_plugin['id'])
    
    def _configure_plugin(self) -> None:
        """Configure the current plugin."""
        if self.current_plugin:
            self.parent().configure_plugin_requested.emit(self.current_plugin['id'])


class PluginView(BaseView):
    """Plugin management view for TopDeck."""
    
    # Signals
    load_plugin_requested = pyqtSignal(str)  # plugin_id
    unload_plugin_requested = pyqtSignal(str)  # plugin_id
    enable_plugin_requested = pyqtSignal(str)  # plugin_id
    disable_plugin_requested = pyqtSignal(str)  # plugin_id
    configure_plugin_requested = pyqtSignal(str)  # plugin_id
    install_plugin_requested = pyqtSignal(str)  # plugin_path
    uninstall_plugin_requested = pyqtSignal(str)  # plugin_id
    
    def __init__(self, parent=None):
        """Initialize plugin view."""
        # Initialize components
        self.plugin_service = None
        self.plugin_table = None
        self.plugin_info_widget = None
        self.type_filter = None
        self.state_filter = None
        self.search_edit = None
        self.current_data = {}
        
        # Call parent init
        super().__init__("Plugin Manager", parent)
        
        self._setup_service()
        self._connect_signals()
    
    def init_ui(self) -> None:
        """Initialize the plugin management UI."""
        # Create main splitter
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel - plugin list and filters
        left_panel = self._create_left_panel()
        main_splitter.addWidget(left_panel)
        
        # Right panel - plugin details
        right_panel = self._create_right_panel()
        main_splitter.addWidget(right_panel)
        
        # Set splitter proportions
        main_splitter.setSizes([600, 400])
        
        self.content_layout.addWidget(main_splitter)
        
        # Toolbar
        self._create_toolbar()
    
    def _create_left_panel(self) -> QWidget:
        """Create left plugin list panel."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Filters section
        filters_frame = QFrame()
        filters_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        filters_layout = QHBoxLayout(filters_frame)
        
        # Search box
        filters_layout.addWidget(QLabel("Search:"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search plugins...")
        self.search_edit.textChanged.connect(self._on_search_changed)
        filters_layout.addWidget(self.search_edit)
        
        # Type filter
        filters_layout.addWidget(QLabel("Type:"))
        self.type_filter = QComboBox()
        self.type_filter.addItem("All Types")
        for plugin_type in PluginType:
            self.type_filter.addItem(plugin_type.value.title())
        self.type_filter.currentTextChanged.connect(self._on_filter_changed)
        filters_layout.addWidget(self.type_filter)
        
        # State filter
        filters_layout.addWidget(QLabel("State:"))
        self.state_filter = QComboBox()
        self.state_filter.addItems([
            "All States", "Unloaded", "Loaded", "Active", "Error", "Disabled"
        ])
        self.state_filter.currentTextChanged.connect(self._on_filter_changed)
        filters_layout.addWidget(self.state_filter)
        
        layout.addWidget(filters_frame)
        
        # Plugin table
        self.plugin_table = QTableWidget()
        self.plugin_table.setColumnCount(5)
        self.plugin_table.setHorizontalHeaderLabels([
            "Name", "Version", "Type", "State", "Author"
        ])
        
        # Configure table
        header = self.plugin_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        
        self.plugin_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.plugin_table.setAlternatingRowColors(True)
        self.plugin_table.itemSelectionChanged.connect(self._on_plugin_selected)
        
        layout.addWidget(self.plugin_table)
        
        return panel
    
    def _create_right_panel(self) -> QWidget:
        """Create right plugin details panel."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Plugin info widget
        self.plugin_info_widget = PluginInfoWidget(self)
        layout.addWidget(self.plugin_info_widget)
        
        return panel
    
    def _create_toolbar(self) -> None:
        """Create toolbar with plugin management actions."""
        toolbar_layout = QHBoxLayout()
        
        # Discover plugins button
        discover_button = QPushButton("🔍 Discover")
        discover_button.clicked.connect(self._discover_plugins)
        toolbar_layout.addWidget(discover_button)
        
        # Install plugin button
        install_button = QPushButton("📥 Install")
        install_button.clicked.connect(self._install_plugin)
        toolbar_layout.addWidget(install_button)
        
        # Uninstall plugin button
        uninstall_button = QPushButton("🗑️ Uninstall")
        uninstall_button.clicked.connect(self._uninstall_plugin)
        toolbar_layout.addWidget(uninstall_button)
        
        toolbar_layout.addStretch()
        
        # Auto-load button
        autoload_button = QPushButton("⚡ Auto-load")
        autoload_button.clicked.connect(self._auto_load_plugins)
        toolbar_layout.addWidget(autoload_button)
        
        # Refresh button
        refresh_button = QPushButton("🔄 Refresh")
        refresh_button.clicked.connect(self._refresh_plugins)
        toolbar_layout.addWidget(refresh_button)
        
        # Add to main layout
        toolbar_widget = QWidget()
        toolbar_widget.setLayout(toolbar_layout)
        self.content_layout.insertWidget(0, toolbar_widget)
    
    def _setup_service(self) -> None:
        """Setup the plugin service."""
        self.plugin_service = service_manager.get_service("plugin")
        if not self.plugin_service:
            self.plugin_service = PluginService()
            service_manager.register_service("plugin", self.plugin_service)
        
        # Start service
        self.plugin_service.start()
        
        # Discover plugins
        self.plugin_service.discover_plugins()
    
    def _connect_signals(self) -> None:
        """Connect service and internal signals."""
        if self.plugin_service:
            self.plugin_service.data_updated.connect(self.update_data)
            self.plugin_service.error_occurred.connect(self.show_error)
        
        # Connect internal signals
        self.load_plugin_requested.connect(self._handle_load_plugin)
        self.unload_plugin_requested.connect(self._handle_unload_plugin)
        self.enable_plugin_requested.connect(self._handle_enable_plugin)
        self.disable_plugin_requested.connect(self._handle_disable_plugin)
        self.configure_plugin_requested.connect(self._handle_configure_plugin)
        self.install_plugin_requested.connect(self._handle_install_plugin)
        self.uninstall_plugin_requested.connect(self._handle_uninstall_plugin)

    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new plugin data."""
        if not data:
            return

        self.current_data = data

        # Update plugin table
        self._update_plugin_table(data.get('plugins', {}))

        # Update statistics display (could add a status bar or info panel)
        stats = data.get('statistics', {})
        self.show_info(f"Plugins: {stats.get('total_plugins', 0)} total, "
                      f"{stats.get('loaded_plugins', 0)} loaded, "
                      f"{stats.get('active_plugins', 0)} active")

    def _update_plugin_table(self, plugins_by_type: Dict[str, List[Dict[str, Any]]]) -> None:
        """Update plugin table with plugin data."""
        if not self.plugin_table:
            return

        # Clear existing rows
        self.plugin_table.setRowCount(0)

        # Get current filters
        search_query = self.search_edit.text().lower() if self.search_edit else ""
        type_filter = self.type_filter.currentText() if self.type_filter else "All Types"
        state_filter = self.state_filter.currentText() if self.state_filter else "All States"

        # Collect all plugins
        all_plugins = []
        for plugin_type, plugins in plugins_by_type.items():
            for plugin in plugins:
                # Apply filters
                if search_query and search_query not in plugin['name'].lower() and search_query not in plugin['description'].lower():
                    continue

                if type_filter != "All Types" and plugin['plugin_type'] != type_filter.lower():
                    continue

                if state_filter != "All States" and plugin['state'] != state_filter.lower():
                    continue

                all_plugins.append(plugin)

        # Sort plugins by name
        all_plugins.sort(key=lambda x: x['name'])

        # Add plugins to table
        self.plugin_table.setRowCount(len(all_plugins))

        for row, plugin in enumerate(all_plugins):
            # Name
            name_item = QTableWidgetItem(plugin['name'])
            name_item.setData(Qt.ItemDataRole.UserRole, plugin)
            self.plugin_table.setItem(row, 0, name_item)

            # Version
            version_item = QTableWidgetItem(plugin['version'])
            self.plugin_table.setItem(row, 1, version_item)

            # Type
            type_item = QTableWidgetItem(plugin['plugin_type'].title())
            self.plugin_table.setItem(row, 2, type_item)

            # State
            state_item = QTableWidgetItem(plugin['state'].title())

            # Color code state
            state_colors = {
                'unloaded': Qt.GlobalColor.gray,
                'loading': Qt.GlobalColor.darkYellow,
                'loaded': Qt.GlobalColor.blue,
                'active': Qt.GlobalColor.darkGreen,
                'error': Qt.GlobalColor.red,
                'disabled': Qt.GlobalColor.lightGray
            }

            state_color = state_colors.get(plugin['state'], Qt.GlobalColor.black)
            state_item.setForeground(state_color)
            self.plugin_table.setItem(row, 3, state_item)

            # Author
            author_item = QTableWidgetItem(plugin['author'])
            self.plugin_table.setItem(row, 4, author_item)

    def _on_plugin_selected(self) -> None:
        """Handle plugin selection."""
        current_row = self.plugin_table.currentRow()
        if current_row >= 0:
            name_item = self.plugin_table.item(current_row, 0)
            if name_item:
                plugin_data = name_item.data(Qt.ItemDataRole.UserRole)
                if plugin_data:
                    self.plugin_info_widget.show_plugin(plugin_data)
        else:
            self.plugin_info_widget.clear_plugin()

    def _on_search_changed(self, text: str) -> None:
        """Handle search text change."""
        # Refresh table with current data
        if self.current_data:
            self._update_plugin_table(self.current_data.get('plugins', {}))

    def _on_filter_changed(self, text: str) -> None:
        """Handle filter change."""
        # Refresh table with current data
        if self.current_data:
            self._update_plugin_table(self.current_data.get('plugins', {}))

    def _discover_plugins(self) -> None:
        """Discover available plugins."""
        if self.plugin_service:
            self.plugin_service.discover_plugins()
            self.show_info("Plugin discovery completed")

    def _install_plugin(self) -> None:
        """Install a plugin from file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Install Plugin",
            "",
            "Plugin Files (*.zip *.tar.gz);;All Files (*)"
        )

        if file_path:
            self.install_plugin_requested.emit(file_path)

    def _uninstall_plugin(self) -> None:
        """Uninstall selected plugin."""
        current_row = self.plugin_table.currentRow()
        if current_row >= 0:
            name_item = self.plugin_table.item(current_row, 0)
            if name_item:
                plugin_data = name_item.data(Qt.ItemDataRole.UserRole)
                if plugin_data:
                    reply = QMessageBox.question(
                        self,
                        "Uninstall Plugin",
                        f"Are you sure you want to uninstall '{plugin_data['name']}'?",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                        QMessageBox.StandardButton.No
                    )

                    if reply == QMessageBox.StandardButton.Yes:
                        self.uninstall_plugin_requested.emit(plugin_data['id'])

    def _auto_load_plugins(self) -> None:
        """Auto-load enabled plugins."""
        if self.plugin_service:
            self.plugin_service.auto_load_plugins()
            self.show_info("Auto-loading enabled plugins...")

    def _refresh_plugins(self) -> None:
        """Refresh plugin data."""
        if self.plugin_service:
            self.plugin_service.refresh_now()

    def _handle_load_plugin(self, plugin_id: str) -> None:
        """Handle load plugin request."""
        if self.plugin_service:
            if self.plugin_service.load_plugin(plugin_id):
                self.show_info(f"Plugin '{plugin_id}' loaded successfully")
            else:
                self.show_error(f"Failed to load plugin '{plugin_id}'")

    def _handle_unload_plugin(self, plugin_id: str) -> None:
        """Handle unload plugin request."""
        if self.plugin_service:
            if self.plugin_service.unload_plugin(plugin_id):
                self.show_info(f"Plugin '{plugin_id}' unloaded successfully")
            else:
                self.show_error(f"Failed to unload plugin '{plugin_id}'")

    def _handle_enable_plugin(self, plugin_id: str) -> None:
        """Handle enable plugin request."""
        if self.plugin_service:
            if self.plugin_service.enable_plugin(plugin_id):
                self.show_info(f"Plugin '{plugin_id}' enabled")
            else:
                self.show_error(f"Failed to enable plugin '{plugin_id}'")

    def _handle_disable_plugin(self, plugin_id: str) -> None:
        """Handle disable plugin request."""
        if self.plugin_service:
            if self.plugin_service.disable_plugin(plugin_id):
                self.show_info(f"Plugin '{plugin_id}' disabled")
            else:
                self.show_error(f"Failed to disable plugin '{plugin_id}'")

    def _handle_configure_plugin(self, plugin_id: str) -> None:
        """Handle configure plugin request."""
        if self.plugin_service:
            # Get current configuration
            current_config = self.plugin_service.get_plugin_config(plugin_id)

            # Show configuration dialog
            dialog = PluginConfigDialog(plugin_id, current_config, self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                new_config = dialog.get_config()
                if self.plugin_service.set_plugin_config(plugin_id, new_config):
                    self.show_info(f"Configuration updated for plugin '{plugin_id}'")
                else:
                    self.show_error(f"Failed to update configuration for plugin '{plugin_id}'")

    def _handle_install_plugin(self, plugin_path: str) -> None:
        """Handle install plugin request."""
        if self.plugin_service:
            if self.plugin_service.install_plugin(plugin_path):
                self.show_info(f"Plugin installed from '{plugin_path}'")
            else:
                self.show_error(f"Failed to install plugin from '{plugin_path}'")

    def _handle_uninstall_plugin(self, plugin_id: str) -> None:
        """Handle uninstall plugin request."""
        if self.plugin_service:
            if self.plugin_service.uninstall_plugin(plugin_id):
                self.show_info(f"Plugin '{plugin_id}' uninstalled successfully")
            else:
                self.show_error(f"Failed to uninstall plugin '{plugin_id}'")


class PluginConfigDialog(QDialog):
    """Dialog for configuring plugin settings."""

    def __init__(self, plugin_id: str, current_config: Dict[str, Any], parent=None):
        """Initialize plugin config dialog.

        Args:
            plugin_id: Plugin ID
            current_config: Current configuration
            parent: Parent widget
        """
        super().__init__(parent)
        self.plugin_id = plugin_id
        self.current_config = current_config

        self.setWindowTitle(f"Configure Plugin: {plugin_id}")
        self.setMinimumSize(400, 300)

        self._setup_ui()
        self._load_config()

    def _setup_ui(self) -> None:
        """Setup dialog UI."""
        layout = QVBoxLayout(self)

        # Info label
        info_label = QLabel(f"Configuration for plugin: {self.plugin_id}")
        info_label.setFont(QFont("", 10, QFont.Weight.Bold))
        layout.addWidget(info_label)

        # Configuration text area
        self.config_text = QTextEdit()
        self.config_text.setPlaceholderText("Enter plugin configuration as JSON...")
        layout.addWidget(self.config_text)

        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def _load_config(self) -> None:
        """Load current configuration."""
        if self.current_config:
            import json
            config_text = json.dumps(self.current_config, indent=2)
            self.config_text.setPlainText(config_text)

    def get_config(self) -> Dict[str, Any]:
        """Get configuration from dialog.

        Returns:
            Configuration dictionary
        """
        try:
            import json
            config_text = self.config_text.toPlainText().strip()
            if config_text:
                return json.loads(config_text)
            else:
                return {}
        except json.JSONDecodeError:
            QMessageBox.warning(self, "Invalid JSON", "Please enter valid JSON configuration.")
            return self.current_config
