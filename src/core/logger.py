"""Logging configuration for TopDeck application."""

import logging
import logging.config
import os
from pathlib import Path
from typing import Optional

from core.config_manager import config


class Logger:
    """Centralized logging manager for the application."""
    
    _instance: Optional['Logger'] = None
    _initialized = False
    
    def __new__(cls) -> 'Logger':
        """Singleton pattern implementation."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize logger if not already done."""
        if not self._initialized:
            self._setup_logging()
            Logger._initialized = True
    
    def _setup_logging(self) -> None:
        """Setup logging configuration."""
        # Get log configuration from config
        log_level = config.get('logging.level', 'INFO')
        log_file = config.get('logging.file', '~/.cache/topdeck/logs/app.log')
        
        # Expand path
        log_file = config.expand_path(log_file)
        log_dir = Path(log_file).parent
        
        # Ensure log directory exists
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Configure logging
        logging_config = {
            'version': 1,
            'disable_existing_loggers': False,
            'formatters': {
                'standard': {
                    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
                },
                'simple': {
                    'format': '%(levelname)s - %(message)s'
                }
            },
            'handlers': {
                'console': {
                    'level': log_level,
                    'class': 'logging.StreamHandler',
                    'formatter': 'simple',
                    'stream': 'ext://sys.stdout'
                },
                'file': {
                    'level': log_level,
                    'class': 'logging.handlers.RotatingFileHandler',
                    'formatter': 'standard',
                    'filename': log_file,
                    'maxBytes': 10485760,  # 10MB
                    'backupCount': 5
                }
            },
            'loggers': {
                'topdeck': {
                    'level': log_level,
                    'handlers': ['console', 'file'],
                    'propagate': False
                }
            },
            'root': {
                'level': log_level,
                'handlers': ['console']
            }
        }
        
        logging.config.dictConfig(logging_config)
    
    def get_logger(self, name: str) -> logging.Logger:
        """Get a logger instance.
        
        Args:
            name: Logger name
            
        Returns:
            Logger instance
        """
        return logging.getLogger(f'topdeck.{name}')


# Global logger instance
logger_manager = Logger()


def get_logger(name: str) -> logging.Logger:
    """Convenience function to get a logger.
    
    Args:
        name: Logger name
        
    Returns:
        Logger instance
    """
    return logger_manager.get_logger(name)
