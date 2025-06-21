"""Device manager view for hardware monitoring and management."""

from typing import Dict, Any, List, Optional
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QTreeWidget, QTreeWidgetItem,
    QTextEdit, QLabel, QPushButton, QComboBox, QCheckBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QFrame, QScrollArea, QProgressBar,
    QTabWidget, QGroupBox, QGridLayout, QMessageBox, QMenu
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QAction

from ui.views.base_view import BaseView
from services.base_service import service_manager
from services.device_service import DeviceService


class DeviceDetailsWidget(QWidget):
    """Widget for displaying detailed device information."""
    
    def __init__(self, parent=None):
        """Initialize device details widget."""
        super().__init__(parent)
        self._setup_ui()
        self.current_device = None
    
    def _setup_ui(self) -> None:
        """Setup device details UI."""
        layout = QVBoxLayout(self)
        
        # Header
        self.header_label = QLabel("Device Details")
        self.header_label.setFont(QFont("", 12, QFont.Weight.Bold))
        self.header_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.header_label)
        
        # Device info section
        self.info_frame = QFrame()
        self.info_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        info_layout = QVBoxLayout(self.info_frame)
        
        self.device_name_label = QLabel("No device selected")
        self.device_name_label.setFont(QFont("", 10, QFont.Weight.Bold))
        self.device_name_label.setWordWrap(True)
        info_layout.addWidget(self.device_name_label)
        
        self.device_status_label = QLabel("")
        self.device_status_label.setWordWrap(True)
        info_layout.addWidget(self.device_status_label)
        
        layout.addWidget(self.info_frame)
        
        # Properties section
        properties_label = QLabel("Properties")
        properties_label.setFont(QFont("", 10, QFont.Weight.Bold))
        layout.addWidget(properties_label)
        
        self.properties_text = QTextEdit()
        self.properties_text.setReadOnly(True)
        self.properties_text.setMaximumHeight(150)
        layout.addWidget(self.properties_text)
        
        # Metrics section
        metrics_label = QLabel("Current Metrics")
        metrics_label.setFont(QFont("", 10, QFont.Weight.Bold))
        layout.addWidget(metrics_label)
        
        self.metrics_text = QTextEdit()
        self.metrics_text.setReadOnly(True)
        self.metrics_text.setMaximumHeight(150)
        layout.addWidget(self.metrics_text)
        
        # Action buttons
        buttons_layout = QHBoxLayout()
        
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self._refresh_device)
        self.refresh_button.setEnabled(False)
        buttons_layout.addWidget(self.refresh_button)
        
        self.details_button = QPushButton("More Details")
        self.details_button.clicked.connect(self._show_more_details)
        self.details_button.setEnabled(False)
        buttons_layout.addWidget(self.details_button)
        
        buttons_layout.addStretch()
        layout.addLayout(buttons_layout)
        
        layout.addStretch()
    
    def show_device(self, device_info: Dict[str, Any]) -> None:
        """Show device information.
        
        Args:
            device_info: Device information dictionary
        """
        self.current_device = device_info
        
        # Update header
        self.header_label.setText(f"Device: {device_info['name']}")
        
        # Update device info
        self.device_name_label.setText(device_info['name'])
        
        status = device_info['status']
        status_color = {
            'online': 'green',
            'offline': 'red',
            'warning': 'orange',
            'error': 'red',
            'unknown': 'gray'
        }.get(status, 'gray')
        
        status_text = f"<span style='color: {status_color}'>● {status.title()}</span>"
        status_text += f" | Type: {device_info['device_type'].title()}"
        status_text += f" | ID: {device_info['device_id']}"
        status_text += f" | Updated: {device_info['last_updated'][:19].replace('T', ' ')}"
        
        self.device_status_label.setText(status_text)
        
        # Update properties
        properties = device_info.get('properties', {})
        if properties:
            props_text = []
            for key, value in properties.items():
                if isinstance(value, list):
                    value = ', '.join(str(v) for v in value[:5])  # Limit list display
                    if len(device_info.get('properties', {}).get(key, [])) > 5:
                        value += "..."
                props_text.append(f"{key.replace('_', ' ').title()}: {value}")
            self.properties_text.setPlainText('\n'.join(props_text))
        else:
            self.properties_text.setPlainText("No properties available")
        
        # Update metrics
        metrics = device_info.get('metrics', {})
        if metrics:
            metrics_text = []
            for key, value in metrics.items():
                if value is not None:
                    if isinstance(value, float):
                        value = f"{value:.2f}"
                    metrics_text.append(f"{key.replace('_', ' ').title()}: {value}")
            self.metrics_text.setPlainText('\n'.join(metrics_text))
        else:
            self.metrics_text.setPlainText("No metrics available")
        
        # Enable buttons
        self.refresh_button.setEnabled(True)
        self.details_button.setEnabled(True)
    
    def clear_device(self) -> None:
        """Clear the device display."""
        self.current_device = None
        self.header_label.setText("Device Details")
        self.device_name_label.setText("No device selected")
        self.device_status_label.setText("")
        self.properties_text.clear()
        self.metrics_text.clear()
        self.refresh_button.setEnabled(False)
        self.details_button.setEnabled(False)
    
    def _refresh_device(self) -> None:
        """Refresh current device information."""
        if self.current_device:
            # Emit signal to parent to refresh device
            self.parent().refresh_device_requested.emit(self.current_device['device_id'])
    
    def _show_more_details(self) -> None:
        """Show more detailed device information."""
        if self.current_device:
            # Emit signal to parent to show detailed dialog
            self.parent().device_details_requested.emit(self.current_device['device_id'])


class DeviceManagerView(BaseView):
    """Device manager view for hardware monitoring."""
    
    # Signals
    refresh_device_requested = pyqtSignal(str)  # device_id
    device_details_requested = pyqtSignal(str)  # device_id
    
    def __init__(self, parent=None):
        """Initialize device manager view."""
        # Initialize components
        self.device_service = None
        self.device_tree = None
        self.details_widget = None
        self.summary_widget = None
        self.filter_combo = None
        self.status_filter_combo = None
        self.current_data = {}
        
        # Call parent init
        super().__init__("Device Manager", parent)
        
        self._setup_service()
        self._connect_signals()
    
    def init_ui(self) -> None:
        """Initialize the device manager UI."""
        # Create main splitter
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel - device tree and filters
        left_panel = self._create_left_panel()
        main_splitter.addWidget(left_panel)
        
        # Right panel - details and summary
        right_panel = self._create_right_panel()
        main_splitter.addWidget(right_panel)
        
        # Set splitter proportions
        main_splitter.setSizes([400, 400])
        
        self.content_layout.addWidget(main_splitter)
        
        # Toolbar
        self._create_toolbar()
    
    def _create_left_panel(self) -> QWidget:
        """Create left device tree panel."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Filters section
        filters_frame = QFrame()
        filters_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        filters_layout = QGridLayout(filters_frame)
        
        # Device type filter
        filters_layout.addWidget(QLabel("Device Type:"), 0, 0)
        self.filter_combo = QComboBox()
        self.filter_combo.addItems([
            "All Devices", "CPU", "Memory", "Disk", "Network", 
            "Graphics", "Audio", "USB", "PCI", "Sensors"
        ])
        self.filter_combo.currentTextChanged.connect(self._on_filter_changed)
        filters_layout.addWidget(self.filter_combo, 0, 1)
        
        # Status filter
        filters_layout.addWidget(QLabel("Status:"), 1, 0)
        self.status_filter_combo = QComboBox()
        self.status_filter_combo.addItems([
            "All Status", "Online", "Offline", "Warning", "Error", "Unknown"
        ])
        self.status_filter_combo.currentTextChanged.connect(self._on_status_filter_changed)
        filters_layout.addWidget(self.status_filter_combo, 1, 1)
        
        layout.addWidget(filters_frame)
        
        # Device tree
        tree_label = QLabel("Devices")
        tree_label.setFont(QFont("", 10, QFont.Weight.Bold))
        layout.addWidget(tree_label)
        
        self.device_tree = QTreeWidget()
        self.device_tree.setHeaderLabels(["Device", "Status", "Type"])
        self.device_tree.itemSelectionChanged.connect(self._on_device_selected)
        self.device_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.device_tree.customContextMenuRequested.connect(self._show_context_menu)
        layout.addWidget(self.device_tree)
        
        return panel
    
    def _create_right_panel(self) -> QWidget:
        """Create right details panel."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Summary section
        self.summary_widget = self._create_summary_widget()
        layout.addWidget(self.summary_widget)
        
        # Device details
        self.details_widget = DeviceDetailsWidget(self)
        layout.addWidget(self.details_widget)
        
        return panel
    
    def _create_summary_widget(self) -> QWidget:
        """Create device summary widget."""
        widget = QGroupBox("System Summary")
        layout = QGridLayout(widget)
        
        # Summary labels
        self.total_devices_label = QLabel("Total Devices: 0")
        layout.addWidget(self.total_devices_label, 0, 0)
        
        self.online_devices_label = QLabel("Online: 0")
        layout.addWidget(self.online_devices_label, 0, 1)
        
        self.offline_devices_label = QLabel("Offline: 0")
        layout.addWidget(self.offline_devices_label, 1, 0)
        
        self.warning_devices_label = QLabel("Warning: 0")
        layout.addWidget(self.warning_devices_label, 1, 1)
        
        # System info
        self.system_info_label = QLabel("System: Loading...")
        self.system_info_label.setWordWrap(True)
        layout.addWidget(self.system_info_label, 2, 0, 1, 2)
        
        return widget
    
    def _create_toolbar(self) -> None:
        """Create toolbar with common actions."""
        toolbar_layout = QHBoxLayout()
        
        # Refresh button
        refresh_button = QPushButton("Refresh All")
        refresh_button.clicked.connect(self._refresh_all_devices)
        toolbar_layout.addWidget(refresh_button)
        
        # Scan button
        scan_button = QPushButton("Rescan Devices")
        scan_button.clicked.connect(self._rescan_devices)
        toolbar_layout.addWidget(scan_button)
        
        toolbar_layout.addStretch()
        
        # Status indicator
        self.status_label = QLabel("Ready")
        toolbar_layout.addWidget(self.status_label)
        
        # Add to main layout
        toolbar_widget = QWidget()
        toolbar_widget.setLayout(toolbar_layout)
        self.content_layout.insertWidget(0, toolbar_widget)
    
    def _setup_service(self) -> None:
        """Setup the device service."""
        self.device_service = service_manager.get_service("device")
        if not self.device_service:
            self.device_service = DeviceService()
            service_manager.register_service("device", self.device_service)
        
        # Start service
        self.device_service.start()
    
    def _connect_signals(self) -> None:
        """Connect service signals."""
        if self.device_service:
            self.device_service.data_updated.connect(self.update_data)
            self.device_service.error_occurred.connect(self.show_error)
        
        # Connect internal signals
        self.refresh_device_requested.connect(self._handle_refresh_device)
        self.device_details_requested.connect(self._handle_device_details)

    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new device data."""
        if not data:
            return

        self.current_data = data

        # Update device tree
        self._update_device_tree(data.get('devices', {}))

        # Update summary
        self._update_summary(data.get('summary', {}), data.get('system_info', {}))

        # Update status
        self.status_label.setText(f"Last scan: {data.get('last_scan', 'Unknown')[:19].replace('T', ' ')}")

    def _update_device_tree(self, devices: Dict[str, List[Dict[str, Any]]]) -> None:
        """Update device tree with device data."""
        if not self.device_tree:
            return

        # Clear existing items
        self.device_tree.clear()

        # Get current filters
        type_filter = self.filter_combo.currentText().lower() if self.filter_combo else "all devices"
        status_filter = self.status_filter_combo.currentText().lower() if self.status_filter_combo else "all status"

        # Add devices by category
        for category, device_list in devices.items():
            # Apply type filter
            if type_filter != "all devices" and category != type_filter:
                continue

            # Create category item
            category_item = QTreeWidgetItem([category.title(), "", "Category"])
            category_item.setFont(0, QFont("", 9, QFont.Weight.Bold))
            self.device_tree.addTopLevelItem(category_item)

            # Add devices in this category
            for device in device_list:
                # Apply status filter
                if status_filter != "all status" and device['status'] != status_filter:
                    continue

                device_item = QTreeWidgetItem([
                    device['name'],
                    device['status'].title(),
                    device['device_type'].title()
                ])

                # Set status color
                status_colors = {
                    'online': 'green',
                    'offline': 'red',
                    'warning': 'orange',
                    'error': 'red',
                    'unknown': 'gray'
                }
                color = status_colors.get(device['status'], 'black')
                device_item.setForeground(1, Qt.GlobalColor.green if color == 'green' else
                                         Qt.GlobalColor.red if color == 'red' else
                                         Qt.GlobalColor.darkYellow if color == 'orange' else
                                         Qt.GlobalColor.gray)

                # Store device data
                device_item.setData(0, Qt.ItemDataRole.UserRole, device)

                category_item.addChild(device_item)

            # Expand category if it has devices
            if category_item.childCount() > 0:
                category_item.setExpanded(True)
            else:
                # Remove empty categories
                self.device_tree.takeTopLevelItem(self.device_tree.indexOfTopLevelItem(category_item))

    def _update_summary(self, summary: Dict[str, Any], system_info: Dict[str, Any]) -> None:
        """Update summary information."""
        # Update device counts
        if self.total_devices_label:
            self.total_devices_label.setText(f"Total Devices: {summary.get('total_devices', 0)}")

        status_summary = summary.get('status_summary', {})
        if self.online_devices_label:
            self.online_devices_label.setText(f"Online: {status_summary.get('online', 0)}")
        if self.offline_devices_label:
            self.offline_devices_label.setText(f"Offline: {status_summary.get('offline', 0)}")
        if self.warning_devices_label:
            self.warning_devices_label.setText(f"Warning: {status_summary.get('warning', 0)}")

        # Update system info
        if self.system_info_label and system_info:
            system_text = f"System: {system_info.get('system', 'Unknown')} {system_info.get('release', '')}"
            system_text += f"\nHostname: {system_info.get('hostname', 'Unknown')}"
            system_text += f"\nArchitecture: {system_info.get('machine', 'Unknown')}"
            uptime_seconds = system_info.get('uptime_seconds', 0)
            if uptime_seconds:
                uptime_hours = uptime_seconds // 3600
                uptime_minutes = (uptime_seconds % 3600) // 60
                system_text += f"\nUptime: {uptime_hours}h {uptime_minutes}m"
            self.system_info_label.setText(system_text)

    def _on_device_selected(self) -> None:
        """Handle device selection."""
        current_item = self.device_tree.currentItem()
        if current_item and current_item.parent():  # Only device items, not categories
            device_data = current_item.data(0, Qt.ItemDataRole.UserRole)
            if device_data:
                self.details_widget.show_device(device_data)
        else:
            self.details_widget.clear_device()

    def _on_filter_changed(self, filter_text: str) -> None:
        """Handle device type filter change."""
        # Refresh tree with current data
        if self.current_data:
            self._update_device_tree(self.current_data.get('devices', {}))

    def _on_status_filter_changed(self, filter_text: str) -> None:
        """Handle status filter change."""
        # Refresh tree with current data
        if self.current_data:
            self._update_device_tree(self.current_data.get('devices', {}))

    def _refresh_all_devices(self) -> None:
        """Refresh all device information."""
        if self.device_service:
            self.device_service.refresh_now()
            self.status_label.setText("Refreshing devices...")

    def _rescan_devices(self) -> None:
        """Rescan for new devices."""
        if self.device_service:
            # Force a complete device discovery
            self.device_service.refresh_now()
            self.status_label.setText("Rescanning devices...")

    def _show_context_menu(self, position) -> None:
        """Show context menu for device operations."""
        item = self.device_tree.itemAt(position)
        if not item or not item.parent():  # Only show for device items
            return

        device_data = item.data(0, Qt.ItemDataRole.UserRole)
        if not device_data:
            return

        menu = QMenu(self)

        # Refresh device action
        refresh_action = menu.addAction("Refresh Device")
        refresh_action.triggered.connect(lambda: self._handle_refresh_device(device_data['device_id']))

        # Show details action
        details_action = menu.addAction("Show Details")
        details_action.triggered.connect(lambda: self._handle_device_details(device_data['device_id']))

        menu.addSeparator()

        # Copy device info action
        copy_action = menu.addAction("Copy Device Info")
        copy_action.triggered.connect(lambda: self._copy_device_info(device_data))

        menu.exec(self.device_tree.mapToGlobal(position))

    def _handle_refresh_device(self, device_id: str) -> None:
        """Handle device refresh request."""
        if self.device_service:
            self.device_service.refresh_now()
            self.show_info(f"Refreshing device: {device_id}")

    def _handle_device_details(self, device_id: str) -> None:
        """Handle device details request."""
        if self.device_service:
            details = self.device_service.get_device_details(device_id)
            if details:
                self._show_device_details_dialog(details)
            else:
                self.show_error(f"Could not get details for device: {device_id}")

    def _copy_device_info(self, device_data: Dict[str, Any]) -> None:
        """Copy device information to clipboard."""
        from PyQt6.QtWidgets import QApplication

        info_text = f"Device: {device_data['name']}\n"
        info_text += f"Type: {device_data['device_type']}\n"
        info_text += f"Status: {device_data['status']}\n"
        info_text += f"ID: {device_data['device_id']}\n"

        properties = device_data.get('properties', {})
        if properties:
            info_text += "\nProperties:\n"
            for key, value in properties.items():
                info_text += f"  {key}: {value}\n"

        metrics = device_data.get('metrics', {})
        if metrics:
            info_text += "\nMetrics:\n"
            for key, value in metrics.items():
                info_text += f"  {key}: {value}\n"

        clipboard = QApplication.clipboard()
        clipboard.setText(info_text)
        self.show_info("Device information copied to clipboard")

    def _show_device_details_dialog(self, details: Dict[str, Any]) -> None:
        """Show detailed device information dialog."""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QDialogButtonBox

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Device Details - {details['name']}")
        dialog.setMinimumSize(600, 500)

        layout = QVBoxLayout(dialog)

        # Device information
        info_text = QTextEdit()
        info_text.setReadOnly(True)

        # Format detailed information
        content = f"Device: {details['name']}\n"
        content += f"Type: {details['device_type']}\n"
        content += f"Status: {details['status']}\n"
        content += f"ID: {details['device_id']}\n"
        content += f"Last Updated: {details['last_updated']}\n\n"

        # Properties
        properties = details.get('properties', {})
        if properties:
            content += "Properties:\n"
            content += "=" * 40 + "\n"
            for key, value in properties.items():
                if isinstance(value, list):
                    content += f"{key.replace('_', ' ').title()}:\n"
                    for item in value:
                        content += f"  - {item}\n"
                else:
                    content += f"{key.replace('_', ' ').title()}: {value}\n"
            content += "\n"

        # Current metrics
        metrics = details.get('metrics', {})
        if metrics:
            content += "Current Metrics:\n"
            content += "=" * 40 + "\n"
            for key, value in metrics.items():
                content += f"{key.replace('_', ' ').title()}: {value}\n"
            content += "\n"

        # Additional metrics
        additional_metrics = details.get('additional_metrics', {})
        if additional_metrics:
            content += "Additional Metrics:\n"
            content += "=" * 40 + "\n"
            for key, value in additional_metrics.items():
                if isinstance(value, dict):
                    content += f"{key.replace('_', ' ').title()}:\n"
                    for subkey, subvalue in value.items():
                        content += f"  {subkey}: {subvalue}\n"
                elif isinstance(value, list):
                    content += f"{key.replace('_', ' ').title()}: {', '.join(map(str, value))}\n"
                else:
                    content += f"{key.replace('_', ' ').title()}: {value}\n"

        info_text.setPlainText(content)
        layout.addWidget(info_text)

        # Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        button_box.accepted.connect(dialog.accept)
        layout.addWidget(button_box)

        dialog.exec()
