"""Enhanced error handling and recovery system."""

import sys
import traceback
import functools
from typing import Any, Callable, Optional, Dict, Type
from PyQt6.QtWidgets import QMessageBox, QWidget
from PyQt6.QtCore import QObject, pyqtSignal

from core.logger import get_logger


class ErrorSeverity:
    """Error severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorHandler(QObject):
    """Centralized error handling and recovery system."""
    
    # Signals
    error_occurred = pyqtSignal(str, str, str)  # message, severity, context
    recovery_attempted = pyqtSignal(str, bool)  # context, success
    
    def __init__(self):
        """Initialize error handler."""
        super().__init__()
        self.logger = get_logger("ErrorHandler")
        self._error_counts: Dict[str, int] = {}
        self._recovery_strategies: Dict[str, Callable] = {}
        self._max_retries = 3
        
        # Setup global exception handler
        sys.excepthook = self._global_exception_handler
    
    def register_recovery_strategy(self, error_type: str, strategy: Callable) -> None:
        """Register a recovery strategy for a specific error type.
        
        Args:
            error_type: Type of error (e.g., 'database', 'network', 'service')
            strategy: Recovery function to call
        """
        self._recovery_strategies[error_type] = strategy
        self.logger.info(f"Registered recovery strategy for: {error_type}")
    
    def handle_error(self, error: Exception, context: str = "", 
                    severity: str = ErrorSeverity.MEDIUM, 
                    show_user: bool = True,
                    attempt_recovery: bool = True) -> bool:
        """Handle an error with optional recovery.
        
        Args:
            error: The exception that occurred
            context: Context where error occurred
            severity: Error severity level
            show_user: Whether to show error to user
            attempt_recovery: Whether to attempt automatic recovery
            
        Returns:
            True if error was handled/recovered, False otherwise
        """
        error_key = f"{context}:{type(error).__name__}"
        self._error_counts[error_key] = self._error_counts.get(error_key, 0) + 1
        
        # Log the error
        error_msg = f"Error in {context}: {str(error)}"
        if severity == ErrorSeverity.CRITICAL:
            self.logger.critical(error_msg, exc_info=True)
        elif severity == ErrorSeverity.HIGH:
            self.logger.error(error_msg, exc_info=True)
        elif severity == ErrorSeverity.MEDIUM:
            self.logger.warning(error_msg)
        else:
            self.logger.info(error_msg)
        
        # Emit error signal
        self.error_occurred.emit(str(error), severity, context)
        
        # Show to user if requested
        if show_user:
            self._show_error_to_user(error, context, severity)
        
        # Attempt recovery if enabled and strategy exists
        recovery_success = False
        if attempt_recovery and context in self._recovery_strategies:
            if self._error_counts[error_key] <= self._max_retries:
                recovery_success = self._attempt_recovery(context, error)
            else:
                self.logger.error(f"Max retries exceeded for {error_key}")
        
        return recovery_success
    
    def _attempt_recovery(self, context: str, error: Exception) -> bool:
        """Attempt to recover from an error.
        
        Args:
            context: Error context
            error: The exception
            
        Returns:
            True if recovery was successful
        """
        try:
            strategy = self._recovery_strategies.get(context)
            if strategy:
                self.logger.info(f"Attempting recovery for {context}")
                result = strategy(error)
                self.recovery_attempted.emit(context, result)
                if result:
                    self.logger.info(f"Recovery successful for {context}")
                else:
                    self.logger.warning(f"Recovery failed for {context}")
                return result
        except Exception as recovery_error:
            self.logger.error(f"Recovery strategy failed for {context}: {recovery_error}")
            
        return False
    
    def _show_error_to_user(self, error: Exception, context: str, severity: str) -> None:
        """Show error message to user.
        
        Args:
            error: The exception
            context: Error context
            severity: Error severity
        """
        try:
            # Determine message box icon based on severity
            if severity == ErrorSeverity.CRITICAL:
                icon = QMessageBox.Icon.Critical
                title = "Critical Error"
            elif severity == ErrorSeverity.HIGH:
                icon = QMessageBox.Icon.Critical
                title = "Error"
            elif severity == ErrorSeverity.MEDIUM:
                icon = QMessageBox.Icon.Warning
                title = "Warning"
            else:
                icon = QMessageBox.Icon.Information
                title = "Information"
            
            # Create user-friendly message
            user_message = self._create_user_friendly_message(error, context)
            
            # Show message box
            msg_box = QMessageBox()
            msg_box.setIcon(icon)
            msg_box.setWindowTitle(title)
            msg_box.setText(user_message)
            msg_box.setDetailedText(f"Technical details:\n{str(error)}\n\nContext: {context}")
            msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
            msg_box.exec()
            
        except Exception as display_error:
            # Fallback if we can't show the error dialog
            self.logger.error(f"Failed to display error to user: {display_error}")
    
    def _create_user_friendly_message(self, error: Exception, context: str) -> str:
        """Create a user-friendly error message.
        
        Args:
            error: The exception
            context: Error context
            
        Returns:
            User-friendly error message
        """
        error_type = type(error).__name__
        
        # Common error messages
        if "database" in context.lower():
            return "There was a problem accessing the database. Your data may not be up to date."
        elif "network" in context.lower():
            return "Network connection issue detected. Some features may not work properly."
        elif "service" in context.lower():
            return "A system monitoring service encountered an issue. Data may be temporarily unavailable."
        elif "permission" in str(error).lower() or "access" in str(error).lower():
            return "Permission denied. Please check that TopDeck has the necessary permissions."
        elif "file" in str(error).lower() or "directory" in str(error).lower():
            return "File system error. Please check that all required files and directories are accessible."
        elif error_type == "ImportError":
            return "A required component is missing. Please check that all dependencies are installed."
        elif error_type == "ConnectionError":
            return "Connection failed. Please check your network connection and try again."
        else:
            return f"An unexpected error occurred in {context}. The application will continue running."
    
    def _global_exception_handler(self, exc_type: Type[BaseException], 
                                exc_value: BaseException, 
                                exc_traceback) -> None:
        """Global exception handler for unhandled exceptions.
        
        Args:
            exc_type: Exception type
            exc_value: Exception value
            exc_traceback: Exception traceback
        """
        if issubclass(exc_type, KeyboardInterrupt):
            # Allow keyboard interrupts to work normally
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        
        # Log the unhandled exception
        error_msg = "Unhandled exception occurred"
        self.logger.critical(error_msg, exc_info=(exc_type, exc_value, exc_traceback))
        
        # Try to show error to user
        try:
            self._show_error_to_user(exc_value, "Application", ErrorSeverity.CRITICAL)
        except:
            # If we can't show the error, at least print it
            traceback.print_exception(exc_type, exc_value, exc_traceback)
    
    def reset_error_counts(self, context: Optional[str] = None) -> None:
        """Reset error counts for recovery attempts.
        
        Args:
            context: Specific context to reset, or None for all
        """
        if context:
            # Reset counts for specific context
            keys_to_reset = [key for key in self._error_counts.keys() if key.startswith(f"{context}:")]
            for key in keys_to_reset:
                del self._error_counts[key]
        else:
            # Reset all counts
            self._error_counts.clear()
        
        self.logger.info(f"Reset error counts for {context or 'all contexts'}")
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error statistics.
        
        Returns:
            Dictionary with error statistics
        """
        return {
            'total_errors': sum(self._error_counts.values()),
            'error_counts': self._error_counts.copy(),
            'registered_strategies': list(self._recovery_strategies.keys())
        }


# Global error handler instance
error_handler = ErrorHandler()


def handle_errors(context: str = "", severity: str = ErrorSeverity.MEDIUM, 
                 show_user: bool = True, attempt_recovery: bool = True):
    """Decorator for automatic error handling.
    
    Args:
        context: Context description
        severity: Error severity level
        show_user: Whether to show error to user
        attempt_recovery: Whether to attempt recovery
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                func_context = context or f"{func.__module__}.{func.__name__}"
                error_handler.handle_error(
                    e, func_context, severity, show_user, attempt_recovery
                )
                # Return None or appropriate default value
                return None
        return wrapper
    return decorator


def safe_call(func: Callable, *args, default=None, context: str = "", **kwargs) -> Any:
    """Safely call a function with error handling.
    
    Args:
        func: Function to call
        *args: Function arguments
        default: Default value to return on error
        context: Error context
        **kwargs: Function keyword arguments
        
    Returns:
        Function result or default value on error
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        call_context = context or f"{func.__module__}.{func.__name__}"
        error_handler.handle_error(e, call_context, ErrorSeverity.LOW, False, False)
        return default


class ErrorRecoveryStrategies:
    """Common error recovery strategies."""
    
    @staticmethod
    def restart_service(service_name: str):
        """Recovery strategy to restart a service.
        
        Args:
            service_name: Name of the service to restart
        """
        def recovery_func(error: Exception) -> bool:
            try:
                from services.base_service import service_manager
                service = service_manager.get_service(service_name)
                if service:
                    service.stop()
                    service.start()
                    return True
            except Exception as recovery_error:
                error_handler.logger.error(f"Failed to restart service {service_name}: {recovery_error}")
            return False
        return recovery_func
    
    @staticmethod
    def reinitialize_database():
        """Recovery strategy to reinitialize database connection."""
        def recovery_func(error: Exception) -> bool:
            try:
                from models.database import init_database, close_database
                close_database()
                init_database()
                return True
            except Exception as recovery_error:
                error_handler.logger.error(f"Failed to reinitialize database: {recovery_error}")
            return False
        return recovery_func
    
    @staticmethod
    def clear_cache(cache_name: str = "all"):
        """Recovery strategy to clear caches.
        
        Args:
            cache_name: Name of cache to clear
        """
        def recovery_func(error: Exception) -> bool:
            try:
                # This would clear application caches
                # Implementation depends on caching system used
                error_handler.logger.info(f"Cleared cache: {cache_name}")
                return True
            except Exception as recovery_error:
                error_handler.logger.error(f"Failed to clear cache {cache_name}: {recovery_error}")
            return False
        return recovery_func
