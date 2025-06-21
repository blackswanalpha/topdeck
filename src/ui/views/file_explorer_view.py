"""File explorer view with preview capabilities."""

from typing import Dict, Any, List, Optional
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QTreeWidget, QTreeWidgetItem,
    QTextEdit, QLabel, QPushButton, QLineEdit, QComboBox, QCheckBox, QListWidget,
    QListWidgetItem, QFrame, QScrollArea, QMessageBox, QMenu, QFileDialog,
    QProgressBar, QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread, QMimeData
from PyQt6.QtGui import QFont, QPixmap, QIcon, QAction, QDrag

from ui.views.base_view import BaseView
from services.base_service import service_manager
from services.file_service import FileService


class FilePreviewWidget(QWidget):
    """Widget for displaying file previews."""
    
    def __init__(self, parent=None):
        """Initialize file preview widget."""
        super().__init__(parent)
        self._setup_ui()
        self.current_file = None
    
    def _setup_ui(self) -> None:
        """Setup preview widget UI."""
        layout = QVBoxLayout(self)
        
        # Header
        self.header_label = QLabel("File Preview")
        self.header_label.setFont(QFont("", 12, QFont.Weight.Bold))
        self.header_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.header_label)
        
        # File info section
        self.info_frame = QFrame()
        self.info_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        info_layout = QVBoxLayout(self.info_frame)
        
        self.file_name_label = QLabel("No file selected")
        self.file_name_label.setFont(QFont("", 10, QFont.Weight.Bold))
        self.file_name_label.setWordWrap(True)
        info_layout.addWidget(self.file_name_label)
        
        self.file_details_label = QLabel("")
        self.file_details_label.setWordWrap(True)
        info_layout.addWidget(self.file_details_label)
        
        layout.addWidget(self.info_frame)
        
        # Preview content area
        self.preview_area = QScrollArea()
        self.preview_area.setWidgetResizable(True)
        self.preview_area.setMinimumHeight(200)
        
        self.preview_content = QWidget()
        self.preview_layout = QVBoxLayout(self.preview_content)
        
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setPlaceholderText("Preview will appear here...")
        self.preview_layout.addWidget(self.preview_text)
        
        self.preview_area.setWidget(self.preview_content)
        layout.addWidget(self.preview_area)
        
        # Action buttons
        buttons_layout = QHBoxLayout()
        
        self.open_button = QPushButton("Open")
        self.open_button.clicked.connect(self._open_file)
        self.open_button.setEnabled(False)
        buttons_layout.addWidget(self.open_button)
        
        self.copy_path_button = QPushButton("Copy Path")
        self.copy_path_button.clicked.connect(self._copy_path)
        self.copy_path_button.setEnabled(False)
        buttons_layout.addWidget(self.copy_path_button)
        
        buttons_layout.addStretch()
        layout.addLayout(buttons_layout)
    
    def show_preview(self, file_info: Dict[str, Any], preview_data: Optional[Dict[str, Any]] = None) -> None:
        """Show preview for a file.
        
        Args:
            file_info: File information dictionary
            preview_data: Preview data from service
        """
        self.current_file = file_info
        
        # Update header
        self.header_label.setText(f"Preview: {file_info['name']}")
        
        # Update file info
        self.file_name_label.setText(file_info['name'])
        
        details = [
            f"Size: {file_info['size_formatted']}",
            f"Type: {file_info['mime_type']}",
            f"Modified: {file_info['modified'][:19].replace('T', ' ')}",
            f"Permissions: {file_info['permissions']}"
        ]
        self.file_details_label.setText("\n".join(details))
        
        # Update preview content
        if preview_data and preview_data.get('preview_type') == 'text':
            self.preview_text.setPlainText(preview_data.get('content', ''))
        elif file_info['is_dir']:
            self.preview_text.setPlainText("Directory - double-click to navigate")
        elif file_info['category'] == 'image':
            self.preview_text.setPlainText("Image file - click 'Open' to view with system default")
        else:
            self.preview_text.setPlainText(f"Binary file ({file_info['category']}) - click 'Open' to view with system default")
        
        # Enable buttons
        self.open_button.setEnabled(True)
        self.copy_path_button.setEnabled(True)
    
    def clear_preview(self) -> None:
        """Clear the preview."""
        self.current_file = None
        self.header_label.setText("File Preview")
        self.file_name_label.setText("No file selected")
        self.file_details_label.setText("")
        self.preview_text.clear()
        self.open_button.setEnabled(False)
        self.copy_path_button.setEnabled(False)
    
    def _open_file(self) -> None:
        """Open the current file with system default."""
        if self.current_file:
            # Emit signal to parent to handle file opening
            self.parent().open_file_requested.emit(self.current_file['path'])
    
    def _copy_path(self) -> None:
        """Copy file path to clipboard."""
        if self.current_file:
            from PyQt6.QtWidgets import QApplication
            clipboard = QApplication.clipboard()
            clipboard.setText(self.current_file['path'])


class FileExplorerView(BaseView):
    """File explorer view with preview capabilities."""
    
    # Signals
    open_file_requested = pyqtSignal(str)  # file_path
    
    def __init__(self, parent=None):
        """Initialize file explorer view."""
        # Initialize components
        self.file_service = None
        self.file_table = None
        self.preview_widget = None
        self.path_edit = None
        self.bookmarks_list = None
        self.filter_combo = None
        self.show_hidden_check = None
        self.current_data = {}
        
        # Call parent init
        super().__init__("File Explorer", parent)
        
        self._setup_service()
        self._connect_signals()
    
    def init_ui(self) -> None:
        """Initialize the file explorer UI."""
        # Create main splitter
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel - navigation and bookmarks
        left_panel = self._create_left_panel()
        main_splitter.addWidget(left_panel)
        
        # Center panel - file list
        center_panel = self._create_center_panel()
        main_splitter.addWidget(center_panel)
        
        # Right panel - preview
        right_panel = self._create_right_panel()
        main_splitter.addWidget(right_panel)
        
        # Set splitter proportions
        main_splitter.setSizes([200, 500, 300])
        
        self.content_layout.addWidget(main_splitter)
        
        # Toolbar
        self._create_toolbar()
    
    def _create_left_panel(self) -> QWidget:
        """Create left navigation panel."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Bookmarks section
        bookmarks_label = QLabel("Bookmarks")
        bookmarks_label.setFont(QFont("", 10, QFont.Weight.Bold))
        layout.addWidget(bookmarks_label)
        
        self.bookmarks_list = QListWidget()
        self.bookmarks_list.itemClicked.connect(self._on_bookmark_clicked)
        layout.addWidget(self.bookmarks_list)
        
        # Quick filters
        filters_label = QLabel("Filters")
        filters_label.setFont(QFont("", 10, QFont.Weight.Bold))
        layout.addWidget(filters_label)
        
        self.filter_combo = QComboBox()
        self.filter_combo.addItems([
            "All Files", "Text Files", "Images", "Audio", "Video", "Documents", "Archives"
        ])
        self.filter_combo.currentTextChanged.connect(self._on_filter_changed)
        layout.addWidget(self.filter_combo)
        
        self.show_hidden_check = QCheckBox("Show Hidden Files")
        self.show_hidden_check.toggled.connect(self._on_show_hidden_toggled)
        layout.addWidget(self.show_hidden_check)
        
        layout.addStretch()
        return panel
    
    def _create_center_panel(self) -> QWidget:
        """Create center file list panel."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Path navigation
        nav_layout = QHBoxLayout()
        
        up_button = QPushButton("↑")
        up_button.setMaximumWidth(30)
        up_button.clicked.connect(self._navigate_up)
        nav_layout.addWidget(up_button)
        
        self.path_edit = QLineEdit()
        self.path_edit.returnPressed.connect(self._navigate_to_path)
        nav_layout.addWidget(self.path_edit)
        
        refresh_button = QPushButton("⟳")
        refresh_button.setMaximumWidth(30)
        refresh_button.clicked.connect(self._refresh_current)
        nav_layout.addWidget(refresh_button)
        
        layout.addLayout(nav_layout)
        
        # File table
        self.file_table = QTableWidget()
        self.file_table.setColumnCount(4)
        self.file_table.setHorizontalHeaderLabels(["Name", "Size", "Type", "Modified"])
        
        # Configure table
        header = self.file_table.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        
        self.file_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.file_table.setAlternatingRowColors(True)
        self.file_table.setSortingEnabled(True)
        
        # Connect signals
        self.file_table.itemSelectionChanged.connect(self._on_file_selected)
        self.file_table.itemDoubleClicked.connect(self._on_file_double_clicked)
        self.file_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.file_table.customContextMenuRequested.connect(self._show_context_menu)
        
        layout.addWidget(self.file_table)
        
        # Status bar
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)
        
        return panel
    
    def _create_right_panel(self) -> QWidget:
        """Create right preview panel."""
        self.preview_widget = FilePreviewWidget(self)
        return self.preview_widget
    
    def _create_toolbar(self) -> None:
        """Create toolbar with common actions."""
        toolbar_layout = QHBoxLayout()
        
        # Navigation buttons
        home_button = QPushButton("Home")
        home_button.clicked.connect(self._navigate_home)
        toolbar_layout.addWidget(home_button)
        
        # View options
        toolbar_layout.addStretch()
        
        # Add to main layout
        toolbar_widget = QWidget()
        toolbar_widget.setLayout(toolbar_layout)
        self.content_layout.insertWidget(0, toolbar_widget)
    
    def _setup_service(self) -> None:
        """Setup the file service."""
        self.file_service = service_manager.get_service("file")
        if not self.file_service:
            self.file_service = FileService()
            service_manager.register_service("file", self.file_service)
        
        # Start service
        self.file_service.start()
    
    def _connect_signals(self) -> None:
        """Connect service signals."""
        if self.file_service:
            self.file_service.data_updated.connect(self.update_data)
            self.file_service.error_occurred.connect(self.show_error)
        
        # Connect preview widget signal
        self.open_file_requested.connect(self._open_file_with_system)

    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new file data."""
        if not data:
            return

        self.current_data = data

        # Update path
        if self.path_edit:
            self.path_edit.setText(data.get('current_path', ''))

        # Update bookmarks
        self._update_bookmarks(data.get('bookmarks', []))

        # Update file table
        self._update_file_table(data.get('files', []))

        # Update status
        total_files = data.get('total_files', 0)
        total_dirs = data.get('total_dirs', 0)
        if self.status_label:
            self.status_label.setText(f"{total_dirs} folders, {total_files} files")

        # Update filter state
        if self.show_hidden_check:
            self.show_hidden_check.setChecked(data.get('show_hidden', False))

    def _update_bookmarks(self, bookmarks: List[Dict[str, str]]) -> None:
        """Update bookmarks list."""
        if not self.bookmarks_list:
            return

        self.bookmarks_list.clear()
        for bookmark in bookmarks:
            item = QListWidgetItem(bookmark['name'])
            item.setData(Qt.ItemDataRole.UserRole, bookmark['path'])
            self.bookmarks_list.addItem(item)

    def _update_file_table(self, files: List[Dict[str, Any]]) -> None:
        """Update file table with file list."""
        if not self.file_table:
            return

        self.file_table.setRowCount(len(files))

        for row, file_info in enumerate(files):
            # Name
            name_item = QTableWidgetItem(file_info['name'])
            if file_info['is_dir']:
                name_item.setText(f"📁 {file_info['name']}")
            else:
                # Add icon based on file type
                icon = self._get_file_icon(file_info['category'])
                name_item.setText(f"{icon} {file_info['name']}")

            name_item.setData(Qt.ItemDataRole.UserRole, file_info)
            self.file_table.setItem(row, 0, name_item)

            # Size
            size_item = QTableWidgetItem(file_info['size_formatted'])
            size_item.setData(Qt.ItemDataRole.UserRole, file_info['size'])
            self.file_table.setItem(row, 1, size_item)

            # Type
            type_item = QTableWidgetItem(file_info['category'].title())
            self.file_table.setItem(row, 2, type_item)

            # Modified
            modified = file_info['modified'][:19].replace('T', ' ')
            modified_item = QTableWidgetItem(modified)
            self.file_table.setItem(row, 3, modified_item)

    def _get_file_icon(self, category: str) -> str:
        """Get emoji icon for file category."""
        icons = {
            "text": "📄",
            "image": "🖼️",
            "audio": "🎵",
            "video": "🎬",
            "document": "📋",
            "archive": "📦",
            "application": "⚙️",
            "directory": "📁",
            "other": "📄"
        }
        return icons.get(category, "📄")

    def _on_bookmark_clicked(self, item: QListWidgetItem) -> None:
        """Handle bookmark click."""
        path = item.data(Qt.ItemDataRole.UserRole)
        if path and self.file_service:
            if self.file_service.navigate_to(path):
                self.file_service.refresh_now()
            else:
                self.show_error(f"Cannot navigate to: {path}")

    def _on_filter_changed(self, filter_text: str) -> None:
        """Handle filter change."""
        if not self.file_service:
            return

        filter_map = {
            "All Files": "all",
            "Text Files": "text",
            "Images": "image",
            "Audio": "audio",
            "Video": "video",
            "Documents": "document",
            "Archives": "archive"
        }

        filter_type = filter_map.get(filter_text, "all")
        self.file_service.set_file_filter(filter_type)
        self.file_service.refresh_now()

    def _on_show_hidden_toggled(self, checked: bool) -> None:
        """Handle show hidden files toggle."""
        if self.file_service:
            self.file_service.set_show_hidden(checked)
            self.file_service.refresh_now()

    def _navigate_up(self) -> None:
        """Navigate to parent directory."""
        if self.file_service:
            if self.file_service.navigate_up():
                self.file_service.refresh_now()

    def _navigate_to_path(self) -> None:
        """Navigate to path in path edit."""
        if self.file_service and self.path_edit:
            path = self.path_edit.text().strip()
            if path:
                if self.file_service.navigate_to(path):
                    self.file_service.refresh_now()
                else:
                    self.show_error(f"Cannot navigate to: {path}")

    def _navigate_home(self) -> None:
        """Navigate to home directory."""
        if self.file_service:
            home_path = str(Path.home())
            if self.file_service.navigate_to(home_path):
                self.file_service.refresh_now()

    def _refresh_current(self) -> None:
        """Refresh current directory."""
        if self.file_service:
            self.file_service.refresh_now()

    def _on_file_selected(self) -> None:
        """Handle file selection."""
        current_row = self.file_table.currentRow()
        if current_row >= 0:
            name_item = self.file_table.item(current_row, 0)
            if name_item:
                file_info = name_item.data(Qt.ItemDataRole.UserRole)
                if file_info:
                    # Get preview data
                    preview_data = None
                    if self.file_service and not file_info['is_dir']:
                        preview_data = self.file_service.get_file_preview(file_info['path'])

                    # Show preview
                    self.preview_widget.show_preview(file_info, preview_data)

    def _on_file_double_clicked(self, item: QTableWidgetItem) -> None:
        """Handle file double-click."""
        file_info = item.data(Qt.ItemDataRole.UserRole)
        if not file_info:
            return

        if file_info['is_dir']:
            # Navigate to directory
            if self.file_service:
                if self.file_service.navigate_to(file_info['path']):
                    self.file_service.refresh_now()
                else:
                    self.show_error(f"Cannot navigate to: {file_info['path']}")
        else:
            # Open file
            self._open_file_with_system(file_info['path'])

    def _show_context_menu(self, position) -> None:
        """Show context menu for file operations."""
        item = self.file_table.itemAt(position)
        if not item:
            return

        file_info = item.data(Qt.ItemDataRole.UserRole)
        if not file_info:
            return

        menu = QMenu(self)

        # Open action
        open_action = menu.addAction("Open")
        open_action.triggered.connect(lambda: self._open_file_with_system(file_info['path']))

        # Copy path action
        copy_path_action = menu.addAction("Copy Path")
        copy_path_action.triggered.connect(lambda: self._copy_path_to_clipboard(file_info['path']))

        menu.addSeparator()

        # Properties action
        properties_action = menu.addAction("Properties")
        properties_action.triggered.connect(lambda: self._show_file_properties(file_info))

        menu.exec(self.file_table.mapToGlobal(position))

    def _open_file_with_system(self, file_path: str) -> None:
        """Open file with system default application."""
        if self.file_service:
            if self.file_service.open_file_with_system(file_path):
                self.show_info(f"Opened: {Path(file_path).name}")
            else:
                self.show_error(f"Cannot open: {file_path}")

    def _copy_path_to_clipboard(self, file_path: str) -> None:
        """Copy file path to clipboard."""
        from PyQt6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(file_path)
        self.show_info("Path copied to clipboard")

    def _show_file_properties(self, file_info: Dict[str, Any]) -> None:
        """Show file properties dialog."""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QDialogButtonBox

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Properties - {file_info['name']}")
        dialog.setMinimumSize(400, 300)

        layout = QVBoxLayout(dialog)

        # File information
        info_text = f"""
Name: {file_info['name']}
Path: {file_info['path']}
Type: {file_info['mime_type']}
Size: {file_info['size_formatted']} ({file_info['size']:,} bytes)
Modified: {file_info['modified'][:19].replace('T', ' ')}
Created: {file_info['created'][:19].replace('T', ' ')}
Permissions: {file_info['permissions']}
Readable: {'Yes' if file_info['owner_readable'] else 'No'}
Writable: {'Yes' if file_info['owner_writable'] else 'No'}
Executable: {'Yes' if file_info['owner_executable'] else 'No'}
        """.strip()

        info_label = QLabel(info_text)
        info_label.setWordWrap(True)
        layout.addWidget(info_label)

        # Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        button_box.accepted.connect(dialog.accept)
        layout.addWidget(button_box)

        dialog.exec()
