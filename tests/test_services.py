"""Tests for service functionality."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from PyQt6.QtCore import QObject

from services.base_service import BaseService, ServiceManager
from services.disk_service import DiskService
from services.process_service import ProcessService
from services.network_service import NetworkService
from services.notes_service import NotesService


class TestService(BaseService):
    """Test service implementation."""
    
    def get_data(self):
        return {"test": "data"}


class TestBaseService:
    """Test base service functionality."""
    
    def test_service_initialization(self):
        """Test service initialization."""
        service = TestService(refresh_interval=1000)
        assert service.refresh_interval == 1000
        assert service.is_running() is False
        assert service.get_last_data() is None
    
    def test_service_start_stop(self):
        """Test service start and stop."""
        service = TestService()
        
        # Start service
        service.start()
        assert service.is_running() is True
        
        # Stop service
        service.stop()
        assert service.is_running() is False
    
    def test_service_data_refresh(self):
        """Test service data refresh."""
        service = TestService()
        
        # Test manual refresh
        service.refresh_now()
        data = service.get_last_data()
        assert data == {"test": "data"}
    
    def test_service_signals(self, qapp):
        """Test service signals."""
        service = TestService()
        
        # Mock signal handlers
        data_handler = Mock()
        error_handler = Mock()
        
        service.data_updated.connect(data_handler)
        service.error_occurred.connect(error_handler)
        
        # Trigger data refresh
        service.refresh_now()
        
        # Check signal was emitted
        data_handler.assert_called_once_with({"test": "data"})


class TestServiceManager:
    """Test service manager functionality."""
    
    def test_service_registration(self):
        """Test service registration."""
        manager = ServiceManager()
        service = TestService()
        
        # Register service
        manager.register_service("test", service)
        
        # Retrieve service
        retrieved = manager.get_service("test")
        assert retrieved is service
    
    def test_service_lifecycle(self):
        """Test service lifecycle management."""
        manager = ServiceManager()
        service = TestService()
        
        manager.register_service("test", service)
        
        # Start all services
        manager.start_all()
        assert service.is_running() is True
        
        # Stop all services
        manager.stop_all()
        assert service.is_running() is False
    
    def test_service_removal(self):
        """Test service removal."""
        manager = ServiceManager()
        service = TestService()
        
        manager.register_service("test", service)
        assert manager.get_service("test") is service
        
        # Remove service
        removed = manager.remove_service("test")
        assert removed is service
        assert manager.get_service("test") is None


class TestDiskService:
    """Test disk service functionality."""
    
    @patch('psutil.disk_partitions')
    @patch('psutil.disk_usage')
    @patch('psutil.disk_io_counters')
    def test_disk_data_collection(self, mock_io, mock_usage, mock_partitions):
        """Test disk data collection."""
        # Mock psutil responses
        mock_partitions.return_value = [
            Mock(device='/dev/sda1', mountpoint='/', fstype='ext4')
        ]
        
        mock_usage.return_value = Mock(
            total=1000000000000,
            used=500000000000,
            free=500000000000
        )
        
        mock_io.return_value = Mock(
            read_count=1000,
            write_count=500,
            read_bytes=1000000,
            write_bytes=500000,
            read_time=100,
            write_time=50
        )
        
        service = DiskService()
        data = service.get_data()
        
        assert 'partitions' in data
        assert 'io_stats' in data
        assert len(data['partitions']) == 1
        
        partition = data['partitions'][0]
        assert partition['device'] == '/dev/sda1'
        assert partition['mountpoint'] == '/'
        assert partition['percent'] == 50.0
    
    def test_total_disk_usage(self):
        """Test total disk usage calculation."""
        service = DiskService()
        
        # Mock get_data to return test data
        with patch.object(service, 'get_data') as mock_get_data:
            mock_get_data.return_value = {
                'partitions': [
                    {
                        'total': 1000000000000,
                        'used': 300000000000,
                        'free': 700000000000
                    },
                    {
                        'total': 500000000000,
                        'used': 200000000000,
                        'free': 300000000000
                    }
                ]
            }
            
            total_usage = service.get_total_disk_usage()
            
            assert total_usage['total_size'] == 1500000000000
            assert total_usage['total_used'] == 500000000000
            assert total_usage['total_free'] == 1000000000000
            assert abs(total_usage['total_percent'] - 33.33) < 0.1


class TestProcessService:
    """Test process service functionality."""
    
    @patch('psutil.process_iter')
    @patch('psutil.cpu_percent')
    @patch('psutil.virtual_memory')
    def test_process_data_collection(self, mock_memory, mock_cpu, mock_processes):
        """Test process data collection."""
        # Mock system stats
        mock_cpu.return_value = 25.0
        mock_memory.return_value = Mock(
            total=8589934592,
            used=4294967296,
            available=4294967296,
            percent=50.0
        )
        
        # Mock process
        mock_process = Mock()
        mock_process.info = {
            'pid': 1234,
            'name': 'test_process',
            'username': 'testuser',
            'status': 'running',
            'cpu_percent': 10.0,
            'memory_percent': 5.0,
            'memory_info': Mock(rss=104857600),  # 100MB
            'create_time': 1640995200,
            'cmdline': ['test_process', '--arg']
        }
        
        mock_processes.return_value = [mock_process]
        
        service = ProcessService()
        data = service.get_data()
        
        assert 'processes' in data
        assert 'system_stats' in data
        assert len(data['processes']) == 1
        
        process = data['processes'][0]
        assert process['pid'] == 1234
        assert process['name'] == 'test_process'
        assert process['memory_mb'] == 100.0
    
    @patch('psutil.Process')
    def test_kill_process(self, mock_process_class):
        """Test process killing functionality."""
        mock_process = Mock()
        mock_process_class.return_value = mock_process
        
        service = ProcessService()
        
        # Test successful kill
        result = service.kill_process(1234)
        assert result is True
        mock_process.terminate.assert_called_once()
        
        # Test process not found
        mock_process_class.side_effect = psutil.NoSuchProcess(1234)
        result = service.kill_process(1234)
        assert result is False


class TestNetworkService:
    """Test network service functionality."""
    
    @patch('psutil.net_io_counters')
    @patch('psutil.net_if_addrs')
    @patch('psutil.net_if_stats')
    def test_network_data_collection(self, mock_stats, mock_addrs, mock_io):
        """Test network data collection."""
        # Mock network I/O
        mock_io.return_value = {
            'eth0': Mock(
                bytes_sent=1000000,
                bytes_recv=2000000,
                packets_sent=1000,
                packets_recv=2000,
                errin=0,
                errout=0,
                dropin=0,
                dropout=0
            )
        }
        
        # Mock addresses
        mock_addrs.return_value = {
            'eth0': [
                Mock(
                    family=2,  # AF_INET
                    address='192.168.1.100',
                    netmask='255.255.255.0',
                    broadcast='192.168.1.255'
                )
            ]
        }
        
        # Mock interface stats
        mock_stats.return_value = {
            'eth0': Mock(
                isup=True,
                duplex=2,  # Full duplex
                speed=1000,  # 1Gbps
                mtu=1500
            )
        }
        
        service = NetworkService()
        data = service.get_data()
        
        assert 'interfaces' in data
        assert 'total_stats' in data
        assert 'eth0' in data['interfaces']
        
        interface = data['interfaces']['eth0']
        assert interface['bytes_sent'] == 1000000
        assert interface['bytes_recv'] == 2000000
    
    def test_interface_history(self):
        """Test interface history tracking."""
        service = NetworkService()
        
        # Test getting history for non-existent interface
        history = service.get_interface_history('nonexistent')
        assert history['send_speeds'] == []
        assert history['recv_speeds'] == []
        
        # Test resetting history
        service.reset_interface_history('eth0')
        history = service.get_interface_history('eth0')
        assert history['send_speeds'] == []


class TestNotesService:
    """Test notes service functionality."""
    
    def test_notes_service_initialization(self, temp_database):
        """Test notes service initialization."""
        service = NotesService()
        data = service.get_data()
        
        assert 'notes' in data
        assert 'categories' in data
        assert 'templates' in data
        assert 'stats' in data
    
    def test_create_note(self, temp_database):
        """Test note creation."""
        service = NotesService()
        
        note_id = service.create_note(
            title="Test Note",
            content="Test content",
            tags=["test", "sample"]
        )
        
        assert note_id is not None
        
        # Verify note was created
        data = service.get_data()
        notes = data['notes']
        assert len(notes) > 0
        
        created_note = next((n for n in notes if n['id'] == note_id), None)
        assert created_note is not None
        assert created_note['title'] == "Test Note"
        assert created_note['content'] == "Test content"
        assert "test" in created_note['tags']
    
    def test_update_note(self, temp_database):
        """Test note updating."""
        service = NotesService()
        
        # Create note
        note_id = service.create_note(title="Original Title")
        
        # Update note
        success = service.update_note(note_id, title="Updated Title", is_pinned=True)
        assert success is True
        
        # Verify update
        data = service.get_data()
        updated_note = next((n for n in data['notes'] if n['id'] == note_id), None)
        assert updated_note['title'] == "Updated Title"
        assert updated_note['is_pinned'] is True
    
    def test_delete_note(self, temp_database):
        """Test note deletion."""
        service = NotesService()
        
        # Create note
        note_id = service.create_note(title="To Delete")
        
        # Delete note (soft delete)
        success = service.delete_note(note_id, permanent=False)
        assert success is True
        
        # Verify note is marked as deleted
        data = service.get_data()
        deleted_note = next((n for n in data['notes'] if n['id'] == note_id), None)
        assert deleted_note is None  # Should not appear in regular data
    
    def test_search_notes(self, temp_database):
        """Test note searching."""
        service = NotesService()
        
        # Create test notes
        note1_id = service.create_note(title="Python Tutorial", content="Learn Python programming")
        note2_id = service.create_note(title="JavaScript Guide", content="Web development with JS")
        
        # Search by title
        results = service.search_notes("Python")
        assert len(results) == 1
        assert results[0]['title'] == "Python Tutorial"
        
        # Search by content
        results = service.search_notes("programming")
        assert len(results) == 1
        assert results[0]['content'] == "Learn Python programming"
        
        # Search with no results
        results = service.search_notes("nonexistent")
        assert len(results) == 0
    
    def test_create_category(self, temp_database):
        """Test category creation."""
        service = NotesService()
        
        category_id = service.create_category(
            name="Test Category",
            description="A test category",
            color="#ff0000"
        )
        
        assert category_id is not None
        
        # Verify category was created
        data = service.get_data()
        categories = data['categories']
        created_category = next((c for c in categories if c['id'] == category_id), None)
        assert created_category is not None
        assert created_category['name'] == "Test Category"
        assert created_category['color'] == "#ff0000"
