"""Notification manager for displaying alerts and notifications."""

import sys
import os
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QPushButton, QFrame, QScrollArea, QApplication,
                            QSystemTrayIcon, QMenu, QMessageBox)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QPropertyAnimation, QRect, QEasingCurve
from PyQt6.QtGui import QFont, QColor, QIcon, QPalette

from core.logger import get_logger
from services.alert_service import AlertLevel, alert_service


class NotificationWidget(QFrame):
    """Individual notification widget."""
    
    dismissed = pyqtSignal(str)  # Emitted when notification is dismissed
    
    def __init__(self, alert_data: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.alert_data = alert_data
        self.alert_id = alert_data.get('id', '')
        self.logger = get_logger(self.__class__.__name__)
        
        self.init_ui()
        self.setup_auto_dismiss()
    
    def init_ui(self):
        """Initialize notification UI."""
        self.setFrameStyle(QFrame.Shape.StyledPanel)
        self.setFixedHeight(80)
        
        # Style based on alert level
        level = self.alert_data.get('level', 'info')
        if level == 'critical':
            self.setStyleSheet("""
                QFrame {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 #fee2e2, stop:1 #fecaca);
                    border: 2px solid #f87171;
                    border-radius: 8px;
                    margin: 4px;
                    padding: 8px;
                }
            """)
            icon = "🚨"
            text_color = "#991b1b"
        elif level == 'warning':
            self.setStyleSheet("""
                QFrame {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 #fef3c7, stop:1 #fde68a);
                    border: 2px solid #f59e0b;
                    border-radius: 8px;
                    margin: 4px;
                    padding: 8px;
                }
            """)
            icon = "⚠️"
            text_color = "#92400e"
        else:
            self.setStyleSheet("""
                QFrame {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 #dbeafe, stop:1 #bfdbfe);
                    border: 2px solid #3b82f6;
                    border-radius: 8px;
                    margin: 4px;
                    padding: 8px;
                }
            """)
            icon = "ℹ️"
            text_color = "#1e40af"
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)
        
        # Icon
        icon_label = QLabel(icon)
        icon_label.setFont(QFont("Arial", 16))
        icon_label.setFixedSize(24, 24)
        layout.addWidget(icon_label)
        
        # Content
        content_layout = QVBoxLayout()
        content_layout.setSpacing(4)
        
        # Title
        title_label = QLabel(self.alert_data.get('title', 'Alert'))
        title_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        title_label.setStyleSheet(f"color: {text_color}; margin: 0px;")
        content_layout.addWidget(title_label)
        
        # Message
        message_label = QLabel(self.alert_data.get('message', ''))
        message_label.setFont(QFont("Arial", 9))
        message_label.setStyleSheet(f"color: {text_color}; margin: 0px;")
        message_label.setWordWrap(True)
        content_layout.addWidget(message_label)
        
        layout.addLayout(content_layout)
        layout.addStretch()
        
        # Dismiss button
        dismiss_btn = QPushButton("✕")
        dismiss_btn.setFixedSize(20, 20)
        dismiss_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {text_color};
                font-weight: bold;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background: rgba(0, 0, 0, 0.1);
                border-radius: 10px;
            }}
        """)
        dismiss_btn.clicked.connect(self.dismiss)
        layout.addWidget(dismiss_btn)
    
    def setup_auto_dismiss(self):
        """Setup auto-dismiss timer if applicable."""
        auto_dismiss = self.alert_data.get('auto_dismiss', False)
        dismiss_after = self.alert_data.get('dismiss_after_seconds', 0)
        
        if auto_dismiss and dismiss_after > 0:
            QTimer.singleShot(dismiss_after * 1000, self.dismiss)
    
    def dismiss(self):
        """Dismiss this notification."""
        self.dismissed.emit(self.alert_id)
        self.hide()
        self.deleteLater()


class NotificationManager(QWidget):
    """Manager for displaying notifications in the application."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = get_logger(self.__class__.__name__)
        self.notifications: Dict[str, NotificationWidget] = {}
        
        self.init_ui()
        self.setup_system_tray()
        self.connect_alert_service()
    
    def init_ui(self):
        """Initialize notification manager UI."""
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedWidth(350)
        
        # Position in top-right corner
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.width() - 370, 20)
        
        # Main layout
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        # Scroll area for notifications
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background: rgba(0, 0, 0, 0.1);
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: rgba(0, 0, 0, 0.3);
                border-radius: 4px;
                min-height: 20px;
            }
        """)
        
        # Container for notifications
        self.notifications_container = QWidget()
        self.notifications_layout = QVBoxLayout(self.notifications_container)
        self.notifications_layout.setContentsMargins(0, 0, 0, 0)
        self.notifications_layout.setSpacing(4)
        self.notifications_layout.addStretch()
        
        self.scroll_area.setWidget(self.notifications_container)
        self.main_layout.addWidget(self.scroll_area)
        
        # Initially hidden
        self.hide()
    
    def setup_system_tray(self):
        """Setup system tray icon for notifications."""
        try:
            if QSystemTrayIcon.isSystemTrayAvailable():
                self.tray_icon = QSystemTrayIcon(self)
                
                # Set icon (you would use a proper icon file in production)
                self.tray_icon.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_ComputerIcon))
                
                # Create context menu
                tray_menu = QMenu()
                
                show_action = tray_menu.addAction("Show Notifications")
                show_action.triggered.connect(self.show_notifications)
                
                clear_action = tray_menu.addAction("Clear All Alerts")
                clear_action.triggered.connect(self.clear_all_notifications)
                
                tray_menu.addSeparator()
                
                quit_action = tray_menu.addAction("Quit")
                quit_action.triggered.connect(QApplication.quit)
                
                self.tray_icon.setContextMenu(tray_menu)
                self.tray_icon.show()
                
                # Connect signals
                self.tray_icon.activated.connect(self.on_tray_activated)
                
                self.logger.info("System tray icon initialized")
            else:
                self.tray_icon = None
                self.logger.warning("System tray not available")
                
        except Exception as e:
            self.logger.error(f"Failed to setup system tray: {e}")
            self.tray_icon = None
    
    def connect_alert_service(self):
        """Connect to alert service signals."""
        try:
            alert_service.alert_triggered.connect(self.show_notification)
            alert_service.alert_dismissed.connect(self.remove_notification)
            self.logger.info("Connected to alert service")
        except Exception as e:
            self.logger.error(f"Failed to connect to alert service: {e}")
    
    def show_notification(self, alert_data: Dict[str, Any]):
        """Show a notification for an alert.
        
        Args:
            alert_data: Alert data dictionary
        """
        try:
            alert_id = alert_data.get('id', '')
            if not alert_id:
                return
            
            # Remove existing notification for this alert
            if alert_id in self.notifications:
                self.remove_notification(alert_id)
            
            # Create new notification widget
            notification = NotificationWidget(alert_data, self)
            notification.dismissed.connect(self.remove_notification)
            
            # Add to layout (insert at top)
            self.notifications_layout.insertWidget(0, notification)
            self.notifications[alert_id] = notification
            
            # Show notification manager if hidden
            if not self.isVisible():
                self.show_notifications()
            
            # Update height
            self.update_height()
            
            # Show system tray notification
            if self.tray_icon:
                level = alert_data.get('level', 'info')
                icon = QSystemTrayIcon.MessageIcon.Critical if level == 'critical' else QSystemTrayIcon.MessageIcon.Warning
                self.tray_icon.showMessage(
                    alert_data.get('title', 'Alert'),
                    alert_data.get('message', ''),
                    icon,
                    5000  # 5 seconds
                )
            
            self.logger.info(f"Notification shown for alert: {alert_id}")
            
        except Exception as e:
            self.logger.error(f"Failed to show notification: {e}")
    
    def remove_notification(self, alert_id: str):
        """Remove a notification.
        
        Args:
            alert_id: ID of alert to remove notification for
        """
        try:
            if alert_id in self.notifications:
                notification = self.notifications[alert_id]
                self.notifications_layout.removeWidget(notification)
                notification.deleteLater()
                del self.notifications[alert_id]
                
                # Update height
                self.update_height()
                
                # Hide if no notifications
                if not self.notifications:
                    self.hide()
                
                self.logger.info(f"Notification removed for alert: {alert_id}")
                
        except Exception as e:
            self.logger.error(f"Failed to remove notification: {e}")
    
    def clear_all_notifications(self):
        """Clear all notifications."""
        try:
            for alert_id in list(self.notifications.keys()):
                self.remove_notification(alert_id)
            
            # Also clear alerts from service
            alert_service.clear_all_alerts()
            
            self.logger.info("All notifications cleared")
            
        except Exception as e:
            self.logger.error(f"Failed to clear all notifications: {e}")
    
    def show_notifications(self):
        """Show the notification manager."""
        if self.notifications:
            self.show()
            self.raise_()
            self.activateWindow()
    
    def update_height(self):
        """Update the height based on number of notifications."""
        if not self.notifications:
            self.hide()
            return
        
        # Calculate height based on notifications
        notification_height = 84  # Height per notification including margins
        max_notifications = 5  # Maximum notifications to show without scrolling
        
        visible_notifications = min(len(self.notifications), max_notifications)
        new_height = visible_notifications * notification_height + 20  # Extra padding
        
        self.setFixedHeight(new_height)
    
    def on_tray_activated(self, reason):
        """Handle system tray icon activation."""
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            if self.isVisible():
                self.hide()
            else:
                self.show_notifications()


# Global notification manager instance
notification_manager = None

def get_notification_manager() -> Optional[NotificationManager]:
    """Get the global notification manager instance."""
    return notification_manager

def initialize_notification_manager(parent=None) -> NotificationManager:
    """Initialize the global notification manager."""
    global notification_manager
    if notification_manager is None:
        notification_manager = NotificationManager(parent)
    return notification_manager
