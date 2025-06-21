"""Hardware sensor monitoring view."""

from typing import Dict, Any, List
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, 
                            QTableWidgetItem, QHeaderView, QPushButton, QLabel, 
                            QFrame, QProgressBar, QTabWidget, QGridLayout)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QColor

from ui.views.base_view import BaseView
from services.base_service import service_manager
from services.sensor_service import SensorService


class SensorCard(QFrame):
    """Widget for displaying a sensor reading."""
    
    def __init__(self, title: str, parent=None):
        """Initialize sensor card.
        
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
        value_font.setPointSize(20)
        value_font.setBold(True)
        self.value_label.setFont(value_font)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.value_label)
        
        # Status
        self.status_label = QLabel("Unknown")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)
        
        # Progress bar (for percentage values)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
    
    def update_value(self, value: str, status: str = "OK", percentage: int = None) -> None:
        """Update the card value.
        
        Args:
            value: Current value to display
            status: Status text
            percentage: Optional percentage for progress bar
        """
        self.value_label.setText(value)
        self.status_label.setText(status)
        
        # Color coding based on status
        if status in ['Critical', 'High']:
            color = "#dc3545"  # Red
        elif status in ['Warning', 'Low']:
            color = "#fd7e14"  # Orange
        elif status == 'Charging':
            color = "#20c997"  # Green
        else:
            color = "#28a745"  # Green
        
        self.value_label.setStyleSheet(f"color: {color};")
        self.status_label.setStyleSheet(f"color: {color}; font-weight: bold;")
        
        # Show/hide progress bar
        if percentage is not None:
            self.progress_bar.setValue(percentage)
            self.progress_bar.setVisible(True)
            
            # Color progress bar based on status
            self.progress_bar.setStyleSheet(f"""
                QProgressBar::chunk {{
                    background-color: {color};
                }}
            """)
        else:
            self.progress_bar.setVisible(False)


class SensorView(BaseView):
    """View for monitoring hardware sensors."""
    
    def __init__(self, parent=None):
        """Initialize sensor view."""
        # Initialize UI components first
        self.sensor_service = None
        self.temp_table = None
        self.fan_table = None
        self.cpu_cards = []
        self.battery_card = None
        self.summary_cards = {}
        self.status_info_label = None
        self.voltage_label = None
        self.cpu_grid_layout = None

        # Call parent init (which will call init_ui)
        super().__init__("Hardware Sensors", parent)

        self._setup_service()
        self._connect_signals()
    
    def init_ui(self) -> None:
        """Initialize the sensor view UI."""
        # Create tab widget for different sensor types
        tab_widget = QTabWidget()
        
        # Overview tab
        overview_tab = self._create_overview_tab()
        tab_widget.addTab(overview_tab, "Overview")
        
        # Temperature tab
        temp_tab = self._create_temperature_tab()
        tab_widget.addTab(temp_tab, "Temperature")
        
        # Fans & Power tab
        fans_tab = self._create_fans_tab()
        tab_widget.addTab(fans_tab, "Fans & Power")
        
        # CPU tab
        cpu_tab = self._create_cpu_tab()
        tab_widget.addTab(cpu_tab, "CPU Cores")
        
        self.content_layout.addWidget(tab_widget)
        
        # Action buttons
        self._create_action_buttons()
    
    def _create_overview_tab(self) -> QWidget:
        """Create the overview tab with summary cards."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Summary cards grid
        cards_layout = QGridLayout()
        cards_layout.setSpacing(20)
        
        # Create summary cards
        self.summary_cards['max_temp'] = SensorCard("Max Temperature")
        self.summary_cards['avg_temp'] = SensorCard("Avg Temperature")
        self.summary_cards['cpu_usage'] = SensorCard("CPU Usage")
        self.battery_card = SensorCard("Battery")
        
        # Add cards to grid
        cards_layout.addWidget(self.summary_cards['max_temp'], 0, 0)
        cards_layout.addWidget(self.summary_cards['avg_temp'], 0, 1)
        cards_layout.addWidget(self.summary_cards['cpu_usage'], 1, 0)
        cards_layout.addWidget(self.battery_card, 1, 1)
        
        # Add cards to layout
        cards_widget = QWidget()
        cards_widget.setLayout(cards_layout)
        layout.addWidget(cards_widget)
        
        # Status information
        status_frame = QFrame()
        status_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        status_layout = QVBoxLayout(status_frame)
        
        status_title = QLabel("System Status")
        status_title.setFont(QFont("", 14, QFont.Weight.Bold))
        status_layout.addWidget(status_title)
        
        self.status_info_label = QLabel("Loading sensor information...")
        status_layout.addWidget(self.status_info_label)
        
        layout.addWidget(status_frame)
        layout.addStretch()
        
        return tab
    
    def _create_temperature_tab(self) -> QWidget:
        """Create the temperature monitoring tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Temperature table
        temp_title = QLabel("Temperature Sensors")
        temp_title.setFont(QFont("", 14, QFont.Weight.Bold))
        layout.addWidget(temp_title)
        
        self.temp_table = QTableWidget()
        self.temp_table.setColumnCount(6)
        self.temp_table.setHorizontalHeaderLabels([
            "Sensor", "Label", "Current (°C)", "High (°C)", "Critical (°C)", "Status"
        ])
        
        # Configure table
        header = self.temp_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        
        self.temp_table.setAlternatingRowColors(True)
        self.temp_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.temp_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        layout.addWidget(self.temp_table)
        
        return tab
    
    def _create_fans_tab(self) -> QWidget:
        """Create the fans and power monitoring tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Fan table
        fan_title = QLabel("Fan Sensors")
        fan_title.setFont(QFont("", 14, QFont.Weight.Bold))
        layout.addWidget(fan_title)
        
        self.fan_table = QTableWidget()
        self.fan_table.setColumnCount(4)
        self.fan_table.setHorizontalHeaderLabels([
            "Chip", "Label", "Speed (RPM)", "Status"
        ])
        
        # Configure table
        header = self.fan_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        
        self.fan_table.setAlternatingRowColors(True)
        self.fan_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.fan_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        layout.addWidget(self.fan_table)
        
        # Voltage information (if available)
        voltage_title = QLabel("Voltage Information")
        voltage_title.setFont(QFont("", 14, QFont.Weight.Bold))
        layout.addWidget(voltage_title)
        
        self.voltage_label = QLabel("No voltage information available")
        layout.addWidget(self.voltage_label)
        
        layout.addStretch()
        
        return tab
    
    def _create_cpu_tab(self) -> QWidget:
        """Create the CPU cores monitoring tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        cpu_title = QLabel("CPU Core Usage")
        cpu_title.setFont(QFont("", 14, QFont.Weight.Bold))
        layout.addWidget(cpu_title)
        
        # CPU cores grid
        self.cpu_grid_layout = QGridLayout()
        self.cpu_grid_layout.setSpacing(15)
        
        cpu_grid_widget = QWidget()
        cpu_grid_widget.setLayout(self.cpu_grid_layout)
        layout.addWidget(cpu_grid_widget)
        
        layout.addStretch()
        
        return tab
    
    def _create_action_buttons(self) -> None:
        """Create action buttons."""
        buttons_layout = QHBoxLayout()
        
        # Refresh button
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self._refresh_data)
        buttons_layout.addWidget(refresh_btn)
        
        # Install sensors button (if not available)
        self.install_btn = QPushButton("Install lm-sensors")
        self.install_btn.clicked.connect(self._show_install_info)
        self.install_btn.setVisible(False)  # Show only if sensors not available
        buttons_layout.addWidget(self.install_btn)
        
        buttons_layout.addStretch()
        
        # Auto-refresh toggle
        auto_refresh_btn = QPushButton("Auto-refresh: ON")
        auto_refresh_btn.setCheckable(True)
        auto_refresh_btn.setChecked(True)
        auto_refresh_btn.clicked.connect(self._toggle_auto_refresh)
        buttons_layout.addWidget(auto_refresh_btn)
        
        buttons_widget = QWidget()
        buttons_widget.setLayout(buttons_layout)
        self.content_layout.addWidget(buttons_widget)
    
    def _setup_service(self) -> None:
        """Setup the sensor service."""
        self.sensor_service = service_manager.get_service("sensor")
        if not self.sensor_service:
            self.sensor_service = SensorService()
            service_manager.register_service("sensor", self.sensor_service)
        
        # Start service
        self.sensor_service.start()
    
    def _connect_signals(self) -> None:
        """Connect service signals."""
        if self.sensor_service:
            self.sensor_service.data_updated.connect(self.update_data)
            self.sensor_service.error_occurred.connect(self.show_error)
    
    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new sensor data.
        
        Args:
            data: Sensor data from service
        """
        if not data:
            return
        
        # Update overview cards
        self._update_overview_cards(data)
        
        # Update temperature table
        self._update_temperature_table(data.get('temperatures', {}))
        
        # Update fan table
        self._update_fan_table(data.get('fans', {}))
        
        # Update CPU cores
        self._update_cpu_cores(data.get('cpu_usage', {}))
        
        # Update status information
        self._update_status_info(data)
        
        # Update voltage information
        self._update_voltage_info(data.get('voltages', {}))
    
    def _update_overview_cards(self, data: Dict[str, Any]) -> None:
        """Update the overview summary cards."""
        summary = data.get('summary', {})
        
        # Max temperature
        max_temp = summary.get('max_temp', 0)
        if max_temp > 0:
            self.summary_cards['max_temp'].update_value(
                f"{max_temp:.1f}°C",
                "Critical" if max_temp >= 80 else "High" if max_temp >= 70 else "OK"
            )
        
        # Average temperature
        avg_temp = summary.get('avg_temp', 0)
        if avg_temp > 0:
            self.summary_cards['avg_temp'].update_value(
                f"{avg_temp:.1f}°C",
                "High" if avg_temp >= 65 else "OK"
            )
        
        # CPU usage
        cpu_data = data.get('cpu_usage', {})
        avg_cpu = cpu_data.get('average', 0)
        self.summary_cards['cpu_usage'].update_value(
            f"{avg_cpu:.1f}%",
            "Critical" if avg_cpu >= 90 else "High" if avg_cpu >= 75 else "OK",
            int(avg_cpu)
        )
        
        # Battery
        battery_data = data.get('battery', {})
        if battery_data.get('percent') is not None:
            percent = battery_data['percent']
            status = battery_data.get('status', 'Unknown')
            self.battery_card.update_value(
                f"{percent:.0f}%",
                status,
                int(percent)
            )
        else:
            self.battery_card.update_value("N/A", "No battery detected")
    
    def _update_temperature_table(self, temperatures: Dict[str, List]) -> None:
        """Update the temperature table."""
        if not self.temp_table:
            return
        
        # Count total temperature sensors
        total_sensors = sum(len(temp_list) for temp_list in temperatures.values())
        self.temp_table.setRowCount(total_sensors)
        
        row = 0
        for sensor_name, temp_list in temperatures.items():
            for temp_info in temp_list:
                try:
                    # Sensor name
                    self.temp_table.setItem(row, 0, QTableWidgetItem(sensor_name))
                    
                    # Label
                    self.temp_table.setItem(row, 1, QTableWidgetItem(temp_info.get('label', '')))
                    
                    # Current temperature
                    current = temp_info.get('current', 0)
                    self.temp_table.setItem(row, 2, QTableWidgetItem(f"{current:.1f}"))
                    
                    # High threshold
                    high = temp_info.get('high')
                    high_text = f"{high:.1f}" if high else "N/A"
                    self.temp_table.setItem(row, 3, QTableWidgetItem(high_text))
                    
                    # Critical threshold
                    critical = temp_info.get('critical')
                    critical_text = f"{critical:.1f}" if critical else "N/A"
                    self.temp_table.setItem(row, 4, QTableWidgetItem(critical_text))
                    
                    # Status
                    status = temp_info.get('status', 'Unknown')
                    status_item = QTableWidgetItem(status)
                    
                    # Color code status
                    if status == 'Critical':
                        status_item.setBackground(QColor("#dc3545"))
                        status_item.setForeground(QColor("white"))
                    elif status == 'High':
                        status_item.setBackground(QColor("#fd7e14"))
                        status_item.setForeground(QColor("white"))
                    elif status == 'Warning':
                        status_item.setBackground(QColor("#ffc107"))
                    
                    self.temp_table.setItem(row, 5, status_item)
                    
                    row += 1
                    
                except Exception as e:
                    self.logger.error(f"Error updating temperature row {row}: {e}")
    
    def _update_fan_table(self, fans: Dict[str, List]) -> None:
        """Update the fan table."""
        if not self.fan_table:
            return
        
        # Count total fans
        total_fans = sum(len(fan_list) for fan_list in fans.values())
        self.fan_table.setRowCount(total_fans)
        
        if total_fans == 0:
            # Show install button if no fans detected
            if hasattr(self, 'install_btn'):
                self.install_btn.setVisible(True)
        
        row = 0
        for chip_name, fan_list in fans.items():
            for fan_info in fan_list:
                try:
                    # Chip name
                    self.fan_table.setItem(row, 0, QTableWidgetItem(chip_name))
                    
                    # Label
                    self.fan_table.setItem(row, 1, QTableWidgetItem(fan_info.get('label', '')))
                    
                    # RPM
                    rpm = fan_info.get('rpm', 0)
                    self.fan_table.setItem(row, 2, QTableWidgetItem(str(rpm)))
                    
                    # Status
                    status = fan_info.get('status', 'Unknown')
                    status_item = QTableWidgetItem(status)
                    
                    if status == 'Stopped':
                        status_item.setBackground(QColor("#fd7e14"))
                        status_item.setForeground(QColor("white"))
                    
                    self.fan_table.setItem(row, 3, status_item)
                    
                    row += 1
                    
                except Exception as e:
                    self.logger.error(f"Error updating fan row {row}: {e}")
    
    def _update_cpu_cores(self, cpu_data: Dict[str, Any]) -> None:
        """Update CPU core usage display."""
        per_core = cpu_data.get('per_core', [])
        
        # Clear existing CPU cards
        for card in self.cpu_cards:
            card.deleteLater()
        self.cpu_cards.clear()
        
        # Create cards for each CPU core
        cols = 4  # 4 cores per row
        for i, core_info in enumerate(per_core):
            row = i // cols
            col = i % cols
            
            core_num = core_info.get('core', i)
            usage = core_info.get('usage', 0)
            status = core_info.get('status', 'Unknown')
            
            card = SensorCard(f"Core {core_num}")
            card.update_value(f"{usage:.1f}%", status, int(usage))
            
            self.cpu_grid_layout.addWidget(card, row, col)
            self.cpu_cards.append(card)
    
    def _update_status_info(self, data: Dict[str, Any]) -> None:
        """Update status information."""
        if not hasattr(self, 'status_info_label'):
            return
        
        summary = data.get('summary', {})
        
        status_text = f"""
        Temperature Sensors: {len([t for temps in data.get('temperatures', {}).values() for t in temps])}
        Max Temperature: {summary.get('max_temp', 0):.1f}°C
        Critical Temperatures: {summary.get('critical_temps', 0)}
        
        Fan Sensors: {summary.get('total_fans', 0)}
        Working Fans: {summary.get('working_fans', 0)}
        
        CPU Cores: {data.get('cpu_usage', {}).get('core_count', 0)}
        Average CPU Usage: {data.get('cpu_usage', {}).get('average', 0):.1f}%
        """
        
        self.status_info_label.setText(status_text.strip())
    
    def _update_voltage_info(self, voltages: Dict[str, List]) -> None:
        """Update voltage information."""
        if not hasattr(self, 'voltage_label'):
            return
        
        if not voltages:
            self.voltage_label.setText("No voltage information available")
            return
        
        voltage_text = "Voltage Readings:\n"
        for chip_name, voltage_list in voltages.items():
            voltage_text += f"\n{chip_name}:\n"
            for voltage_info in voltage_list:
                label = voltage_info.get('label', 'Unknown')
                voltage = voltage_info.get('voltage', 0)
                voltage_text += f"  {label}: {voltage:.2f}V\n"
        
        self.voltage_label.setText(voltage_text.strip())
    
    def _refresh_data(self) -> None:
        """Refresh sensor data."""
        if self.sensor_service:
            self.sensor_service.refresh_now()
            self.show_info("Refreshing sensor data...")
    
    def _show_install_info(self) -> None:
        """Show information about installing lm-sensors."""
        from PyQt6.QtWidgets import QMessageBox
        
        msg = QMessageBox(self)
        msg.setWindowTitle("Install lm-sensors")
        msg.setText("To get detailed sensor information, install lm-sensors:")
        msg.setDetailedText("""
        Ubuntu/Debian:
        sudo apt-get install lm-sensors
        sudo sensors-detect
        
        Fedora/CentOS:
        sudo dnf install lm_sensors
        sudo sensors-detect
        
        Arch Linux:
        sudo pacman -S lm_sensors
        sudo sensors-detect
        
        After installation, run 'sensors-detect' and restart the application.
        """)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()
    
    def _toggle_auto_refresh(self) -> None:
        """Toggle auto-refresh mode."""
        sender = self.sender()
        if sender.isChecked():
            sender.setText("Auto-refresh: ON")
            self.set_auto_refresh(True)
        else:
            sender.setText("Auto-refresh: OFF")
            self.set_auto_refresh(False)
