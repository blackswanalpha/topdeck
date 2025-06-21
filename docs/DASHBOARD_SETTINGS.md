# TopDeck Dashboard & Settings System

The TopDeck Dashboard & Settings System provides a comprehensive system overview dashboard with customizable widgets and a centralized configuration management interface for all application settings.

## Features

### 📊 Dashboard System
- **Customizable Layouts**: Create and manage multiple dashboard layouts
- **Widget System**: Flexible widget framework with multiple types
- **Real-Time Data**: Live data integration from all monitoring services
- **Grid-Based Layout**: Responsive grid system with drag-and-drop positioning
- **Multiple Widget Types**: Metric, Progress, Chart, Gauge, and custom widgets

### ⚙️ Settings Management
- **Hierarchical Configuration**: Organized settings by scope and category
- **Multiple Input Types**: String, number, boolean, choice, range, and file inputs
- **Validation System**: Built-in validation with custom validators
- **Import/Export**: Settings backup and restore functionality
- **Live Updates**: Real-time configuration changes with restart notifications

### 🎛️ Advanced Features
- **Widget Data Sources**: Connect widgets to any service metric
- **Setting Scopes**: Application, UI, Monitoring, Notifications, Plugins, Advanced
- **Default Layouts**: Pre-configured system overview dashboard
- **Responsive Design**: Adaptive layout for different screen sizes

## Architecture

### Dashboard Framework (`src/core/dashboard_framework.py`)

Core framework for dashboard widgets and layouts:

```python
# Core classes
class DashboardLayout           # Layout definition with widgets
class WidgetConfig             # Widget configuration and settings
class DashboardWidget          # Base widget class
class MetricWidget             # Single metric display widget
class ProgressWidget           # Progress bar widget

# Enums
class WidgetType              # Metric, Progress, Chart, Gauge, etc.
class WidgetSize              # Small, Medium, Large, Wide, Tall, XL
```

### Settings Framework (`src/core/settings_framework.py`)

Comprehensive settings management system:

```python
# Core classes
class SettingDefinition        # Setting metadata and validation
class SettingsManager          # Central settings management
class SettingWidget            # Base setting input widget
class StringSettingWidget      # String input widget
class NumberSettingWidget      # Numeric input widget
class BooleanSettingWidget     # Checkbox widget
class ChoiceSettingWidget      # Dropdown selection widget
class RangeSettingWidget       # Slider widget

# Enums
class SettingType             # String, Integer, Boolean, Choice, etc.
class SettingScope            # Application, UI, Monitoring, etc.
```

### Dashboard Service (`src/services/dashboard_service.py`)

Service for dashboard management:

```python
class DashboardService(BaseService):
    def create_layout(name, description, grid_rows, grid_cols) -> str
    def update_layout(layout_id, **kwargs) -> bool
    def delete_layout(layout_id) -> bool
    def set_current_layout(layout_id) -> bool
    def add_widget(layout_id, widget_config) -> bool
    def update_widget(layout_id, widget_id, widget_config) -> bool
    def remove_widget(layout_id, widget_id) -> bool
```

### UI Components

- **Dashboard View** (`src/ui/views/dashboard_view.py`): Main dashboard interface
- **Settings View** (`src/ui/views/settings_view.py`): Settings management interface

## Dashboard System

### Widget Types

#### 1. Metric Widget
Displays a single metric value with optional thresholds:

```python
WidgetConfig(
    id="cpu_usage",
    title="CPU Usage",
    widget_type=WidgetType.METRIC,
    size=WidgetSize.SMALL,
    position=(0, 0),
    data_source="cpu.usage_percent",
    settings={
        'unit': '%',
        'precision': 1,
        'warning_threshold': 80,
        'critical_threshold': 90
    }
)
```

#### 2. Progress Widget
Displays progress bars with color coding:

```python
WidgetConfig(
    id="memory_usage",
    title="Memory Usage",
    widget_type=WidgetType.PROGRESS,
    size=WidgetSize.MEDIUM,
    position=(0, 1),
    data_source="memory.percent",
    settings={
        'details_format': 'Memory: {value}%'
    }
)
```

#### 3. Chart Widget (Future)
Time-series charts and graphs:

```python
WidgetConfig(
    id="cpu_history",
    title="CPU History",
    widget_type=WidgetType.CHART,
    size=WidgetSize.LARGE,
    position=(1, 0),
    data_source="cpu.usage_percent",
    settings={
        'chart_type': 'line',
        'time_range': '1h',
        'update_interval': 5000
    }
)
```

### Widget Sizes

Available widget sizes for grid layout:

- **SMALL** (1x1): Single metric displays
- **MEDIUM** (2x1): Progress bars, dual metrics
- **LARGE** (2x2): Charts, detailed displays
- **WIDE** (3x1): Horizontal lists, timelines
- **TALL** (1x3): Vertical lists, gauges
- **EXTRA_LARGE** (3x2): Complex dashboards

### Data Sources

Widgets can connect to any service metric using dot notation:

```
cpu.usage_percent           # CPU usage percentage
memory.percent              # Memory usage percentage
memory.available            # Available memory in bytes
disk.usage_percent          # Disk usage percentage
network.bytes_sent          # Network bytes sent
network.bytes_recv          # Network bytes received
sensors.temperatures.cpu    # CPU temperature
processes.count             # Number of processes
alerts.active_count         # Number of active alerts
```

### Layout Management

#### Creating Layouts

```python
# Create new layout
layout_id = dashboard_service.create_layout(
    name="System Performance",
    description="Performance monitoring dashboard",
    grid_rows=6,
    grid_cols=4
)

# Add widgets to layout
widget_config = WidgetConfig(...)
dashboard_service.add_widget(layout_id, widget_config)

# Set as current layout
dashboard_service.set_current_layout(layout_id)
```

#### Default Layout

TopDeck includes a default "System Overview" layout with:

1. **CPU Usage** (Progress) - Shows current CPU utilization
2. **Memory Usage** (Progress) - Shows current memory utilization
3. **Disk Usage** (Metric) - Shows disk space usage
4. **Network Sent** (Metric) - Shows network bytes sent

### Storage

Dashboard data is stored in:
- **Layouts**: `~/.local/share/topdeck/dashboard_layouts.json`

## Settings System

### Setting Scopes

Settings are organized into logical scopes:

#### 1. Application Settings
- Application name and version
- Core application behavior
- Read-only system information

#### 2. User Interface Settings
- Theme and appearance
- Sidebar width and behavior
- Auto-refresh settings
- Notification preferences

#### 3. Monitoring Settings
- Service refresh intervals
- Alert thresholds
- Data collection settings

#### 4. Notifications Settings
- Notification channel configuration
- Email and webhook settings
- Sound notification preferences

#### 5. Plugin Settings
- Plugin system configuration
- Auto-loading preferences
- Plugin-specific settings

#### 6. Advanced Settings
- Logging configuration
- Database paths
- Debug options
- Performance tuning

### Setting Types

#### String Settings
Text input with optional validation:

```python
SettingDefinition(
    key="app.name",
    name="Application Name",
    description="Name of the application",
    setting_type=SettingType.STRING,
    scope=SettingScope.APPLICATION,
    default_value="TopDeck"
)
```

#### Numeric Settings
Integer or float inputs with range validation:

```python
SettingDefinition(
    key="ui.sidebar_width",
    name="Sidebar Width",
    description="Width of the sidebar in pixels",
    setting_type=SettingType.INTEGER,
    scope=SettingScope.USER_INTERFACE,
    default_value=200,
    min_value=150,
    max_value=400
)
```

#### Boolean Settings
Checkbox inputs for true/false values:

```python
SettingDefinition(
    key="ui.auto_refresh",
    name="Auto Refresh",
    description="Automatically refresh data",
    setting_type=SettingType.BOOLEAN,
    scope=SettingScope.USER_INTERFACE,
    default_value=True
)
```

#### Choice Settings
Dropdown selection from predefined options:

```python
SettingDefinition(
    key="app.theme",
    name="Theme",
    description="Application theme",
    setting_type=SettingType.CHOICE,
    scope=SettingScope.USER_INTERFACE,
    default_value="default",
    choices=["default", "dark", "light", "blue"]
)
```

#### Range Settings
Slider input for numeric ranges:

```python
SettingDefinition(
    key="monitoring.alert_thresholds.cpu_percent",
    name="CPU Alert Threshold",
    description="CPU usage percentage threshold for alerts",
    setting_type=SettingType.RANGE,
    scope=SettingScope.MONITORING,
    default_value=80,
    min_value=50,
    max_value=95,
    step=5
)
```

### Setting Features

#### Validation
Built-in and custom validation:

```python
def validate_port(value):
    return 1 <= value <= 65535

SettingDefinition(
    key="network.port",
    name="Network Port",
    setting_type=SettingType.INTEGER,
    validator=validate_port,
    min_value=1,
    max_value=65535
)
```

#### Restart Requirements
Settings that require application restart:

```python
SettingDefinition(
    key="logging.level",
    name="Log Level",
    setting_type=SettingType.CHOICE,
    requires_restart=True,
    choices=["DEBUG", "INFO", "WARNING", "ERROR"]
)
```

#### Advanced Settings
Settings hidden by default:

```python
SettingDefinition(
    key="database.connection_pool_size",
    name="Connection Pool Size",
    setting_type=SettingType.INTEGER,
    advanced=True,
    default_value=10
)
```

### Settings Management

#### Getting/Setting Values

```python
from core.settings_framework import get_settings_manager

settings = get_settings_manager()

# Get setting value
theme = settings.get_value("app.theme", "default")

# Set setting value
settings.set_value("app.theme", "dark")

# Reset to default
settings.reset_to_default("app.theme")
```

#### Import/Export

```python
# Export settings
settings.export_settings("/path/to/backup.json")

# Import settings
settings.import_settings("/path/to/backup.json")
```

### Default Settings

TopDeck includes comprehensive default settings:

#### Application
- **app.name**: "TopDeck"
- **app.theme**: "default"

#### User Interface
- **ui.sidebar_width**: 200
- **ui.auto_refresh**: true
- **ui.show_notifications**: true

#### Monitoring
- **monitoring.refresh_intervals.disk**: 5000ms
- **monitoring.refresh_intervals.processes**: 2000ms
- **monitoring.refresh_intervals.network**: 1000ms
- **monitoring.alert_thresholds.cpu_percent**: 80%
- **monitoring.alert_thresholds.memory_percent**: 85%

#### Notifications
- **notifications.desktop.enabled**: true
- **notifications.sound.enabled**: true
- **notifications.email.enabled**: false

#### Plugins
- **plugins.enabled**: true
- **plugins.auto_load**: true

#### Advanced
- **logging.level**: "INFO"
- **database.path**: "~/.local/share/topdeck/notes.db"

## Usage Examples

### Creating Custom Dashboard

```python
from services.dashboard_service import DashboardService
from core.dashboard_framework import WidgetConfig, WidgetType, WidgetSize

# Get dashboard service
dashboard_service = service_manager.get_service("dashboard")

# Create new layout
layout_id = dashboard_service.create_layout(
    name="Network Monitoring",
    description="Network performance dashboard"
)

# Add network widgets
widgets = [
    WidgetConfig(
        id="network_sent",
        title="Bytes Sent",
        widget_type=WidgetType.METRIC,
        size=WidgetSize.SMALL,
        position=(0, 0),
        data_source="network.bytes_sent",
        settings={'unit': 'MB', 'precision': 2}
    ),
    WidgetConfig(
        id="network_recv",
        title="Bytes Received",
        widget_type=WidgetType.METRIC,
        size=WidgetSize.SMALL,
        position=(0, 1),
        data_source="network.bytes_recv",
        settings={'unit': 'MB', 'precision': 2}
    ),
    WidgetConfig(
        id="network_speed",
        title="Network Speed",
        widget_type=WidgetType.PROGRESS,
        size=WidgetSize.MEDIUM,
        position=(1, 0),
        data_source="network.speed_mbps",
        settings={'details_format': '{value} Mbps'}
    )
]

# Add widgets to layout
for widget in widgets:
    dashboard_service.add_widget(layout_id, widget)

# Set as current layout
dashboard_service.set_current_layout(layout_id)
```

### Custom Setting Registration

```python
from core.settings_framework import get_settings_manager, SettingDefinition, SettingType, SettingScope

settings = get_settings_manager()

# Register custom setting
custom_setting = SettingDefinition(
    key="custom.feature_enabled",
    name="Enable Custom Feature",
    description="Enable the custom feature functionality",
    setting_type=SettingType.BOOLEAN,
    scope=SettingScope.APPLICATION,
    default_value=False
)

settings.register_setting(custom_setting)

# Use the setting
if settings.get_value("custom.feature_enabled"):
    # Enable custom feature
    pass
```

### Widget Data Integration

```python
from core.dashboard_framework import MetricWidget, WidgetConfig

# Create widget with custom data source
widget_config = WidgetConfig(
    id="custom_metric",
    title="Custom Metric",
    widget_type=WidgetType.METRIC,
    size=WidgetSize.SMALL,
    position=(0, 0),
    data_source="custom_service.metric_name"
)

widget = MetricWidget(widget_config)

# Update with data
data = {
    'custom_service': {
        'metric_name': 42.5
    }
}

widget.update_data(data)
```

## Integration

### Service Integration

Dashboard widgets automatically integrate with all TopDeck services:

- **CPU Service**: cpu.usage_percent, cpu.frequency, cpu.cores
- **Memory Service**: memory.percent, memory.available, memory.used
- **Disk Service**: disk.usage_percent, disk.free, disk.total
- **Network Service**: network.bytes_sent, network.bytes_recv
- **Sensor Service**: sensors.temperatures.*, sensors.fans.*
- **Process Service**: processes.count, processes.cpu_top
- **Alerts Service**: alerts.active_count, alerts.total_today

### Plugin Integration

Plugins can extend both dashboard and settings:

```python
# Plugin can register custom widgets
def register_dashboard_widgets():
    return [
        WidgetConfig(
            id="plugin_widget",
            title="Plugin Widget",
            widget_type=WidgetType.METRIC,
            data_source="plugin_service.metric"
        )
    ]

# Plugin can register custom settings
def register_plugin_settings():
    return [
        SettingDefinition(
            key="plugin.enabled",
            name="Enable Plugin",
            setting_type=SettingType.BOOLEAN,
            scope=SettingScope.PLUGINS
        )
    ]
```

## Configuration

### Dashboard Configuration

Dashboard service configuration in `config.json`:

```json
{
  "dashboard": {
    "refresh_interval": 10000,
    "max_layouts": 10,
    "default_grid_rows": 6,
    "default_grid_cols": 4,
    "widget_animation": true
  }
}
```

### Settings Configuration

Settings system configuration:

```json
{
  "settings": {
    "auto_save": true,
    "backup_on_change": true,
    "show_advanced_by_default": false,
    "validation_strict": true
  }
}
```

## Troubleshooting

### Common Issues

1. **Widgets Not Updating**
   - Check data source path
   - Verify service is running
   - Check widget refresh interval

2. **Settings Not Saving**
   - Check file permissions
   - Verify configuration directory exists
   - Check for validation errors

3. **Layout Not Loading**
   - Check layout file integrity
   - Verify widget configurations
   - Check for missing data sources

### Debug Mode

Enable debug logging for dashboard and settings:

```python
import logging
logging.getLogger("DashboardService").setLevel(logging.DEBUG)
logging.getLogger("SettingsManager").setLevel(logging.DEBUG)
```

## Testing

Test dashboard and settings functionality:

```bash
# Test basic functionality
python3 -c "
import sys; sys.path.insert(0, 'src')
from core.dashboard_framework import DashboardLayout
from core.settings_framework import get_settings_manager
print('✓ Dashboard and Settings systems working')
"

# Run full application
python3 src/main.py
```
