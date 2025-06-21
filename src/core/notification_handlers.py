"""Notification handlers for TopDeck alerts system."""

import os
import subprocess
import json
import smtplib
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any

from PyQt6.QtWidgets import QSystemTrayIcon, QApplication
from PyQt6.QtGui import QIcon

# QSound is not available in PyQt6, use alternative
try:
    from PyQt6.QtMultimedia import QSoundEffect
    QSOUND_AVAILABLE = True
except ImportError:
    QSOUND_AVAILABLE = False

from core.alerts_framework import NotificationHandler, Alert, AlertRule, NotificationChannel
from core.logger import get_logger


class DesktopNotificationHandler(NotificationHandler):
    """Desktop notification handler using system notifications."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize desktop notification handler."""
        super().__init__(NotificationChannel.DESKTOP, config)
        self._notification_available = self._check_notification_support()
    
    def send_notification(self, alert: Alert, rule: AlertRule) -> bool:
        """Send desktop notification.
        
        Args:
            alert: Alert instance
            rule: Alert rule
            
        Returns:
            True if notification sent successfully, False otherwise
        """
        if not self.is_enabled() or not self._notification_available:
            return False
        
        try:
            title = f"TopDeck Alert: {alert.rule_name}"
            message = alert.message
            
            # Add severity icon
            severity_icons = {
                'info': '🔵',
                'warning': '🟡',
                'critical': '🔴',
                'error': '🔴'
            }
            icon = severity_icons.get(alert.severity.value, '🔵')
            title = f"{icon} {title}"
            
            # Try different notification methods
            if self._try_notify_send(title, message, alert.severity.value):
                return True
            elif self._try_zenity(title, message):
                return True
            elif self._try_kdialog(title, message):
                return True
            else:
                self.logger.warning("No desktop notification method available")
                return False
                
        except Exception as e:
            self.logger.error(f"Error sending desktop notification: {e}")
            return False
    
    def _check_notification_support(self) -> bool:
        """Check if desktop notifications are supported."""
        # Check for common notification tools
        tools = ['notify-send', 'zenity', 'kdialog']
        for tool in tools:
            if subprocess.run(['which', tool], capture_output=True).returncode == 0:
                return True
        return False
    
    def _try_notify_send(self, title: str, message: str, severity: str) -> bool:
        """Try sending notification with notify-send."""
        try:
            urgency_map = {
                'info': 'normal',
                'warning': 'normal',
                'critical': 'critical',
                'error': 'critical'
            }
            urgency = urgency_map.get(severity, 'normal')
            
            cmd = [
                'notify-send',
                '--urgency', urgency,
                '--app-name', 'TopDeck',
                '--expire-time', '10000',  # 10 seconds
                title,
                message
            ]
            
            result = subprocess.run(cmd, capture_output=True, timeout=5)
            return result.returncode == 0
            
        except Exception:
            return False
    
    def _try_zenity(self, title: str, message: str) -> bool:
        """Try sending notification with zenity."""
        try:
            cmd = [
                'zenity',
                '--notification',
                '--text', f"{title}\n{message}"
            ]
            
            result = subprocess.run(cmd, capture_output=True, timeout=5)
            return result.returncode == 0
            
        except Exception:
            return False
    
    def _try_kdialog(self, title: str, message: str) -> bool:
        """Try sending notification with kdialog."""
        try:
            cmd = [
                'kdialog',
                '--passivepopup', f"{title}\n{message}",
                '10'  # 10 seconds
            ]
            
            result = subprocess.run(cmd, capture_output=True, timeout=5)
            return result.returncode == 0
            
        except Exception:
            return False


class SystemTrayNotificationHandler(NotificationHandler):
    """System tray notification handler."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize system tray notification handler."""
        super().__init__(NotificationChannel.SYSTEM_TRAY, config)
        self._tray_icon = None
        self._setup_tray_icon()
    
    def send_notification(self, alert: Alert, rule: AlertRule) -> bool:
        """Send system tray notification.
        
        Args:
            alert: Alert instance
            rule: Alert rule
            
        Returns:
            True if notification sent successfully, False otherwise
        """
        if not self.is_enabled() or not self._tray_icon:
            return False
        
        try:
            title = f"TopDeck Alert: {alert.rule_name}"
            message = alert.message
            
            # Map severity to QSystemTrayIcon message type
            severity_map = {
                'info': QSystemTrayIcon.MessageIcon.Information,
                'warning': QSystemTrayIcon.MessageIcon.Warning,
                'critical': QSystemTrayIcon.MessageIcon.Critical,
                'error': QSystemTrayIcon.MessageIcon.Critical
            }
            
            icon = severity_map.get(alert.severity.value, QSystemTrayIcon.MessageIcon.Information)
            
            # Show tray message
            self._tray_icon.showMessage(title, message, icon, 10000)  # 10 seconds
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error sending system tray notification: {e}")
            return False
    
    def _setup_tray_icon(self) -> None:
        """Setup system tray icon."""
        try:
            app = QApplication.instance()
            if app and QSystemTrayIcon.isSystemTrayAvailable():
                self._tray_icon = QSystemTrayIcon()
                # Set a default icon (you might want to use a proper icon file)
                self._tray_icon.setIcon(app.style().standardIcon(app.style().StandardPixmap.SP_ComputerIcon))
                self._tray_icon.show()
            else:
                self.logger.warning("System tray not available")
                
        except Exception as e:
            self.logger.error(f"Error setting up system tray icon: {e}")


class SoundNotificationHandler(NotificationHandler):
    """Sound notification handler."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize sound notification handler."""
        super().__init__(NotificationChannel.SOUND, config)
        self._sound_files = self._get_sound_files()
    
    def send_notification(self, alert: Alert, rule: AlertRule) -> bool:
        """Send sound notification.
        
        Args:
            alert: Alert instance
            rule: Alert rule
            
        Returns:
            True if notification sent successfully, False otherwise
        """
        if not self.is_enabled():
            return False
        
        try:
            # Get sound file for severity
            sound_file = self._sound_files.get(alert.severity.value)
            if not sound_file:
                sound_file = self._sound_files.get('default')
            
            if sound_file and os.path.exists(sound_file):
                # Try Qt sound first
                if self._try_qt_sound(sound_file):
                    return True
                # Fallback to system commands
                elif self._try_system_sound(sound_file):
                    return True
            
            # Fallback to system beep
            return self._try_system_beep()
            
        except Exception as e:
            self.logger.error(f"Error sending sound notification: {e}")
            return False
    
    def _get_sound_files(self) -> Dict[str, str]:
        """Get sound files for different severities."""
        sound_config = self.config.get('sounds', {})
        
        # Default sound mappings
        default_sounds = {
            'info': '/usr/share/sounds/alsa/Front_Left.wav',
            'warning': '/usr/share/sounds/alsa/Front_Right.wav',
            'critical': '/usr/share/sounds/alsa/Front_Center.wav',
            'error': '/usr/share/sounds/alsa/Front_Center.wav',
            'default': '/usr/share/sounds/alsa/Front_Left.wav'
        }
        
        # Override with config
        for severity, path in sound_config.items():
            if os.path.exists(path):
                default_sounds[severity] = path
        
        return default_sounds
    
    def _try_qt_sound(self, sound_file: str) -> bool:
        """Try playing sound with Qt."""
        try:
            if QSOUND_AVAILABLE:
                # Use QSoundEffect for PyQt6
                sound_effect = QSoundEffect()
                sound_effect.setSource(f"file://{sound_file}")
                sound_effect.play()
                return True
            return False
        except Exception:
            return False
    
    def _try_system_sound(self, sound_file: str) -> bool:
        """Try playing sound with system commands."""
        try:
            # Try different audio players
            players = ['aplay', 'paplay', 'play', 'ffplay']
            
            for player in players:
                if subprocess.run(['which', player], capture_output=True).returncode == 0:
                    result = subprocess.run([player, sound_file], capture_output=True, timeout=5)
                    if result.returncode == 0:
                        return True
            
            return False
            
        except Exception:
            return False
    
    def _try_system_beep(self) -> bool:
        """Try system beep as fallback."""
        try:
            # Terminal bell
            print('\a', end='', flush=True)
            return True
        except Exception:
            return False


class LogNotificationHandler(NotificationHandler):
    """Log notification handler."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize log notification handler."""
        super().__init__(NotificationChannel.LOG, config)
        self.alert_logger = get_logger("AlertNotifications")
    
    def send_notification(self, alert: Alert, rule: AlertRule) -> bool:
        """Send log notification.
        
        Args:
            alert: Alert instance
            rule: Alert rule
            
        Returns:
            True if notification sent successfully, False otherwise
        """
        if not self.is_enabled():
            return False
        
        try:
            log_message = (
                f"ALERT [{alert.severity.value.upper()}] {alert.rule_name}: {alert.message} "
                f"(Rule ID: {alert.rule_id}, Alert ID: {alert.id})"
            )
            
            # Log at appropriate level based on severity
            if alert.severity.value == 'critical':
                self.alert_logger.critical(log_message)
            elif alert.severity.value == 'error':
                self.alert_logger.error(log_message)
            elif alert.severity.value == 'warning':
                self.alert_logger.warning(log_message)
            else:
                self.alert_logger.info(log_message)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error sending log notification: {e}")
            return False


class EmailNotificationHandler(NotificationHandler):
    """Email notification handler."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize email notification handler."""
        super().__init__(NotificationChannel.EMAIL, config)
        self._validate_config()
    
    def send_notification(self, alert: Alert, rule: AlertRule) -> bool:
        """Send email notification.
        
        Args:
            alert: Alert instance
            rule: Alert rule
            
        Returns:
            True if notification sent successfully, False otherwise
        """
        if not self.is_enabled() or not self._is_config_valid():
            return False
        
        try:
            # Create email message
            msg = MIMEMultipart()
            msg['From'] = self.config['from_email']
            msg['To'] = ', '.join(self.config['to_emails'])
            msg['Subject'] = f"TopDeck Alert: {alert.rule_name} [{alert.severity.value.upper()}]"
            
            # Create email body
            body = self._create_email_body(alert, rule)
            msg.attach(MIMEText(body, 'html'))
            
            # Send email
            return self._send_email(msg)
            
        except Exception as e:
            self.logger.error(f"Error sending email notification: {e}")
            return False
    
    def _validate_config(self) -> None:
        """Validate email configuration."""
        required_fields = ['smtp_server', 'smtp_port', 'from_email', 'to_emails']
        for field in required_fields:
            if field not in self.config:
                self.logger.error(f"Missing email config field: {field}")
                self.enabled = False
                return
        
        if not isinstance(self.config['to_emails'], list):
            self.config['to_emails'] = [self.config['to_emails']]
    
    def _is_config_valid(self) -> bool:
        """Check if email configuration is valid."""
        required_fields = ['smtp_server', 'smtp_port', 'from_email', 'to_emails']
        return all(field in self.config for field in required_fields)
    
    def _create_email_body(self, alert: Alert, rule: AlertRule) -> str:
        """Create HTML email body.
        
        Args:
            alert: Alert instance
            rule: Alert rule
            
        Returns:
            HTML email body
        """
        severity_colors = {
            'info': '#2196F3',
            'warning': '#FF9800',
            'critical': '#F44336',
            'error': '#F44336'
        }
        
        color = severity_colors.get(alert.severity.value, '#2196F3')
        
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; margin: 20px;">
            <div style="border-left: 4px solid {color}; padding-left: 20px;">
                <h2 style="color: {color}; margin-top: 0;">
                    TopDeck Alert: {alert.rule_name}
                </h2>
                <p><strong>Severity:</strong> <span style="color: {color}; text-transform: uppercase;">{alert.severity.value}</span></p>
                <p><strong>Message:</strong> {alert.message}</p>
                <p><strong>Triggered:</strong> {alert.triggered_at.strftime('%Y-%m-%d %H:%M:%S')}</p>
                <p><strong>Rule ID:</strong> {alert.rule_id}</p>
                <p><strong>Alert ID:</strong> {alert.id}</p>
                
                {self._format_metric_values(alert.metric_values)}
                
                <hr style="margin: 20px 0; border: none; border-top: 1px solid #eee;">
                <p style="color: #666; font-size: 12px;">
                    This alert was generated by TopDeck System Monitor.<br>
                    To manage alerts, open TopDeck and navigate to the Alerts section.
                </p>
            </div>
        </body>
        </html>
        """
        
        return html
    
    def _format_metric_values(self, metric_values: Dict[str, Any]) -> str:
        """Format metric values for email display.
        
        Args:
            metric_values: Metric values dictionary
            
        Returns:
            HTML formatted metric values
        """
        if not metric_values:
            return ""
        
        html = "<p><strong>Metric Values:</strong></p><ul>"
        for key, value in metric_values.items():
            html += f"<li><strong>{key}:</strong> {value}</li>"
        html += "</ul>"
        
        return html
    
    def _send_email(self, msg: MIMEMultipart) -> bool:
        """Send email message.
        
        Args:
            msg: Email message
            
        Returns:
            True if sent successfully, False otherwise
        """
        try:
            # Create SMTP connection
            if self.config.get('use_tls', True):
                server = smtplib.SMTP(self.config['smtp_server'], self.config['smtp_port'])
                server.starttls()
            else:
                server = smtplib.SMTP(self.config['smtp_server'], self.config['smtp_port'])
            
            # Login if credentials provided
            if 'username' in self.config and 'password' in self.config:
                server.login(self.config['username'], self.config['password'])
            
            # Send email
            text = msg.as_string()
            server.sendmail(self.config['from_email'], self.config['to_emails'], text)
            server.quit()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error sending email: {e}")
            return False


class WebhookNotificationHandler(NotificationHandler):
    """Webhook notification handler."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize webhook notification handler."""
        super().__init__(NotificationChannel.WEBHOOK, config)
        self._validate_config()
    
    def send_notification(self, alert: Alert, rule: AlertRule) -> bool:
        """Send webhook notification.
        
        Args:
            alert: Alert instance
            rule: Alert rule
            
        Returns:
            True if notification sent successfully, False otherwise
        """
        if not self.is_enabled() or not self._is_config_valid():
            return False
        
        try:
            # Create webhook payload
            payload = {
                'alert': alert.to_dict(),
                'rule': {
                    'id': rule.id,
                    'name': rule.name,
                    'description': rule.description,
                    'severity': rule.severity.value,
                    'tags': rule.tags
                },
                'timestamp': alert.triggered_at.isoformat(),
                'source': 'TopDeck'
            }
            
            # Send webhook
            response = requests.post(
                self.config['url'],
                json=payload,
                headers=self.config.get('headers', {}),
                timeout=self.config.get('timeout', 10)
            )
            
            response.raise_for_status()
            return True
            
        except Exception as e:
            self.logger.error(f"Error sending webhook notification: {e}")
            return False
    
    def _validate_config(self) -> None:
        """Validate webhook configuration."""
        if 'url' not in self.config:
            self.logger.error("Missing webhook URL")
            self.enabled = False
    
    def _is_config_valid(self) -> bool:
        """Check if webhook configuration is valid."""
        return 'url' in self.config
