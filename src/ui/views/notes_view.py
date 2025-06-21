"""Notes management view."""

from typing import Dict, Any, List, Optional
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
                            QTableWidgetItem, QHeaderView, QPushButton, QLabel,
                            QFrame, QLineEdit, QTextEdit, QComboBox, QDialog,
                            QDialogButtonBox, QFormLayout, QSpinBox, QCheckBox,
                            QTabWidget, QListWidget, QListWidgetItem, QSplitter,
                            QMessageBox, QMenu, QInputDialog, QToolBar, QFontComboBox,
                            QColorDialog, QFileDialog)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QColor, QAction, QTextCharFormat, QTextCursor

from ui.views.base_view import BaseView
from services.base_service import service_manager
from services.notes_service import NotesService


class NoteDialog(QDialog):
    """Dialog for creating/editing notes."""
    
    def __init__(self, note_data: Optional[Dict] = None, categories: List[Dict] = None, parent=None):
        """Initialize note dialog.
        
        Args:
            note_data: Existing note data for editing
            categories: Available categories
            parent: Parent widget
        """
        super().__init__(parent)
        self.note_data = note_data
        self.categories = categories or []
        self.is_editing = note_data is not None
        
        self.setWindowTitle("Edit Note" if self.is_editing else "New Note")
        self.setMinimumSize(600, 500)
        
        self._setup_ui()
        self._populate_data()
    
    def _setup_ui(self) -> None:
        """Setup dialog UI."""
        layout = QVBoxLayout(self)
        
        # Form layout
        form_layout = QFormLayout()
        
        # Title
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Enter note title...")
        form_layout.addRow("Title:", self.title_edit)
        
        # Category
        self.category_combo = QComboBox()
        self.category_combo.addItem("No Category", None)
        for category in self.categories:
            self.category_combo.addItem(category['name'], category['id'])
        form_layout.addRow("Category:", self.category_combo)
        
        # Priority
        self.priority_combo = QComboBox()
        self.priority_combo.addItems(["Normal", "Low", "Medium", "High"])
        form_layout.addRow("Priority:", self.priority_combo)
        
        # Tags
        self.tags_edit = QLineEdit()
        self.tags_edit.setPlaceholderText("Enter tags separated by commas...")
        form_layout.addRow("Tags:", self.tags_edit)
        
        # Checkboxes
        checkbox_layout = QHBoxLayout()
        self.pinned_check = QCheckBox("Pinned")
        self.archived_check = QCheckBox("Archived")
        checkbox_layout.addWidget(self.pinned_check)
        checkbox_layout.addWidget(self.archived_check)
        checkbox_layout.addStretch()
        form_layout.addRow("Options:", checkbox_layout)
        
        layout.addLayout(form_layout)
        
        # Content
        content_label = QLabel("Content:")
        content_label.setFont(QFont("", 10, QFont.Weight.Bold))
        layout.addWidget(content_label)

        # Rich text toolbar
        self._create_rich_text_toolbar(layout)

        self.content_edit = QTextEdit()
        self.content_edit.setPlaceholderText("Enter note content...")
        self.content_edit.setAcceptRichText(True)
        layout.addWidget(self.content_edit)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def _create_rich_text_toolbar(self, layout: QVBoxLayout) -> None:
        """Create rich text formatting toolbar."""
        toolbar = QToolBar()
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

        # Bold action
        bold_action = QAction("B", self)
        bold_action.setCheckable(True)
        bold_action.setToolTip("Bold")
        bold_action.triggered.connect(self._toggle_bold)
        toolbar.addAction(bold_action)

        # Italic action
        italic_action = QAction("I", self)
        italic_action.setCheckable(True)
        italic_action.setToolTip("Italic")
        italic_action.triggered.connect(self._toggle_italic)
        toolbar.addAction(italic_action)

        # Underline action
        underline_action = QAction("U", self)
        underline_action.setCheckable(True)
        underline_action.setToolTip("Underline")
        underline_action.triggered.connect(self._toggle_underline)
        toolbar.addAction(underline_action)

        toolbar.addSeparator()

        # Font size
        font_size_combo = QComboBox()
        font_size_combo.addItems(["8", "9", "10", "11", "12", "14", "16", "18", "20", "24", "28", "32"])
        font_size_combo.setCurrentText("12")
        font_size_combo.currentTextChanged.connect(self._change_font_size)
        toolbar.addWidget(font_size_combo)

        toolbar.addSeparator()

        # Text color
        color_action = QAction("Color", self)
        color_action.setToolTip("Text Color")
        color_action.triggered.connect(self._change_text_color)
        toolbar.addAction(color_action)

        layout.addWidget(toolbar)

    def _toggle_bold(self) -> None:
        """Toggle bold formatting."""
        if hasattr(self, 'content_edit'):
            fmt = QTextCharFormat()
            fmt.setFontWeight(QFont.Weight.Bold if self.sender().isChecked() else QFont.Weight.Normal)
            self._merge_format_on_word_or_selection(fmt)

    def _toggle_italic(self) -> None:
        """Toggle italic formatting."""
        if hasattr(self, 'content_edit'):
            fmt = QTextCharFormat()
            fmt.setFontItalic(self.sender().isChecked())
            self._merge_format_on_word_or_selection(fmt)

    def _toggle_underline(self) -> None:
        """Toggle underline formatting."""
        if hasattr(self, 'content_edit'):
            fmt = QTextCharFormat()
            fmt.setFontUnderline(self.sender().isChecked())
            self._merge_format_on_word_or_selection(fmt)

    def _change_font_size(self, size_text: str) -> None:
        """Change font size."""
        if hasattr(self, 'content_edit'):
            try:
                size = int(size_text)
                fmt = QTextCharFormat()
                fmt.setFontPointSize(size)
                self._merge_format_on_word_or_selection(fmt)
            except ValueError:
                pass

    def _change_text_color(self) -> None:
        """Change text color."""
        if hasattr(self, 'content_edit'):
            color = QColorDialog.getColor(Qt.GlobalColor.black, self)
            if color.isValid():
                fmt = QTextCharFormat()
                fmt.setForeground(color)
                self._merge_format_on_word_or_selection(fmt)

    def _merge_format_on_word_or_selection(self, fmt: QTextCharFormat) -> None:
        """Apply formatting to selection or current word."""
        cursor = self.content_edit.textCursor()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        cursor.mergeCharFormat(fmt)
        self.content_edit.mergeCurrentCharFormat(fmt)
    
    def _populate_data(self) -> None:
        """Populate dialog with existing note data."""
        if not self.note_data:
            return
        
        self.title_edit.setText(self.note_data.get('title', ''))
        content = self.note_data.get('content', '')
        # Try to set as HTML first, fallback to plain text
        try:
            self.content_edit.setHtml(content)
        except:
            self.content_edit.setPlainText(content)
        
        # Set category
        category_id = self.note_data.get('category_id')
        if category_id:
            for i in range(self.category_combo.count()):
                if self.category_combo.itemData(i) == category_id:
                    self.category_combo.setCurrentIndex(i)
                    break
        
        # Set priority
        priority = self.note_data.get('priority', 0)
        self.priority_combo.setCurrentIndex(priority)
        
        # Set tags
        tags = self.note_data.get('tags', [])
        if tags:
            self.tags_edit.setText(', '.join(tags))
        
        # Set checkboxes
        self.pinned_check.setChecked(self.note_data.get('is_pinned', False))
        self.archived_check.setChecked(self.note_data.get('is_archived', False))
    
    def get_note_data(self) -> Dict[str, Any]:
        """Get note data from dialog.
        
        Returns:
            Dictionary with note data
        """
        tags_text = self.tags_edit.text().strip()
        tags = [tag.strip() for tag in tags_text.split(',') if tag.strip()] if tags_text else []
        
        return {
            'title': self.title_edit.text().strip(),
            'content': self.content_edit.toHtml(),  # Save as HTML to preserve formatting
            'category_id': self.category_combo.currentData(),
            'priority': self.priority_combo.currentIndex(),
            'tags': tags,
            'is_pinned': self.pinned_check.isChecked(),
            'is_archived': self.archived_check.isChecked()
        }


class CategoryDialog(QDialog):
    """Dialog for creating/editing categories."""
    
    def __init__(self, category_data: Optional[Dict] = None, parent=None):
        """Initialize category dialog."""
        super().__init__(parent)
        self.category_data = category_data
        self.is_editing = category_data is not None
        
        self.setWindowTitle("Edit Category" if self.is_editing else "New Category")
        self.setMinimumSize(400, 200)
        
        self._setup_ui()
        self._populate_data()
    
    def _setup_ui(self) -> None:
        """Setup dialog UI."""
        layout = QVBoxLayout(self)
        
        # Form layout
        form_layout = QFormLayout()
        
        # Name
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Enter category name...")
        form_layout.addRow("Name:", self.name_edit)
        
        # Description
        self.description_edit = QTextEdit()
        self.description_edit.setPlaceholderText("Enter category description...")
        self.description_edit.setMaximumHeight(100)
        form_layout.addRow("Description:", self.description_edit)
        
        # Color
        self.color_combo = QComboBox()
        colors = [
            ("Blue", "#0057D8"),
            ("Green", "#28a745"),
            ("Yellow", "#ffc107"),
            ("Red", "#dc3545"),
            ("Purple", "#6f42c1"),
            ("Orange", "#fd7e14"),
            ("Teal", "#20c997"),
            ("Gray", "#6c757d")
        ]
        for name, color in colors:
            self.color_combo.addItem(name, color)
        form_layout.addRow("Color:", self.color_combo)
        
        layout.addLayout(form_layout)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
    
    def _populate_data(self) -> None:
        """Populate dialog with existing category data."""
        if not self.category_data:
            return
        
        self.name_edit.setText(self.category_data.get('name', ''))
        self.description_edit.setPlainText(self.category_data.get('description', ''))
        
        # Set color
        color = self.category_data.get('color', '#0057D8')
        for i in range(self.color_combo.count()):
            if self.color_combo.itemData(i) == color:
                self.color_combo.setCurrentIndex(i)
                break
    
    def get_category_data(self) -> Dict[str, Any]:
        """Get category data from dialog."""
        return {
            'name': self.name_edit.text().strip(),
            'description': self.description_edit.toPlainText(),
            'color': self.color_combo.currentData()
        }


class NotesView(BaseView):
    """View for managing notes, categories, and templates."""
    
    def __init__(self, parent=None):
        """Initialize notes view."""
        # Initialize UI components first
        self.notes_service = None
        self.notes_table = None
        self.search_edit = None
        self.category_filter = None
        self.notes_list = None
        self.note_content = None
        self.current_note_id = None
        self.categories_data = []
        self.templates_data = []
        
        # Call parent init
        super().__init__("Notes", parent)
        
        self._setup_service()
        self._connect_signals()
    
    def init_ui(self) -> None:
        """Initialize the notes view UI."""
        # Create splitter for main layout
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel - notes list and controls
        left_panel = self._create_left_panel()
        main_splitter.addWidget(left_panel)
        
        # Right panel - note content
        right_panel = self._create_right_panel()
        main_splitter.addWidget(right_panel)
        
        # Set splitter proportions
        main_splitter.setSizes([400, 600])
        
        self.content_layout.addWidget(main_splitter)
        
        # Action buttons
        self._create_action_buttons()
    
    def _create_left_panel(self) -> QWidget:
        """Create the left panel with notes list and controls."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Search and filter section
        search_layout = QVBoxLayout()
        
        # Search box
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search notes...")
        self.search_edit.textChanged.connect(self._filter_notes)
        search_layout.addWidget(self.search_edit)
        
        # Filter controls
        filter_layout = QHBoxLayout()
        
        # Category filter
        filter_layout.addWidget(QLabel("Category:"))
        self.category_filter = QComboBox()
        self.category_filter.addItem("All Categories", None)
        self.category_filter.currentTextChanged.connect(self._filter_notes)
        filter_layout.addWidget(self.category_filter)
        
        filter_layout.addStretch()
        search_layout.addLayout(filter_layout)
        
        layout.addLayout(search_layout)
        
        # Notes list
        self.notes_list = QListWidget()
        self.notes_list.itemClicked.connect(self._on_note_selected)
        self.notes_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.notes_list.customContextMenuRequested.connect(self._show_note_context_menu)
        layout.addWidget(self.notes_list)
        
        # Statistics section
        stats_frame = QFrame()
        stats_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        stats_layout = QVBoxLayout(stats_frame)

        stats_label = QLabel("Statistics")
        stats_label.setFont(QFont("", 10, QFont.Weight.Bold))
        stats_layout.addWidget(stats_label)

        self.stats_text = QLabel("Loading...")
        self.stats_text.setWordWrap(True)
        stats_layout.addWidget(self.stats_text)

        layout.addWidget(stats_frame)

        # Quick action buttons
        quick_layout = QHBoxLayout()

        new_note_btn = QPushButton("New Note")
        new_note_btn.clicked.connect(self._create_note)
        quick_layout.addWidget(new_note_btn)

        new_category_btn = QPushButton("New Category")
        new_category_btn.clicked.connect(self._create_category)
        quick_layout.addWidget(new_category_btn)

        layout.addLayout(quick_layout)
        
        return panel
    
    def _create_right_panel(self) -> QWidget:
        """Create the right panel with note content."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Note header
        self.note_header = QLabel("Select a note to view")
        self.note_header.setFont(QFont("", 14, QFont.Weight.Bold))
        self.note_header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.note_header)
        
        # Note content
        self.note_content = QTextEdit()
        self.note_content.setReadOnly(True)
        self.note_content.setPlaceholderText("Note content will appear here...")
        layout.addWidget(self.note_content)
        
        # Note actions
        actions_layout = QHBoxLayout()
        
        self.edit_note_btn = QPushButton("Edit")
        self.edit_note_btn.clicked.connect(self._edit_current_note)
        self.edit_note_btn.setEnabled(False)
        actions_layout.addWidget(self.edit_note_btn)
        
        self.delete_note_btn = QPushButton("Delete")
        self.delete_note_btn.clicked.connect(self._delete_current_note)
        self.delete_note_btn.setEnabled(False)
        self.delete_note_btn.setStyleSheet("QPushButton { background-color: #dc3545; color: white; }")
        actions_layout.addWidget(self.delete_note_btn)
        
        actions_layout.addStretch()
        layout.addLayout(actions_layout)
        
        return panel
    
    def _create_action_buttons(self) -> None:
        """Create main action buttons."""
        buttons_layout = QHBoxLayout()
        
        # Template buttons
        template_btn = QPushButton("From Template")
        template_btn.clicked.connect(self._show_template_menu)
        buttons_layout.addWidget(template_btn)
        
        # Import/Export buttons
        import_btn = QPushButton("Import")
        import_btn.clicked.connect(self._import_notes)
        buttons_layout.addWidget(import_btn)

        export_btn = QPushButton("Export")
        export_btn.clicked.connect(self._export_notes)
        buttons_layout.addWidget(export_btn)
        
        buttons_layout.addStretch()
        
        # Refresh button
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self._refresh_data)
        buttons_layout.addWidget(refresh_btn)
        
        buttons_widget = QWidget()
        buttons_widget.setLayout(buttons_layout)
        self.content_layout.addWidget(buttons_widget)
    
    def _setup_service(self) -> None:
        """Setup the notes service."""
        self.notes_service = service_manager.get_service("notes")
        if not self.notes_service:
            self.notes_service = NotesService()
            service_manager.register_service("notes", self.notes_service)
        
        # Start service
        self.notes_service.start()
    
    def _connect_signals(self) -> None:
        """Connect service signals."""
        if self.notes_service:
            self.notes_service.data_updated.connect(self.update_data)
            self.notes_service.error_occurred.connect(self.show_error)
    
    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new notes data."""
        if not data:
            return
        
        # Store data
        self.categories_data = data.get('categories', [])
        self.templates_data = data.get('templates', [])
        
        # Update category filter
        self._update_category_filter()
        
        # Update notes list
        self._update_notes_list(data.get('notes', []))

        # Update statistics
        self._update_statistics(data)
    
    def _update_category_filter(self) -> None:
        """Update category filter combo box."""
        if not self.category_filter:
            return
        
        current_text = self.category_filter.currentText()
        self.category_filter.clear()
        self.category_filter.addItem("All Categories", None)
        
        for category in self.categories_data:
            self.category_filter.addItem(category['name'], category['id'])
        
        # Restore selection
        index = self.category_filter.findText(current_text)
        if index >= 0:
            self.category_filter.setCurrentIndex(index)
    
    def _update_notes_list(self, notes: List[Dict]) -> None:
        """Update the notes list widget."""
        if not self.notes_list:
            return
        
        self.notes_list.clear()
        
        for note in notes:
            item = QListWidgetItem()
            
            # Create display text
            title = note.get('title', 'Untitled')
            category_name = note.get('category_name', '')
            priority_text = note.get('priority_text', 'Normal')
            
            display_text = title
            if category_name:
                display_text += f" [{category_name}]"
            if note.get('is_pinned'):
                display_text = "📌 " + display_text
            if note.get('is_archived'):
                display_text += " (Archived)"
            
            item.setText(display_text)
            item.setData(Qt.ItemDataRole.UserRole, note)
            
            # Color coding by priority
            priority_color = note.get('priority_color', '#6c757d')
            item.setForeground(QColor(priority_color))
            
            self.notes_list.addItem(item)

    def _update_statistics(self, data: Dict[str, Any]) -> None:
        """Update statistics display."""
        if not hasattr(self, 'stats_text'):
            return

        notes = data.get('notes', [])
        categories = data.get('categories', [])
        templates = data.get('templates', [])

        # Calculate statistics
        total_notes = len(notes)
        pinned_notes = len([n for n in notes if n.get('is_pinned')])
        archived_notes = len([n for n in notes if n.get('is_archived')])
        active_notes = total_notes - archived_notes

        # Priority breakdown
        priority_counts = {0: 0, 1: 0, 2: 0, 3: 0}
        for note in notes:
            priority = note.get('priority', 0)
            priority_counts[priority] = priority_counts.get(priority, 0) + 1

        # Category breakdown
        category_counts = {}
        for note in notes:
            cat_name = note.get('category_name', 'Uncategorized')
            category_counts[cat_name] = category_counts.get(cat_name, 0) + 1

        # Build statistics text
        stats_lines = [
            f"Total Notes: {total_notes}",
            f"Active: {active_notes}",
            f"Pinned: {pinned_notes}",
            f"Archived: {archived_notes}",
            "",
            f"Categories: {len(categories)}",
            f"Templates: {len(templates)}",
            "",
            "Priority Distribution:",
            f"  Normal: {priority_counts[0]}",
            f"  Low: {priority_counts[1]}",
            f"  Medium: {priority_counts[2]}",
            f"  High: {priority_counts[3]}"
        ]

        self.stats_text.setText("\n".join(stats_lines))
    
    def _filter_notes(self) -> None:
        """Filter notes based on search and category."""
        if not self.notes_service:
            return
        
        search_query = self.search_edit.text().strip() if self.search_edit else ""
        category_id = self.category_filter.currentData() if self.category_filter else None
        
        # Get filtered notes
        notes = self.notes_service.search_notes(
            query=search_query,
            category_id=category_id,
            include_archived=True
        )
        
        self._update_notes_list(notes)
    
    def _on_note_selected(self, item: QListWidgetItem) -> None:
        """Handle note selection."""
        note_data = item.data(Qt.ItemDataRole.UserRole)
        if not note_data:
            return
        
        self.current_note_id = note_data['id']
        
        # Update header
        title = note_data.get('title', 'Untitled')
        category_name = note_data.get('category_name', '')
        if category_name:
            title += f" [{category_name}]"
        
        self.note_header.setText(title)
        
        # Update content
        content = note_data.get('content', '')
        # Try to display as HTML first, fallback to plain text
        try:
            self.note_content.setHtml(content)
        except:
            self.note_content.setPlainText(content)
        
        # Enable action buttons
        self.edit_note_btn.setEnabled(True)
        self.delete_note_btn.setEnabled(True)
    
    def _show_note_context_menu(self, position) -> None:
        """Show context menu for notes list."""
        item = self.notes_list.itemAt(position)
        if not item:
            return
        
        note_data = item.data(Qt.ItemDataRole.UserRole)
        if not note_data:
            return
        
        menu = QMenu(self)
        
        # Edit action
        edit_action = menu.addAction("Edit")
        edit_action.triggered.connect(lambda: self._edit_note(note_data))
        
        # Pin/Unpin action
        if note_data.get('is_pinned'):
            pin_action = menu.addAction("Unpin")
            pin_action.triggered.connect(lambda: self._toggle_pin(note_data['id'], False))
        else:
            pin_action = menu.addAction("Pin")
            pin_action.triggered.connect(lambda: self._toggle_pin(note_data['id'], True))
        
        # Archive/Unarchive action
        if note_data.get('is_archived'):
            archive_action = menu.addAction("Unarchive")
            archive_action.triggered.connect(lambda: self._toggle_archive(note_data['id'], False))
        else:
            archive_action = menu.addAction("Archive")
            archive_action.triggered.connect(lambda: self._toggle_archive(note_data['id'], True))
        
        menu.addSeparator()
        
        # Delete action
        delete_action = menu.addAction("Delete")
        delete_action.triggered.connect(lambda: self._delete_note(note_data['id']))
        
        menu.exec(self.notes_list.mapToGlobal(position))
    
    def _create_note(self) -> None:
        """Create a new note."""
        dialog = NoteDialog(categories=self.categories_data, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            note_data = dialog.get_note_data()
            if note_data['title']:
                note_id = self.notes_service.create_note(**note_data)
                if note_id:
                    self.show_info(f"Created note: {note_data['title']}")
                    self._refresh_data()
                else:
                    self.show_error("Failed to create note")
            else:
                self.show_error("Note title is required")
    
    def _edit_current_note(self) -> None:
        """Edit the currently selected note."""
        if not self.current_note_id:
            return
        
        # Get current note data
        current_item = self.notes_list.currentItem()
        if current_item:
            note_data = current_item.data(Qt.ItemDataRole.UserRole)
            self._edit_note(note_data)
    
    def _edit_note(self, note_data: Dict) -> None:
        """Edit a specific note."""
        dialog = NoteDialog(note_data=note_data, categories=self.categories_data, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            updated_data = dialog.get_note_data()
            if updated_data['title']:
                success = self.notes_service.update_note(note_data['id'], **updated_data)
                if success:
                    self.show_info(f"Updated note: {updated_data['title']}")
                    self._refresh_data()
                else:
                    self.show_error("Failed to update note")
            else:
                self.show_error("Note title is required")
    
    def _delete_current_note(self) -> None:
        """Delete the currently selected note."""
        if self.current_note_id:
            self._delete_note(self.current_note_id)
    
    def _delete_note(self, note_id: int) -> None:
        """Delete a specific note."""
        reply = QMessageBox.question(
            self,
            "Delete Note",
            "Are you sure you want to delete this note?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            success = self.notes_service.delete_note(note_id)
            if success:
                self.show_info("Note deleted")
                self._refresh_data()
                # Clear selection
                self.current_note_id = None
                self.note_header.setText("Select a note to view")
                self.note_content.clear()
                self.edit_note_btn.setEnabled(False)
                self.delete_note_btn.setEnabled(False)
            else:
                self.show_error("Failed to delete note")
    
    def _toggle_pin(self, note_id: int, pinned: bool) -> None:
        """Toggle note pin status."""
        success = self.notes_service.update_note(note_id, is_pinned=pinned)
        if success:
            action = "pinned" if pinned else "unpinned"
            self.show_info(f"Note {action}")
            self._refresh_data()
        else:
            self.show_error("Failed to update note")
    
    def _toggle_archive(self, note_id: int, archived: bool) -> None:
        """Toggle note archive status."""
        success = self.notes_service.update_note(note_id, is_archived=archived)
        if success:
            action = "archived" if archived else "unarchived"
            self.show_info(f"Note {action}")
            self._refresh_data()
        else:
            self.show_error("Failed to update note")
    
    def _create_category(self) -> None:
        """Create a new category."""
        dialog = CategoryDialog(parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            category_data = dialog.get_category_data()
            if category_data['name']:
                category_id = self.notes_service.create_category(**category_data)
                if category_id:
                    self.show_info(f"Created category: {category_data['name']}")
                    self._refresh_data()
                else:
                    self.show_error("Failed to create category")
            else:
                self.show_error("Category name is required")
    
    def _show_template_menu(self) -> None:
        """Show template selection menu."""
        if not self.templates_data:
            self.show_info("No templates available")
            return
        
        menu = QMenu(self)
        
        for template in self.templates_data:
            action = menu.addAction(template['name'])
            action.triggered.connect(lambda checked, t=template: self._create_from_template(t))
        
        # Show menu at button position
        sender = self.sender()
        if sender:
            menu.exec(sender.mapToGlobal(sender.rect().bottomLeft()))
    
    def _create_from_template(self, template: Dict) -> None:
        """Create a note from a template."""
        note_id = self.notes_service.create_note_from_template(template['id'])
        if note_id:
            self.show_info(f"Created note from template: {template['name']}")
            self._refresh_data()
        else:
            self.show_error("Failed to create note from template")
    
    def _import_notes(self) -> None:
        """Import notes from JSON file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Notes",
            "",
            "JSON Files (*.json);;All Files (*)"
        )

        if not file_path:
            return

        try:
            import json
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            imported_count = 0

            # Import categories first
            categories = data.get('categories', [])
            for cat_data in categories:
                if 'name' in cat_data:
                    self.notes_service.create_category(
                        name=cat_data['name'],
                        description=cat_data.get('description', ''),
                        color=cat_data.get('color', '#0057D8')
                    )

            # Import notes
            notes = data.get('notes', [])
            for note_data in notes:
                if 'title' in note_data:
                    note_id = self.notes_service.create_note(
                        title=note_data['title'],
                        content=note_data.get('content', ''),
                        tags=note_data.get('tags', []),
                        priority=note_data.get('priority', 0)
                    )
                    if note_id:
                        imported_count += 1

            self.show_info(f"Imported {imported_count} notes successfully!")
            self._refresh_data()

        except Exception as e:
            self.show_error(f"Failed to import notes: {str(e)}")

    def _export_notes(self) -> None:
        """Export notes to JSON file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Notes",
            "topdeck_notes.json",
            "JSON Files (*.json);;All Files (*)"
        )

        if not file_path:
            return

        try:
            # Get all data
            data = self.notes_service.get_data()

            # Prepare export data
            export_data = {
                'export_info': {
                    'application': 'TopDeck',
                    'version': '1.0.0',
                    'export_date': str(datetime.now()),
                    'total_notes': len(data.get('notes', [])),
                    'total_categories': len(data.get('categories', []))
                },
                'categories': data.get('categories', []),
                'notes': data.get('notes', []),
                'templates': data.get('templates', [])
            }

            # Write to file
            import json
            from datetime import datetime
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False, default=str)

            self.show_info(f"Exported {len(data.get('notes', []))} notes successfully!")

        except Exception as e:
            self.show_error(f"Failed to export notes: {str(e)}")
    
    def _refresh_data(self) -> None:
        """Refresh notes data."""
        if self.notes_service:
            self.notes_service.refresh_now()
            self.show_info("Refreshing notes...")
