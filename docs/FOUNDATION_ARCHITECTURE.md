# TopDeck Foundation Architecture

This document describes the foundational architecture of TopDeck, including the service layer, configuration management, and logging system.

## Overview

The TopDeck foundation provides a robust, scalable architecture for building system monitoring applications. It consists of three core components:

1. **Service Layer Foundation** - Abstract base classes and management for services
2. **Configuration Management** - JSON-based configuration system with scopes
3. **Logging System** - Centralized logging with rotation and advanced features

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    TopDeck Application                      │
├─────────────────────────────────────────────────────────────┤
│                    Service Layer                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Service   │  │   Service   │  │   Service   │        │
│  │      A      │  │      B      │  │      C      │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
├─────────────────────────────────────────────────────────────┤
│                 Service Manager                             │
│  • Lifecycle Management    • Dependency Resolution         │
│  • Health Monitoring       • Error Recovery                │
├─────────────────────────────────────────────────────────────┤
│                Foundation Components                        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Service   │  │    Config   │  │   Logging   │        │
│  │    Base     │  │   System    │  │   System    │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
├─────────────────────────────────────────────────────────────┤
│                    Qt Framework                             │
└─────────────────────────────────────────────────────────────┘
```

## Service Layer Foundation

### BaseService Class

The `BaseService` class provides the foundation for all services in TopDeck:

```python
from core.service_base import BaseService, ServicePriority

class MyService(BaseService):
    def __init__(self):
        super().__init__(
            name="my_service",
            priority=ServicePriority.NORMAL,
            update_interval=5.0,
            auto_start=True
        )
    
    def collect_data(self) -> Dict[str, Any]:
        # Implement data collection logic
        return {"timestamp": datetime.now(), "data": "example"}
    
    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        # Implement configuration validation
        return True
```

### Key Features

- **Lifecycle Management**: Start, stop, restart, pause, resume
- **State Tracking**: Comprehensive state management with signals
- **Metrics Collection**: Performance and health metrics
- **Dependency Management**: Service dependencies and startup ordering
- **Error Handling**: Built-in error handling and recovery
- **Configuration**: Per-service configuration management
- **Threading**: Qt-based threading with timers

### Service States

```python
class ServiceState(Enum):
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"
    PAUSED = "paused"
```

### Service Priorities

```python
class ServicePriority(Enum):
    CRITICAL = 0    # Core services (config, logging)
    HIGH = 1        # Essential services (database)
    NORMAL = 2      # Standard services (monitoring)
    LOW = 3         # Optional services (plugins)
```

## Configuration Management

### ConfigurationManager Class

The configuration system provides hierarchical, scope-based configuration management:

```python
from core.config_system import get_config_manager

config = get_config_manager()

# Set configuration values
config.set('app.name', 'TopDeck')
config.set('services.update_interval', 2.0)

# Get configuration values
name = config.get('app.name')
interval = config.get('services.update_interval', 5.0)  # with default

# Save configuration
config.save()
```

### Configuration Scopes

1. **SYSTEM** - System-wide configuration (`/etc/topdeck/config.json`)
2. **USER** - User-specific configuration (`~/.config/topdeck/config.json`)
3. **SESSION** - Session-specific configuration (`~/.config/topdeck/session.json`)
4. **RUNTIME** - Runtime-only configuration (not persisted)

### Configuration Schema

Configuration schemas provide validation and documentation:

```python
from core.config_system import ConfigSchema, ConfigScope

schema = ConfigSchema(
    key="services.update_interval",
    data_type=float,
    default_value=2.0,
    description="Default service update interval in seconds",
    required=False,
    validator=lambda x: x > 0,
    scope=ConfigScope.USER
)

config.register_schema(schema)
```

### Features

- **Hierarchical Keys**: Dot notation support (`app.window.width`)
- **Type Validation**: Automatic type checking and conversion
- **File Watching**: Automatic reload on file changes
- **Import/Export**: Configuration backup and restore
- **Change Listeners**: Callbacks for configuration changes
- **Schema Validation**: Structured configuration validation

## Logging System

### LoggingSystem Class

The logging system provides centralized, structured logging with advanced features:

```python
from core.logging_system import get_logger, LogLevel

# Get logger
logger = get_logger("my_component")

# Log messages
logger.debug("Debug information")
logger.info("Information message")
logger.warning("Warning message")
logger.error("Error message")

# Structured logging with extra data
logger.info("User action", action="login", user_id=123, duration=0.5)
```

### Log Levels

```python
class LogLevel(Enum):
    TRACE = 5
    DEBUG = 10
    INFO = 20
    WARNING = 30
    ERROR = 40
    CRITICAL = 50
    FATAL = 60
```

### Log Formats

```python
class LogFormat(Enum):
    SIMPLE = "simple"        # Basic format
    DETAILED = "detailed"    # Detailed format with function/line
    JSON = "json"           # JSON structured format
    STRUCTURED = "structured" # Structured text format
```

### Features

- **Multiple Handlers**: Console, file, and memory handlers
- **Log Rotation**: Automatic file rotation with size limits
- **Structured Logging**: JSON and structured text formats
- **Memory Buffer**: In-memory log storage for recent entries
- **Performance Monitoring**: Logging statistics and metrics
- **Export Capabilities**: Export logs in various formats

## Service Manager

### ServiceManager Class

The service manager coordinates all services in the application:

```python
from core.service_manager import get_service_manager

manager = get_service_manager()

# Register services
manager.register_service("my_service", my_service_instance)

# Start all services
manager.start_all_services()

# Get service status
status = manager.get_service_status()

# Perform health check
health_report = manager.perform_health_check()

# Stop all services
manager.stop_all_services()
```

### Features

- **Dependency Resolution**: Automatic startup ordering based on dependencies
- **Health Monitoring**: Periodic health checks with reporting
- **Auto-restart**: Automatic restart of failed services
- **Lifecycle Hooks**: Startup and shutdown hooks
- **Statistics**: Comprehensive service statistics
- **Error Recovery**: Built-in error handling and recovery strategies

## Usage Examples

### Creating a Custom Service

```python
from core.service_base import BaseService, ServicePriority
from core.logging_system import get_logger
import psutil

class CPUMonitorService(BaseService):
    def __init__(self):
        super().__init__(
            name="cpu_monitor",
            priority=ServicePriority.NORMAL,
            update_interval=1.0,
            auto_start=True
        )
        self._logger = get_logger("cpu_monitor")
    
    def collect_data(self) -> Dict[str, Any]:
        cpu_percent = psutil.cpu_percent(interval=None)
        cpu_count = psutil.cpu_count()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "cpu_percent": cpu_percent,
            "cpu_count": cpu_count,
            "load_average": psutil.getloadavg() if hasattr(psutil, 'getloadavg') else None
        }
    
    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        if 'update_interval' in config:
            interval = config['update_interval']
            if not isinstance(interval, (int, float)) or interval <= 0:
                return False
        return True
```

### Registering and Starting Services

```python
from core.service_manager import get_service_manager

# Create service instance
cpu_service = CPUMonitorService()

# Get service manager
manager = get_service_manager()

# Register service
manager.register_service("cpu_monitor", cpu_service)

# Start all services
if manager.start_all_services():
    print("All services started successfully")
else:
    print("Some services failed to start")
```

### Configuration Management

```python
from core.config_system import get_config_manager, ConfigScope

config = get_config_manager()

# Application settings
config.set('app.name', 'TopDeck System Monitor')
config.set('app.version', '1.0.0')

# Service settings
config.set('services.cpu_monitor.enabled', True)
config.set('services.cpu_monitor.update_interval', 1.0)

# UI settings
config.set('ui.theme', 'dark')
config.set('ui.window.width', 1200)
config.set('ui.window.height', 800)

# Save configuration
config.save(ConfigScope.USER)
```

### Logging Configuration

```python
from core.logging_system import get_logging_system, LogLevel, LogFormat

logging_system = get_logging_system()

# Configure logging
logging_system.set_log_level(LogLevel.INFO)
logging_system.set_log_format(LogFormat.DETAILED)

# Enable/disable handlers
logging_system.enable_console_logging(True)
logging_system.enable_file_logging(True)

# Get logger and use it
logger = logging_system.get_logger("main")
logger.info("Application started")
```

## Best Practices

### Service Development

1. **Inherit from BaseService**: Always extend the BaseService class
2. **Implement Required Methods**: Implement `collect_data()` and `validate_configuration()`
3. **Handle Errors Gracefully**: Use try-catch blocks and proper error reporting
4. **Use Appropriate Priorities**: Set correct service priorities for startup ordering
5. **Define Dependencies**: Clearly specify service dependencies
6. **Validate Configuration**: Always validate configuration parameters

### Configuration Management

1. **Use Schemas**: Define configuration schemas for validation
2. **Hierarchical Keys**: Use dot notation for organized configuration
3. **Appropriate Scopes**: Use correct configuration scopes
4. **Default Values**: Always provide sensible default values
5. **Change Listeners**: Use change listeners for dynamic configuration updates

### Logging

1. **Appropriate Levels**: Use correct log levels for different message types
2. **Structured Data**: Include relevant context in log messages
3. **Performance**: Avoid excessive logging in performance-critical code
4. **Error Context**: Include stack traces and context for errors
5. **Log Rotation**: Configure appropriate log rotation settings

## Integration

The foundation components are designed to work together seamlessly:

1. **Services use Configuration**: Services automatically load their configuration
2. **Services use Logging**: All services have built-in logging capabilities
3. **Manager coordinates everything**: Service manager handles lifecycle and dependencies
4. **Qt Integration**: All components integrate with Qt's event system

This foundation provides a solid base for building robust, scalable system monitoring applications with TopDeck.
