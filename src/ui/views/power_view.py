"""Power management and battery monitoring view."""

from typing import Dict, Any
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QFrame, QProgressBar, QComboBox, QPushButton,
                            QGridLayout, QTabWidget, QTextEdit, QGroupBox)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QPixmap, QPainter, QColor

from ui.views.base_view import BaseView
from services.base_service import service_manager
from services.power_service import PowerService


class BatteryWidget(QFrame):
    """Custom widget for displaying battery status."""
    
    def __init__(self, parent=None):
        """Initialize battery widget."""
        super().__init__(parent)
        self.battery_percent = 0
        self.is_charging = False
        self.setMinimumSize(200, 100)
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Setup the widget UI."""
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
        
        # Battery icon area (will be custom painted)
        self.battery_icon = QLabel()
        self.battery_icon.setMinimumHeight(60)
        self.battery_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.battery_icon)
        
        # Battery percentage
        self.percent_label = QLabel("--")
        self.percent_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont()
        font.setPointSize(16)
        font.setBold(True)
        self.percent_label.setFont(font)
        layout.addWidget(self.percent_label)
        
        # Status label
        self.status_label = QLabel("Unknown")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)
    
    def update_battery(self, percent: float, is_charging: bool, status: str) -> None:
        """Update battery display.
        
        Args:
            percent: Battery percentage
            is_charging: Whether battery is charging
            status: Battery status string
        """
        self.battery_percent = percent
        self.is_charging = is_charging
        
        # Update labels
        self.percent_label.setText(f"{percent:.0f}%")
        self.status_label.setText(status)
        
        # Color coding
        if is_charging:
            color = "#20c997"  # Green
        elif percent <= 15:
            color = "#dc3545"  # Red
        elif percent <= 30:
            color = "#fd7e14"  # Orange
        else:
            color = "#28a745"  # Green
        
        self.percent_label.setStyleSheet(f"color: {color};")
        self.status_label.setStyleSheet(f"color: {color}; font-weight: bold;")
        
        # Update battery icon
        self._draw_battery_icon()
    
    def _draw_battery_icon(self) -> None:
        """Draw a simple battery icon."""
        pixmap = QPixmap(80, 40)
        pixmap.fill(Qt.GlobalColor.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Battery outline
        painter.setPen(QColor("#333"))
        painter.drawRect(5, 10, 60, 20)
        painter.drawRect(65, 15, 5, 10)  # Battery tip
        
        # Battery fill based on percentage
        fill_width = int(58 * self.battery_percent / 100)
        
        if self.is_charging:
            fill_color = QColor("#20c997")
        elif self.battery_percent <= 15:
            fill_color = QColor("#dc3545")
        elif self.battery_percent <= 30:
            fill_color = QColor("#fd7e14")
        else:
            fill_color = QColor("#28a745")
        
        painter.fillRect(6, 11, fill_width, 18, fill_color)
        
        # Charging indicator
        if self.is_charging:
            painter.setPen(QColor("white"))
            painter.drawText(25, 25, "⚡")
        
        painter.end()
        self.battery_icon.setPixmap(pixmap)


class PowerView(BaseView):
    """View for power management and battery monitoring."""
    
    def __init__(self, parent=None):
        """Initialize power view."""
        # Initialize UI components first
        self.power_service = None
        self.battery_widget = None
        self.profile_combo = None
        self.apply_profile_btn = None
        self.power_info_text = None
        self.thermal_info_text = None
        self.uptime_label = None

        # Call parent init (which will call init_ui)
        super().__init__("Power & Battery", parent)

        self._setup_service()
        self._connect_signals()
    
    def init_ui(self) -> None:
        """Initialize the power view UI."""
        # Create tab widget
        tab_widget = QTabWidget()
        
        # Battery tab
        battery_tab = self._create_battery_tab()
        tab_widget.addTab(battery_tab, "Battery")
        
        # Power profiles tab
        profiles_tab = self._create_profiles_tab()
        tab_widget.addTab(profiles_tab, "Power Profiles")
        
        # System info tab
        system_tab = self._create_system_tab()
        tab_widget.addTab(system_tab, "System Info")
        
        self.content_layout.addWidget(tab_widget)
        
        # Action buttons
        self._create_action_buttons()
    
    def _create_battery_tab(self) -> QWidget:
        """Create the battery monitoring tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Battery status section
        battery_group = QGroupBox("Battery Status")
        battery_layout = QHBoxLayout(battery_group)
        
        # Battery widget
        self.battery_widget = BatteryWidget()
        battery_layout.addWidget(self.battery_widget)
        
        # Battery details
        details_layout = QVBoxLayout()
        
        self.time_remaining_label = QLabel("Time Remaining: --")
        self.time_remaining_label.setFont(QFont("", 12))
        details_layout.addWidget(self.time_remaining_label)
        
        self.health_label = QLabel("Health: --")
        self.health_label.setFont(QFont("", 12))
        details_layout.addWidget(self.health_label)
        
        self.technology_label = QLabel("Technology: --")
        details_layout.addWidget(self.technology_label)
        
        self.manufacturer_label = QLabel("Manufacturer: --")
        details_layout.addWidget(self.manufacturer_label)
        
        self.cycle_count_label = QLabel("Cycle Count: --")
        details_layout.addWidget(self.cycle_count_label)
        
        details_layout.addStretch()
        battery_layout.addLayout(details_layout)
        
        layout.addWidget(battery_group)
        
        # AC Adapter section
        ac_group = QGroupBox("AC Adapter")
        ac_layout = QVBoxLayout(ac_group)
        
        self.ac_status_label = QLabel("Status: --")
        self.ac_status_label.setFont(QFont("", 12))
        ac_layout.addWidget(self.ac_status_label)
        
        layout.addWidget(ac_group)
        
        # Power consumption section
        consumption_group = QGroupBox("Power Consumption")
        consumption_layout = QVBoxLayout(consumption_group)
        
        self.consumption_label = QLabel("Estimated Consumption: --")
        self.consumption_label.setFont(QFont("", 12))
        consumption_layout.addWidget(self.consumption_label)
        
        # Simple consumption meter
        self.consumption_bar = QProgressBar()
        self.consumption_bar.setRange(0, 100)
        consumption_layout.addWidget(self.consumption_bar)
        
        layout.addWidget(consumption_group)
        
        layout.addStretch()
        return tab
    
    def _create_profiles_tab(self) -> QWidget:
        """Create the power profiles tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Power profile selection
        profile_group = QGroupBox("Power Profile")
        profile_layout = QVBoxLayout(profile_group)
        
        # Current profile info
        self.current_profile_label = QLabel("Current Profile: --")
        self.current_profile_label.setFont(QFont("", 12, QFont.Weight.Bold))
        profile_layout.addWidget(self.current_profile_label)
        
        # Profile selection
        selection_layout = QHBoxLayout()
        selection_layout.addWidget(QLabel("Select Profile:"))
        
        self.profile_combo = QComboBox()
        self.profile_combo.addItems(["power-saver", "balanced", "performance"])
        selection_layout.addWidget(self.profile_combo)
        
        self.apply_profile_btn = QPushButton("Apply")
        self.apply_profile_btn.clicked.connect(self._apply_power_profile)
        selection_layout.addWidget(self.apply_profile_btn)
        
        selection_layout.addStretch()
        profile_layout.addLayout(selection_layout)
        
        # Profile descriptions
        descriptions = QLabel("""
        Power Saver: Reduces performance to extend battery life
        Balanced: Balances performance and power consumption
        Performance: Maximum performance, higher power consumption
        """)
        descriptions.setStyleSheet("color: #666; font-size: 11px;")
        profile_layout.addWidget(descriptions)
        
        layout.addWidget(profile_group)
        
        # Thermal information
        thermal_group = QGroupBox("Thermal Status")
        thermal_layout = QVBoxLayout(thermal_group)
        
        self.thermal_info_text = QTextEdit()
        self.thermal_info_text.setMaximumHeight(150)
        self.thermal_info_text.setReadOnly(True)
        thermal_layout.addWidget(self.thermal_info_text)
        
        layout.addWidget(thermal_group)
        
        layout.addStretch()
        return tab
    
    def _create_system_tab(self) -> QWidget:
        """Create the system information tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # System uptime
        uptime_group = QGroupBox("System Information")
        uptime_layout = QVBoxLayout(uptime_group)
        
        self.uptime_label = QLabel("Uptime: --")
        self.uptime_label.setFont(QFont("", 12))
        uptime_layout.addWidget(self.uptime_label)
        
        self.boot_time_label = QLabel("Boot Time: --")
        uptime_layout.addWidget(self.boot_time_label)
        
        layout.addWidget(uptime_group)
        
        # Detailed power information
        power_group = QGroupBox("Detailed Power Information")
        power_layout = QVBoxLayout(power_group)
        
        self.power_info_text = QTextEdit()
        self.power_info_text.setReadOnly(True)
        power_layout.addWidget(self.power_info_text)
        
        layout.addWidget(power_group)
        
        return tab
    
    def _create_action_buttons(self) -> None:
        """Create action buttons."""
        buttons_layout = QHBoxLayout()
        
        # Refresh button
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self._refresh_data)
        buttons_layout.addWidget(refresh_btn)
        
        # Power settings button (placeholder)
        settings_btn = QPushButton("Power Settings")
        settings_btn.clicked.connect(self._open_power_settings)
        buttons_layout.addWidget(settings_btn)
        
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
        """Setup the power service."""
        self.power_service = service_manager.get_service("power")
        if not self.power_service:
            self.power_service = PowerService()
            service_manager.register_service("power", self.power_service)
        
        # Start service
        self.power_service.start()
    
    def _connect_signals(self) -> None:
        """Connect service signals."""
        if self.power_service:
            self.power_service.data_updated.connect(self.update_data)
            self.power_service.error_occurred.connect(self.show_error)
    
    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new power data.
        
        Args:
            data: Power data from service
        """
        if not data:
            return
        
        # Update battery information
        self._update_battery_info(data.get('battery', {}))
        
        # Update power profiles
        self._update_power_profiles(data.get('power_profiles', {}))
        
        # Update AC adapter info
        self._update_ac_adapter_info(data.get('ac_adapter', {}))
        
        # Update power consumption
        self._update_power_consumption(data.get('power_consumption', {}))
        
        # Update thermal information
        self._update_thermal_info(data.get('thermal_state', {}))
        
        # Update system information
        self._update_system_info(data.get('system_power', {}))
        
        # Update detailed power information
        self._update_detailed_info(data)
    
    def _update_battery_info(self, battery_data: Dict[str, Any]) -> None:
        """Update battery information display."""
        if not battery_data.get('present', False):
            if self.battery_widget:
                self.battery_widget.update_battery(0, False, "No battery detected")
            return
        
        percent = battery_data.get('percent', 0)
        is_charging = battery_data.get('power_plugged', False)
        status = battery_data.get('status', 'Unknown')
        
        # Update battery widget
        if self.battery_widget:
            self.battery_widget.update_battery(percent, is_charging, status)
        
        # Update time remaining
        if hasattr(self, 'time_remaining_label'):
            time_left = battery_data.get('time_left_formatted', 'Unknown')
            self.time_remaining_label.setText(f"Time Remaining: {time_left}")
        
        # Update health
        if hasattr(self, 'health_label'):
            health = battery_data.get('health', 'Unknown')
            wear = battery_data.get('wear_percent')
            health_text = f"Health: {health}"
            if wear is not None:
                health_text += f" (Wear: {wear:.1f}%)"
            self.health_label.setText(health_text)
        
        # Update technology and manufacturer
        if hasattr(self, 'technology_label'):
            technology = battery_data.get('technology', 'Unknown')
            self.technology_label.setText(f"Technology: {technology}")
        
        if hasattr(self, 'manufacturer_label'):
            manufacturer = battery_data.get('manufacturer', 'Unknown')
            self.manufacturer_label.setText(f"Manufacturer: {manufacturer}")
        
        if hasattr(self, 'cycle_count_label'):
            cycle_count = battery_data.get('cycle_count', 'Unknown')
            self.cycle_count_label.setText(f"Cycle Count: {cycle_count}")
    
    def _update_power_profiles(self, profiles_data: Dict[str, Any]) -> None:
        """Update power profiles information."""
        if not profiles_data.get('available', False):
            if hasattr(self, 'current_profile_label'):
                self.current_profile_label.setText("Current Profile: Not available")
            if self.apply_profile_btn:
                self.apply_profile_btn.setEnabled(False)
            return
        
        # Update current profile
        current = profiles_data.get('current', 'Unknown')
        if hasattr(self, 'current_profile_label'):
            self.current_profile_label.setText(f"Current Profile: {current}")
        
        # Update available profiles in combo box
        if self.profile_combo:
            self.profile_combo.clear()
            profiles = profiles_data.get('profiles', [])
            if profiles:
                self.profile_combo.addItems(profiles)
                # Select current profile
                if current in profiles:
                    self.profile_combo.setCurrentText(current)
    
    def _update_ac_adapter_info(self, ac_data: Dict[str, Any]) -> None:
        """Update AC adapter information."""
        if hasattr(self, 'ac_status_label'):
            adapters = ac_data.get('adapters', [])
            any_connected = ac_data.get('any_connected', False)
            
            if any_connected:
                self.ac_status_label.setText("Status: Connected")
                self.ac_status_label.setStyleSheet("color: #28a745; font-weight: bold;")
            else:
                self.ac_status_label.setText("Status: Not Connected")
                self.ac_status_label.setStyleSheet("color: #dc3545; font-weight: bold;")
    
    def _update_power_consumption(self, consumption_data: Dict[str, Any]) -> None:
        """Update power consumption information."""
        if hasattr(self, 'consumption_label'):
            estimated = consumption_data.get('estimated_consumption', 'Unknown')
            cpu_usage = consumption_data.get('cpu_usage', 0)
            
            self.consumption_label.setText(f"Estimated Consumption: {estimated}")
            
            # Update consumption bar based on CPU usage as proxy
            if self.consumption_bar:
                self.consumption_bar.setValue(int(cpu_usage))
                
                # Color code the bar
                if cpu_usage >= 75:
                    color = "#dc3545"  # Red
                elif cpu_usage >= 50:
                    color = "#fd7e14"  # Orange
                else:
                    color = "#28a745"  # Green
                
                self.consumption_bar.setStyleSheet(f"""
                    QProgressBar::chunk {{
                        background-color: {color};
                    }}
                """)
    
    def _update_thermal_info(self, thermal_data: Dict[str, Any]) -> None:
        """Update thermal information."""
        if self.thermal_info_text:
            max_temp = thermal_data.get('max_temp', 0)
            avg_temp = thermal_data.get('avg_temp', 0)
            thermal_state = thermal_data.get('thermal_state', 'Unknown')
            
            thermal_text = f"""
            Thermal State: {thermal_state}
            Maximum Temperature: {max_temp:.1f}°C
            Average Temperature: {avg_temp:.1f}°C
            
            Thermal states:
            • Normal: < 65°C
            • Warm: 65-75°C  
            • Hot: 75-85°C
            • Critical: > 85°C
            """
            
            self.thermal_info_text.setPlainText(thermal_text.strip())
    
    def _update_system_info(self, system_data: Dict[str, Any]) -> None:
        """Update system information."""
        if hasattr(self, 'uptime_label'):
            uptime = system_data.get('uptime_formatted', 'Unknown')
            self.uptime_label.setText(f"Uptime: {uptime}")
        
        if hasattr(self, 'boot_time_label'):
            boot_time = system_data.get('boot_time')
            if boot_time:
                import datetime
                boot_dt = datetime.datetime.fromtimestamp(boot_time)
                boot_str = boot_dt.strftime("%Y-%m-%d %H:%M:%S")
                self.boot_time_label.setText(f"Boot Time: {boot_str}")
    
    def _update_detailed_info(self, data: Dict[str, Any]) -> None:
        """Update detailed power information."""
        if self.power_info_text:
            info_text = "=== Power Information ===\n\n"
            
            # Battery details
            battery = data.get('battery', {})
            if battery.get('present'):
                info_text += "Battery:\n"
                for key, value in battery.items():
                    if key not in ['present']:
                        info_text += f"  {key}: {value}\n"
                info_text += "\n"
            
            # Power profiles
            profiles = data.get('power_profiles', {})
            if profiles.get('available'):
                info_text += "Power Profiles:\n"
                info_text += f"  Current: {profiles.get('current', 'Unknown')}\n"
                info_text += f"  Available: {', '.join(profiles.get('profiles', []))}\n\n"
            
            # AC Adapter
            ac = data.get('ac_adapter', {})
            if 'adapters' in ac:
                info_text += "AC Adapters:\n"
                for adapter in ac['adapters']:
                    status = "Online" if adapter['online'] else "Offline"
                    info_text += f"  {adapter['name']}: {status}\n"
                info_text += "\n"
            
            self.power_info_text.setPlainText(info_text)
    
    def _apply_power_profile(self) -> None:
        """Apply selected power profile."""
        if not self.power_service or not self.profile_combo:
            return
        
        selected_profile = self.profile_combo.currentText()
        if selected_profile:
            success = self.power_service.set_power_profile(selected_profile)
            if success:
                self.show_info(f"Power profile set to: {selected_profile}")
                # Refresh data to show updated profile
                self._refresh_data()
            else:
                self.show_error(f"Failed to set power profile to: {selected_profile}")
    
    def _open_power_settings(self) -> None:
        """Open system power settings."""
        import subprocess
        try:
            # Try to open GNOME power settings
            subprocess.Popen(['gnome-control-center', 'power'])
        except FileNotFoundError:
            try:
                # Try KDE power settings
                subprocess.Popen(['systemsettings5', 'powerdevilprofilesconfig'])
            except FileNotFoundError:
                self.show_info("Please open your system's power settings manually")
    
    def _refresh_data(self) -> None:
        """Refresh power data."""
        if self.power_service:
            self.power_service.refresh_now()
            self.show_info("Refreshing power data...")
    
    def _toggle_auto_refresh(self) -> None:
        """Toggle auto-refresh mode."""
        sender = self.sender()
        if sender.isChecked():
            sender.setText("Auto-refresh: ON")
            self.set_auto_refresh(True)
        else:
            sender.setText("Auto-refresh: OFF")
            self.set_auto_refresh(False)
