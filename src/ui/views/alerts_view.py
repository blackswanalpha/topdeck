"""Alerts management view for TopDeck."""

from typing import Dict, Any, List, Optional
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QComboBox, QLineEdit, QTextEdit, QCheckBox, QGroupBox,
    QSplitter, QHeaderView, QMessageBox, QDialog, QDialogButtonBox, QFormLayout,
    QSpinBox, QFrame, QScrollArea, QTreeWidget, QTreeWidgetItem, QProgressBar
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QPixmap

from ui.views.base_view import BaseView
from services.base_service import service_manager
from services.alerts_service import AlertsService
from core.alerts_framework import AlertSeverity, AlertState, ConditionOperator, NotificationChannel


class AlertsOverviewWidget(QWidget):
    """Widget for displaying alerts overview and statistics."""
    
    def __init__(self, parent=None):
        """Initialize alerts overview widget."""
        super().__init__(parent)
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Setup overview UI."""
        layout = QVBoxLayout(self)
        
        # Statistics section
        stats_group = QGroupBox("Alert Statistics")
        stats_layout = QHBoxLayout(stats_group)
        
        # Create stat cards
        self.total_rules_label = self._create_stat_card("Total Rules", "0", "#2196F3")
        self.active_rules_label = self._create_stat_card("Active Rules", "0", "#4CAF50")
        self.active_alerts_label = self._create_stat_card("Active Alerts", "0", "#FF9800")
        self.today_alerts_label = self._create_stat_card("Today's Alerts", "0", "#9C27B0")
        
        stats_layout.addWidget(self.total_rules_label)
        stats_layout.addWidget(self.active_rules_label)
        stats_layout.addWidget(self.active_alerts_label)
        stats_layout.addWidget(self.today_alerts_label)
        
        layout.addWidget(stats_group)
        
        # Severity breakdown
        severity_group = QGroupBox("Alerts by Severity")
        severity_layout = QVBoxLayout(severity_group)
        
        self.severity_bars = {}
        severities = [
            ("Critical", "critical", "#F44336"),
            ("Error", "error", "#F44336"),
            ("Warning", "warning", "#FF9800"),
            ("Info", "info", "#2196F3")
        ]
        
        for name, key, color in severities:
            bar_layout = QHBoxLayout()
            
            label = QLabel(name)
            label.setMinimumWidth(80)
            bar_layout.addWidget(label)
            
            progress_bar = QProgressBar()
            progress_bar.setRange(0, 100)
            progress_bar.setValue(0)
            progress_bar.setStyleSheet(f"""
                QProgressBar::chunk {{
                    background-color: {color};
                }}
            """)
            bar_layout.addWidget(progress_bar)
            
            count_label = QLabel("0")
            count_label.setMinimumWidth(30)
            bar_layout.addWidget(count_label)
            
            self.severity_bars[key] = (progress_bar, count_label)
            severity_layout.addLayout(bar_layout)
        
        layout.addWidget(severity_group)
        
        # Notification handlers status
        handlers_group = QGroupBox("Notification Handlers")
        handlers_layout = QVBoxLayout(handlers_group)
        
        self.handlers_list = QTreeWidget()
        self.handlers_list.setHeaderLabels(["Handler", "Status", "Enabled"])
        self.handlers_list.setMaximumHeight(150)
        handlers_layout.addWidget(self.handlers_list)
        
        layout.addWidget(handlers_group)
        
        layout.addStretch()
    
    def _create_stat_card(self, title: str, value: str, color: str) -> QFrame:
        """Create a statistics card widget.
        
        Args:
            title: Card title
            value: Card value
            color: Card color
            
        Returns:
            Stat card widget
        """
        card = QFrame()
        card.setFrameStyle(QFrame.Shape.StyledPanel)
        card.setStyleSheet(f"""
            QFrame {{
                border: 2px solid {color};
                border-radius: 8px;
                background-color: rgba({color[1:3]}, {color[3:5]}, {color[5:7]}, 0.1);
            }}
        """)
        
        layout = QVBoxLayout(card)
        
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setFont(QFont("", 10))
        layout.addWidget(title_label)
        
        value_label = QLabel(value)
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        value_label.setFont(QFont("", 16, QFont.Weight.Bold))
        value_label.setStyleSheet(f"color: {color};")
        layout.addWidget(value_label)
        
        # Store value label for updates
        card.value_label = value_label
        
        return card
    
    def update_statistics(self, stats: Dict[str, Any]) -> None:
        """Update statistics display.
        
        Args:
            stats: Statistics data
        """
        # Update stat cards
        self.total_rules_label.value_label.setText(str(stats.get('total_rules', 0)))
        self.active_rules_label.value_label.setText(str(stats.get('active_rules', 0)))
        self.active_alerts_label.value_label.setText(str(stats.get('active_alerts', 0)))
        self.today_alerts_label.value_label.setText(str(stats.get('total_alerts_today', 0)))
        
        # Update severity bars
        severity_counts = stats.get('alerts_by_severity', {})
        total_alerts = sum(severity_counts.values())
        
        for severity, (progress_bar, count_label) in self.severity_bars.items():
            count = severity_counts.get(severity, 0)
            count_label.setText(str(count))
            
            if total_alerts > 0:
                percentage = int((count / total_alerts) * 100)
                progress_bar.setValue(percentage)
            else:
                progress_bar.setValue(0)
    
    def update_handlers_status(self, handlers: Dict[str, Any]) -> None:
        """Update notification handlers status.
        
        Args:
            handlers: Handlers status data
        """
        self.handlers_list.clear()
        
        for handler_name, status in handlers.items():
            item = QTreeWidgetItem([
                handler_name.title(),
                "Available" if status.get('available', False) else "Unavailable",
                "Yes" if status.get('enabled', False) else "No"
            ])
            
            # Color code status
            if status.get('enabled', False) and status.get('available', False):
                item.setForeground(1, Qt.GlobalColor.darkGreen)
            else:
                item.setForeground(1, Qt.GlobalColor.red)
            
            self.handlers_list.addTopLevelItem(item)


class ActiveAlertsWidget(QWidget):
    """Widget for displaying and managing active alerts."""
    
    # Signals
    acknowledge_alert = pyqtSignal(str)  # alert_id
    resolve_alert = pyqtSignal(str, str)  # alert_id, message
    suppress_alert = pyqtSignal(str, int)  # alert_id, duration_minutes
    
    def __init__(self, parent=None):
        """Initialize active alerts widget."""
        super().__init__(parent)
        self._setup_ui()
        self.current_alerts = {}
    
    def _setup_ui(self) -> None:
        """Setup active alerts UI."""
        layout = QVBoxLayout(self)
        
        # Header with filters
        header_layout = QHBoxLayout()
        
        header_layout.addWidget(QLabel("Active Alerts"))
        header_layout.addStretch()
        
        # Severity filter
        header_layout.addWidget(QLabel("Severity:"))
        self.severity_filter = QComboBox()
        self.severity_filter.addItems(["All", "Critical", "Error", "Warning", "Info"])
        self.severity_filter.currentTextChanged.connect(self._on_filter_changed)
        header_layout.addWidget(self.severity_filter)
        
        layout.addLayout(header_layout)
        
        # Alerts table
        self.alerts_table = QTableWidget()
        self.alerts_table.setColumnCount(6)
        self.alerts_table.setHorizontalHeaderLabels([
            "Severity", "Rule", "Message", "Triggered", "State", "Actions"
        ])
        
        # Configure table
        header = self.alerts_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        
        self.alerts_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.alerts_table.setAlternatingRowColors(True)
        
        layout.addWidget(self.alerts_table)
    
    def update_alerts(self, alerts_by_severity: Dict[str, List[Dict[str, Any]]]) -> None:
        """Update alerts display.
        
        Args:
            alerts_by_severity: Alerts organized by severity
        """
        # Clear existing alerts
        self.alerts_table.setRowCount(0)
        self.current_alerts.clear()
        
        # Get current filter
        severity_filter = self.severity_filter.currentText().lower()
        
        # Collect all alerts
        all_alerts = []
        for severity, alerts in alerts_by_severity.items():
            if severity_filter != "all" and severity != severity_filter:
                continue
            
            for alert in alerts:
                all_alerts.append(alert)
                self.current_alerts[alert['id']] = alert
        
        # Sort by triggered time (newest first)
        all_alerts.sort(key=lambda x: x['triggered_at'], reverse=True)
        
        # Add alerts to table
        self.alerts_table.setRowCount(len(all_alerts))
        
        for row, alert in enumerate(all_alerts):
            self._add_alert_row(row, alert)
    
    def _add_alert_row(self, row: int, alert: Dict[str, Any]) -> None:
        """Add alert row to table.
        
        Args:
            row: Row index
            alert: Alert data
        """
        # Severity
        severity_item = QTableWidgetItem(alert['severity'].upper())
        severity_colors = {
            'critical': Qt.GlobalColor.red,
            'error': Qt.GlobalColor.red,
            'warning': Qt.GlobalColor.darkYellow,
            'info': Qt.GlobalColor.blue
        }
        color = severity_colors.get(alert['severity'], Qt.GlobalColor.black)
        severity_item.setForeground(color)
        severity_item.setFont(QFont("", 9, QFont.Weight.Bold))
        self.alerts_table.setItem(row, 0, severity_item)
        
        # Rule name
        rule_item = QTableWidgetItem(alert['rule_name'])
        self.alerts_table.setItem(row, 1, rule_item)
        
        # Message
        message_item = QTableWidgetItem(alert['message'])
        self.alerts_table.setItem(row, 2, message_item)
        
        # Triggered time
        triggered_time = alert['triggered_at'][:19].replace('T', ' ')
        time_item = QTableWidgetItem(triggered_time)
        self.alerts_table.setItem(row, 3, time_item)
        
        # State
        state_item = QTableWidgetItem(alert['state'].title())
        if alert['state'] == 'acknowledged':
            state_item.setForeground(Qt.GlobalColor.darkGreen)
        elif alert['state'] == 'suppressed':
            state_item.setForeground(Qt.GlobalColor.gray)
        self.alerts_table.setItem(row, 4, state_item)
        
        # Actions
        actions_widget = self._create_actions_widget(alert['id'], alert['state'])
        self.alerts_table.setCellWidget(row, 5, actions_widget)
    
    def _create_actions_widget(self, alert_id: str, state: str) -> QWidget:
        """Create actions widget for alert row.
        
        Args:
            alert_id: Alert ID
            state: Alert state
            
        Returns:
            Actions widget
        """
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(2, 2, 2, 2)
        
        if state == 'active':
            # Acknowledge button
            ack_btn = QPushButton("Ack")
            ack_btn.setMaximumSize(40, 25)
            ack_btn.clicked.connect(lambda: self.acknowledge_alert.emit(alert_id))
            layout.addWidget(ack_btn)
            
            # Suppress button
            suppress_btn = QPushButton("Suppress")
            suppress_btn.setMaximumSize(60, 25)
            suppress_btn.clicked.connect(lambda: self._suppress_alert_dialog(alert_id))
            layout.addWidget(suppress_btn)
        
        # Resolve button
        resolve_btn = QPushButton("Resolve")
        resolve_btn.setMaximumSize(60, 25)
        resolve_btn.clicked.connect(lambda: self._resolve_alert_dialog(alert_id))
        layout.addWidget(resolve_btn)
        
        layout.addStretch()
        return widget
    
    def _suppress_alert_dialog(self, alert_id: str) -> None:
        """Show suppress alert dialog.
        
        Args:
            alert_id: Alert ID to suppress
        """
        dialog = QDialog(self)
        dialog.setWindowTitle("Suppress Alert")
        dialog.setModal(True)
        
        layout = QVBoxLayout(dialog)
        
        layout.addWidget(QLabel("Suppress alert for:"))
        
        duration_layout = QHBoxLayout()
        duration_spin = QSpinBox()
        duration_spin.setRange(1, 1440)  # 1 minute to 24 hours
        duration_spin.setValue(60)  # Default 1 hour
        duration_layout.addWidget(duration_spin)
        duration_layout.addWidget(QLabel("minutes"))
        layout.addLayout(duration_layout)
        
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.suppress_alert.emit(alert_id, duration_spin.value())
    
    def _resolve_alert_dialog(self, alert_id: str) -> None:
        """Show resolve alert dialog.
        
        Args:
            alert_id: Alert ID to resolve
        """
        dialog = QDialog(self)
        dialog.setWindowTitle("Resolve Alert")
        dialog.setModal(True)
        
        layout = QVBoxLayout(dialog)
        
        layout.addWidget(QLabel("Resolution message (optional):"))
        
        message_edit = QTextEdit()
        message_edit.setMaximumHeight(100)
        layout.addWidget(message_edit)
        
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            message = message_edit.toPlainText().strip()
            self.resolve_alert.emit(alert_id, message)
    
    def _on_filter_changed(self, filter_text: str) -> None:
        """Handle filter change."""
        # This will be handled by parent view refreshing data
        pass


class AlertRulesWidget(QWidget):
    """Widget for managing alert rules."""

    # Signals
    create_rule = pyqtSignal()
    edit_rule = pyqtSignal(str)  # rule_id
    delete_rule = pyqtSignal(str)  # rule_id
    test_rule = pyqtSignal(str)  # rule_id
    toggle_rule = pyqtSignal(str, bool)  # rule_id, enabled

    def __init__(self, parent=None):
        """Initialize alert rules widget."""
        super().__init__(parent)
        self._setup_ui()
        self.current_rules = {}

    def _setup_ui(self) -> None:
        """Setup alert rules UI."""
        layout = QVBoxLayout(self)

        # Header with controls
        header_layout = QHBoxLayout()

        header_layout.addWidget(QLabel("Alert Rules"))
        header_layout.addStretch()

        # Create rule button
        create_btn = QPushButton("➕ Create Rule")
        create_btn.clicked.connect(self.create_rule.emit)
        header_layout.addWidget(create_btn)

        layout.addLayout(header_layout)

        # Rules table
        self.rules_table = QTableWidget()
        self.rules_table.setColumnCount(6)
        self.rules_table.setHorizontalHeaderLabels([
            "Name", "Severity", "Conditions", "Enabled", "Last Updated", "Actions"
        ])

        # Configure table
        header = self.rules_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)

        self.rules_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.rules_table.setAlternatingRowColors(True)

        layout.addWidget(self.rules_table)

    def update_rules(self, rules: List[Dict[str, Any]]) -> None:
        """Update rules display.

        Args:
            rules: List of alert rules
        """
        self.rules_table.setRowCount(len(rules))
        self.current_rules.clear()

        for row, rule in enumerate(rules):
            self.current_rules[rule['id']] = rule
            self._add_rule_row(row, rule)

    def _add_rule_row(self, row: int, rule: Dict[str, Any]) -> None:
        """Add rule row to table.

        Args:
            row: Row index
            rule: Rule data
        """
        # Name
        name_item = QTableWidgetItem(rule['name'])
        self.rules_table.setItem(row, 0, name_item)

        # Severity
        severity_item = QTableWidgetItem(rule['severity'].upper())
        severity_colors = {
            'critical': Qt.GlobalColor.red,
            'error': Qt.GlobalColor.red,
            'warning': Qt.GlobalColor.darkYellow,
            'info': Qt.GlobalColor.blue
        }
        color = severity_colors.get(rule['severity'], Qt.GlobalColor.black)
        severity_item.setForeground(color)
        severity_item.setFont(QFont("", 9, QFont.Weight.Bold))
        self.rules_table.setItem(row, 1, severity_item)

        # Conditions
        conditions_text = f"{len(rule['conditions'])} condition(s)"
        conditions_item = QTableWidgetItem(conditions_text)
        self.rules_table.setItem(row, 2, conditions_item)

        # Enabled
        enabled_item = QTableWidgetItem("Yes" if rule['enabled'] else "No")
        enabled_item.setForeground(Qt.GlobalColor.darkGreen if rule['enabled'] else Qt.GlobalColor.red)
        self.rules_table.setItem(row, 3, enabled_item)

        # Last updated
        updated_time = rule['updated_at'][:19].replace('T', ' ') if rule['updated_at'] else 'Never'
        updated_item = QTableWidgetItem(updated_time)
        self.rules_table.setItem(row, 4, updated_item)

        # Actions
        actions_widget = self._create_rule_actions_widget(rule['id'], rule['enabled'])
        self.rules_table.setCellWidget(row, 5, actions_widget)

    def _create_rule_actions_widget(self, rule_id: str, enabled: bool) -> QWidget:
        """Create actions widget for rule row.

        Args:
            rule_id: Rule ID
            enabled: Whether rule is enabled

        Returns:
            Actions widget
        """
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(2, 2, 2, 2)

        # Edit button
        edit_btn = QPushButton("Edit")
        edit_btn.setMaximumSize(40, 25)
        edit_btn.clicked.connect(lambda: self.edit_rule.emit(rule_id))
        layout.addWidget(edit_btn)

        # Test button
        test_btn = QPushButton("Test")
        test_btn.setMaximumSize(40, 25)
        test_btn.clicked.connect(lambda: self.test_rule.emit(rule_id))
        layout.addWidget(test_btn)

        # Enable/Disable button
        toggle_btn = QPushButton("Disable" if enabled else "Enable")
        toggle_btn.setMaximumSize(60, 25)
        toggle_btn.clicked.connect(lambda: self.toggle_rule.emit(rule_id, not enabled))
        layout.addWidget(toggle_btn)

        # Delete button
        delete_btn = QPushButton("Delete")
        delete_btn.setMaximumSize(50, 25)
        delete_btn.setStyleSheet("QPushButton { color: red; }")
        delete_btn.clicked.connect(lambda: self._confirm_delete_rule(rule_id))
        layout.addWidget(delete_btn)

        layout.addStretch()
        return widget

    def _confirm_delete_rule(self, rule_id: str) -> None:
        """Confirm rule deletion.

        Args:
            rule_id: Rule ID to delete
        """
        rule = self.current_rules.get(rule_id)
        if not rule:
            return

        reply = QMessageBox.question(
            self,
            "Delete Alert Rule",
            f"Are you sure you want to delete the rule '{rule['name']}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            self.delete_rule.emit(rule_id)


class AlertsView(BaseView):
    """Alerts management view for TopDeck."""

    def __init__(self, parent=None):
        """Initialize alerts view."""
        # Initialize components
        self.alerts_service = None
        self.overview_widget = None
        self.active_alerts_widget = None
        self.rules_widget = None
        self.current_data = {}

        # Call parent init
        super().__init__("Alerts & Notifications", parent)

        self._setup_service()
        self._connect_signals()

    def init_ui(self) -> None:
        """Initialize the alerts management UI."""
        # Create main tab widget
        tab_widget = QTabWidget()

        # Overview tab
        self.overview_widget = AlertsOverviewWidget()
        tab_widget.addTab(self.overview_widget, "Overview")

        # Active alerts tab
        self.active_alerts_widget = ActiveAlertsWidget()
        tab_widget.addTab(self.active_alerts_widget, "Active Alerts")

        # Alert rules tab
        self.rules_widget = AlertRulesWidget()
        tab_widget.addTab(self.rules_widget, "Alert Rules")

        self.content_layout.addWidget(tab_widget)

        # Toolbar
        self._create_toolbar()

    def _create_toolbar(self) -> None:
        """Create toolbar with alert management actions."""
        toolbar_layout = QHBoxLayout()

        # Test notifications button
        test_btn = QPushButton("🔔 Test Notifications")
        test_btn.clicked.connect(self._test_notifications)
        toolbar_layout.addWidget(test_btn)

        # Clear all alerts button
        clear_btn = QPushButton("🗑️ Clear Resolved")
        clear_btn.clicked.connect(self._clear_resolved_alerts)
        toolbar_layout.addWidget(clear_btn)

        toolbar_layout.addStretch()

        # Auto-refresh toggle
        self.auto_refresh_check = QCheckBox("Auto-refresh")
        self.auto_refresh_check.setChecked(True)
        toolbar_layout.addWidget(self.auto_refresh_check)

        # Refresh button
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self._refresh_alerts)
        toolbar_layout.addWidget(refresh_btn)

        # Add to main layout
        toolbar_widget = QWidget()
        toolbar_widget.setLayout(toolbar_layout)
        self.content_layout.insertWidget(0, toolbar_widget)

    def _setup_service(self) -> None:
        """Setup the alerts service."""
        self.alerts_service = service_manager.get_service("alerts")
        if not self.alerts_service:
            self.alerts_service = AlertsService()
            service_manager.register_service("alerts", self.alerts_service)

        # Start service
        self.alerts_service.start()

    def _connect_signals(self) -> None:
        """Connect service and widget signals."""
        if self.alerts_service:
            self.alerts_service.data_updated.connect(self.update_data)
            self.alerts_service.error_occurred.connect(self.show_error)

        # Connect widget signals
        if self.active_alerts_widget:
            self.active_alerts_widget.acknowledge_alert.connect(self._acknowledge_alert)
            self.active_alerts_widget.resolve_alert.connect(self._resolve_alert)
            self.active_alerts_widget.suppress_alert.connect(self._suppress_alert)

        if self.rules_widget:
            self.rules_widget.create_rule.connect(self._create_rule)
            self.rules_widget.edit_rule.connect(self._edit_rule)
            self.rules_widget.delete_rule.connect(self._delete_rule)
            self.rules_widget.test_rule.connect(self._test_rule)
            self.rules_widget.toggle_rule.connect(self._toggle_rule)

    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new alerts data."""
        if not data:
            return

        self.current_data = data

        # Update overview
        if self.overview_widget:
            self.overview_widget.update_statistics(data.get('statistics', {}))
            self.overview_widget.update_handlers_status(data.get('notification_handlers', {}))

        # Update active alerts
        if self.active_alerts_widget:
            self.active_alerts_widget.update_alerts(data.get('active_alerts', {}))

        # Update rules
        if self.rules_widget:
            self.rules_widget.update_rules(data.get('alert_rules', []))

    def _acknowledge_alert(self, alert_id: str) -> None:
        """Acknowledge an alert."""
        if self.alerts_service:
            if self.alerts_service.acknowledge_alert(alert_id):
                self.show_info(f"Alert acknowledged")
            else:
                self.show_error("Failed to acknowledge alert")

    def _resolve_alert(self, alert_id: str, message: str) -> None:
        """Resolve an alert."""
        if self.alerts_service:
            if self.alerts_service.resolve_alert(alert_id, message):
                self.show_info(f"Alert resolved")
            else:
                self.show_error("Failed to resolve alert")

    def _suppress_alert(self, alert_id: str, duration_minutes: int) -> None:
        """Suppress an alert."""
        if self.alerts_service:
            if self.alerts_service.suppress_alert(alert_id, duration_minutes):
                self.show_info(f"Alert suppressed for {duration_minutes} minutes")
            else:
                self.show_error("Failed to suppress alert")

    def _create_rule(self) -> None:
        """Create a new alert rule."""
        # TODO: Implement rule creation dialog
        self.show_info("Rule creation dialog not yet implemented")

    def _edit_rule(self, rule_id: str) -> None:
        """Edit an alert rule."""
        # TODO: Implement rule editing dialog
        self.show_info(f"Rule editing dialog not yet implemented for rule: {rule_id}")

    def _delete_rule(self, rule_id: str) -> None:
        """Delete an alert rule."""
        if self.alerts_service:
            if self.alerts_service.delete_alert_rule(rule_id):
                self.show_info("Alert rule deleted")
            else:
                self.show_error("Failed to delete alert rule")

    def _test_rule(self, rule_id: str) -> None:
        """Test an alert rule."""
        if self.alerts_service:
            rule = None
            for r in self.current_data.get('alert_rules', []):
                if r['id'] == rule_id:
                    from core.alerts_framework import AlertRule
                    rule = AlertRule.from_dict(r)
                    break

            if rule:
                result = self.alerts_service.test_alert_rule(rule)

                if result.get('rule_triggered'):
                    self.show_info("Rule test: TRIGGERED - Rule conditions are currently met")
                else:
                    self.show_info("Rule test: NOT TRIGGERED - Rule conditions are not met")
            else:
                self.show_error("Rule not found")

    def _toggle_rule(self, rule_id: str, enabled: bool) -> None:
        """Toggle rule enabled state."""
        if self.alerts_service:
            # Get current rule
            rule_data = None
            for r in self.current_data.get('alert_rules', []):
                if r['id'] == rule_id:
                    rule_data = r
                    break

            if rule_data:
                from core.alerts_framework import AlertRule
                rule = AlertRule.from_dict(rule_data)
                rule.enabled = enabled

                if self.alerts_service.update_alert_rule(rule):
                    status = "enabled" if enabled else "disabled"
                    self.show_info(f"Alert rule {status}")
                else:
                    self.show_error("Failed to update alert rule")

    def _test_notifications(self) -> None:
        """Test notification handlers."""
        # TODO: Implement notification testing
        self.show_info("Notification testing not yet implemented")

    def _clear_resolved_alerts(self) -> None:
        """Clear resolved alerts from history."""
        # TODO: Implement clearing resolved alerts
        self.show_info("Clear resolved alerts not yet implemented")

    def _refresh_alerts(self) -> None:
        """Refresh alerts data."""
        if self.alerts_service:
            self.alerts_service.refresh_now()
