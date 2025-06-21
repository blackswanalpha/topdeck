"""Abstract base classes for the service layer foundation."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Callable, Type
from enum import Enum
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime

from PyQt6.QtCore import QObject, QTimer, pyqtSignal, QThread
from PyQt6.QtWidgets import QApplication

from core.logger import get_logger


class ServiceState(Enum):
    """Service lifecycle states."""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"
    PAUSED = "paused"


class ServicePriority(Enum):
    """Service priority levels for startup order."""
    CRITICAL = 0    # Core services (config, logging)
    HIGH = 1        # Essential services (database)
    NORMAL = 2      # Standard services (monitoring)
    LOW = 3         # Optional services (plugins)


@dataclass
class ServiceMetrics:
    """Service performance and health metrics."""
    start_time: Optional[datetime] = None
    last_update: Optional[datetime] = None
    update_count: int = 0
    error_count: int = 0
    average_update_time: float = 0.0
    memory_usage: int = 0
    cpu_usage: float = 0.0
    health_score: float = 100.0
    
    def record_update(self, duration: float) -> None:
        """Record a successful update operation."""
        self.last_update = datetime.now()
        self.update_count += 1
        
        # Calculate rolling average
        if self.average_update_time == 0:
            self.average_update_time = duration
        else:
            self.average_update_time = (self.average_update_time * 0.9) + (duration * 0.1)
    
    def record_error(self) -> None:
        """Record an error occurrence."""
        self.error_count += 1
        # Reduce health score based on error frequency
        error_rate = self.error_count / max(self.update_count, 1)
        self.health_score = max(0, 100 - (error_rate * 100))


class ServiceDependency:
    """Represents a dependency between services."""
    
    def __init__(self, service_name: str, required: bool = True, 
                 timeout: float = 30.0):
        """Initialize service dependency.
        
        Args:
            service_name: Name of the dependent service
            required: Whether this dependency is required for startup
            timeout: Maximum time to wait for dependency
        """
        self.service_name = service_name
        self.required = required
        self.timeout = timeout


class BaseServiceMeta(type(QObject), type(ABC)):
    """Metaclass to resolve QObject and ABC conflicts."""
    pass


class BaseService(QObject, ABC, metaclass=BaseServiceMeta):
    """Abstract base class for all services in TopDeck.
    
    Provides common functionality for service lifecycle management,
    configuration, logging, error handling, and metrics collection.
    """
    
    # Signals
    state_changed = pyqtSignal(str, ServiceState)  # service_name, new_state
    data_updated = pyqtSignal(str, dict)  # service_name, data
    error_occurred = pyqtSignal(str, str, Exception)  # service_name, message, exception
    metrics_updated = pyqtSignal(str, ServiceMetrics)  # service_name, metrics
    
    def __init__(self, name: str, priority: ServicePriority = ServicePriority.NORMAL,
                 update_interval: float = 5.0, auto_start: bool = True):
        """Initialize base service.
        
        Args:
            name: Unique service name
            priority: Service priority for startup ordering
            update_interval: Data update interval in seconds
            auto_start: Whether to start automatically with service manager
        """
        super().__init__()
        
        self._name = name
        self._priority = priority
        self._update_interval = update_interval
        self._auto_start = auto_start
        
        # State management
        self._state = ServiceState.STOPPED
        self._state_lock = threading.RLock()
        
        # Dependencies
        self._dependencies: List[ServiceDependency] = []
        self._dependents: List[str] = []
        
        # Metrics and monitoring
        self._metrics = ServiceMetrics()
        self._last_data: Optional[Dict[str, Any]] = None
        
        # Threading and timers
        self._update_timer: Optional[QTimer] = None
        self._worker_thread: Optional[QThread] = None
        
        # Configuration and logging
        self._logger = get_logger(f"service.{name}")
        self._config: Dict[str, Any] = {}
        
        # Lifecycle hooks
        self._startup_hooks: List[Callable] = []
        self._shutdown_hooks: List[Callable] = []
        
        self._logger.debug(f"Initialized service: {name}")
    
    # Properties
    @property
    def name(self) -> str:
        """Get service name."""
        return self._name
    
    @property
    def priority(self) -> ServicePriority:
        """Get service priority."""
        return self._priority
    
    @property
    def state(self) -> ServiceState:
        """Get current service state."""
        with self._state_lock:
            return self._state
    
    @property
    def is_running(self) -> bool:
        """Check if service is running."""
        return self.state == ServiceState.RUNNING
    
    @property
    def is_healthy(self) -> bool:
        """Check if service is healthy."""
        return self._metrics.health_score > 50.0
    
    @property
    def metrics(self) -> ServiceMetrics:
        """Get service metrics."""
        return self._metrics
    
    @property
    def last_data(self) -> Optional[Dict[str, Any]]:
        """Get last collected data."""
        return self._last_data
    
    # Abstract methods
    @abstractmethod
    def collect_data(self) -> Dict[str, Any]:
        """Collect service-specific data.
        
        Returns:
            Dictionary containing collected data
            
        Raises:
            Exception: If data collection fails
        """
        pass
    
    @abstractmethod
    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        """Validate service configuration.
        
        Args:
            config: Configuration dictionary to validate
            
        Returns:
            True if configuration is valid, False otherwise
        """
        pass
    
    # Lifecycle management
    def start(self) -> bool:
        """Start the service.
        
        Returns:
            True if started successfully, False otherwise
        """
        with self._state_lock:
            if self._state in [ServiceState.RUNNING, ServiceState.STARTING]:
                self._logger.warning(f"Service {self._name} already running or starting")
                return True
            
            self._set_state(ServiceState.STARTING)
        
        try:
            self._logger.info(f"Starting service: {self._name}")
            
            # Check dependencies
            if not self._check_dependencies():
                self._set_state(ServiceState.ERROR)
                return False
            
            # Run startup hooks
            for hook in self._startup_hooks:
                try:
                    hook()
                except Exception as e:
                    self._logger.error(f"Startup hook failed: {e}")
            
            # Initialize service-specific components
            if not self._initialize():
                self._set_state(ServiceState.ERROR)
                return False
            
            # Start update timer
            self._start_update_timer()
            
            # Record start time
            self._metrics.start_time = datetime.now()
            
            self._set_state(ServiceState.RUNNING)
            self._logger.info(f"Service {self._name} started successfully")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to start service {self._name}: {e}")
            self._set_state(ServiceState.ERROR)
            self.error_occurred.emit(self._name, f"Startup failed: {e}", e)
            return False
    
    def stop(self) -> bool:
        """Stop the service.
        
        Returns:
            True if stopped successfully, False otherwise
        """
        with self._state_lock:
            if self._state in [ServiceState.STOPPED, ServiceState.STOPPING]:
                self._logger.warning(f"Service {self._name} already stopped or stopping")
                return True
            
            self._set_state(ServiceState.STOPPING)
        
        try:
            self._logger.info(f"Stopping service: {self._name}")
            
            # Stop update timer
            self._stop_update_timer()
            
            # Run shutdown hooks
            for hook in self._shutdown_hooks:
                try:
                    hook()
                except Exception as e:
                    self._logger.error(f"Shutdown hook failed: {e}")
            
            # Cleanup service-specific components
            self._cleanup()
            
            self._set_state(ServiceState.STOPPED)
            self._logger.info(f"Service {self._name} stopped successfully")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to stop service {self._name}: {e}")
            self.error_occurred.emit(self._name, f"Shutdown failed: {e}", e)
            return False
    
    def restart(self) -> bool:
        """Restart the service.
        
        Returns:
            True if restarted successfully, False otherwise
        """
        self._logger.info(f"Restarting service: {self._name}")
        return self.stop() and self.start()
    
    def pause(self) -> bool:
        """Pause the service (stop updates but keep initialized).
        
        Returns:
            True if paused successfully, False otherwise
        """
        if self._state != ServiceState.RUNNING:
            return False
        
        self._stop_update_timer()
        self._set_state(ServiceState.PAUSED)
        self._logger.info(f"Service {self._name} paused")
        return True
    
    def resume(self) -> bool:
        """Resume the service from paused state.
        
        Returns:
            True if resumed successfully, False otherwise
        """
        if self._state != ServiceState.PAUSED:
            return False
        
        self._start_update_timer()
        self._set_state(ServiceState.RUNNING)
        self._logger.info(f"Service {self._name} resumed")
        return True
    
    # Configuration management
    def configure(self, config: Dict[str, Any]) -> bool:
        """Configure the service.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            True if configured successfully, False otherwise
        """
        try:
            if not self.validate_configuration(config):
                self._logger.error(f"Invalid configuration for service {self._name}")
                return False
            
            self._config = config.copy()
            
            # Update update interval if specified
            if 'update_interval' in config:
                self._update_interval = config['update_interval']
                if self._update_timer and self._update_timer.isActive():
                    self._update_timer.setInterval(int(self._update_interval * 1000))
            
            self._logger.info(f"Service {self._name} configured successfully")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to configure service {self._name}: {e}")
            return False
    
    def get_config(self, key: str = None, default: Any = None) -> Any:
        """Get configuration value.
        
        Args:
            key: Configuration key (dot notation supported)
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        if key is None:
            return self._config.copy()
        
        # Support dot notation for nested keys
        keys = key.split('.')
        value = self._config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    # Dependency management
    def add_dependency(self, dependency: ServiceDependency) -> None:
        """Add a service dependency.
        
        Args:
            dependency: Service dependency to add
        """
        self._dependencies.append(dependency)
        self._logger.debug(f"Added dependency: {dependency.service_name}")
    
    def add_dependent(self, service_name: str) -> None:
        """Add a dependent service.
        
        Args:
            service_name: Name of dependent service
        """
        if service_name not in self._dependents:
            self._dependents.append(service_name)
            self._logger.debug(f"Added dependent: {service_name}")
    
    def get_dependencies(self) -> List[ServiceDependency]:
        """Get list of service dependencies."""
        return self._dependencies.copy()
    
    def get_dependents(self) -> List[str]:
        """Get list of dependent services."""
        return self._dependents.copy()
    
    # Lifecycle hooks
    def add_startup_hook(self, hook: Callable) -> None:
        """Add a startup hook function."""
        self._startup_hooks.append(hook)
    
    def add_shutdown_hook(self, hook: Callable) -> None:
        """Add a shutdown hook function."""
        self._shutdown_hooks.append(hook)
    
    # Data collection and updates
    def update_data(self) -> None:
        """Update service data (called by timer)."""
        if self._state != ServiceState.RUNNING:
            return
        
        start_time = time.time()
        
        try:
            # Collect new data
            data = self.collect_data()
            
            # Store data
            self._last_data = data
            
            # Record metrics
            duration = time.time() - start_time
            self._metrics.record_update(duration)
            
            # Emit signals
            self.data_updated.emit(self._name, data)
            self.metrics_updated.emit(self._name, self._metrics)
            
        except Exception as e:
            self._metrics.record_error()
            self._logger.error(f"Data update failed for {self._name}: {e}")
            self.error_occurred.emit(self._name, f"Data update failed: {e}", e)
    
    def force_update(self) -> Dict[str, Any]:
        """Force immediate data update.
        
        Returns:
            Updated data dictionary
        """
        self.update_data()
        return self._last_data or {}
    
    # Internal methods
    def _set_state(self, new_state: ServiceState) -> None:
        """Set service state and emit signal."""
        with self._state_lock:
            old_state = self._state
            self._state = new_state
            
            if old_state != new_state:
                self._logger.debug(f"Service {self._name} state: {old_state.value} -> {new_state.value}")
                self.state_changed.emit(self._name, new_state)
    
    def _check_dependencies(self) -> bool:
        """Check if all dependencies are satisfied."""
        # Avoid circular import by importing here
        try:
            from core.service_manager import get_service_manager
            service_manager = get_service_manager()
        except ImportError:
            # If service manager not available, assume dependencies are met
            return True

        for dep in self._dependencies:
            service = service_manager.get_service(dep.service_name)

            if service is None:
                if dep.required:
                    self._logger.error(f"Required dependency not found: {dep.service_name}")
                    return False
                else:
                    self._logger.warning(f"Optional dependency not found: {dep.service_name}")
                    continue

            if not service.is_running:
                if dep.required:
                    self._logger.error(f"Required dependency not running: {dep.service_name}")
                    return False
                else:
                    self._logger.warning(f"Optional dependency not running: {dep.service_name}")

        return True
    
    def _start_update_timer(self) -> None:
        """Start the update timer."""
        if self._update_timer is None:
            self._update_timer = QTimer()
            self._update_timer.timeout.connect(self.update_data)
        
        interval_ms = int(self._update_interval * 1000)
        self._update_timer.start(interval_ms)
        self._logger.debug(f"Started update timer with {interval_ms}ms interval")
    
    def _stop_update_timer(self) -> None:
        """Stop the update timer."""
        if self._update_timer and self._update_timer.isActive():
            self._update_timer.stop()
            self._logger.debug("Stopped update timer")
    
    def _initialize(self) -> bool:
        """Initialize service-specific components.
        
        Override in subclasses for custom initialization.
        
        Returns:
            True if initialization successful, False otherwise
        """
        return True
    
    def _cleanup(self) -> None:
        """Cleanup service-specific components.
        
        Override in subclasses for custom cleanup.
        """
        pass
    
    def __str__(self) -> str:
        """String representation of service."""
        return f"Service({self._name}, {self._state.value}, priority={self._priority.value})"
    
    def __repr__(self) -> str:
        """Detailed string representation of service."""
        return (f"Service(name='{self._name}', state={self._state.value}, "
                f"priority={self._priority.value}, interval={self._update_interval}s, "
                f"health={self._metrics.health_score:.1f}%)")


class ServiceRegistry:
    """Registry for service types and factory functions."""
    
    def __init__(self):
        """Initialize service registry."""
        self._service_types: Dict[str, Type[BaseService]] = {}
        self._factories: Dict[str, Callable[..., BaseService]] = {}
        self._logger = get_logger("service.registry")
    
    def register_service_type(self, name: str, service_class: Type[BaseService]) -> None:
        """Register a service type.
        
        Args:
            name: Service type name
            service_class: Service class
        """
        self._service_types[name] = service_class
        self._logger.debug(f"Registered service type: {name}")
    
    def register_factory(self, name: str, factory: Callable[..., BaseService]) -> None:
        """Register a service factory function.
        
        Args:
            name: Service type name
            factory: Factory function
        """
        self._factories[name] = factory
        self._logger.debug(f"Registered service factory: {name}")
    
    def create_service(self, service_type: str, name: str, **kwargs) -> Optional[BaseService]:
        """Create a service instance.
        
        Args:
            service_type: Type of service to create
            name: Service instance name
            **kwargs: Additional arguments for service creation
            
        Returns:
            Service instance or None if creation failed
        """
        try:
            # Try factory first
            if service_type in self._factories:
                return self._factories[service_type](name, **kwargs)
            
            # Try direct class instantiation
            if service_type in self._service_types:
                service_class = self._service_types[service_type]
                return service_class(name, **kwargs)
            
            self._logger.error(f"Unknown service type: {service_type}")
            return None
            
        except Exception as e:
            self._logger.error(f"Failed to create service {name} of type {service_type}: {e}")
            return None
    
    def get_service_types(self) -> List[str]:
        """Get list of registered service types."""
        return list(self._service_types.keys()) + list(self._factories.keys())


# Global service registry
service_registry = ServiceRegistry()
