"""Network monitoring view."""

from typing import Dict, Any, List
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, 
                            QTableWidgetItem, QHeaderView, QPushButton, QLabel, 
                            QFrame, QComboBox, QProgressBar, QTabWidget)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QPainter, QPen
import time

from ui.views.base_view import BaseView
from services.base_service import service_manager
from services.network_service import NetworkService


class NetworkSpeedWidget(QWidget):
    """Widget for displaying network speed with a simple graph."""
    
    def __init__(self, parent=None):
        """Initialize network speed widget."""
        super().__init__(parent)
        self.setMinimumHeight(100)
        self.send_history = []
        self.recv_history = []
        self.max_points = 60
        
    def update_speeds(self, send_speed: float, recv_speed: float) -> None:
        """Update speed data.
        
        Args:
            send_speed: Send speed in bytes per second
            recv_speed: Receive speed in bytes per second
        """
        self.send_history.append(send_speed)
        self.recv_history.append(recv_speed)
        
        # Keep only recent data
        if len(self.send_history) > self.max_points:
            self.send_history.pop(0)
        if len(self.recv_history) > self.max_points:
            self.recv_history.pop(0)
        
        self.update()  # Trigger repaint
    
    def paintEvent(self, event):
        """Paint the speed graph."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Get widget dimensions
        width = self.width()
        height = self.height()
        
        if not self.send_history and not self.recv_history:
            painter.drawText(width // 2 - 50, height // 2, "No data available")
            return
        
        # Calculate max value for scaling
        all_values = self.send_history + self.recv_history
        max_value = max(all_values) if all_values else 1
        if max_value == 0:
            max_value = 1
        
        # Draw background
        painter.fillRect(0, 0, width, height, Qt.GlobalColor.white)
        
        # Draw grid lines
        painter.setPen(QPen(Qt.GlobalColor.lightGray, 1))
        for i in range(5):
            y = height * i / 4
            painter.drawLine(0, y, width, y)
        
        # Draw send speed (upload) in blue
        if len(self.send_history) > 1:
            painter.setPen(QPen(Qt.GlobalColor.blue, 2))
            for i in range(1, len(self.send_history)):
                x1 = width * (i - 1) / (self.max_points - 1)
                y1 = height - (height * self.send_history[i - 1] / max_value)
                x2 = width * i / (self.max_points - 1)
                y2 = height - (height * self.send_history[i] / max_value)
                painter.drawLine(x1, y1, x2, y2)
        
        # Draw receive speed (download) in green
        if len(self.recv_history) > 1:
            painter.setPen(QPen(Qt.GlobalColor.darkGreen, 2))
            for i in range(1, len(self.recv_history)):
                x1 = width * (i - 1) / (self.max_points - 1)
                y1 = height - (height * self.recv_history[i - 1] / max_value)
                x2 = width * i / (self.max_points - 1)
                y2 = height - (height * self.recv_history[i] / max_value)
                painter.drawLine(x1, y1, x2, y2)
        
        # Draw legend
        painter.setPen(QPen(Qt.GlobalColor.black, 1))
        painter.drawText(10, 20, f"Upload (Blue): {self._format_speed(self.send_history[-1] if self.send_history else 0)}")
        painter.drawText(10, 40, f"Download (Green): {self._format_speed(self.recv_history[-1] if self.recv_history else 0)}")
        painter.drawText(10, height - 10, f"Max: {self._format_speed(max_value)}")
    
    def _format_speed(self, speed_bps: float) -> str:
        """Format speed for display.
        
        Args:
            speed_bps: Speed in bytes per second
            
        Returns:
            Formatted speed string
        """
        if speed_bps >= 1024**3:
            return f"{speed_bps / (1024**3):.1f} GB/s"
        elif speed_bps >= 1024**2:
            return f"{speed_bps / (1024**2):.1f} MB/s"
        elif speed_bps >= 1024:
            return f"{speed_bps / 1024:.1f} KB/s"
        else:
            return f"{speed_bps:.0f} B/s"


class NetworkView(BaseView):
    """View for monitoring network interfaces and traffic."""
    
    def __init__(self, parent=None):
        """Initialize network view."""
        # Initialize UI components first
        self.network_service = None
        self.interface_combo = None
        self.interfaces_table = None
        self.speed_widget = None
        self.summary_frame = None
        self.total_sent_label = None
        self.total_recv_label = None
        self.current_speed_label = None
        self.connections_label = None
        self.current_interface = None

        # Call parent init (which will call init_ui)
        super().__init__("Network Monitor", parent)

        self._setup_service()
        self._connect_signals()
    
    def init_ui(self) -> None:
        """Initialize the network view UI."""
        # Create tab widget for different views
        tab_widget = QTabWidget()
        
        # Interface overview tab
        overview_tab = self._create_overview_tab()
        tab_widget.addTab(overview_tab, "Interface Overview")
        
        # Speed monitoring tab
        speed_tab = self._create_speed_tab()
        tab_widget.addTab(speed_tab, "Speed Monitor")
        
        # Connections tab
        connections_tab = self._create_connections_tab()
        tab_widget.addTab(connections_tab, "Connections")
        
        self.content_layout.addWidget(tab_widget)
        
        # Action buttons
        self._create_action_buttons()
    
    def _create_overview_tab(self) -> QWidget:
        """Create the interface overview tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Summary section
        self._create_summary_section(layout)
        
        # Interface table
        self._create_interfaces_table(layout)
        
        return tab
    
    def _create_speed_tab(self) -> QWidget:
        """Create the speed monitoring tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Interface selector
        selector_layout = QHBoxLayout()
        selector_layout.addWidget(QLabel("Monitor Interface:"))
        
        self.interface_combo = QComboBox()
        self.interface_combo.currentTextChanged.connect(self._on_interface_changed)
        selector_layout.addWidget(self.interface_combo)
        
        selector_layout.addStretch()
        layout.addLayout(selector_layout)
        
        # Speed graph
        graph_frame = QFrame()
        graph_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        graph_layout = QVBoxLayout(graph_frame)
        
        graph_title = QLabel("Real-time Network Speed")
        graph_title.setFont(QFont("", 12, QFont.Weight.Bold))
        graph_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        graph_layout.addWidget(graph_title)
        
        self.speed_widget = NetworkSpeedWidget()
        graph_layout.addWidget(self.speed_widget)
        
        # Current speed display
        self.current_speed_label = QLabel("Upload: 0 B/s | Download: 0 B/s")
        self.current_speed_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.current_speed_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #0057D8;")
        graph_layout.addWidget(self.current_speed_label)
        
        layout.addWidget(graph_frame)
        
        return tab
    
    def _create_connections_tab(self) -> QWidget:
        """Create the connections monitoring tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Connections summary
        conn_frame = QFrame()
        conn_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        conn_layout = QVBoxLayout(conn_frame)
        
        conn_title = QLabel("Network Connections")
        conn_title.setFont(QFont("", 12, QFont.Weight.Bold))
        conn_layout.addWidget(conn_title)
        
        self.connections_label = QLabel("Loading connection information...")
        conn_layout.addWidget(self.connections_label)
        
        layout.addWidget(conn_frame)
        layout.addStretch()
        
        return tab
    
    def _create_summary_section(self, layout: QVBoxLayout) -> None:
        """Create the network summary section."""
        self.summary_frame = QFrame()
        self.summary_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        self.summary_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        
        summary_layout = QHBoxLayout(self.summary_frame)
        
        # Total sent
        sent_widget = QWidget()
        sent_layout = QVBoxLayout(sent_widget)
        sent_layout.setContentsMargins(0, 0, 0, 0)
        
        sent_title = QLabel("Total Sent")
        sent_title.setFont(QFont("", 10, QFont.Weight.Bold))
        sent_layout.addWidget(sent_title)
        
        self.total_sent_label = QLabel("--")
        self.total_sent_label.setFont(QFont("", 16, QFont.Weight.Bold))
        self.total_sent_label.setStyleSheet("color: #0057D8;")
        sent_layout.addWidget(self.total_sent_label)
        
        summary_layout.addWidget(sent_widget)
        
        # Total received
        recv_widget = QWidget()
        recv_layout = QVBoxLayout(recv_widget)
        recv_layout.setContentsMargins(0, 0, 0, 0)
        
        recv_title = QLabel("Total Received")
        recv_title.setFont(QFont("", 10, QFont.Weight.Bold))
        recv_layout.addWidget(recv_title)
        
        self.total_recv_label = QLabel("--")
        self.total_recv_label.setFont(QFont("", 16, QFont.Weight.Bold))
        self.total_recv_label.setStyleSheet("color: #20C997;")
        recv_layout.addWidget(self.total_recv_label)
        
        summary_layout.addWidget(recv_widget)
        
        summary_layout.addStretch()
        
        layout.addWidget(self.summary_frame)
    
    def _create_interfaces_table(self, layout: QVBoxLayout) -> None:
        """Create the network interfaces table."""
        # Table title
        table_title = QLabel("Network Interfaces")
        table_font = QFont()
        table_font.setPointSize(14)
        table_font.setBold(True)
        table_title.setFont(table_font)
        layout.addWidget(table_title)
        
        # Create table
        self.interfaces_table = QTableWidget()
        self.interfaces_table.setColumnCount(8)
        self.interfaces_table.setHorizontalHeaderLabels([
            "Interface", "Status", "Speed", "Sent", "Received", "Upload Rate", "Download Rate", "Errors"
        ])
        
        # Configure table
        header = self.interfaces_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)  # Interface
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)  # Status
        
        self.interfaces_table.setAlternatingRowColors(True)
        self.interfaces_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.interfaces_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        layout.addWidget(self.interfaces_table)
    
    def _create_action_buttons(self) -> None:
        """Create action buttons."""
        buttons_layout = QHBoxLayout()
        
        # Refresh button
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self._refresh_data)
        buttons_layout.addWidget(refresh_btn)
        
        # Reset history button
        reset_btn = QPushButton("Reset History")
        reset_btn.clicked.connect(self._reset_history)
        buttons_layout.addWidget(reset_btn)
        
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
        """Setup the network service."""
        self.network_service = service_manager.get_service("network")
        if not self.network_service:
            self.network_service = NetworkService()
            service_manager.register_service("network", self.network_service)
        
        # Start service
        self.network_service.start()
    
    def _connect_signals(self) -> None:
        """Connect service signals."""
        if self.network_service:
            self.network_service.data_updated.connect(self.update_data)
            self.network_service.error_occurred.connect(self.show_error)
    
    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new network data.
        
        Args:
            data: Network data from service
        """
        if not data:
            return
        
        # Update summary
        self._update_summary(data.get('total_stats', {}))
        
        # Update interfaces table
        self._update_interfaces_table(data.get('interfaces', {}))
        
        # Update interface combo
        self._update_interface_combo(data.get('interfaces', {}))
        
        # Update speed graph
        self._update_speed_graph(data.get('interfaces', {}))
        
        # Update connections info
        if self.network_service:
            conn_info = self.network_service.get_connection_info()
            self._update_connections_info(conn_info)
    
    def _update_summary(self, total_stats: Dict[str, Any]) -> None:
        """Update the summary section."""
        if not self.total_sent_label or not self.total_recv_label:
            return
        
        sent_mb = total_stats.get('total_sent_mb', 0)
        recv_mb = total_stats.get('total_recv_mb', 0)
        
        self.total_sent_label.setText(f"{sent_mb:.1f} MB")
        self.total_recv_label.setText(f"{recv_mb:.1f} MB")
    
    def _update_interfaces_table(self, interfaces: Dict[str, Any]) -> None:
        """Update the interfaces table."""
        if not self.interfaces_table:
            return
        
        self.interfaces_table.setRowCount(len(interfaces))
        
        for row, (name, interface) in enumerate(interfaces.items()):
            try:
                # Interface name
                self.interfaces_table.setItem(row, 0, QTableWidgetItem(name))
                
                # Status (from interface stats if available)
                status = "Up" if interface.get('isup', True) else "Down"
                self.interfaces_table.setItem(row, 1, QTableWidgetItem(status))
                
                # Speed
                speed = interface.get('speed', 0)
                speed_text = f"{speed} Mbps" if speed > 0 else "Unknown"
                self.interfaces_table.setItem(row, 2, QTableWidgetItem(speed_text))
                
                # Sent
                sent_mb = interface.get('bytes_sent_mb', 0)
                self.interfaces_table.setItem(row, 3, QTableWidgetItem(f"{sent_mb:.1f} MB"))
                
                # Received
                recv_mb = interface.get('bytes_recv_mb', 0)
                self.interfaces_table.setItem(row, 4, QTableWidgetItem(f"{recv_mb:.1f} MB"))
                
                # Upload rate
                upload_kbps = interface.get('send_speed_kbps', 0)
                self.interfaces_table.setItem(row, 5, QTableWidgetItem(f"{upload_kbps:.1f} KB/s"))
                
                # Download rate
                download_kbps = interface.get('recv_speed_kbps', 0)
                self.interfaces_table.setItem(row, 6, QTableWidgetItem(f"{download_kbps:.1f} KB/s"))
                
                # Errors
                errors = interface.get('errin', 0) + interface.get('errout', 0)
                self.interfaces_table.setItem(row, 7, QTableWidgetItem(str(errors)))
                
            except Exception as e:
                self.logger.error(f"Error updating interface row {row}: {e}")
    
    def _update_interface_combo(self, interfaces: Dict[str, Any]) -> None:
        """Update the interface selection combo box."""
        if not self.interface_combo:
            return
        
        current_text = self.interface_combo.currentText()
        self.interface_combo.clear()
        
        interface_names = list(interfaces.keys())
        self.interface_combo.addItems(interface_names)
        
        # Restore selection or select first interface
        if current_text in interface_names:
            self.interface_combo.setCurrentText(current_text)
        elif interface_names:
            self.interface_combo.setCurrentText(interface_names[0])
    
    def _update_speed_graph(self, interfaces: Dict[str, Any]) -> None:
        """Update the speed graph."""
        if not self.speed_widget or not self.current_interface:
            return
        
        if self.current_interface in interfaces:
            interface = interfaces[self.current_interface]
            send_speed = interface.get('send_speed_bps', 0)
            recv_speed = interface.get('recv_speed_bps', 0)
            
            self.speed_widget.update_speeds(send_speed, recv_speed)
            
            # Update current speed label
            if self.current_speed_label:
                send_text = self._format_speed(send_speed)
                recv_text = self._format_speed(recv_speed)
                self.current_speed_label.setText(f"Upload: {send_text} | Download: {recv_text}")
    
    def _update_connections_info(self, conn_info: Dict[str, Any]) -> None:
        """Update connections information."""
        if not self.connections_label:
            return
        
        total = conn_info.get('total_connections', 0)
        established = conn_info.get('established', 0)
        listen = conn_info.get('listen', 0)
        
        info_text = f"""
        Total Connections: {total}
        Established: {established}
        Listening: {listen}
        Time Wait: {conn_info.get('time_wait', 0)}
        Close Wait: {conn_info.get('close_wait', 0)}
        
        By Protocol:
        TCP: {conn_info.get('by_protocol', {}).get('TCP', 0)}
        UDP: {conn_info.get('by_protocol', {}).get('UDP', 0)}
        """
        
        self.connections_label.setText(info_text.strip())
    
    def _format_speed(self, speed_bps: float) -> str:
        """Format speed for display."""
        if speed_bps >= 1024**3:
            return f"{speed_bps / (1024**3):.1f} GB/s"
        elif speed_bps >= 1024**2:
            return f"{speed_bps / (1024**2):.1f} MB/s"
        elif speed_bps >= 1024:
            return f"{speed_bps / 1024:.1f} KB/s"
        else:
            return f"{speed_bps:.0f} B/s"
    
    def _on_interface_changed(self, interface_name: str) -> None:
        """Handle interface selection change."""
        self.current_interface = interface_name
        if self.speed_widget:
            # Clear history when switching interfaces
            self.speed_widget.send_history.clear()
            self.speed_widget.recv_history.clear()
    
    def _refresh_data(self) -> None:
        """Refresh network data."""
        if self.network_service:
            self.network_service.refresh_now()
            self.show_info("Refreshing network data...")
    
    def _reset_history(self) -> None:
        """Reset network history."""
        if self.network_service:
            self.network_service.reset_interface_history()
        if self.speed_widget:
            self.speed_widget.send_history.clear()
            self.speed_widget.recv_history.clear()
        self.show_info("Network history reset")
    
    def _toggle_auto_refresh(self) -> None:
        """Toggle auto-refresh mode."""
        sender = self.sender()
        if sender.isChecked():
            sender.setText("Auto-refresh: ON")
            self.set_auto_refresh(True)
        else:
            sender.setText("Auto-refresh: OFF")
            self.set_auto_refresh(False)
