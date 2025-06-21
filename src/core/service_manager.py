"""Service manager for coordinating all services in TopDeck."""

import threading
import time
from typing import Dict, List, Optional, Set, Callable, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from core.service_base import BaseService, ServiceState, ServicePriority, ServiceDependency
from core.logger import get_logger
from core.config_manager import config


class ServiceManagerState(Enum):
    """Service manager states."""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"


@dataclass
class ServiceInfo:
    """Information about a registered service."""
    service: BaseService
    auto_start: bool
    startup_order: int
    dependencies: List[str]
    dependents: List[str]
    last_health_check: Optional[datetime] = None
    health_status: bool = True
    restart_count: int = 0
    last_restart: Optional[datetime] = None


class ServiceManager(QObject):
    """Centralized service manager for TopDeck application."""
    
    # Signals
    service_registered = pyqtSignal(str)  # service_name
    service_unregistered = pyqtSignal(str)  # service_name
    service_started = pyqtSignal(str)  # service_name
    service_stopped = pyqtSignal(str)  # service_name
    service_failed = pyqtSignal(str, str)  # service_name, error_message
    all_services_started = pyqtSignal()
    all_services_stopped = pyqtSignal()
    health_check_completed = pyqtSignal(dict)  # health_report
    
    def __init__(self):
        """Initialize service manager."""
        super().__init__()
        
        self._services: Dict[str, ServiceInfo] = {}
        self._state = ServiceManagerState.STOPPED
        self._lock = threading.RLock()
        self._logger = get_logger("service_manager")
        
        # Configuration
        self._config = config
        self._auto_start_enabled = True
        self._health_check_interval = 30.0  # seconds
        self._max_restart_attempts = 3
        self._restart_cooldown = 60.0  # seconds
        
        # Health monitoring
        self._health_timer: Optional[QTimer] = None
        self._health_enabled = True
        
        # Startup/shutdown hooks
        self._startup_hooks: List[Callable] = []
        self._shutdown_hooks: List[Callable] = []
        
        # Statistics
        self._stats = {
            'total_services': 0,
            'running_services': 0,
            'failed_services': 0,
            'total_restarts': 0,
            'start_time': None,
            'last_health_check': None
        }
        
        self._logger.info("Service manager initialized")
    
    @property
    def state(self) -> ServiceManagerState:
        """Get service manager state."""
        return self._state
    
    @property
    def is_running(self) -> bool:
        """Check if service manager is running."""
        return self._state == ServiceManagerState.RUNNING
    
    def register_service(self, name: str, service: BaseService,
                        auto_start: bool = None, dependencies: List[str] = None) -> bool:
        """Register a service with the manager.
        
        Args:
            name: Unique service name
            service: Service instance
            auto_start: Whether to auto-start (uses service default if None)
            dependencies: List of dependency service names
            
        Returns:
            True if registered successfully, False otherwise
        """
        with self._lock:
            if name in self._services:
                self._logger.warning(f"Service {name} already registered")
                return False
            
            try:
                # Determine auto-start setting
                if auto_start is None:
                    auto_start = getattr(service, '_auto_start', True)
                
                # Get dependencies
                if dependencies is None:
                    dependencies = [dep.service_name for dep in service.get_dependencies()]
                
                # Calculate startup order based on priority and dependencies
                startup_order = self._calculate_startup_order(service.priority, dependencies)
                
                # Create service info
                service_info = ServiceInfo(
                    service=service,
                    auto_start=auto_start,
                    startup_order=startup_order,
                    dependencies=dependencies,
                    dependents=[]
                )
                
                # Connect service signals
                service.state_changed.connect(self._on_service_state_changed)
                service.error_occurred.connect(self._on_service_error)
                
                # Register service
                self._services[name] = service_info
                
                # Update dependent services
                self._update_dependents(name, dependencies)
                
                # Update statistics
                self._stats['total_services'] = len(self._services)
                
                self._logger.info(f"Registered service: {name} (auto_start={auto_start})")
                self.service_registered.emit(name)
                
                return True
                
            except Exception as e:
                self._logger.error(f"Failed to register service {name}: {e}")
                return False
    
    def unregister_service(self, name: str, stop_first: bool = True) -> bool:
        """Unregister a service from the manager.
        
        Args:
            name: Service name
            stop_first: Whether to stop service before unregistering
            
        Returns:
            True if unregistered successfully, False otherwise
        """
        with self._lock:
            if name not in self._services:
                self._logger.warning(f"Service {name} not registered")
                return False
            
            try:
                service_info = self._services[name]
                
                # Stop service if requested and running
                if stop_first and service_info.service.is_running:
                    self.stop_service(name)
                
                # Disconnect signals
                service_info.service.state_changed.disconnect()
                service_info.service.error_occurred.disconnect()
                
                # Remove from dependents of other services
                for dep_name in service_info.dependencies:
                    if dep_name in self._services:
                        dep_info = self._services[dep_name]
                        if name in dep_info.dependents:
                            dep_info.dependents.remove(name)
                
                # Remove service
                del self._services[name]
                
                # Update statistics
                self._stats['total_services'] = len(self._services)
                
                self._logger.info(f"Unregistered service: {name}")
                self.service_unregistered.emit(name)
                
                return True
                
            except Exception as e:
                self._logger.error(f"Failed to unregister service {name}: {e}")
                return False
    
    def get_service(self, name: str) -> Optional[BaseService]:
        """Get a registered service.
        
        Args:
            name: Service name
            
        Returns:
            Service instance or None if not found
        """
        with self._lock:
            service_info = self._services.get(name)
            return service_info.service if service_info else None
    
    def get_service_info(self, name: str) -> Optional[ServiceInfo]:
        """Get service information.
        
        Args:
            name: Service name
            
        Returns:
            Service info or None if not found
        """
        with self._lock:
            return self._services.get(name)
    
    def list_services(self) -> List[str]:
        """Get list of registered service names."""
        with self._lock:
            return list(self._services.keys())
    
    def start_service(self, name: str, force: bool = False) -> bool:
        """Start a specific service.
        
        Args:
            name: Service name
            force: Whether to force start even if dependencies not met
            
        Returns:
            True if started successfully, False otherwise
        """
        with self._lock:
            if name not in self._services:
                self._logger.error(f"Service {name} not registered")
                return False
            
            service_info = self._services[name]
            service = service_info.service
            
            if service.is_running:
                self._logger.info(f"Service {name} already running")
                return True
            
            try:
                # Check dependencies unless forced
                if not force and not self._check_dependencies(name):
                    self._logger.error(f"Dependencies not met for service {name}")
                    return False
                
                # Start service
                if service.start():
                    self._logger.info(f"Started service: {name}")
                    self.service_started.emit(name)
                    self._update_running_count()
                    return True
                else:
                    self._logger.error(f"Failed to start service: {name}")
                    return False
                
            except Exception as e:
                self._logger.error(f"Exception starting service {name}: {e}")
                return False
    
    def stop_service(self, name: str, stop_dependents: bool = True) -> bool:
        """Stop a specific service.
        
        Args:
            name: Service name
            stop_dependents: Whether to stop dependent services first
            
        Returns:
            True if stopped successfully, False otherwise
        """
        with self._lock:
            if name not in self._services:
                self._logger.error(f"Service {name} not registered")
                return False
            
            service_info = self._services[name]
            service = service_info.service
            
            if not service.is_running:
                self._logger.info(f"Service {name} already stopped")
                return True
            
            try:
                # Stop dependents first if requested
                if stop_dependents:
                    for dependent in service_info.dependents:
                        if not self.stop_service(dependent, stop_dependents=False):
                            self._logger.warning(f"Failed to stop dependent service: {dependent}")
                
                # Stop service
                if service.stop():
                    self._logger.info(f"Stopped service: {name}")
                    self.service_stopped.emit(name)
                    self._update_running_count()
                    return True
                else:
                    self._logger.error(f"Failed to stop service: {name}")
                    return False
                
            except Exception as e:
                self._logger.error(f"Exception stopping service {name}: {e}")
                return False
    
    def restart_service(self, name: str) -> bool:
        """Restart a specific service.
        
        Args:
            name: Service name
            
        Returns:
            True if restarted successfully, False otherwise
        """
        with self._lock:
            if name not in self._services:
                self._logger.error(f"Service {name} not registered")
                return False
            
            service_info = self._services[name]
            
            # Check restart cooldown
            if (service_info.last_restart and 
                datetime.now() - service_info.last_restart < timedelta(seconds=self._restart_cooldown)):
                self._logger.warning(f"Service {name} in restart cooldown")
                return False
            
            # Check restart limit
            if service_info.restart_count >= self._max_restart_attempts:
                self._logger.error(f"Service {name} exceeded restart limit")
                return False
            
            try:
                # Restart service
                if service_info.service.restart():
                    service_info.restart_count += 1
                    service_info.last_restart = datetime.now()
                    self._stats['total_restarts'] += 1
                    
                    self._logger.info(f"Restarted service: {name}")
                    return True
                else:
                    self._logger.error(f"Failed to restart service: {name}")
                    return False
                
            except Exception as e:
                self._logger.error(f"Exception restarting service {name}: {e}")
                return False
    
    def start_all_services(self) -> bool:
        """Start all registered services in dependency order.
        
        Returns:
            True if all services started successfully, False otherwise
        """
        with self._lock:
            if self._state != ServiceManagerState.STOPPED:
                self._logger.warning("Service manager not in stopped state")
                return False
            
            self._state = ServiceManagerState.STARTING
            self._stats['start_time'] = datetime.now()
            
            try:
                # Get services in startup order
                ordered_services = self._get_startup_order()
                
                success_count = 0
                total_count = 0
                
                for name in ordered_services:
                    service_info = self._services[name]
                    
                    if service_info.auto_start:
                        total_count += 1
                        if self.start_service(name):
                            success_count += 1
                        else:
                            self._logger.error(f"Failed to start service: {name}")
                
                # Start health monitoring
                if self._health_enabled:
                    self._start_health_monitoring()
                
                # Run startup hooks
                for hook in self._startup_hooks:
                    try:
                        hook()
                    except Exception as e:
                        self._logger.error(f"Startup hook failed: {e}")
                
                if success_count == total_count:
                    self._state = ServiceManagerState.RUNNING
                    self._logger.info(f"All services started successfully ({success_count}/{total_count})")
                    self.all_services_started.emit()
                    return True
                else:
                    self._state = ServiceManagerState.ERROR
                    self._logger.error(f"Some services failed to start ({success_count}/{total_count})")
                    return False
                
            except Exception as e:
                self._state = ServiceManagerState.ERROR
                self._logger.error(f"Exception during service startup: {e}")
                return False
    
    def stop_all_services(self) -> bool:
        """Stop all running services in reverse dependency order.
        
        Returns:
            True if all services stopped successfully, False otherwise
        """
        with self._lock:
            if self._state == ServiceManagerState.STOPPED:
                self._logger.info("Service manager already stopped")
                return True
            
            self._state = ServiceManagerState.STOPPING
            
            try:
                # Stop health monitoring
                self._stop_health_monitoring()
                
                # Run shutdown hooks
                for hook in self._shutdown_hooks:
                    try:
                        hook()
                    except Exception as e:
                        self._logger.error(f"Shutdown hook failed: {e}")
                
                # Get services in reverse startup order
                ordered_services = list(reversed(self._get_startup_order()))
                
                success_count = 0
                total_count = 0
                
                for name in ordered_services:
                    service_info = self._services[name]
                    
                    if service_info.service.is_running:
                        total_count += 1
                        if self.stop_service(name, stop_dependents=False):
                            success_count += 1
                        else:
                            self._logger.error(f"Failed to stop service: {name}")
                
                self._state = ServiceManagerState.STOPPED
                
                if success_count == total_count:
                    self._logger.info(f"All services stopped successfully ({success_count}/{total_count})")
                    self.all_services_stopped.emit()
                    return True
                else:
                    self._logger.warning(f"Some services failed to stop ({success_count}/{total_count})")
                    return False
                
            except Exception as e:
                self._state = ServiceManagerState.ERROR
                self._logger.error(f"Exception during service shutdown: {e}")
                return False
    
    def get_service_status(self) -> Dict[str, Any]:
        """Get status of all services.
        
        Returns:
            Dictionary with service status information
        """
        with self._lock:
            status = {
                'manager_state': self._state.value,
                'total_services': len(self._services),
                'running_services': sum(1 for info in self._services.values() 
                                      if info.service.is_running),
                'services': {}
            }
            
            for name, info in self._services.items():
                service = info.service
                status['services'][name] = {
                    'state': service.state.value,
                    'is_running': service.is_running,
                    'is_healthy': service.is_healthy,
                    'priority': service.priority.value,
                    'auto_start': info.auto_start,
                    'restart_count': info.restart_count,
                    'dependencies': info.dependencies,
                    'dependents': info.dependents,
                    'metrics': {
                        'update_count': service.metrics.update_count,
                        'error_count': service.metrics.error_count,
                        'health_score': service.metrics.health_score,
                        'average_update_time': service.metrics.average_update_time
                    }
                }
            
            return status
    
    def perform_health_check(self) -> Dict[str, Any]:
        """Perform health check on all services.
        
        Returns:
            Health check report
        """
        with self._lock:
            report = {
                'timestamp': datetime.now().isoformat(),
                'overall_health': True,
                'services': {},
                'summary': {
                    'total': len(self._services),
                    'healthy': 0,
                    'unhealthy': 0,
                    'stopped': 0
                }
            }
            
            for name, info in self._services.items():
                service = info.service
                
                # Check service health
                is_healthy = service.is_running and service.is_healthy
                
                report['services'][name] = {
                    'healthy': is_healthy,
                    'running': service.is_running,
                    'state': service.state.value,
                    'health_score': service.metrics.health_score,
                    'error_count': service.metrics.error_count,
                    'last_update': service.metrics.last_update.isoformat() if service.metrics.last_update else None
                }
                
                # Update summary
                if not service.is_running:
                    report['summary']['stopped'] += 1
                elif is_healthy:
                    report['summary']['healthy'] += 1
                else:
                    report['summary']['unhealthy'] += 1
                    report['overall_health'] = False
                
                # Update service info
                info.last_health_check = datetime.now()
                info.health_status = is_healthy
            
            self._stats['last_health_check'] = datetime.now()
            self.health_check_completed.emit(report)
            
            return report
    
    def add_startup_hook(self, hook: Callable) -> None:
        """Add a startup hook function."""
        self._startup_hooks.append(hook)
    
    def add_shutdown_hook(self, hook: Callable) -> None:
        """Add a shutdown hook function."""
        self._shutdown_hooks.append(hook)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get service manager statistics."""
        with self._lock:
            stats = self._stats.copy()
            stats['running_services'] = sum(1 for info in self._services.values() 
                                          if info.service.is_running)
            stats['failed_services'] = sum(1 for info in self._services.values() 
                                         if info.service.state == ServiceState.ERROR)
            return stats
    
    # Internal methods
    def _calculate_startup_order(self, priority: ServicePriority, dependencies: List[str]) -> int:
        """Calculate startup order based on priority and dependencies."""
        base_order = priority.value * 1000
        dependency_offset = len(dependencies) * 10
        return base_order + dependency_offset
    
    def _update_dependents(self, service_name: str, dependencies: List[str]) -> None:
        """Update dependent lists for dependency services."""
        for dep_name in dependencies:
            if dep_name in self._services:
                dep_info = self._services[dep_name]
                if service_name not in dep_info.dependents:
                    dep_info.dependents.append(service_name)
    
    def _check_dependencies(self, service_name: str) -> bool:
        """Check if service dependencies are satisfied."""
        service_info = self._services[service_name]
        
        for dep_name in service_info.dependencies:
            if dep_name not in self._services:
                self._logger.error(f"Dependency {dep_name} not registered for {service_name}")
                return False
            
            dep_service = self._services[dep_name].service
            if not dep_service.is_running:
                self._logger.error(f"Dependency {dep_name} not running for {service_name}")
                return False
        
        return True
    
    def _get_startup_order(self) -> List[str]:
        """Get services in startup order."""
        services_with_order = [(name, info.startup_order) 
                              for name, info in self._services.items()]
        services_with_order.sort(key=lambda x: x[1])
        return [name for name, _ in services_with_order]
    
    def _update_running_count(self) -> None:
        """Update running services count in statistics."""
        self._stats['running_services'] = sum(1 for info in self._services.values() 
                                            if info.service.is_running)
    
    def _start_health_monitoring(self) -> None:
        """Start health monitoring timer."""
        if self._health_timer is None:
            self._health_timer = QTimer()
            self._health_timer.timeout.connect(self.perform_health_check)
        
        interval_ms = int(self._health_check_interval * 1000)
        self._health_timer.start(interval_ms)
        self._logger.debug(f"Started health monitoring with {interval_ms}ms interval")
    
    def _stop_health_monitoring(self) -> None:
        """Stop health monitoring timer."""
        if self._health_timer and self._health_timer.isActive():
            self._health_timer.stop()
            self._logger.debug("Stopped health monitoring")
    
    def _on_service_state_changed(self, service_name: str, new_state: ServiceState) -> None:
        """Handle service state changes."""
        self._logger.debug(f"Service {service_name} state changed to {new_state.value}")
        
        # Auto-restart failed services if enabled
        if (new_state == ServiceState.ERROR and 
            self._config.get('services.auto_restart', False)):
            
            if service_name in self._services:
                service_info = self._services[service_name]
                if service_info.restart_count < self._max_restart_attempts:
                    self._logger.info(f"Auto-restarting failed service: {service_name}")
                    self.restart_service(service_name)
    
    def _on_service_error(self, service_name: str, message: str, exception: Exception) -> None:
        """Handle service errors."""
        self._logger.error(f"Service {service_name} error: {message}")
        self.service_failed.emit(service_name, message)


# Global service manager instance
service_manager: Optional[ServiceManager] = None


def get_service_manager() -> ServiceManager:
    """Get global service manager instance."""
    global service_manager
    if service_manager is None:
        service_manager = ServiceManager()
    return service_manager
