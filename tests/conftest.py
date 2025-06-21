"""Pytest configuration and fixtures for TopDeck tests."""

import pytest
import sys
import os
from pathlib import Path
from unittest.mock import Mock, patch
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

# Add src directory to path
src_dir = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_dir))


@pytest.fixture(scope="session")
def qapp():
    """Create QApplication instance for GUI tests."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app
    app.quit()


@pytest.fixture
def mock_config():
    """Mock configuration manager."""
    with patch('core.config_manager.config') as mock:
        mock.get.return_value = "test_value"
        mock.set.return_value = None
        mock.save.return_value = None
        yield mock


@pytest.fixture
def mock_logger():
    """Mock logger."""
    with patch('core.logger.get_logger') as mock:
        logger_mock = Mock()
        mock.return_value = logger_mock
        yield logger_mock


@pytest.fixture
def mock_psutil():
    """Mock psutil for system monitoring tests."""
    with patch('psutil.cpu_percent') as cpu_mock, \
         patch('psutil.virtual_memory') as memory_mock, \
         patch('psutil.disk_usage') as disk_mock, \
         patch('psutil.disk_partitions') as partitions_mock, \
         patch('psutil.process_iter') as process_mock:
        
        # Setup default return values
        cpu_mock.return_value = 50.0
        
        memory_mock.return_value = Mock(
            total=8589934592,  # 8GB
            available=4294967296,  # 4GB
            percent=50.0,
            used=4294967296
        )
        
        disk_mock.return_value = Mock(
            total=1000000000000,  # 1TB
            used=500000000000,    # 500GB
            free=500000000000     # 500GB
        )
        
        partitions_mock.return_value = [
            Mock(device='/dev/sda1', mountpoint='/', fstype='ext4')
        ]
        
        process_mock.return_value = []
        
        yield {
            'cpu': cpu_mock,
            'memory': memory_mock,
            'disk': disk_mock,
            'partitions': partitions_mock,
            'processes': process_mock
        }


@pytest.fixture
def temp_database():
    """Create temporary database for testing."""
    import tempfile
    import sqlite3
    
    # Create temporary database file
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)
    
    # Patch database path
    with patch('core.config_manager.config.get') as config_mock:
        config_mock.return_value = db_path
        
        # Initialize database
        from models.database import init_database
        init_database()
        
        yield db_path
    
    # Cleanup
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture
def sample_note_data():
    """Sample note data for testing."""
    return {
        'title': 'Test Note',
        'content': 'This is a test note content.',
        'category_id': 1,
        'priority': 0,
        'tags': ['test', 'sample'],
        'is_pinned': False,
        'is_archived': False
    }


@pytest.fixture
def sample_category_data():
    """Sample category data for testing."""
    return {
        'name': 'Test Category',
        'description': 'A test category',
        'color': '#0057D8'
    }


@pytest.fixture
def mock_service_manager():
    """Mock service manager."""
    with patch('services.base_service.service_manager') as mock:
        mock.get_service.return_value = None
        mock.register_service.return_value = None
        yield mock


@pytest.fixture
def mock_error_handler():
    """Mock error handler."""
    with patch('core.error_handler.error_handler') as mock:
        mock.handle_error.return_value = True
        yield mock


class MockService:
    """Mock service for testing."""
    
    def __init__(self):
        self.is_running = False
        self.data = {}
    
    def start(self):
        self.is_running = True
    
    def stop(self):
        self.is_running = False
    
    def get_data(self):
        return self.data
    
    def refresh_now(self):
        pass


@pytest.fixture
def mock_disk_service():
    """Mock disk service."""
    service = MockService()
    service.data = {
        'partitions': [
            {
                'device': '/dev/sda1',
                'mountpoint': '/',
                'fstype': 'ext4',
                'total': 1000000000000,
                'used': 500000000000,
                'free': 500000000000,
                'percent': 50.0,
                'total_gb': 931.32,
                'used_gb': 465.66,
                'free_gb': 465.66
            }
        ],
        'io_stats': {
            'read_count': 1000,
            'write_count': 500,
            'read_bytes': 1000000,
            'write_bytes': 500000
        },
        'total_partitions': 1
    }
    return service


@pytest.fixture
def mock_process_service():
    """Mock process service."""
    service = MockService()
    service.data = {
        'processes': [
            {
                'pid': 1234,
                'name': 'test_process',
                'username': 'testuser',
                'status': 'running',
                'cpu_percent': 10.5,
                'memory_percent': 5.2,
                'memory_mb': 100.0,
                'create_time': 1640995200,
                'cmdline': 'test_process --arg'
            }
        ],
        'system_stats': {
            'cpu_percent': 25.0,
            'memory_percent': 60.0,
            'memory_total_gb': 8.0,
            'memory_used_gb': 4.8,
            'memory_available_gb': 3.2
        },
        'process_count': 1
    }
    return service


@pytest.fixture
def mock_network_service():
    """Mock network service."""
    service = MockService()
    service.data = {
        'interfaces': {
            'eth0': {
                'name': 'eth0',
                'bytes_sent': 1000000,
                'bytes_recv': 2000000,
                'packets_sent': 1000,
                'packets_recv': 2000,
                'send_speed_bps': 1024,
                'recv_speed_bps': 2048,
                'send_speed_kbps': 1.0,
                'recv_speed_kbps': 2.0
            }
        },
        'total_stats': {
            'total_sent': 1000000,
            'total_recv': 2000000,
            'total_send_speed_bps': 1024,
            'total_recv_speed_bps': 2048
        },
        'interface_count': 1
    }
    return service


# Test utilities
def wait_for_signal(signal, timeout=1000):
    """Wait for a Qt signal to be emitted."""
    import time
    from PyQt6.QtCore import QEventLoop
    
    loop = QEventLoop()
    signal.connect(loop.quit)
    
    timer = QTimer()
    timer.timeout.connect(loop.quit)
    timer.start(timeout)
    
    loop.exec()
    timer.stop()


def create_test_widget(widget_class, *args, **kwargs):
    """Create a widget for testing."""
    widget = widget_class(*args, **kwargs)
    widget.show()
    return widget
