"""Tests for core functionality."""

import pytest
import json
import tempfile
import os
from unittest.mock import Mock, patch, mock_open

from core.config_manager import ConfigManager
from core.logger import Logger, get_logger
from core.error_handler import ErrorHandler, ErrorSeverity, handle_errors


class TestConfigManager:
    """Test configuration manager."""
    
    def test_init_creates_default_config(self):
        """Test that initialization creates default configuration."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            config_path = f.name
        
        try:
            config = ConfigManager(config_path)
            assert config.get('app.name') == 'TopDeck'
            assert config.get('app.version') == '1.0.0'
        finally:
            if os.path.exists(config_path):
                os.unlink(config_path)
    
    def test_get_with_default(self):
        """Test getting values with defaults."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            config_path = f.name
        
        try:
            config = ConfigManager(config_path)
            
            # Test existing key
            assert config.get('app.name') == 'TopDeck'
            
            # Test non-existing key with default
            assert config.get('non.existing.key', 'default') == 'default'
            
            # Test nested key
            assert config.get('ui.sidebar_width', 200) == 200
        finally:
            if os.path.exists(config_path):
                os.unlink(config_path)
    
    def test_set_and_get(self):
        """Test setting and getting values."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            config_path = f.name
        
        try:
            config = ConfigManager(config_path)
            
            # Set simple value
            config.set('test.key', 'test_value')
            assert config.get('test.key') == 'test_value'
            
            # Set nested value
            config.set('test.nested.key', 42)
            assert config.get('test.nested.key') == 42
        finally:
            if os.path.exists(config_path):
                os.unlink(config_path)
    
    def test_expand_path(self):
        """Test path expansion."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            config_path = f.name
        
        try:
            config = ConfigManager(config_path)
            
            # Test home directory expansion
            expanded = config.expand_path('~/test')
            assert expanded.startswith(os.path.expanduser('~'))
            
            # Test absolute path
            expanded = config.expand_path('/absolute/path')
            assert expanded == '/absolute/path'
        finally:
            if os.path.exists(config_path):
                os.unlink(config_path)
    
    def test_save_and_load(self):
        """Test saving and loading configuration."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            config_path = f.name
        
        try:
            # Create config and set values
            config1 = ConfigManager(config_path)
            config1.set('test.save', 'saved_value')
            config1.save()
            
            # Create new config instance and verify value persisted
            config2 = ConfigManager(config_path)
            assert config2.get('test.save') == 'saved_value'
        finally:
            if os.path.exists(config_path):
                os.unlink(config_path)


class TestLogger:
    """Test logging functionality."""
    
    def test_singleton_pattern(self):
        """Test that Logger follows singleton pattern."""
        logger1 = Logger()
        logger2 = Logger()
        assert logger1 is logger2
    
    def test_get_logger(self):
        """Test getting logger instances."""
        logger1 = get_logger('test1')
        logger2 = get_logger('test2')
        logger3 = get_logger('test1')  # Same name
        
        assert logger1.name == 'topdeck.test1'
        assert logger2.name == 'topdeck.test2'
        assert logger1.name == logger3.name
    
    @patch('core.config_manager.config')
    def test_logger_configuration(self, mock_config):
        """Test logger configuration."""
        mock_config.get.side_effect = lambda key, default: {
            'logging.level': 'DEBUG',
            'logging.file': '/tmp/test.log'
        }.get(key, default)
        mock_config.expand_path.return_value = '/tmp/test.log'
        
        # Create new logger instance
        logger = Logger()
        test_logger = logger.get_logger('test')
        
        assert test_logger is not None
        assert test_logger.name == 'topdeck.test'


class TestErrorHandler:
    """Test error handling functionality."""
    
    def test_error_handler_singleton(self):
        """Test error handler singleton behavior."""
        from core.error_handler import error_handler
        handler1 = ErrorHandler()
        assert error_handler is not None
    
    def test_handle_error_basic(self):
        """Test basic error handling."""
        handler = ErrorHandler()
        
        # Create test error
        test_error = ValueError("Test error")
        
        # Handle error
        result = handler.handle_error(
            test_error, 
            "test_context", 
            ErrorSeverity.LOW,
            show_user=False,
            attempt_recovery=False
        )
        
        # Should return False since no recovery was attempted
        assert result is False
        
        # Check error was logged
        stats = handler.get_error_statistics()
        assert stats['total_errors'] > 0
    
    def test_recovery_strategy(self):
        """Test error recovery strategies."""
        handler = ErrorHandler()
        
        # Register mock recovery strategy
        recovery_called = False
        def mock_recovery(error):
            nonlocal recovery_called
            recovery_called = True
            return True
        
        handler.register_recovery_strategy("test_context", mock_recovery)
        
        # Handle error with recovery
        test_error = RuntimeError("Test error")
        result = handler.handle_error(
            test_error,
            "test_context",
            ErrorSeverity.MEDIUM,
            show_user=False,
            attempt_recovery=True
        )
        
        assert result is True
        assert recovery_called is True
    
    def test_error_decorator(self):
        """Test error handling decorator."""
        @handle_errors("test_function", ErrorSeverity.LOW, show_user=False)
        def test_function():
            raise ValueError("Test error")
        
        # Should not raise exception
        result = test_function()
        assert result is None
    
    def test_max_retries(self):
        """Test maximum retry limit."""
        handler = ErrorHandler()
        handler._max_retries = 2
        
        # Register recovery strategy that always fails
        def failing_recovery(error):
            return False
        
        handler.register_recovery_strategy("test_retry", failing_recovery)
        
        # Trigger multiple errors
        test_error = RuntimeError("Test error")
        for i in range(5):
            handler.handle_error(
                test_error,
                "test_retry",
                ErrorSeverity.LOW,
                show_user=False,
                attempt_recovery=True
            )
        
        # Check error counts
        stats = handler.get_error_statistics()
        assert "test_retry:RuntimeError" in stats['error_counts']
        assert stats['error_counts']["test_retry:RuntimeError"] == 5
    
    def test_reset_error_counts(self):
        """Test resetting error counts."""
        handler = ErrorHandler()
        
        # Generate some errors
        test_error = ValueError("Test error")
        handler.handle_error(test_error, "test1", show_user=False, attempt_recovery=False)
        handler.handle_error(test_error, "test2", show_user=False, attempt_recovery=False)
        
        # Check counts exist
        stats = handler.get_error_statistics()
        assert stats['total_errors'] > 0
        
        # Reset all counts
        handler.reset_error_counts()
        
        # Check counts are cleared
        stats = handler.get_error_statistics()
        assert stats['total_errors'] == 0
    
    def test_user_friendly_messages(self):
        """Test user-friendly error message generation."""
        handler = ErrorHandler()
        
        # Test different error types
        db_error = Exception("database connection failed")
        message = handler._create_user_friendly_message(db_error, "database_service")
        assert "database" in message.lower()
        
        network_error = Exception("network timeout")
        message = handler._create_user_friendly_message(network_error, "network_monitor")
        assert "network" in message.lower()
        
        permission_error = PermissionError("access denied")
        message = handler._create_user_friendly_message(permission_error, "file_access")
        assert "permission" in message.lower()



