"""Base service class for system monitoring services."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from core.logger import get_logger
from core.error_handler import error_handler, ErrorSeverity, handle_errors


class BaseServiceMeta(type(QObject), type(ABC)):
    """Metaclass to resolve conflict between QObject and ABC."""
    pass


class BaseService(QObject, ABC, metaclass=BaseServiceMeta):
    """Abstract base class for all system monitoring services."""
    
    # Signals
    data_updated = pyqtSignal(dict)  # Emitted when data is updated
    error_occurred = pyqtSignal(str)  # Emitted when an error occurs
    
    def __init__(self, refresh_interval: int = 5000):
        """Initialize base service.
        
        Args:
            refresh_interval: Refresh interval in milliseconds
        """
        super().__init__()
        self.logger = get_logger(self.__class__.__name__)
        self.refresh_interval = refresh_interval
        self._timer = QTimer()
        self._timer.timeout.connect(self._refresh_data)
        self._is_running = False
        self._last_data: Optional[Dict[str, Any]] = None
    
    @abstractmethod
    def get_data(self) -> Dict[str, Any]:
        """Get current service data.
        
        Returns:
            Dictionary containing service data
        """
        pass
    
    def start(self) -> None:
        """Start the service and begin periodic data updates."""
        if not self._is_running:
            self.logger.info(f"Starting {self.__class__.__name__}")
            self._is_running = True
            self._refresh_data()  # Get initial data
            self._timer.start(self.refresh_interval)
    
    def stop(self) -> None:
        """Stop the service and periodic updates."""
        if self._is_running:
            self.logger.info(f"Stopping {self.__class__.__name__}")
            self._is_running = False
            self._timer.stop()
    
    def is_running(self) -> bool:
        """Check if service is currently running.
        
        Returns:
            True if service is running, False otherwise
        """
        return self._is_running
    
    def set_refresh_interval(self, interval: int) -> None:
        """Set refresh interval.
        
        Args:
            interval: Refresh interval in milliseconds
        """
        self.refresh_interval = interval
        if self._is_running:
            self._timer.setInterval(interval)
    
    def get_last_data(self) -> Optional[Dict[str, Any]]:
        """Get the last retrieved data.
        
        Returns:
            Last data dictionary or None if no data available
        """
        return self._last_data
    
    def refresh_now(self) -> None:
        """Force immediate data refresh."""
        self._refresh_data()
    
    def _refresh_data(self) -> None:
        """Internal method to refresh data and emit signals."""
        try:
            data = self.get_data()
            self._last_data = data
            self.data_updated.emit(data)
        except Exception as e:
            error_msg = f"Error refreshing data in {self.__class__.__name__}: {str(e)}"
            self.logger.error(error_msg)
            self.error_occurred.emit(error_msg)

            # Use enhanced error handling but disable recovery to prevent recursion
            error_handler.handle_error(
                e,
                f"service.{self.__class__.__name__}",
                ErrorSeverity.MEDIUM,
                show_user=False,  # Don't show to user for service errors
                attempt_recovery=False  # Disable recovery to prevent recursion
            )


class ServiceManager(QObject):
    """Manages multiple services and their lifecycle."""
    
    def __init__(self):
        """Initialize service manager."""
        super().__init__()
        self.logger = get_logger(self.__class__.__name__)
        self._services: Dict[str, BaseService] = {}
    
    def register_service(self, name: str, service: BaseService) -> None:
        """Register a service with the manager.
        
        Args:
            name: Service name
            service: Service instance
        """
        self._services[name] = service
        self.logger.info(f"Registered service: {name}")
    
    def get_service(self, name: str) -> Optional[BaseService]:
        """Get a service by name.
        
        Args:
            name: Service name
            
        Returns:
            Service instance or None if not found
        """
        return self._services.get(name)
    
    def start_service(self, name: str) -> bool:
        """Start a specific service.
        
        Args:
            name: Service name
            
        Returns:
            True if service was started, False otherwise
        """
        service = self._services.get(name)
        if service:
            service.start()
            return True
        return False
    
    def stop_service(self, name: str) -> bool:
        """Stop a specific service.
        
        Args:
            name: Service name
            
        Returns:
            True if service was stopped, False otherwise
        """
        service = self._services.get(name)
        if service:
            service.stop()
            return True
        return False
    
    def start_all(self) -> None:
        """Start all registered services."""
        for name, service in self._services.items():
            service.start()
        self.logger.info("Started all services")
    
    def stop_all(self) -> None:
        """Stop all registered services."""
        for name, service in self._services.items():
            service.stop()
        self.logger.info("Stopped all services")
    
    def get_service_names(self) -> List[str]:
        """Get names of all registered services.

        Returns:
            List of service names
        """
        return list(self._services.keys())

    def get_all_services(self) -> Dict[str, BaseService]:
        """Get all registered services.

        Returns:
            Dictionary of service name to service instance
        """
        return self._services.copy()


# Global service manager instance
service_manager = ServiceManager()
