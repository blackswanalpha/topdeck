"""Tests for UI components."""

import pytest
from unittest.mock import Mock, patch
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest

from ui.main_window import MainWindow
from ui.sidebar import Sidebar, SidebarItem
from ui.views.home_view import HomeView, MetricCard
from ui.views.notes_view import NotesView, NoteDialog, CategoryDialog


class TestSidebarItem:
    """Test sidebar item functionality."""
    
    def test_sidebar_item_creation(self, qapp):
        """Test sidebar item creation."""
        item = SidebarItem("test", "Test Item", "test_icon")
        
        assert item.name == "test"
        assert item.title == "Test Item"
        assert item.icon_name == "test_icon"
        assert item.text() == "Test Item"
        assert item.isCheckable() is True
    
    def test_sidebar_item_active_state(self, qapp):
        """Test sidebar item active state."""
        item = SidebarItem("test", "Test Item")
        
        # Initially not active
        assert item.is_active() is False
        assert item.isChecked() is False
        
        # Set active
        item.set_active(True)
        assert item.is_active() is True
        assert item.isChecked() is True
        
        # Set inactive
        item.set_active(False)
        assert item.is_active() is False
        assert item.isChecked() is False


class TestSidebar:
    """Test sidebar functionality."""
    
    @patch('core.config_manager.config')
    def test_sidebar_creation(self, mock_config, qapp):
        """Test sidebar creation."""
        mock_config.get.return_value = 200
        
        sidebar = Sidebar()
        
        assert sidebar.width() == 200
        assert len(sidebar.get_items()) > 0  # Should have default items
    
    @patch('core.config_manager.config')
    def test_sidebar_item_management(self, mock_config, qapp):
        """Test sidebar item management."""
        mock_config.get.return_value = 200
        
        sidebar = Sidebar()
        initial_count = len(sidebar.get_items())
        
        # Add new item
        sidebar.add_item("test", "Test Item", "test_icon")
        assert len(sidebar.get_items()) == initial_count + 1
        assert "test" in sidebar.get_items()
        
        # Remove item
        success = sidebar.remove_item("test")
        assert success is True
        assert len(sidebar.get_items()) == initial_count
        assert "test" not in sidebar.get_items()
    
    @patch('core.config_manager.config')
    def test_sidebar_selection(self, mock_config, qapp):
        """Test sidebar item selection."""
        mock_config.get.return_value = 200
        
        sidebar = Sidebar()
        
        # Select item
        success = sidebar.select_item("home")
        assert success is True
        assert sidebar.get_current_item() == "home"
        
        # Select non-existent item
        success = sidebar.select_item("nonexistent")
        assert success is False
    
    @patch('core.config_manager.config')
    def test_sidebar_collapse(self, mock_config, qapp):
        """Test sidebar collapse functionality."""
        mock_config.get.side_effect = lambda key, default: {
            'ui.sidebar_width': 200,
            'ui.sidebar_collapsed_width': 60
        }.get(key, default)
        
        sidebar = Sidebar()
        
        # Initially not collapsed
        assert sidebar.is_collapsed() is False
        assert sidebar.width() == 200
        
        # Collapse sidebar
        sidebar.set_collapsed(True)
        assert sidebar.is_collapsed() is True
        assert sidebar.width() == 60
        
        # Expand sidebar
        sidebar.set_collapsed(False)
        assert sidebar.is_collapsed() is False
        assert sidebar.width() == 200


class TestMetricCard:
    """Test metric card functionality."""
    
    def test_metric_card_creation(self, qapp):
        """Test metric card creation."""
        card = MetricCard("CPU Usage")
        
        assert card.title == "CPU Usage"
        assert card.value_label.text() == "--"
        assert card.progress_bar.value() == 0
    
    def test_metric_card_update(self, qapp):
        """Test metric card value updates."""
        card = MetricCard("CPU Usage")
        
        # Update with percentage
        card.update_value(75.5, "High usage", 75)
        
        assert card.value_label.text() == "75.5%"
        assert card.details_label.text() == "High usage"
        assert card.progress_bar.value() == 75
        assert card.progress_bar.isVisible() is True
        
        # Update without percentage
        card.update_value(50.0, "Normal")
        assert card.progress_bar.isVisible() is False


class TestHomeView:
    """Test home view functionality."""
    
    @patch('services.base_service.service_manager')
    def test_home_view_creation(self, mock_service_manager, qapp):
        """Test home view creation."""
        mock_service_manager.get_service.return_value = None
        
        with patch('services.disk_service.DiskService'), \
             patch('services.process_service.ProcessService'):
            
            view = HomeView()
            
            assert view.get_title() == "System Overview"
            assert view.cpu_card is not None
            assert view.memory_card is not None
            assert view.disk_card is not None
            assert view.network_card is not None
    
    @patch('services.base_service.service_manager')
    def test_home_view_data_update(self, mock_service_manager, qapp):
        """Test home view data updates."""
        mock_service_manager.get_service.return_value = None
        
        with patch('services.disk_service.DiskService'), \
             patch('services.process_service.ProcessService'):
            
            view = HomeView()
            
            # Mock service data
            mock_disk_service = Mock()
            mock_disk_service.get_last_data.return_value = {
                'partitions': [{'percent': 60}]
            }
            mock_disk_service.get_total_disk_usage.return_value = {
                'total_percent': 60,
                'total_used_gb': 600,
                'total_size_gb': 1000
            }
            
            mock_process_service = Mock()
            mock_process_service.get_last_data.return_value = {
                'system_stats': {
                    'cpu_percent': 45.0,
                    'memory_percent': 70.0,
                    'memory_used_gb': 5.6,
                    'memory_total_gb': 8.0
                },
                'process_count': 150
            }
            
            view.disk_service = mock_disk_service
            view.process_service = mock_process_service
            
            # Trigger update
            view._update_metrics()
            
            # Verify cards were updated (basic check)
            assert view.cpu_card.value_label.text() == "45.0%"


class TestNoteDialog:
    """Test note dialog functionality."""
    
    def test_note_dialog_creation(self, qapp):
        """Test note dialog creation."""
        categories = [
            {'id': 1, 'name': 'Test Category'},
            {'id': 2, 'name': 'Another Category'}
        ]
        
        dialog = NoteDialog(categories=categories)
        
        assert dialog.windowTitle() == "New Note"
        assert dialog.category_combo.count() == 3  # Including "No Category"
        assert dialog.priority_combo.count() == 4  # Normal, Low, Medium, High
    
    def test_note_dialog_with_data(self, qapp):
        """Test note dialog with existing data."""
        note_data = {
            'title': 'Test Note',
            'content': 'Test content',
            'category_id': 1,
            'priority': 2,
            'tags': ['test', 'sample'],
            'is_pinned': True,
            'is_archived': False
        }
        
        categories = [{'id': 1, 'name': 'Test Category'}]
        
        dialog = NoteDialog(note_data=note_data, categories=categories)
        
        assert dialog.windowTitle() == "Edit Note"
        assert dialog.title_edit.text() == "Test Note"
        assert dialog.content_edit.toPlainText() == "Test content"
        assert dialog.priority_combo.currentIndex() == 2
        assert dialog.tags_edit.text() == "test, sample"
        assert dialog.pinned_check.isChecked() is True
        assert dialog.archived_check.isChecked() is False
    
    def test_note_dialog_get_data(self, qapp):
        """Test getting data from note dialog."""
        dialog = NoteDialog()
        
        # Set some data
        dialog.title_edit.setText("New Note")
        dialog.content_edit.setPlainText("New content")
        dialog.priority_combo.setCurrentIndex(1)
        dialog.tags_edit.setText("tag1, tag2")
        dialog.pinned_check.setChecked(True)
        
        data = dialog.get_note_data()
        
        assert data['title'] == "New Note"
        assert data['content'] == "New content"
        assert data['priority'] == 1
        assert data['tags'] == ['tag1', 'tag2']
        assert data['is_pinned'] is True


class TestCategoryDialog:
    """Test category dialog functionality."""
    
    def test_category_dialog_creation(self, qapp):
        """Test category dialog creation."""
        dialog = CategoryDialog()
        
        assert dialog.windowTitle() == "New Category"
        assert dialog.color_combo.count() > 0
    
    def test_category_dialog_with_data(self, qapp):
        """Test category dialog with existing data."""
        category_data = {
            'name': 'Test Category',
            'description': 'A test category',
            'color': '#28a745'
        }
        
        dialog = CategoryDialog(category_data=category_data)
        
        assert dialog.windowTitle() == "Edit Category"
        assert dialog.name_edit.text() == "Test Category"
        assert dialog.description_edit.toPlainText() == "A test category"
    
    def test_category_dialog_get_data(self, qapp):
        """Test getting data from category dialog."""
        dialog = CategoryDialog()
        
        # Set some data
        dialog.name_edit.setText("New Category")
        dialog.description_edit.setPlainText("New description")
        
        data = dialog.get_category_data()
        
        assert data['name'] == "New Category"
        assert data['description'] == "New description"
        assert 'color' in data


class TestNotesView:
    """Test notes view functionality."""
    
    @patch('services.base_service.service_manager')
    def test_notes_view_creation(self, mock_service_manager, qapp):
        """Test notes view creation."""
        mock_service_manager.get_service.return_value = None
        
        with patch('services.notes_service.NotesService'):
            view = NotesView()
            
            assert view.get_title() == "Notes"
            assert view.notes_list is not None
            assert view.note_content is not None
            assert view.search_edit is not None
    
    @patch('services.base_service.service_manager')
    def test_notes_view_data_update(self, mock_service_manager, qapp):
        """Test notes view data updates."""
        mock_service_manager.get_service.return_value = None
        
        with patch('services.notes_service.NotesService'):
            view = NotesView()
            
            # Mock data
            test_data = {
                'notes': [
                    {
                        'id': 1,
                        'title': 'Test Note',
                        'content': 'Test content',
                        'category_name': 'Test Category',
                        'priority_text': 'Normal',
                        'priority_color': '#6c757d',
                        'is_pinned': False,
                        'is_archived': False,
                        'tags': ['test']
                    }
                ],
                'categories': [
                    {'id': 1, 'name': 'Test Category'}
                ],
                'templates': [],
                'stats': {'total_notes': 1}
            }
            
            # Update view
            view.update_data(test_data)
            
            # Check that data was processed
            assert len(view.categories_data) == 1
            assert view.notes_list.count() == 1


class TestMainWindow:
    """Test main window functionality."""
    
    @patch('core.config_manager.config')
    @patch('services.base_service.service_manager')
    def test_main_window_creation(self, mock_service_manager, mock_config, qapp):
        """Test main window creation."""
        mock_config.get.side_effect = lambda key, default: {
            'app.window.width': 1200,
            'app.window.height': 800,
            'app.window.min_width': 800,
            'app.window.min_height': 600,
            'app.version': '1.0.0'
        }.get(key, default)
        
        mock_service_manager.get_service.return_value = None
        
        with patch('ui.views.home_view.HomeView'), \
             patch('ui.views.disk_view.DiskView'), \
             patch('ui.views.process_view.ProcessView'), \
             patch('ui.views.network_view.NetworkView'), \
             patch('ui.views.sensor_view.SensorView'), \
             patch('ui.views.power_view.PowerView'), \
             patch('ui.views.notes_view.NotesView'):
            
            window = MainWindow()
            
            assert window.windowTitle() == "TopDeck - System Monitor"
            assert window.sidebar is not None
            assert window.content_stack is not None
            assert window.status_label is not None
    
    @patch('core.config_manager.config')
    @patch('services.base_service.service_manager')
    def test_main_window_view_switching(self, mock_service_manager, mock_config, qapp):
        """Test main window view switching."""
        mock_config.get.side_effect = lambda key, default: {
            'app.window.width': 1200,
            'app.window.height': 800,
            'app.window.min_width': 800,
            'app.window.min_height': 600,
            'app.version': '1.0.0'
        }.get(key, default)
        
        mock_service_manager.get_service.return_value = None
        
        with patch('ui.views.home_view.HomeView'), \
             patch('ui.views.disk_view.DiskView'), \
             patch('ui.views.process_view.ProcessView'), \
             patch('ui.views.network_view.NetworkView'), \
             patch('ui.views.sensor_view.SensorView'), \
             patch('ui.views.power_view.PowerView'), \
             patch('ui.views.notes_view.NotesView'):
            
            window = MainWindow()
            
            # Test sidebar selection
            window._on_sidebar_selection("disk")
            
            # Should switch to disk view (basic test)
            assert window.status_label.text().startswith("Viewing:")


# Integration test
class TestIntegration:
    """Integration tests for UI components."""
    
    @patch('core.config_manager.config')
    @patch('services.base_service.service_manager')
    def test_application_startup(self, mock_service_manager, mock_config, qapp):
        """Test basic application startup."""
        mock_config.get.side_effect = lambda key, default: {
            'app.window.width': 800,
            'app.window.height': 600,
            'app.window.min_width': 600,
            'app.window.min_height': 400,
            'app.version': '1.0.0',
            'ui.sidebar_width': 200
        }.get(key, default)
        
        mock_service_manager.get_service.return_value = None
        
        with patch('ui.views.home_view.HomeView'), \
             patch('ui.views.disk_view.DiskView'), \
             patch('ui.views.process_view.ProcessView'), \
             patch('ui.views.network_view.NetworkView'), \
             patch('ui.views.sensor_view.SensorView'), \
             patch('ui.views.power_view.PowerView'), \
             patch('ui.views.notes_view.NotesView'):
            
            # Create main window
            window = MainWindow()
            
            # Basic checks
            assert window is not None
            assert window.sidebar is not None
            assert window.content_stack is not None
            
            # Test that views are registered
            from ui.views.base_view import view_manager
            assert len(view_manager.get_all_views()) > 0
