"""Sidebar navigation component."""

from typing import Dict, List, Optional, Tuple
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QLabel, QFrame, QScrollArea, QSizePolicy)
from PyQt6.QtCore import pyqtSignal, Qt, QSize
from PyQt6.QtGui import QFont, QIcon

from core.logger import get_logger
from core.config_manager import config


class SidebarItem(QPushButton):
    """Individual sidebar navigation item."""
    
    def __init__(self, name: str, title: str, icon: Optional[str] = None, parent: Optional[QWidget] = None):
        """Initialize sidebar item.
        
        Args:
            name: Internal name/identifier
            title: Display title
            icon: Icon name or path
            parent: Parent widget
        """
        super().__init__(parent)
        self.name = name
        self.title = title
        self.icon_name = icon
        self._is_active = False
        
        self._setup_ui()
        self._setup_style()
    
    def _setup_ui(self) -> None:
        """Setup the item UI."""
        self.setCheckable(True)
        self.setMinimumHeight(45)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        
        # Set text
        self.setText(self.title)
        
        # Set icon if provided
        if self.icon_name:
            # For now, just use text. Icons can be added later
            pass
    
    def _setup_style(self) -> None:
        """Setup the item styling."""
        self.setStyleSheet("""
            QPushButton {
                text-align: left;
                padding: 10px 15px;
                border: none;
                background-color: transparent;
                color: #333;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #f0f0f0;
            }
            QPushButton:checked {
                background-color: #0057D8;
                color: white;
                font-weight: bold;
            }
        """)
    
    def set_active(self, active: bool) -> None:
        """Set the active state of the item.
        
        Args:
            active: Whether the item should be active
        """
        self._is_active = active
        self.setChecked(active)
    
    def is_active(self) -> bool:
        """Check if the item is active.
        
        Returns:
            True if active, False otherwise
        """
        return self._is_active


class Sidebar(QWidget):
    """Sidebar navigation component."""
    
    # Signals
    item_selected = pyqtSignal(str)  # Emitted when an item is selected
    
    def __init__(self, parent: Optional[QWidget] = None):
        """Initialize sidebar.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        self.logger = get_logger(self.__class__.__name__)
        self._items: Dict[str, SidebarItem] = {}
        self._current_item: Optional[str] = None
        self._collapsed = False
        
        # Get configuration
        self._normal_width = config.get('ui.sidebar_width', 200)
        self._collapsed_width = config.get('ui.sidebar_collapsed_width', 60)
        
        self._setup_ui()
        self._setup_default_items()
    
    def _setup_ui(self) -> None:
        """Setup the sidebar UI."""
        # Set fixed width
        self.setFixedWidth(self._normal_width)
        self.setMinimumHeight(400)
        
        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Header
        self._create_header(layout)
        
        # Separator
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(separator)
        
        # Scroll area for items
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        # Items container
        self.items_widget = QWidget()
        self.items_layout = QVBoxLayout(self.items_widget)
        self.items_layout.setContentsMargins(0, 10, 0, 10)
        self.items_layout.setSpacing(2)
        
        scroll_area.setWidget(self.items_widget)
        layout.addWidget(scroll_area)
        
        # Add stretch at bottom
        self.items_layout.addStretch()
        
        # Apply styling
        self._setup_style()
    
    def _create_header(self, layout: QVBoxLayout) -> None:
        """Create the sidebar header.
        
        Args:
            layout: Layout to add header to
        """
        header_widget = QWidget()
        header_layout = QVBoxLayout(header_widget)
        header_layout.setContentsMargins(15, 20, 15, 15)
        
        # App title
        title_label = QLabel("TopDeck")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(title_label)
        
        # Subtitle
        subtitle_label = QLabel("System Monitor")
        subtitle_font = QFont()
        subtitle_font.setPointSize(10)
        subtitle_label.setFont(subtitle_font)
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_label.setStyleSheet("color: #666;")
        header_layout.addWidget(subtitle_label)
        
        layout.addWidget(header_widget)
    
    def _setup_style(self) -> None:
        """Setup sidebar styling."""
        self.setStyleSheet("""
            Sidebar {
                background-color: #f8f9fa;
                border-right: 1px solid #dee2e6;
            }
        """)
    
    def _setup_default_items(self) -> None:
        """Setup default navigation items."""
        default_items = [
            ("home", "Home", "home"),
            ("disk", "Disk Usage", "disk"),
            ("processes", "Task Manager", "processes"),
            ("network", "Network Monitor", "network"),
            ("sensors", "Sensors", "sensors"),
            ("power", "Battery & Power", "power"),
            ("notes", "Notes", "notes"),
            ("explorer", "File Explorer", "explorer"),
            ("devices", "Device Manager", "devices"),
            ("actions", "Quick Actions", "actions"),
            ("plugins", "Plugins", "plugins")
        ]
        
        for name, title, icon in default_items:
            self.add_item(name, title, icon)
    
    def add_item(self, name: str, title: str, icon: Optional[str] = None) -> None:
        """Add a new item to the sidebar.
        
        Args:
            name: Internal name/identifier
            title: Display title
            icon: Icon name or path
        """
        if name in self._items:
            self.logger.warning(f"Item {name} already exists")
            return
        
        item = SidebarItem(name, title, icon, self)
        item.clicked.connect(lambda checked, n=name: self._on_item_clicked(n))
        
        self._items[name] = item
        self.items_layout.insertWidget(self.items_layout.count() - 1, item)  # Insert before stretch
        
        self.logger.info(f"Added sidebar item: {name}")
    
    def remove_item(self, name: str) -> bool:
        """Remove an item from the sidebar.
        
        Args:
            name: Item name to remove
            
        Returns:
            True if item was removed, False if not found
        """
        if name not in self._items:
            return False
        
        item = self._items[name]
        self.items_layout.removeWidget(item)
        item.deleteLater()
        del self._items[name]
        
        # If this was the current item, clear selection
        if self._current_item == name:
            self._current_item = None
        
        self.logger.info(f"Removed sidebar item: {name}")
        return True
    
    def select_item(self, name: str) -> bool:
        """Select a specific item.
        
        Args:
            name: Item name to select
            
        Returns:
            True if item was selected, False if not found
        """
        if name not in self._items:
            return False
        
        # Deselect current item
        if self._current_item and self._current_item in self._items:
            self._items[self._current_item].set_active(False)
        
        # Select new item
        self._items[name].set_active(True)
        self._current_item = name
        
        return True
    
    def get_current_item(self) -> Optional[str]:
        """Get the currently selected item.
        
        Returns:
            Current item name or None if no selection
        """
        return self._current_item
    
    def get_items(self) -> List[str]:
        """Get list of all item names.
        
        Returns:
            List of item names
        """
        return list(self._items.keys())
    
    def _on_item_clicked(self, name: str) -> None:
        """Handle item click.
        
        Args:
            name: Name of clicked item
        """
        if self.select_item(name):
            self.item_selected.emit(name)
    
    def set_collapsed(self, collapsed: bool) -> None:
        """Set sidebar collapsed state.
        
        Args:
            collapsed: Whether to collapse the sidebar
        """
        self._collapsed = collapsed
        if collapsed:
            self.setFixedWidth(self._collapsed_width)
            # Hide text, show only icons
            for item in self._items.values():
                item.setText("")
        else:
            self.setFixedWidth(self._normal_width)
            # Show text again
            for item in self._items.values():
                item.setText(item.title)
    
    def is_collapsed(self) -> bool:
        """Check if sidebar is collapsed.
        
        Returns:
            True if collapsed, False otherwise
        """
        return self._collapsed
