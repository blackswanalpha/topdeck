# TopDeck Alerts & Notifications System

The TopDeck Alerts & Notifications System provides comprehensive monitoring and alerting capabilities, allowing users to set up intelligent alerts based on system conditions and receive notifications through multiple channels.

## Features

### 🔔 Comprehensive Alerting
- **Flexible Conditions**: Support for multiple condition operators and thresholds
- **Multi-Metric Rules**: Combine multiple conditions in a single alert rule
- **Severity Levels**: Info, Warning, Critical, and Error severity classifications
- **Duration Requirements**: Conditions must persist for specified duration before triggering

### 📢 Multiple Notification Channels
- **Desktop Notifications**: Native system notifications
- **System Tray**: System tray popup notifications
- **Sound Alerts**: Audio notifications with customizable sounds
- **Log Notifications**: Structured logging of alerts
- **Email Notifications**: SMTP email delivery
- **Webhook Notifications**: HTTP webhook integration

### 🎛️ Alert Management
- **Acknowledge**: Mark alerts as acknowledged
- **Resolve**: Manually resolve alerts with resolution messages
- **Suppress**: Temporarily suppress alerts for specified duration
- **Auto-Resolution**: Automatic resolution when conditions are no longer met

### 📊 Monitoring & Statistics
- **Real-Time Dashboard**: Live alert statistics and overview
- **Alert History**: Complete history of triggered alerts
- **Performance Metrics**: Alert frequency and response statistics
- **Handler Status**: Notification handler availability and status

## Architecture

### Alerts Framework (`src/core/alerts_framework.py`)

Core framework providing alert definitions and evaluation:

```python
# Core classes
class AlertRule                 # Alert rule definition
class Alert                    # Active alert instance
class AlertCondition           # Individual condition definition
class ConditionEvaluator       # Condition evaluation engine

# Enums
class AlertSeverity            # Info, Warning, Critical, Error
class AlertState              # Active, Acknowledged, Resolved, Suppressed
class ConditionOperator       # GT, LT, EQ, Contains, Regex, etc.
class NotificationChannel     # Desktop, Email, Sound, Log, Webhook
```

### Notification Handlers (`src/core/notification_handlers.py`)

Pluggable notification delivery system:

```python
class NotificationHandler(ABC)      # Base notification handler
class DesktopNotificationHandler    # Desktop notifications
class SystemTrayNotificationHandler # System tray notifications
class SoundNotificationHandler      # Audio notifications
class LogNotificationHandler        # Log-based notifications
class EmailNotificationHandler      # SMTP email notifications
class WebhookNotificationHandler    # HTTP webhook notifications
```

### Alerts Service (`src/services/alerts_service.py`)

Central service for alert management:

```python
class AlertsService(BaseService):
    def add_alert_rule(rule: AlertRule) -> bool
    def update_alert_rule(rule: AlertRule) -> bool
    def delete_alert_rule(rule_id: str) -> bool
    def acknowledge_alert(alert_id: str) -> bool
    def resolve_alert(alert_id: str, message: str) -> bool
    def suppress_alert(alert_id: str, duration: int) -> bool
    def test_alert_rule(rule: AlertRule) -> Dict[str, Any]
```

### Alerts View (`src/ui/views/alerts_view.py`)

Management interface for alerts:

- **Overview Tab**: Statistics and handler status
- **Active Alerts Tab**: Current active alerts management
- **Alert Rules Tab**: Rule creation and management

## Alert Rules

### Rule Definition

Alert rules define when and how alerts should be triggered:

```python
AlertRule(
    id="high_cpu_usage",
    name="High CPU Usage",
    description="Alert when CPU usage exceeds 90% for 2 minutes",
    conditions=[
        AlertCondition(
            metric_path="cpu.usage_percent",
            operator=ConditionOperator.GREATER_THAN,
            threshold=90.0,
            duration=120  # seconds
        )
    ],
    severity=AlertSeverity.WARNING,
    notification_channels=[
        NotificationChannel.DESKTOP,
        NotificationChannel.LOG
    ],
    cooldown_period=600,  # 10 minutes between alerts
    auto_resolve=True
)
```

### Condition Operators

Supported condition operators:

- **GREATER_THAN** (`gt`): Value > threshold
- **LESS_THAN** (`lt`): Value < threshold
- **GREATER_EQUAL** (`gte`): Value >= threshold
- **LESS_EQUAL** (`lte`): Value <= threshold
- **EQUAL** (`eq`): Value == threshold
- **NOT_EQUAL** (`ne`): Value != threshold
- **CONTAINS** (`contains`): String contains substring
- **NOT_CONTAINS** (`not_contains`): String does not contain substring
- **REGEX_MATCH** (`regex`): String matches regular expression
- **CHANGE_PERCENT** (`change_percent`): Percentage change from baseline

### Metric Paths

Metric paths use dot notation to reference system metrics:

```
cpu.usage_percent           # CPU usage percentage
memory.percent              # Memory usage percentage
disk.usage_percent          # Disk usage percentage
network.bytes_sent          # Network bytes sent
sensors.temperatures.cpu    # CPU temperature
processes.count             # Process count
```

### Default Alert Rules

TopDeck includes default alert rules:

1. **High CPU Usage**: CPU > 90% for 2 minutes
2. **High Memory Usage**: Memory > 95% for 1 minute
3. **Low Disk Space**: Disk usage > 90%
4. **High Temperature**: CPU temperature > 80°C for 30 seconds

## Notification Channels

### Desktop Notifications

Native system notifications using:
- `notify-send` (Linux)
- `zenity` (GNOME)
- `kdialog` (KDE)

Configuration:
```json
{
  "desktop": {
    "enabled": true,
    "urgency": "normal",
    "expire_time": 10000
  }
}
```

### System Tray Notifications

Qt system tray notifications:

Configuration:
```json
{
  "system_tray": {
    "enabled": true,
    "show_duration": 10000
  }
}
```

### Sound Notifications

Audio alerts with customizable sounds:

Configuration:
```json
{
  "sound": {
    "enabled": true,
    "sounds": {
      "critical": "/path/to/critical.wav",
      "warning": "/path/to/warning.wav",
      "info": "/path/to/info.wav"
    }
  }
}
```

### Email Notifications

SMTP email delivery:

Configuration:
```json
{
  "email": {
    "enabled": true,
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "use_tls": true,
    "username": "your-email@gmail.com",
    "password": "your-password",
    "from_email": "topdeck@yourcompany.com",
    "to_emails": ["admin@yourcompany.com"]
  }
}
```

### Webhook Notifications

HTTP webhook integration:

Configuration:
```json
{
  "webhook": {
    "enabled": true,
    "url": "https://hooks.slack.com/services/...",
    "headers": {
      "Content-Type": "application/json",
      "Authorization": "Bearer token"
    },
    "timeout": 10
  }
}
```

### Log Notifications

Structured logging of alerts:

Configuration:
```json
{
  "log": {
    "enabled": true,
    "log_level": "INFO"
  }
}
```

## Alert Lifecycle

### 1. Trigger
- Conditions are evaluated against current metrics
- All conditions in a rule must be met (AND logic)
- Duration requirements must be satisfied
- Cooldown period must have elapsed

### 2. Active State
- Alert is created with ACTIVE state
- Notifications are sent through configured channels
- Alert appears in active alerts list

### 3. Acknowledgment (Optional)
- User can acknowledge alert to indicate awareness
- State changes to ACKNOWLEDGED
- Alert remains visible but marked as acknowledged

### 4. Suppression (Optional)
- User can suppress alert for specified duration
- State changes to SUPPRESSED
- No further notifications sent during suppression period

### 5. Resolution
- Manual resolution by user with optional message
- Automatic resolution when conditions no longer met
- State changes to RESOLVED
- Alert moved to history

## Configuration

### Service Configuration

Alerts service configuration in `config.json`:

```json
{
  "alerts": {
    "refresh_interval": 5000,
    "max_history_entries": 1000,
    "default_cooldown": 300,
    "notifications": {
      "desktop": {"enabled": true},
      "system_tray": {"enabled": true},
      "sound": {"enabled": true},
      "log": {"enabled": true},
      "email": {"enabled": false},
      "webhook": {"enabled": false}
    }
  }
}
```

### Storage

Alert data is stored in:
- **Rules**: `~/.local/share/topdeck/alert_rules.json`
- **History**: `~/.local/share/topdeck/alert_history.json`

## Usage Examples

### Creating Alert Rules

```python
from core.alerts_framework import AlertRule, AlertCondition, AlertSeverity, ConditionOperator

# High memory usage alert
rule = AlertRule(
    id="high_memory",
    name="High Memory Usage",
    description="Memory usage exceeds 95%",
    conditions=[
        AlertCondition(
            metric_path="memory.percent",
            operator=ConditionOperator.GREATER_THAN,
            threshold=95.0,
            duration=60
        )
    ],
    severity=AlertSeverity.CRITICAL,
    cooldown_period=300
)

# Add rule to service
alerts_service.add_alert_rule(rule)
```

### Testing Alert Rules

```python
# Test rule against current metrics
result = alerts_service.test_alert_rule(rule)

if result['rule_triggered']:
    print("Alert would be triggered!")
    for condition in result['conditions']:
        print(f"Condition: {condition['condition']['metric_path']}")
        print(f"Current value: {condition['current_value']}")
        print(f"Met: {condition['met']}")
```

### Managing Active Alerts

```python
# Acknowledge alert
alerts_service.acknowledge_alert(alert_id, "Investigating issue")

# Suppress alert for 1 hour
alerts_service.suppress_alert(alert_id, 60)

# Resolve alert
alerts_service.resolve_alert(alert_id, "Issue resolved by restarting service")
```

### Custom Notification Handlers

```python
from core.alerts_framework import NotificationHandler, NotificationChannel

class CustomNotificationHandler(NotificationHandler):
    def __init__(self, config):
        super().__init__(NotificationChannel.WEBHOOK, config)
    
    def send_notification(self, alert, rule):
        # Custom notification logic
        return True

# Register custom handler
alerts_service.notification_handlers[NotificationChannel.WEBHOOK] = CustomNotificationHandler(config)
```

## Integration

### Service Integration

The alerts service integrates with all TopDeck monitoring services:

```python
# Alerts service automatically collects metrics from:
- CPU Service (cpu.usage_percent)
- Memory Service (memory.percent)
- Disk Service (disk.usage_percent)
- Network Service (network.bytes_sent, network.bytes_recv)
- Sensor Service (sensors.temperatures.*)
- Process Service (processes.count)
```

### Plugin Integration

Plugins can extend the alerts system:

```python
# Plugin can register custom metric paths
def register_custom_metrics():
    # Custom metrics will be available for alert conditions
    return {
        "custom_service.metric_name": current_value
    }
```

## Troubleshooting

### Common Issues

1. **Notifications Not Appearing**
   - Check notification handler status in Overview tab
   - Verify system notification settings
   - Test notification handlers

2. **Alerts Not Triggering**
   - Use "Test" button to verify rule conditions
   - Check metric path availability
   - Verify duration requirements

3. **Email Notifications Failing**
   - Verify SMTP configuration
   - Check network connectivity
   - Test with simple SMTP client

### Debug Mode

Enable debug logging:
```python
import logging
logging.getLogger("AlertsService").setLevel(logging.DEBUG)
```

## Testing

Run alerts system tests:
```bash
# Basic functionality test
python3 test_alerts_system.py

# Full application test
python3 src/main.py
```
