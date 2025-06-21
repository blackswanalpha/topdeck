"""Example service implementation demonstrating the service foundation."""

import time
import random
from typing import Dict, Any
from datetime import datetime

from core.service_base import BaseService, ServicePriority
from core.logger import get_logger


class ExampleMonitoringService(BaseService):
    """Example monitoring service for demonstration purposes."""
    
    def __init__(self, name: str = "example_monitor"):
        """Initialize example monitoring service."""
        super().__init__(
            name=name,
            priority=ServicePriority.NORMAL,
            update_interval=3.0,  # Update every 3 seconds
            auto_start=True
        )
        
        # Service-specific state
        self._counter = 0
        self._last_value = 0.0
        self._error_simulation = False
        
        self._logger.info("Example monitoring service initialized")
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect example monitoring data."""
        # Simulate data collection
        self._counter += 1
        
        # Simulate some processing time
        time.sleep(0.1)
        
        # Generate sample data
        cpu_usage = random.uniform(10.0, 90.0)
        memory_usage = random.uniform(30.0, 80.0)
        network_speed = random.uniform(1.0, 100.0)
        
        # Simulate occasional errors
        if self._error_simulation and random.random() < 0.1:
            raise RuntimeError("Simulated data collection error")
        
        data = {
            'timestamp': datetime.now().isoformat(),
            'counter': self._counter,
            'metrics': {
                'cpu_usage': round(cpu_usage, 2),
                'memory_usage': round(memory_usage, 2),
                'network_speed': round(network_speed, 2)
            },
            'status': {
                'healthy': cpu_usage < 85.0 and memory_usage < 75.0,
                'uptime': time.time() - (self.metrics.start_time.timestamp() 
                                       if self.metrics.start_time else time.time()),
                'last_update': datetime.now().isoformat()
            },
            'trends': {
                'cpu_trend': 'up' if cpu_usage > self._last_value else 'down',
                'change_rate': abs(cpu_usage - self._last_value)
            }
        }
        
        self._last_value = cpu_usage
        
        self._logger.debug(f"Collected data: counter={self._counter}, "
                          f"cpu={cpu_usage:.1f}%, memory={memory_usage:.1f}%")
        
        return data
    
    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        """Validate service configuration."""
        required_keys = ['update_interval']
        
        for key in required_keys:
            if key not in config:
                self._logger.error(f"Missing required config key: {key}")
                return False
        
        # Validate update interval
        update_interval = config.get('update_interval', 0)
        if not isinstance(update_interval, (int, float)) or update_interval <= 0:
            self._logger.error("Invalid update_interval: must be positive number")
            return False
        
        # Validate optional settings
        if 'error_simulation' in config:
            if not isinstance(config['error_simulation'], bool):
                self._logger.error("Invalid error_simulation: must be boolean")
                return False
        
        return True
    
    def _initialize(self) -> bool:
        """Initialize service-specific components."""
        try:
            # Load configuration
            self._error_simulation = self.get_config('error_simulation', False)
            
            # Initialize counters
            self._counter = 0
            self._last_value = 0.0
            
            self._logger.info("Example service initialized successfully")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to initialize example service: {e}")
            return False
    
    def _cleanup(self) -> None:
        """Cleanup service-specific components."""
        try:
            # Reset state
            self._counter = 0
            self._last_value = 0.0
            
            self._logger.info("Example service cleaned up successfully")
            
        except Exception as e:
            self._logger.error(f"Error during example service cleanup: {e}")
    
    # Custom service methods
    def reset_counter(self) -> None:
        """Reset the internal counter."""
        self._counter = 0
        self._logger.info("Counter reset")
    
    def enable_error_simulation(self, enabled: bool) -> None:
        """Enable or disable error simulation."""
        self._error_simulation = enabled
        self._logger.info(f"Error simulation {'enabled' if enabled else 'disabled'}")
    
    def get_summary(self) -> Dict[str, Any]:
        """Get service summary information."""
        last_data = self.last_data or {}
        
        return {
            'service_name': self.name,
            'state': self.state.value,
            'priority': self.priority.value,
            'counter': self._counter,
            'error_simulation': self._error_simulation,
            'health_score': self.metrics.health_score,
            'update_count': self.metrics.update_count,
            'error_count': self.metrics.error_count,
            'last_metrics': last_data.get('metrics', {}),
            'uptime': str(datetime.now() - self.metrics.start_time) 
                     if self.metrics.start_time else "Not started"
        }


class ExampleDependentService(BaseService):
    """Example service that depends on the monitoring service."""
    
    def __init__(self, name: str = "example_dependent"):
        """Initialize example dependent service."""
        super().__init__(
            name=name,
            priority=ServicePriority.LOW,  # Lower priority than dependency
            update_interval=5.0,
            auto_start=True
        )
        
        # Add dependency on monitoring service
        from core.service_base import ServiceDependency
        self.add_dependency(ServiceDependency("example_monitor", required=True))
        
        self._processed_count = 0
        
        self._logger.info("Example dependent service initialized")
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect data that depends on the monitoring service."""
        # Get data from dependency
        from core.service_manager import get_service_manager
        
        manager = get_service_manager()
        monitor_service = manager.get_service("example_monitor")
        
        if not monitor_service or not monitor_service.is_running:
            raise RuntimeError("Monitoring service not available")
        
        monitor_data = monitor_service.last_data or {}
        
        # Process the dependency data
        self._processed_count += 1
        
        processed_data = {
            'timestamp': datetime.now().isoformat(),
            'processed_count': self._processed_count,
            'source_data': {
                'counter': monitor_data.get('counter', 0),
                'cpu_usage': monitor_data.get('metrics', {}).get('cpu_usage', 0)
            },
            'analysis': {
                'high_cpu_alert': monitor_data.get('metrics', {}).get('cpu_usage', 0) > 80.0,
                'processing_rate': self._processed_count / max(1, monitor_data.get('counter', 1)),
                'dependency_healthy': monitor_data.get('status', {}).get('healthy', False)
            }
        }
        
        self._logger.debug(f"Processed dependency data: count={self._processed_count}")
        
        return processed_data
    
    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        """Validate service configuration."""
        # Basic validation
        if 'update_interval' in config:
            interval = config['update_interval']
            if not isinstance(interval, (int, float)) or interval <= 0:
                return False
        
        return True
    
    def _initialize(self) -> bool:
        """Initialize dependent service."""
        try:
            self._processed_count = 0
            self._logger.info("Dependent service initialized successfully")
            return True
        except Exception as e:
            self._logger.error(f"Failed to initialize dependent service: {e}")
            return False
    
    def _cleanup(self) -> None:
        """Cleanup dependent service."""
        self._processed_count = 0
        self._logger.info("Dependent service cleaned up")


def create_example_services() -> Dict[str, BaseService]:
    """Create example services for demonstration.
    
    Returns:
        Dictionary of service name to service instance
    """
    services = {
        'example_monitor': ExampleMonitoringService(),
        'example_dependent': ExampleDependentService()
    }
    
    return services


def register_example_services() -> bool:
    """Register example services with the service manager.
    
    Returns:
        True if all services registered successfully
    """
    try:
        from core.service_manager import get_service_manager
        
        manager = get_service_manager()
        services = create_example_services()
        
        success = True
        for name, service in services.items():
            if not manager.register_service(name, service):
                success = False
        
        return success
        
    except Exception as e:
        logger = get_logger("example_services")
        logger.error(f"Failed to register example services: {e}")
        return False


def demo_service_system():
    """Demonstrate the service system with example services."""
    from core.service_manager import get_service_manager
    from core.logging_system import get_logging_system, LogLevel
    from core.config_system import get_config_manager
    
    # Setup logging
    logging_system = get_logging_system()
    logging_system.set_log_level(LogLevel.DEBUG)
    
    logger = get_logger("demo")
    logger.info("Starting service system demonstration")
    
    try:
        # Setup configuration
        config = get_config_manager()
        config.set('services.auto_start', True)
        config.set('services.update_interval', 2.0)
        
        # Get service manager
        manager = get_service_manager()
        
        # Register example services
        if not register_example_services():
            logger.error("Failed to register example services")
            return False
        
        # Start all services
        logger.info("Starting all services...")
        if not manager.start_all_services():
            logger.error("Failed to start all services")
            return False
        
        # Let services run for a while
        logger.info("Services running... (waiting 10 seconds)")
        time.sleep(10)
        
        # Get service status
        status = manager.get_service_status()
        logger.info(f"Service status: {status['running_services']}/{status['total_services']} running")
        
        # Perform health check
        health_report = manager.perform_health_check()
        logger.info(f"Health check: {health_report['summary']}")
        
        # Get example service data
        monitor_service = manager.get_service("example_monitor")
        if monitor_service and isinstance(monitor_service, ExampleMonitoringService):
            summary = monitor_service.get_summary()
            logger.info(f"Monitor service summary: {summary}")
        
        # Stop all services
        logger.info("Stopping all services...")
        if not manager.stop_all_services():
            logger.error("Failed to stop all services")
            return False
        
        logger.info("Service system demonstration completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Error during demonstration: {e}")
        return False


if __name__ == "__main__":
    # Run demonstration if executed directly
    demo_service_system()
