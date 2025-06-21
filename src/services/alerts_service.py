"""Alerts service for TopDeck monitoring and notifications."""

import json
import uuid
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

from services.base_service import BaseService
from core.alerts_framework import (
    AlertRule, Alert, AlertSeverity, AlertState, ConditionEvaluator,
    NotificationChannel
)
from core.notification_handlers import (
    DesktopNotificationHandler, SystemTrayNotificationHandler,
    SoundNotificationHandler, LogNotificationHandler,
    EmailNotificationHandler, WebhookNotificationHandler
)
from services.base_service import service_manager


class AlertsService(BaseService):
    """Service for managing alerts and notifications."""
    
    def __init__(self, refresh_interval: int = 5000):
        """Initialize alerts service.
        
        Args:
            refresh_interval: Refresh interval in milliseconds
        """
        super().__init__(refresh_interval)
        
        # Core components
        self.condition_evaluator = ConditionEvaluator()
        self.notification_handlers: Dict[NotificationChannel, Any] = {}
        
        # Data storage
        self.alert_rules: Dict[str, AlertRule] = {}
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []
        self.last_notification_times: Dict[str, datetime] = {}
        
        # Statistics
        self.stats = {
            'total_rules': 0,
            'active_rules': 0,
            'active_alerts': 0,
            'total_alerts_today': 0,
            'alerts_by_severity': {
                'info': 0,
                'warning': 0,
                'critical': 0,
                'error': 0
            }
        }
        
        # Setup
        self._setup_notification_handlers()
        self._load_alert_rules()
        self._load_alert_history()
    
    def get_data(self) -> Dict[str, Any]:
        """Get current alerts data.
        
        Returns:
            Dictionary containing alerts information
        """
        # Update statistics
        self._update_statistics()
        
        # Organize alerts by severity
        alerts_by_severity = {
            'info': [],
            'warning': [],
            'critical': [],
            'error': []
        }
        
        for alert in self.active_alerts.values():
            severity = alert.severity.value
            if severity in alerts_by_severity:
                alerts_by_severity[severity].append(alert.to_dict())
        
        # Get recent alert history (last 24 hours)
        recent_history = []
        cutoff_time = datetime.now() - timedelta(hours=24)
        for alert in self.alert_history:
            if alert.triggered_at > cutoff_time:
                recent_history.append(alert.to_dict())
        
        # Sort by triggered time (newest first)
        recent_history.sort(key=lambda x: x['triggered_at'], reverse=True)
        
        return {
            'active_alerts': alerts_by_severity,
            'alert_rules': [rule.to_dict() for rule in self.alert_rules.values()],
            'recent_history': recent_history[:100],  # Last 100 alerts
            'statistics': self.stats,
            'notification_handlers': self._get_handler_status(),
            'last_updated': datetime.now().isoformat()
        }
    
    def add_alert_rule(self, rule: AlertRule) -> bool:
        """Add a new alert rule.
        
        Args:
            rule: Alert rule to add
            
        Returns:
            True if added successfully, False otherwise
        """
        try:
            if rule.id in self.alert_rules:
                self.logger.warning(f"Alert rule {rule.id} already exists")
                return False
            
            rule.updated_at = datetime.now().isoformat()
            self.alert_rules[rule.id] = rule
            self._save_alert_rules()
            
            self.logger.info(f"Added alert rule: {rule.name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error adding alert rule: {e}")
            return False
    
    def update_alert_rule(self, rule: AlertRule) -> bool:
        """Update an existing alert rule.
        
        Args:
            rule: Updated alert rule
            
        Returns:
            True if updated successfully, False otherwise
        """
        try:
            if rule.id not in self.alert_rules:
                self.logger.warning(f"Alert rule {rule.id} not found")
                return False
            
            rule.updated_at = datetime.now().isoformat()
            self.alert_rules[rule.id] = rule
            self._save_alert_rules()
            
            self.logger.info(f"Updated alert rule: {rule.name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error updating alert rule: {e}")
            return False
    
    def delete_alert_rule(self, rule_id: str) -> bool:
        """Delete an alert rule.
        
        Args:
            rule_id: Rule ID to delete
            
        Returns:
            True if deleted successfully, False otherwise
        """
        try:
            if rule_id not in self.alert_rules:
                self.logger.warning(f"Alert rule {rule_id} not found")
                return False
            
            rule_name = self.alert_rules[rule_id].name
            del self.alert_rules[rule_id]
            self._save_alert_rules()
            
            # Resolve any active alerts for this rule
            alerts_to_resolve = [
                alert for alert in self.active_alerts.values()
                if alert.rule_id == rule_id
            ]
            
            for alert in alerts_to_resolve:
                self.resolve_alert(alert.id, "Rule deleted")
            
            self.logger.info(f"Deleted alert rule: {rule_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error deleting alert rule: {e}")
            return False
    
    def acknowledge_alert(self, alert_id: str, acknowledged_by: str = "user") -> bool:
        """Acknowledge an active alert.
        
        Args:
            alert_id: Alert ID to acknowledge
            acknowledged_by: Who acknowledged the alert
            
        Returns:
            True if acknowledged successfully, False otherwise
        """
        try:
            if alert_id not in self.active_alerts:
                self.logger.warning(f"Alert {alert_id} not found")
                return False
            
            alert = self.active_alerts[alert_id]
            alert.state = AlertState.ACKNOWLEDGED
            alert.acknowledged_at = datetime.now()
            alert.acknowledged_by = acknowledged_by
            
            self.logger.info(f"Acknowledged alert: {alert.rule_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error acknowledging alert: {e}")
            return False
    
    def resolve_alert(self, alert_id: str, resolution_message: str = "") -> bool:
        """Resolve an active alert.
        
        Args:
            alert_id: Alert ID to resolve
            resolution_message: Resolution message
            
        Returns:
            True if resolved successfully, False otherwise
        """
        try:
            if alert_id not in self.active_alerts:
                self.logger.warning(f"Alert {alert_id} not found")
                return False
            
            alert = self.active_alerts[alert_id]
            alert.state = AlertState.RESOLVED
            alert.resolved_at = datetime.now()
            alert.resolution_message = resolution_message
            
            # Move to history
            self.alert_history.append(alert)
            del self.active_alerts[alert_id]
            
            # Save history
            self._save_alert_history()
            
            self.logger.info(f"Resolved alert: {alert.rule_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error resolving alert: {e}")
            return False
    
    def suppress_alert(self, alert_id: str, duration_minutes: int = 60) -> bool:
        """Suppress an alert for a specified duration.
        
        Args:
            alert_id: Alert ID to suppress
            duration_minutes: Suppression duration in minutes
            
        Returns:
            True if suppressed successfully, False otherwise
        """
        try:
            if alert_id not in self.active_alerts:
                self.logger.warning(f"Alert {alert_id} not found")
                return False
            
            alert = self.active_alerts[alert_id]
            alert.state = AlertState.SUPPRESSED
            
            # Set suppression end time
            suppression_end = datetime.now() + timedelta(minutes=duration_minutes)
            alert.metric_values['suppression_end'] = suppression_end.isoformat()
            
            self.logger.info(f"Suppressed alert: {alert.rule_name} for {duration_minutes} minutes")
            return True
            
        except Exception as e:
            self.logger.error(f"Error suppressing alert: {e}")
            return False
    
    def test_alert_rule(self, rule: AlertRule) -> Dict[str, Any]:
        """Test an alert rule against current metrics.
        
        Args:
            rule: Alert rule to test
            
        Returns:
            Test result dictionary
        """
        try:
            # Get current metric data from all services
            metric_data = self._collect_metric_data()
            
            # Evaluate rule
            conditions_met = []
            for condition in rule.conditions:
                result = self.condition_evaluator.evaluate_condition(condition, metric_data)
                conditions_met.append({
                    'condition': condition.to_dict(),
                    'met': result,
                    'current_value': self.condition_evaluator._get_metric_value(
                        condition.metric_path, metric_data
                    )
                })
            
            rule_triggered = all(c['met'] for c in conditions_met)
            
            return {
                'rule_triggered': rule_triggered,
                'conditions': conditions_met,
                'metric_data_available': bool(metric_data),
                'test_time': datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error testing alert rule: {e}")
            return {
                'rule_triggered': False,
                'conditions': [],
                'error': str(e),
                'test_time': datetime.now().isoformat()
            }
    
    def _collect_data(self) -> Dict[str, Any]:
        """Collect data for alerts evaluation."""
        try:
            # Get metric data from all services
            metric_data = self._collect_metric_data()
            
            if not metric_data:
                return {}
            
            # Evaluate all enabled alert rules
            for rule in self.alert_rules.values():
                if not rule.enabled:
                    continue
                
                try:
                    self._evaluate_alert_rule(rule, metric_data)
                except Exception as e:
                    self.logger.error(f"Error evaluating rule {rule.name}: {e}")
            
            # Check for auto-resolved alerts
            self._check_auto_resolution(metric_data)
            
            # Clean up old suppressed alerts
            self._cleanup_suppressed_alerts()
            
            return self.get_data()
            
        except Exception as e:
            self.logger.error(f"Error in alerts data collection: {e}")
            return {}
    
    def _collect_metric_data(self) -> Dict[str, Any]:
        """Collect metric data from all services.
        
        Returns:
            Combined metric data from all services
        """
        metric_data = {}
        
        try:
            # Get data from all registered services
            for service_name in service_manager.get_service_names():
                service = service_manager.get_service(service_name)
                if service and hasattr(service, 'get_data'):
                    try:
                        service_data = service.get_data()
                        if service_data:
                            metric_data[service_name] = service_data
                    except Exception as e:
                        self.logger.warning(f"Error getting data from service {service_name}: {e}")
            
            return metric_data
            
        except Exception as e:
            self.logger.error(f"Error collecting metric data: {e}")
            return {}
    
    def _evaluate_alert_rule(self, rule: AlertRule, metric_data: Dict[str, Any]) -> None:
        """Evaluate a single alert rule.
        
        Args:
            rule: Alert rule to evaluate
            metric_data: Current metric data
        """
        try:
            # Check if rule conditions are met
            if not self.condition_evaluator.evaluate_rule(rule, metric_data):
                return
            
            # Check if alert already exists
            existing_alert = None
            for alert in self.active_alerts.values():
                if alert.rule_id == rule.id and alert.state == AlertState.ACTIVE:
                    existing_alert = alert
                    break
            
            if existing_alert:
                # Update existing alert with current metric values
                existing_alert.metric_values = self._extract_metric_values(rule, metric_data)
                return
            
            # Check cooldown period
            if self._is_in_cooldown(rule):
                return
            
            # Create new alert
            alert = self._create_alert(rule, metric_data)
            self.active_alerts[alert.id] = alert
            
            # Send notifications
            self._send_notifications(alert, rule)
            
            # Update last notification time
            self.last_notification_times[rule.id] = datetime.now()
            
            self.logger.info(f"Alert triggered: {rule.name}")
            
        except Exception as e:
            self.logger.error(f"Error evaluating alert rule {rule.name}: {e}")
    
    def _create_alert(self, rule: AlertRule, metric_data: Dict[str, Any]) -> Alert:
        """Create a new alert instance.
        
        Args:
            rule: Alert rule
            metric_data: Current metric data
            
        Returns:
            New alert instance
        """
        alert_id = str(uuid.uuid4())
        
        # Extract current metric values
        metric_values = self._extract_metric_values(rule, metric_data)
        
        # Create alert message
        message = self._create_alert_message(rule, metric_values)
        
        return Alert(
            id=alert_id,
            rule_id=rule.id,
            rule_name=rule.name,
            message=message,
            severity=rule.severity,
            state=AlertState.ACTIVE,
            triggered_at=datetime.now(),
            metric_values=metric_values,
            tags=rule.tags.copy()
        )
    
    def _extract_metric_values(self, rule: AlertRule, metric_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract relevant metric values for alert.
        
        Args:
            rule: Alert rule
            metric_data: Current metric data
            
        Returns:
            Dictionary of relevant metric values
        """
        metric_values = {}
        
        for condition in rule.conditions:
            value = self.condition_evaluator._get_metric_value(condition.metric_path, metric_data)
            if value is not None:
                metric_values[condition.metric_path] = value
        
        return metric_values
    
    def _create_alert_message(self, rule: AlertRule, metric_values: Dict[str, Any]) -> str:
        """Create alert message.
        
        Args:
            rule: Alert rule
            metric_values: Current metric values
            
        Returns:
            Alert message string
        """
        if len(rule.conditions) == 1:
            condition = rule.conditions[0]
            value = metric_values.get(condition.metric_path, 'unknown')
            return f"{condition.metric_path} is {value} (threshold: {condition.threshold})"
        else:
            return f"Multiple conditions met for rule: {rule.name}"
    
    def _is_in_cooldown(self, rule: AlertRule) -> bool:
        """Check if rule is in cooldown period.
        
        Args:
            rule: Alert rule
            
        Returns:
            True if in cooldown, False otherwise
        """
        if rule.id not in self.last_notification_times:
            return False
        
        last_time = self.last_notification_times[rule.id]
        cooldown_end = last_time + timedelta(seconds=rule.cooldown_period)
        
        return datetime.now() < cooldown_end
    
    def _send_notifications(self, alert: Alert, rule: AlertRule) -> None:
        """Send notifications for alert.
        
        Args:
            alert: Alert instance
            rule: Alert rule
        """
        for channel in rule.notification_channels:
            if channel in self.notification_handlers:
                handler = self.notification_handlers[channel]
                try:
                    if handler.is_enabled():
                        success = handler.send_notification(alert, rule)
                        if success:
                            self.logger.debug(f"Sent {channel.value} notification for alert {alert.id}")
                        else:
                            self.logger.warning(f"Failed to send {channel.value} notification for alert {alert.id}")
                except Exception as e:
                    self.logger.error(f"Error sending {channel.value} notification: {e}")
    
    def _check_auto_resolution(self, metric_data: Dict[str, Any]) -> None:
        """Check for auto-resolution of alerts.
        
        Args:
            metric_data: Current metric data
        """
        alerts_to_resolve = []
        
        for alert in self.active_alerts.values():
            if alert.state != AlertState.ACTIVE:
                continue
            
            # Get the rule
            rule = self.alert_rules.get(alert.rule_id)
            if not rule or not rule.auto_resolve:
                continue
            
            # Check if conditions are no longer met
            if not self.condition_evaluator.evaluate_rule(rule, metric_data):
                alerts_to_resolve.append(alert.id)
        
        # Resolve alerts
        for alert_id in alerts_to_resolve:
            self.resolve_alert(alert_id, "Auto-resolved: conditions no longer met")
    
    def _cleanup_suppressed_alerts(self) -> None:
        """Clean up expired suppressed alerts."""
        current_time = datetime.now()
        alerts_to_reactivate = []
        
        for alert in self.active_alerts.values():
            if alert.state == AlertState.SUPPRESSED:
                suppression_end_str = alert.metric_values.get('suppression_end')
                if suppression_end_str:
                    try:
                        suppression_end = datetime.fromisoformat(suppression_end_str)
                        if current_time > suppression_end:
                            alerts_to_reactivate.append(alert.id)
                    except Exception:
                        # Invalid suppression end time, reactivate
                        alerts_to_reactivate.append(alert.id)
        
        # Reactivate alerts
        for alert_id in alerts_to_reactivate:
            if alert_id in self.active_alerts:
                self.active_alerts[alert_id].state = AlertState.ACTIVE
                if 'suppression_end' in self.active_alerts[alert_id].metric_values:
                    del self.active_alerts[alert_id].metric_values['suppression_end']

    def _setup_notification_handlers(self) -> None:
        """Setup notification handlers."""
        try:
            # Get notification configuration
            notification_config = self._get_notification_config()

            # Desktop notifications
            if notification_config.get('desktop', {}).get('enabled', True):
                self.notification_handlers[NotificationChannel.DESKTOP] = DesktopNotificationHandler(
                    notification_config.get('desktop', {})
                )

            # System tray notifications
            if notification_config.get('system_tray', {}).get('enabled', True):
                self.notification_handlers[NotificationChannel.SYSTEM_TRAY] = SystemTrayNotificationHandler(
                    notification_config.get('system_tray', {})
                )

            # Sound notifications
            if notification_config.get('sound', {}).get('enabled', True):
                self.notification_handlers[NotificationChannel.SOUND] = SoundNotificationHandler(
                    notification_config.get('sound', {})
                )

            # Log notifications
            if notification_config.get('log', {}).get('enabled', True):
                self.notification_handlers[NotificationChannel.LOG] = LogNotificationHandler(
                    notification_config.get('log', {})
                )

            # Email notifications
            email_config = notification_config.get('email', {})
            if email_config.get('enabled', False) and email_config.get('smtp_server'):
                self.notification_handlers[NotificationChannel.EMAIL] = EmailNotificationHandler(email_config)

            # Webhook notifications
            webhook_config = notification_config.get('webhook', {})
            if webhook_config.get('enabled', False) and webhook_config.get('url'):
                self.notification_handlers[NotificationChannel.WEBHOOK] = WebhookNotificationHandler(webhook_config)

            self.logger.info(f"Setup {len(self.notification_handlers)} notification handlers")

        except Exception as e:
            self.logger.error(f"Error setting up notification handlers: {e}")

    def _get_notification_config(self) -> Dict[str, Any]:
        """Get notification configuration.

        Returns:
            Notification configuration dictionary
        """
        from core.config_manager import config

        return config.get('alerts.notifications', {
            'desktop': {'enabled': True},
            'system_tray': {'enabled': True},
            'sound': {'enabled': True},
            'log': {'enabled': True},
            'email': {'enabled': False},
            'webhook': {'enabled': False}
        })

    def _get_handler_status(self) -> Dict[str, Any]:
        """Get status of notification handlers.

        Returns:
            Handler status dictionary
        """
        status = {}

        for channel, handler in self.notification_handlers.items():
            status[channel.value] = {
                'enabled': handler.is_enabled(),
                'available': True,
                'config_valid': True
            }

        return status

    def _update_statistics(self) -> None:
        """Update alert statistics."""
        self.stats['total_rules'] = len(self.alert_rules)
        self.stats['active_rules'] = len([r for r in self.alert_rules.values() if r.enabled])
        self.stats['active_alerts'] = len(self.active_alerts)

        # Count alerts by severity
        severity_counts = {'info': 0, 'warning': 0, 'critical': 0, 'error': 0}
        for alert in self.active_alerts.values():
            severity = alert.severity.value
            if severity in severity_counts:
                severity_counts[severity] += 1

        self.stats['alerts_by_severity'] = severity_counts

        # Count today's alerts
        today = datetime.now().date()
        today_count = 0
        for alert in self.alert_history:
            if alert.triggered_at.date() == today:
                today_count += 1

        self.stats['total_alerts_today'] = today_count

    def _load_alert_rules(self) -> None:
        """Load alert rules from file."""
        rules_file = Path.home() / ".local" / "share" / "topdeck" / "alert_rules.json"

        if rules_file.exists():
            try:
                with open(rules_file, 'r') as f:
                    rules_data = json.load(f)

                for rule_data in rules_data:
                    rule = AlertRule.from_dict(rule_data)
                    self.alert_rules[rule.id] = rule

                self.logger.info(f"Loaded {len(self.alert_rules)} alert rules")

            except Exception as e:
                self.logger.error(f"Error loading alert rules: {e}")
        else:
            # Create default rules
            self._create_default_rules()

    def _save_alert_rules(self) -> None:
        """Save alert rules to file."""
        rules_dir = Path.home() / ".local" / "share" / "topdeck"
        rules_dir.mkdir(parents=True, exist_ok=True)

        rules_file = rules_dir / "alert_rules.json"

        try:
            rules_data = [rule.to_dict() for rule in self.alert_rules.values()]

            with open(rules_file, 'w') as f:
                json.dump(rules_data, f, indent=2)

        except Exception as e:
            self.logger.error(f"Error saving alert rules: {e}")

    def _load_alert_history(self) -> None:
        """Load alert history from file."""
        history_file = Path.home() / ".local" / "share" / "topdeck" / "alert_history.json"

        if history_file.exists():
            try:
                with open(history_file, 'r') as f:
                    history_data = json.load(f)

                for alert_data in history_data:
                    alert = Alert.from_dict(alert_data)
                    self.alert_history.append(alert)

                # Keep only last 1000 alerts
                self.alert_history = self.alert_history[-1000:]

                self.logger.info(f"Loaded {len(self.alert_history)} alert history entries")

            except Exception as e:
                self.logger.error(f"Error loading alert history: {e}")

    def _save_alert_history(self) -> None:
        """Save alert history to file."""
        history_dir = Path.home() / ".local" / "share" / "topdeck"
        history_dir.mkdir(parents=True, exist_ok=True)

        history_file = history_dir / "alert_history.json"

        try:
            # Keep only last 1000 alerts
            recent_history = self.alert_history[-1000:]
            history_data = [alert.to_dict() for alert in recent_history]

            with open(history_file, 'w') as f:
                json.dump(history_data, f, indent=2)

        except Exception as e:
            self.logger.error(f"Error saving alert history: {e}")

    def _create_default_rules(self) -> None:
        """Create default alert rules."""
        from core.alerts_framework import AlertCondition, ConditionOperator

        default_rules = [
            # High CPU usage
            AlertRule(
                id="high_cpu_usage",
                name="High CPU Usage",
                description="Alert when CPU usage exceeds 90% for 2 minutes",
                conditions=[
                    AlertCondition(
                        metric_path="cpu.usage_percent",
                        operator=ConditionOperator.GREATER_THAN,
                        threshold=90.0,
                        duration=120
                    )
                ],
                severity=AlertSeverity.WARNING,
                notification_channels=[NotificationChannel.DESKTOP, NotificationChannel.LOG],
                cooldown_period=600,  # 10 minutes
                tags=["cpu", "performance"]
            ),

            # High memory usage
            AlertRule(
                id="high_memory_usage",
                name="High Memory Usage",
                description="Alert when memory usage exceeds 95%",
                conditions=[
                    AlertCondition(
                        metric_path="memory.percent",
                        operator=ConditionOperator.GREATER_THAN,
                        threshold=95.0,
                        duration=60
                    )
                ],
                severity=AlertSeverity.CRITICAL,
                notification_channels=[NotificationChannel.DESKTOP, NotificationChannel.SOUND, NotificationChannel.LOG],
                cooldown_period=300,  # 5 minutes
                tags=["memory", "performance"]
            ),

            # Low disk space
            AlertRule(
                id="low_disk_space",
                name="Low Disk Space",
                description="Alert when disk usage exceeds 90%",
                conditions=[
                    AlertCondition(
                        metric_path="disk.usage_percent",
                        operator=ConditionOperator.GREATER_THAN,
                        threshold=90.0,
                        duration=0
                    )
                ],
                severity=AlertSeverity.WARNING,
                notification_channels=[NotificationChannel.DESKTOP, NotificationChannel.LOG],
                cooldown_period=3600,  # 1 hour
                tags=["disk", "storage"]
            ),

            # High temperature
            AlertRule(
                id="high_temperature",
                name="High CPU Temperature",
                description="Alert when CPU temperature exceeds 80°C",
                conditions=[
                    AlertCondition(
                        metric_path="sensors.temperatures.cpu_thermal",
                        operator=ConditionOperator.GREATER_THAN,
                        threshold=80.0,
                        duration=30
                    )
                ],
                severity=AlertSeverity.CRITICAL,
                notification_channels=[NotificationChannel.DESKTOP, NotificationChannel.SOUND, NotificationChannel.LOG],
                cooldown_period=300,  # 5 minutes
                tags=["temperature", "hardware"]
            )
        ]

        for rule in default_rules:
            self.alert_rules[rule.id] = rule

        self._save_alert_rules()
        self.logger.info(f"Created {len(default_rules)} default alert rules")
