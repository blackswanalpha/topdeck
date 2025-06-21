"""Alert and notification service for disk usage monitoring."""

import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from PyQt6.QtCore import QObject, pyqtSignal, QTimer

from core.logger import get_logger
from core.config_manager import config


class AlertLevel(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertType(Enum):
    """Types of alerts."""
    DISK_USAGE = "disk_usage"
    DISK_FULL = "disk_full"
    IO_ERROR = "io_error"
    SERVICE_ERROR = "service_error"


@dataclass
class Alert:
    """Alert data structure."""
    id: str
    alert_type: AlertType
    level: AlertLevel
    title: str
    message: str
    device_path: Optional[str] = None
    mount_point: Optional[str] = None
    usage_percent: Optional[float] = None
    timestamp: Optional[datetime] = None
    acknowledged: bool = False
    auto_dismiss: bool = False
    dismiss_after_seconds: int = 300  # 5 minutes default
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()
        if self.id is None:
            self.id = f"{self.alert_type.value}_{self.timestamp.timestamp()}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert alert to dictionary."""
        data = asdict(self)
        data['alert_type'] = self.alert_type.value
        data['level'] = self.level.value
        data['timestamp'] = self.timestamp.isoformat() if self.timestamp else None
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Alert':
        """Create alert from dictionary."""
        data = data.copy()
        data['alert_type'] = AlertType(data['alert_type'])
        data['level'] = AlertLevel(data['level'])
        if data.get('timestamp'):
            data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)


class AlertService(QObject):
    """Service for managing alerts and notifications."""
    
    # Signals
    alert_triggered = pyqtSignal(dict)  # Emitted when new alert is created
    alert_acknowledged = pyqtSignal(str)  # Emitted when alert is acknowledged
    alert_dismissed = pyqtSignal(str)  # Emitted when alert is dismissed
    
    def __init__(self):
        super().__init__()
        self.logger = get_logger(self.__class__.__name__)
        
        # Alert storage
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []
        self.max_history_size = 1000
        
        # Configuration
        self.thresholds = {
            'warning': config.get('alerts.disk_usage.warning_threshold', 85.0),
            'critical': config.get('alerts.disk_usage.critical_threshold', 95.0)
        }
        
        self.notification_enabled = config.get('alerts.notifications.enabled', True)
        self.sound_enabled = config.get('alerts.notifications.sound_enabled', True)
        self.desktop_notifications = config.get('alerts.notifications.desktop_enabled', True)
        
        # Alert suppression (prevent spam)
        self.suppression_window = config.get('alerts.suppression_window_minutes', 15)
        self.last_alert_times: Dict[str, datetime] = {}
        
        # Auto-dismiss timer
        self.dismiss_timer = QTimer()
        self.dismiss_timer.timeout.connect(self._check_auto_dismiss)
        self.dismiss_timer.start(60000)  # Check every minute
        
        self.logger.info("AlertService initialized")
    
    def set_thresholds(self, warning: float, critical: float) -> None:
        """Set disk usage alert thresholds.
        
        Args:
            warning: Warning threshold percentage (0-100)
            critical: Critical threshold percentage (0-100)
        """
        self.thresholds['warning'] = warning
        self.thresholds['critical'] = critical
        self.logger.info(f"Alert thresholds updated: warning={warning}%, critical={critical}%")
    
    def check_disk_usage(self, device_path: str, mount_point: str, usage_percent: float) -> Optional[Alert]:
        """Check disk usage and create alert if thresholds are exceeded.
        
        Args:
            device_path: Device path (e.g., /dev/sda1)
            mount_point: Mount point (e.g., /)
            usage_percent: Current usage percentage
            
        Returns:
            Alert object if alert was created, None otherwise
        """
        try:
            # Determine alert level
            alert_level = None
            if usage_percent >= self.thresholds['critical']:
                alert_level = AlertLevel.CRITICAL
            elif usage_percent >= self.thresholds['warning']:
                alert_level = AlertLevel.WARNING
            
            if not alert_level:
                # Usage is below thresholds, clear any existing alerts for this device
                self._clear_device_alerts(device_path, mount_point)
                return None
            
            # Check if we should suppress this alert (prevent spam)
            alert_key = f"{device_path}:{mount_point}:{alert_level.value}"
            if self._should_suppress_alert(alert_key):
                return None
            
            # Create alert
            alert_id = f"disk_usage_{device_path.replace('/', '_')}_{mount_point.replace('/', '_')}_{alert_level.value}"
            
            # Check if this alert already exists
            if alert_id in self.active_alerts:
                # Update existing alert
                existing_alert = self.active_alerts[alert_id]
                existing_alert.usage_percent = usage_percent
                existing_alert.timestamp = datetime.now()
                return existing_alert
            
            # Create new alert
            if alert_level == AlertLevel.CRITICAL:
                title = "Critical Disk Usage"
                message = f"Disk {device_path} ({mount_point}) is {usage_percent:.1f}% full - immediate attention required!"
                auto_dismiss = False
            else:
                title = "High Disk Usage Warning"
                message = f"Disk {device_path} ({mount_point}) is {usage_percent:.1f}% full - consider freeing up space"
                auto_dismiss = True
            
            alert = Alert(
                id=alert_id,
                alert_type=AlertType.DISK_USAGE,
                level=alert_level,
                title=title,
                message=message,
                device_path=device_path,
                mount_point=mount_point,
                usage_percent=usage_percent,
                auto_dismiss=auto_dismiss,
                dismiss_after_seconds=1800 if alert_level == AlertLevel.WARNING else 0  # 30 min for warnings
            )
            
            # Add to active alerts
            self.active_alerts[alert_id] = alert
            
            # Add to history
            self.alert_history.append(alert)
            self._trim_history()
            
            # Record alert time for suppression
            self.last_alert_times[alert_key] = datetime.now()
            
            # Emit signal
            self.alert_triggered.emit(alert.to_dict())
            
            # Show notification
            if self.notification_enabled:
                self._show_notification(alert)
            
            self.logger.warning(f"Alert created: {alert.title} - {alert.message}")
            return alert
            
        except Exception as e:
            self.logger.error(f"Failed to check disk usage alert: {e}")
            return None
    
    def create_custom_alert(self, alert_type: AlertType, level: AlertLevel, 
                          title: str, message: str, **kwargs) -> Alert:
        """Create a custom alert.
        
        Args:
            alert_type: Type of alert
            level: Alert severity level
            title: Alert title
            message: Alert message
            **kwargs: Additional alert properties
            
        Returns:
            Created alert object
        """
        try:
            alert_id = f"{alert_type.value}_{datetime.now().timestamp()}"
            
            alert = Alert(
                id=alert_id,
                alert_type=alert_type,
                level=level,
                title=title,
                message=message,
                **kwargs
            )
            
            # Add to active alerts
            self.active_alerts[alert_id] = alert
            
            # Add to history
            self.alert_history.append(alert)
            self._trim_history()
            
            # Emit signal
            self.alert_triggered.emit(alert.to_dict())
            
            # Show notification
            if self.notification_enabled:
                self._show_notification(alert)
            
            self.logger.info(f"Custom alert created: {title}")
            return alert
            
        except Exception as e:
            self.logger.error(f"Failed to create custom alert: {e}")
            raise
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert.
        
        Args:
            alert_id: ID of alert to acknowledge
            
        Returns:
            True if alert was acknowledged successfully
        """
        try:
            if alert_id in self.active_alerts:
                self.active_alerts[alert_id].acknowledged = True
                self.alert_acknowledged.emit(alert_id)
                self.logger.info(f"Alert acknowledged: {alert_id}")
                return True
            else:
                self.logger.warning(f"Alert not found for acknowledgment: {alert_id}")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to acknowledge alert {alert_id}: {e}")
            return False
    
    def dismiss_alert(self, alert_id: str) -> bool:
        """Dismiss an alert.
        
        Args:
            alert_id: ID of alert to dismiss
            
        Returns:
            True if alert was dismissed successfully
        """
        try:
            if alert_id in self.active_alerts:
                del self.active_alerts[alert_id]
                self.alert_dismissed.emit(alert_id)
                self.logger.info(f"Alert dismissed: {alert_id}")
                return True
            else:
                self.logger.warning(f"Alert not found for dismissal: {alert_id}")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to dismiss alert {alert_id}: {e}")
            return False
    
    def get_active_alerts(self, level: Optional[AlertLevel] = None) -> List[Dict[str, Any]]:
        """Get list of active alerts.
        
        Args:
            level: Optional filter by alert level
            
        Returns:
            List of active alert dictionaries
        """
        try:
            alerts = list(self.active_alerts.values())
            
            if level:
                alerts = [alert for alert in alerts if alert.level == level]
            
            # Sort by timestamp (newest first)
            alerts.sort(key=lambda x: x.timestamp, reverse=True)
            
            return [alert.to_dict() for alert in alerts]
            
        except Exception as e:
            self.logger.error(f"Failed to get active alerts: {e}")
            return []
    
    def get_alert_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get alert history.
        
        Args:
            limit: Maximum number of alerts to return
            
        Returns:
            List of historical alert dictionaries
        """
        try:
            # Get recent alerts
            recent_alerts = self.alert_history[-limit:] if limit > 0 else self.alert_history
            
            # Sort by timestamp (newest first)
            recent_alerts.sort(key=lambda x: x.timestamp, reverse=True)
            
            return [alert.to_dict() for alert in recent_alerts]
            
        except Exception as e:
            self.logger.error(f"Failed to get alert history: {e}")
            return []

    def clear_all_alerts(self) -> int:
        """Clear all active alerts.

        Returns:
            Number of alerts cleared
        """
        try:
            count = len(self.active_alerts)
            self.active_alerts.clear()
            self.logger.info(f"Cleared {count} active alerts")
            return count

        except Exception as e:
            self.logger.error(f"Failed to clear alerts: {e}")
            return 0

    def get_alert_statistics(self) -> Dict[str, Any]:
        """Get alert statistics.

        Returns:
            Dictionary with alert statistics
        """
        try:
            stats = {
                'active_alerts': len(self.active_alerts),
                'total_history': len(self.alert_history),
                'by_level': {
                    'critical': 0,
                    'warning': 0,
                    'info': 0
                },
                'by_type': {
                    'disk_usage': 0,
                    'disk_full': 0,
                    'io_error': 0,
                    'service_error': 0
                },
                'acknowledged_count': 0,
                'thresholds': self.thresholds.copy()
            }

            # Count active alerts by level and type
            for alert in self.active_alerts.values():
                stats['by_level'][alert.level.value] += 1
                stats['by_type'][alert.alert_type.value] += 1
                if alert.acknowledged:
                    stats['acknowledged_count'] += 1

            return stats

        except Exception as e:
            self.logger.error(f"Failed to get alert statistics: {e}")
            return {}

    def _should_suppress_alert(self, alert_key: str) -> bool:
        """Check if alert should be suppressed to prevent spam.

        Args:
            alert_key: Unique key for the alert type/device combination

        Returns:
            True if alert should be suppressed
        """
        if alert_key not in self.last_alert_times:
            return False

        last_time = self.last_alert_times[alert_key]
        time_diff = datetime.now() - last_time

        return time_diff.total_seconds() < (self.suppression_window * 60)

    def _clear_device_alerts(self, device_path: str, mount_point: str) -> None:
        """Clear alerts for a specific device when usage drops below thresholds.

        Args:
            device_path: Device path
            mount_point: Mount point
        """
        try:
            alerts_to_remove = []

            for alert_id, alert in self.active_alerts.items():
                if (alert.alert_type == AlertType.DISK_USAGE and
                    alert.device_path == device_path and
                    alert.mount_point == mount_point):
                    alerts_to_remove.append(alert_id)

            for alert_id in alerts_to_remove:
                self.dismiss_alert(alert_id)

        except Exception as e:
            self.logger.error(f"Failed to clear device alerts: {e}")

    def _check_auto_dismiss(self) -> None:
        """Check for alerts that should be auto-dismissed."""
        try:
            current_time = datetime.now()
            alerts_to_dismiss = []

            for alert_id, alert in self.active_alerts.items():
                if (alert.auto_dismiss and
                    alert.dismiss_after_seconds > 0 and
                    alert.timestamp):

                    time_diff = current_time - alert.timestamp
                    if time_diff.total_seconds() >= alert.dismiss_after_seconds:
                        alerts_to_dismiss.append(alert_id)

            for alert_id in alerts_to_dismiss:
                self.dismiss_alert(alert_id)
                self.logger.info(f"Auto-dismissed alert: {alert_id}")

        except Exception as e:
            self.logger.error(f"Failed to check auto-dismiss: {e}")

    def _trim_history(self) -> None:
        """Trim alert history to maximum size."""
        if len(self.alert_history) > self.max_history_size:
            # Keep only the most recent alerts
            self.alert_history = self.alert_history[-self.max_history_size:]

    def _show_notification(self, alert: Alert) -> None:
        """Show notification for alert.

        Args:
            alert: Alert to show notification for
        """
        try:
            if not self.notification_enabled:
                return

            # Desktop notification
            if self.desktop_notifications:
                self._show_desktop_notification(alert)

            # Sound notification
            if self.sound_enabled:
                self._play_alert_sound(alert)

        except Exception as e:
            self.logger.error(f"Failed to show notification: {e}")

    def _show_desktop_notification(self, alert: Alert) -> None:
        """Show desktop notification.

        Args:
            alert: Alert to show notification for
        """
        try:
            # This is a placeholder for desktop notification
            # In a real implementation, you would use a system notification library
            # like plyer, win10toast, or native Qt notifications

            self.logger.info(f"Desktop notification: {alert.title} - {alert.message}")

            # Example using Qt system tray (if available)
            # from PyQt6.QtWidgets import QSystemTrayIcon
            # if QSystemTrayIcon.isSystemTrayAvailable():
            #     icon = QSystemTrayIcon.MessageIcon.Warning if alert.level == AlertLevel.WARNING else QSystemTrayIcon.MessageIcon.Critical
            #     QSystemTrayIcon.showMessage(alert.title, alert.message, icon, 5000)

        except Exception as e:
            self.logger.error(f"Failed to show desktop notification: {e}")

    def _play_alert_sound(self, alert: Alert) -> None:
        """Play alert sound.

        Args:
            alert: Alert to play sound for
        """
        try:
            # This is a placeholder for sound notification
            # In a real implementation, you would use a sound library
            # like pygame, playsound, or Qt multimedia

            sound_file = "critical.wav" if alert.level == AlertLevel.CRITICAL else "warning.wav"
            self.logger.info(f"Playing alert sound: {sound_file}")

            # Example using Qt multimedia (if available)
            # from PyQt6.QtMultimedia import QSoundEffect
            # from PyQt6.QtCore import QUrl
            # sound = QSoundEffect()
            # sound.setSource(QUrl.fromLocalFile(f"sounds/{sound_file}"))
            # sound.play()

        except Exception as e:
            self.logger.error(f"Failed to play alert sound: {e}")


# Global alert service instance
alert_service = AlertService()
