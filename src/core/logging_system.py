"""Centralized logging system with rotation and advanced features."""

import logging
import logging.handlers
import os
import sys
import threading
from pathlib import Path
from typing import Dict, List, Optional, Any, TextIO
from datetime import datetime, timedelta
from enum import Enum
import json
import traceback
from dataclasses import dataclass, field

from PyQt6.QtCore import QObject, pyqtSignal, QTimer


class LogLevel(Enum):
    """Extended log levels."""
    TRACE = 5
    DEBUG = 10
    INFO = 20
    WARNING = 30
    ERROR = 40
    CRITICAL = 50
    FATAL = 60


class LogFormat(Enum):
    """Log output formats."""
    SIMPLE = "simple"
    DETAILED = "detailed"
    JSON = "json"
    STRUCTURED = "structured"


@dataclass
class LogEntry:
    """Structured log entry."""
    timestamp: datetime
    level: str
    logger_name: str
    message: str
    module: str = ""
    function: str = ""
    line_number: int = 0
    thread_id: int = 0
    process_id: int = 0
    extra_data: Dict[str, Any] = field(default_factory=dict)
    exception_info: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert log entry to dictionary."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "level": self.level,
            "logger": self.logger_name,
            "message": self.message,
            "module": self.module,
            "function": self.function,
            "line": self.line_number,
            "thread": self.thread_id,
            "process": self.process_id,
            "extra": self.extra_data,
            "exception": self.exception_info
        }
    
    def to_json(self) -> str:
        """Convert log entry to JSON string."""
        return json.dumps(self.to_dict(), default=str)


class StructuredFormatter(logging.Formatter):
    """Custom formatter for structured logging."""
    
    def __init__(self, format_type: LogFormat = LogFormat.DETAILED,
                 include_extra: bool = True):
        """Initialize structured formatter.
        
        Args:
            format_type: Output format type
            include_extra: Whether to include extra data
        """
        super().__init__()
        self.format_type = format_type
        self.include_extra = include_extra
        
        # Format templates
        self.formats = {
            LogFormat.SIMPLE: "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            LogFormat.DETAILED: (
                "%(asctime)s [%(levelname)8s] %(name)s:%(lineno)d "
                "in %(funcName)s() - %(message)s"
            ),
            LogFormat.STRUCTURED: (
                "%(asctime)s | %(levelname)8s | %(name)20s | "
                "%(filename)15s:%(lineno)4d | %(funcName)15s | %(message)s"
            )
        }
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record."""
        if self.format_type == LogFormat.JSON:
            return self._format_json(record)
        
        # Use standard formatting
        formatter = logging.Formatter(self.formats.get(
            self.format_type, self.formats[LogFormat.DETAILED]
        ))
        
        formatted = formatter.format(record)
        
        # Add extra data if available and requested
        if self.include_extra and hasattr(record, 'extra_data'):
            extra_str = json.dumps(record.extra_data, default=str)
            formatted += f" | Extra: {extra_str}"
        
        return formatted
    
    def _format_json(self, record: logging.LogRecord) -> str:
        """Format record as JSON."""
        entry = LogEntry(
            timestamp=datetime.fromtimestamp(record.created),
            level=record.levelname,
            logger_name=record.name,
            message=record.getMessage(),
            module=record.module if hasattr(record, 'module') else '',
            function=record.funcName,
            line_number=record.lineno,
            thread_id=record.thread,
            process_id=record.process,
            extra_data=getattr(record, 'extra_data', {}),
            exception_info=self.formatException(record.exc_info) if record.exc_info else None
        )
        
        return entry.to_json()


class MemoryHandler(logging.Handler):
    """In-memory log handler for recent log storage."""
    
    def __init__(self, capacity: int = 1000):
        """Initialize memory handler.
        
        Args:
            capacity: Maximum number of log entries to keep
        """
        super().__init__()
        self.capacity = capacity
        self.buffer: List[LogEntry] = []
        self._lock = threading.Lock()
    
    def emit(self, record: logging.LogRecord) -> None:
        """Emit a log record."""
        try:
            with self._lock:
                entry = LogEntry(
                    timestamp=datetime.fromtimestamp(record.created),
                    level=record.levelname,
                    logger_name=record.name,
                    message=record.getMessage(),
                    module=getattr(record, 'module', ''),
                    function=record.funcName,
                    line_number=record.lineno,
                    thread_id=record.thread,
                    process_id=record.process,
                    extra_data=getattr(record, 'extra_data', {}),
                    exception_info=self.format(record) if record.exc_info else None
                )
                
                self.buffer.append(entry)
                
                # Maintain capacity
                if len(self.buffer) > self.capacity:
                    self.buffer.pop(0)
        
        except Exception:
            self.handleError(record)
    
    def get_recent_logs(self, count: Optional[int] = None,
                       level: Optional[str] = None,
                       logger_name: Optional[str] = None) -> List[LogEntry]:
        """Get recent log entries.
        
        Args:
            count: Maximum number of entries to return
            level: Filter by log level
            logger_name: Filter by logger name
            
        Returns:
            List of recent log entries
        """
        with self._lock:
            filtered_logs = self.buffer.copy()
            
            # Apply filters
            if level:
                filtered_logs = [log for log in filtered_logs if log.level == level]
            
            if logger_name:
                filtered_logs = [log for log in filtered_logs 
                               if logger_name in log.logger_name]
            
            # Apply count limit
            if count:
                filtered_logs = filtered_logs[-count:]
            
            return filtered_logs
    
    def clear(self) -> None:
        """Clear all stored log entries."""
        with self._lock:
            self.buffer.clear()


class LoggingSystem(QObject):
    """Centralized logging system with advanced features."""
    
    # Signals
    log_entry_added = pyqtSignal(LogEntry)
    log_level_changed = pyqtSignal(str)  # new_level
    log_file_rotated = pyqtSignal(str)  # file_path
    
    def __init__(self, app_name: str = "topdeck", log_dir: Optional[str] = None):
        """Initialize logging system.
        
        Args:
            app_name: Application name for log files
            log_dir: Custom log directory
        """
        super().__init__()
        
        self.app_name = app_name
        self._loggers: Dict[str, logging.Logger] = {}
        self._handlers: Dict[str, logging.Handler] = {}
        self._memory_handler: Optional[MemoryHandler] = None
        
        # Configuration
        self._log_level = LogLevel.INFO
        self._log_format = LogFormat.DETAILED
        self._console_enabled = True
        self._file_enabled = True
        self._memory_enabled = True
        
        # File settings
        self._log_dir = self._setup_log_directory(log_dir)
        self._max_file_size = 10 * 1024 * 1024  # 10MB
        self._max_files = 5
        self._file_encoding = 'utf-8'
        
        # Thread safety
        self._lock = threading.RLock()
        
        # Performance monitoring
        self._log_stats = {
            'total_logs': 0,
            'logs_by_level': {level.name: 0 for level in LogLevel},
            'logs_by_logger': {},
            'errors_count': 0,
            'start_time': datetime.now()
        }
        
        # Initialize logging
        self._setup_logging()
        
        # Setup periodic cleanup
        self._cleanup_timer = QTimer()
        self._cleanup_timer.timeout.connect(self._cleanup_old_logs)
        self._cleanup_timer.start(3600000)  # 1 hour
    
    def _setup_log_directory(self, custom_dir: Optional[str]) -> Path:
        """Setup log directory."""
        if custom_dir:
            log_dir = Path(custom_dir)
        else:
            # Use XDG Base Directory specification
            cache_home = os.environ.get('XDG_CACHE_HOME',
                                      os.path.expanduser('~/.cache'))
            log_dir = Path(cache_home) / self.app_name / 'logs'
        
        # Ensure directory exists
        log_dir.mkdir(parents=True, exist_ok=True)
        return log_dir
    
    def _setup_logging(self) -> None:
        """Setup the logging system."""
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(self._log_level.value)
        
        # Clear existing handlers
        root_logger.handlers.clear()
        
        # Setup console handler
        if self._console_enabled:
            self._setup_console_handler()
        
        # Setup file handler
        if self._file_enabled:
            self._setup_file_handler()
        
        # Setup memory handler
        if self._memory_enabled:
            self._setup_memory_handler()
        
        # Add custom log levels
        self._add_custom_levels()
    
    def _setup_console_handler(self) -> None:
        """Setup console logging handler."""
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self._log_level.value)
        
        formatter = StructuredFormatter(self._log_format)
        console_handler.setFormatter(formatter)
        
        logging.getLogger().addHandler(console_handler)
        self._handlers['console'] = console_handler
    
    def _setup_file_handler(self) -> None:
        """Setup file logging handler with rotation."""
        log_file = self._log_dir / f"{self.app_name}.log"
        
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=self._max_file_size,
            backupCount=self._max_files,
            encoding=self._file_encoding
        )
        file_handler.setLevel(self._log_level.value)
        
        formatter = StructuredFormatter(LogFormat.STRUCTURED, include_extra=True)
        file_handler.setFormatter(formatter)
        
        logging.getLogger().addHandler(file_handler)
        self._handlers['file'] = file_handler
    
    def _setup_memory_handler(self) -> None:
        """Setup in-memory logging handler."""
        self._memory_handler = MemoryHandler(capacity=1000)
        self._memory_handler.setLevel(logging.DEBUG)  # Capture all levels
        
        formatter = StructuredFormatter(LogFormat.JSON)
        self._memory_handler.setFormatter(formatter)
        
        logging.getLogger().addHandler(self._memory_handler)
        self._handlers['memory'] = self._memory_handler
    
    def _add_custom_levels(self) -> None:
        """Add custom log levels."""
        # Add TRACE level
        logging.addLevelName(LogLevel.TRACE.value, "TRACE")
        
        def trace(self, message, *args, **kwargs):
            if self.isEnabledFor(LogLevel.TRACE.value):
                self._log(LogLevel.TRACE.value, message, args, **kwargs)
        
        logging.Logger.trace = trace
        
        # Add FATAL level
        logging.addLevelName(LogLevel.FATAL.value, "FATAL")
        
        def fatal(self, message, *args, **kwargs):
            if self.isEnabledFor(LogLevel.FATAL.value):
                self._log(LogLevel.FATAL.value, message, args, **kwargs)
        
        logging.Logger.fatal = fatal
    
    def get_logger(self, name: str) -> logging.Logger:
        """Get or create a logger instance.
        
        Args:
            name: Logger name
            
        Returns:
            Logger instance
        """
        with self._lock:
            if name not in self._loggers:
                logger = logging.getLogger(f"{self.app_name}.{name}")
                logger.setLevel(self._log_level.value)
                
                # Add custom methods
                self._add_logger_methods(logger)
                
                self._loggers[name] = logger
                self._log_stats['logs_by_logger'][name] = 0
            
            return self._loggers[name]
    
    def _add_logger_methods(self, logger: logging.Logger) -> None:
        """Add custom methods to logger."""
        original_log = logger._log
        
        def enhanced_log(level, msg, args, exc_info=None, extra=None, 
                        stack_info=False, stacklevel=1, **kwargs):
            # Update statistics
            self._log_stats['total_logs'] += 1
            level_name = logging.getLevelName(level)
            if level_name in self._log_stats['logs_by_level']:
                self._log_stats['logs_by_level'][level_name] += 1
            
            logger_name = logger.name.replace(f"{self.app_name}.", "")
            self._log_stats['logs_by_logger'][logger_name] = (
                self._log_stats['logs_by_logger'].get(logger_name, 0) + 1
            )
            
            if level >= logging.ERROR:
                self._log_stats['errors_count'] += 1
            
            # Add extra data
            if extra is None:
                extra = {}
            extra['extra_data'] = kwargs
            
            # Call original log method
            original_log(level, msg, args, exc_info, extra, stack_info, stacklevel + 1)
        
        logger._log = enhanced_log
    
    def set_log_level(self, level: LogLevel) -> None:
        """Set global log level.
        
        Args:
            level: New log level
        """
        with self._lock:
            self._log_level = level
            
            # Update all loggers and handlers
            logging.getLogger().setLevel(level.value)
            
            for handler in self._handlers.values():
                if handler != self._memory_handler:  # Keep memory handler at DEBUG
                    handler.setLevel(level.value)
            
            for logger in self._loggers.values():
                logger.setLevel(level.value)
        
        self.log_level_changed.emit(level.name)
    
    def set_log_format(self, format_type: LogFormat) -> None:
        """Set log output format.
        
        Args:
            format_type: New format type
        """
        with self._lock:
            self._log_format = format_type
            
            # Update formatters
            for name, handler in self._handlers.items():
                if name == 'memory':
                    formatter = StructuredFormatter(LogFormat.JSON)
                else:
                    formatter = StructuredFormatter(format_type, include_extra=True)
                handler.setFormatter(formatter)
    
    def enable_console_logging(self, enabled: bool) -> None:
        """Enable or disable console logging.
        
        Args:
            enabled: Whether to enable console logging
        """
        with self._lock:
            if enabled and not self._console_enabled:
                self._setup_console_handler()
                self._console_enabled = True
            elif not enabled and self._console_enabled:
                if 'console' in self._handlers:
                    logging.getLogger().removeHandler(self._handlers['console'])
                    del self._handlers['console']
                self._console_enabled = False
    
    def enable_file_logging(self, enabled: bool) -> None:
        """Enable or disable file logging.
        
        Args:
            enabled: Whether to enable file logging
        """
        with self._lock:
            if enabled and not self._file_enabled:
                self._setup_file_handler()
                self._file_enabled = True
            elif not enabled and self._file_enabled:
                if 'file' in self._handlers:
                    logging.getLogger().removeHandler(self._handlers['file'])
                    del self._handlers['file']
                self._file_enabled = False
    
    def get_recent_logs(self, count: int = 100, level: Optional[str] = None,
                       logger_name: Optional[str] = None) -> List[LogEntry]:
        """Get recent log entries from memory.
        
        Args:
            count: Maximum number of entries
            level: Filter by log level
            logger_name: Filter by logger name
            
        Returns:
            List of recent log entries
        """
        if self._memory_handler:
            return self._memory_handler.get_recent_logs(count, level, logger_name)
        return []
    
    def get_log_statistics(self) -> Dict[str, Any]:
        """Get logging statistics.
        
        Returns:
            Dictionary with logging statistics
        """
        with self._lock:
            stats = self._log_stats.copy()
            stats['uptime'] = str(datetime.now() - stats['start_time'])
            stats['log_files'] = list(self._log_dir.glob(f"{self.app_name}*.log*"))
            stats['handlers'] = list(self._handlers.keys())
            stats['loggers'] = list(self._loggers.keys())
            return stats
    
    def export_logs(self, file_path: str, format_type: LogFormat = LogFormat.JSON,
                   start_time: Optional[datetime] = None,
                   end_time: Optional[datetime] = None) -> bool:
        """Export logs to file.
        
        Args:
            file_path: Export file path
            format_type: Export format
            start_time: Start time filter
            end_time: End time filter
            
        Returns:
            True if exported successfully
        """
        try:
            logs = self.get_recent_logs()
            
            # Apply time filters
            if start_time or end_time:
                filtered_logs = []
                for log in logs:
                    if start_time and log.timestamp < start_time:
                        continue
                    if end_time and log.timestamp > end_time:
                        continue
                    filtered_logs.append(log)
                logs = filtered_logs
            
            with open(file_path, 'w') as f:
                if format_type == LogFormat.JSON:
                    export_data = {
                        'export_time': datetime.now().isoformat(),
                        'log_count': len(logs),
                        'logs': [log.to_dict() for log in logs]
                    }
                    json.dump(export_data, f, indent=2, default=str)
                else:
                    for log in logs:
                        f.write(f"{log.timestamp.isoformat()} [{log.level}] "
                               f"{log.logger_name}: {log.message}\n")
            
            return True
            
        except Exception as e:
            logging.getLogger().error(f"Failed to export logs: {e}")
            return False
    
    def _cleanup_old_logs(self) -> None:
        """Cleanup old log files."""
        try:
            cutoff_time = datetime.now() - timedelta(days=30)
            
            for log_file in self._log_dir.glob(f"{self.app_name}*.log*"):
                if log_file.stat().st_mtime < cutoff_time.timestamp():
                    log_file.unlink()
                    logging.getLogger().info(f"Cleaned up old log file: {log_file}")
        
        except Exception as e:
            logging.getLogger().error(f"Error during log cleanup: {e}")
    
    def shutdown(self) -> None:
        """Shutdown logging system."""
        with self._lock:
            # Stop cleanup timer
            if hasattr(self, '_cleanup_timer'):
                self._cleanup_timer.stop()
            
            # Close all handlers
            for handler in self._handlers.values():
                handler.close()
            
            # Clear handlers
            logging.getLogger().handlers.clear()
            self._handlers.clear()
            self._loggers.clear()


# Global logging system instance
logging_system: Optional[LoggingSystem] = None


def get_logging_system() -> LoggingSystem:
    """Get global logging system instance."""
    global logging_system
    if logging_system is None:
        logging_system = LoggingSystem()
    return logging_system


def get_logger(name: str) -> logging.Logger:
    """Convenience function to get a logger."""
    return get_logging_system().get_logger(name)


def set_log_level(level: LogLevel) -> None:
    """Convenience function to set log level."""
    get_logging_system().set_log_level(level)
