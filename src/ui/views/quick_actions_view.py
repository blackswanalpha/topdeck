"""Quick actions view for rapid task execution and shortcuts."""

from typing import Dict, Any, List, Optional
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QPushButton, QLabel, 
    QLineEdit, QComboBox, QTabWidget, QScrollArea, QFrame, QMessageBox,
    QDialog, QDialogButtonBox, QFormLayout, QTextEdit, QCheckBox, QSpinBox,
    QFileDialog, QMenu, QListWidget, QListWidgetItem, QSplitter, QGroupBox
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QIcon, QAction, QPixmap

from ui.views.base_view import BaseView
from services.base_service import service_manager
from services.quick_actions_service import QuickActionsService, QuickAction


class ActionButton(QPushButton):
    """Custom button for quick actions."""
    
    # Signals
    action_requested = pyqtSignal(str)  # action_id
    context_menu_requested = pyqtSignal(str, object)  # action_id, position
    
    def __init__(self, action_data: Dict[str, Any], parent=None):
        """Initialize action button.
        
        Args:
            action_data: Action data dictionary
            parent: Parent widget
        """
        super().__init__(parent)
        self.action_data = action_data
        self.action_id = action_data['id']
        
        self._setup_button()
        self._setup_context_menu()
    
    def _setup_button(self) -> None:
        """Setup button appearance and behavior."""
        # Set button text and icon
        icon = self.action_data.get('icon', '⚡')
        name = self.action_data['name']
        self.setText(f"{icon} {name}")
        
        # Set tooltip
        description = self.action_data.get('description', '')
        category = self.action_data.get('category', '')
        tooltip = f"{description}\nCategory: {category}"
        if self.action_data.get('shortcut'):
            tooltip += f"\nShortcut: {self.action_data['shortcut']}"
        self.setToolTip(tooltip)
        
        # Set size and style
        self.setMinimumSize(150, 60)
        self.setMaximumSize(200, 80)
        
        # Connect click
        self.clicked.connect(lambda: self.action_requested.emit(self.action_id))
        
        # Enable context menu
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(
            lambda pos: self.context_menu_requested.emit(self.action_id, pos)
        )
    
    def _setup_context_menu(self) -> None:
        """Setup context menu for the button."""
        pass  # Context menu will be handled by parent


class ActionEditDialog(QDialog):
    """Dialog for editing quick actions."""
    
    def __init__(self, action_data: Optional[Dict[str, Any]] = None, parent=None):
        """Initialize action edit dialog.
        
        Args:
            action_data: Existing action data for editing, None for new action
            parent: Parent widget
        """
        super().__init__(parent)
        self.action_data = action_data
        self.is_editing = action_data is not None
        
        self.setWindowTitle("Edit Action" if self.is_editing else "New Action")
        self.setMinimumSize(500, 600)
        
        self._setup_ui()
        self._load_data()
    
    def _setup_ui(self) -> None:
        """Setup dialog UI."""
        layout = QVBoxLayout(self)
        
        # Form layout
        form_layout = QFormLayout()
        
        # Basic fields
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Action name")
        form_layout.addRow("Name:", self.name_edit)
        
        self.description_edit = QTextEdit()
        self.description_edit.setMaximumHeight(80)
        self.description_edit.setPlaceholderText("Action description")
        form_layout.addRow("Description:", self.description_edit)
        
        self.category_combo = QComboBox()
        self.category_combo.setEditable(True)
        self.category_combo.addItems(["System", "TopDeck", "Maintenance", "Quick Access", "Web", "Custom"])
        form_layout.addRow("Category:", self.category_combo)
        
        self.icon_edit = QLineEdit()
        self.icon_edit.setPlaceholderText("⚡ (emoji or icon)")
        form_layout.addRow("Icon:", self.icon_edit)
        
        # Action type
        self.type_combo = QComboBox()
        self.type_combo.addItems(["command", "python", "internal", "url"])
        self.type_combo.currentTextChanged.connect(self._on_type_changed)
        form_layout.addRow("Type:", self.type_combo)
        
        # Command/code field
        self.command_edit = QTextEdit()
        self.command_edit.setMaximumHeight(120)
        form_layout.addRow("Command/Code:", self.command_edit)
        
        # Options
        options_layout = QHBoxLayout()
        
        self.enabled_check = QCheckBox("Enabled")
        self.enabled_check.setChecked(True)
        options_layout.addWidget(self.enabled_check)
        
        self.confirmation_check = QCheckBox("Requires Confirmation")
        options_layout.addWidget(self.confirmation_check)
        
        self.terminal_check = QCheckBox("Run in Terminal")
        options_layout.addWidget(self.terminal_check)
        
        form_layout.addRow("Options:", options_layout)
        
        # Shortcut
        self.shortcut_edit = QLineEdit()
        self.shortcut_edit.setPlaceholderText("Ctrl+Alt+X (optional)")
        form_layout.addRow("Shortcut:", self.shortcut_edit)
        
        layout.addLayout(form_layout)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
    
    def _on_type_changed(self, action_type: str) -> None:
        """Handle action type change."""
        if action_type == "command":
            self.command_edit.setPlaceholderText("Shell command to execute")
            self.terminal_check.setEnabled(True)
        elif action_type == "python":
            self.command_edit.setPlaceholderText("Python code to execute")
            self.terminal_check.setEnabled(False)
        elif action_type == "internal":
            self.command_edit.setPlaceholderText("Internal handler name")
            self.terminal_check.setEnabled(False)
        elif action_type == "url":
            self.command_edit.setPlaceholderText("URL to open")
            self.terminal_check.setEnabled(False)
    
    def _load_data(self) -> None:
        """Load existing action data."""
        if not self.action_data:
            return
        
        self.name_edit.setText(self.action_data.get('name', ''))
        self.description_edit.setPlainText(self.action_data.get('description', ''))
        self.category_combo.setCurrentText(self.action_data.get('category', 'Custom'))
        self.icon_edit.setText(self.action_data.get('icon', '⚡'))
        self.type_combo.setCurrentText(self.action_data.get('action_type', 'command'))
        self.command_edit.setPlainText(self.action_data.get('command', ''))
        self.enabled_check.setChecked(self.action_data.get('enabled', True))
        self.confirmation_check.setChecked(self.action_data.get('requires_confirmation', False))
        self.terminal_check.setChecked(self.action_data.get('run_in_terminal', False))
        self.shortcut_edit.setText(self.action_data.get('shortcut', ''))
    
    def get_action_data(self) -> Dict[str, Any]:
        """Get action data from form.
        
        Returns:
            Action data dictionary
        """
        import uuid
        
        action_id = self.action_data.get('id') if self.action_data else str(uuid.uuid4())
        
        return {
            'id': action_id,
            'name': self.name_edit.text().strip(),
            'description': self.description_edit.toPlainText().strip(),
            'category': self.category_combo.currentText().strip(),
            'action_type': self.type_combo.currentText(),
            'command': self.command_edit.toPlainText().strip(),
            'icon': self.icon_edit.text().strip() or '⚡',
            'shortcut': self.shortcut_edit.text().strip(),
            'enabled': self.enabled_check.isChecked(),
            'requires_confirmation': self.confirmation_check.isChecked(),
            'run_in_terminal': self.terminal_check.isChecked(),
            'parameters': self.action_data.get('parameters', {}) if self.action_data else {}
        }


class QuickActionsView(BaseView):
    """Quick actions view for rapid task execution."""
    
    # Signals
    action_executed = pyqtSignal(str, dict)  # action_id, result
    view_switch_requested = pyqtSignal(str)  # view_name
    
    def __init__(self, parent=None):
        """Initialize quick actions view."""
        # Initialize components
        self.actions_service = None
        self.search_edit = None
        self.category_filter = None
        self.actions_scroll = None
        self.actions_layout = None
        self.recent_list = None
        self.favorites_list = None
        self.current_data = {}
        
        # Call parent init
        super().__init__("Quick Actions", parent)
        
        self._setup_service()
        self._connect_signals()
    
    def init_ui(self) -> None:
        """Initialize the quick actions UI."""
        # Create main layout with tabs
        tab_widget = QTabWidget()
        
        # All Actions tab
        all_actions_tab = self._create_all_actions_tab()
        tab_widget.addTab(all_actions_tab, "All Actions")
        
        # Recent Actions tab
        recent_tab = self._create_recent_tab()
        tab_widget.addTab(recent_tab, "Recent")
        
        # Favorites tab
        favorites_tab = self._create_favorites_tab()
        tab_widget.addTab(favorites_tab, "Favorites")
        
        self.content_layout.addWidget(tab_widget)
        
        # Toolbar
        self._create_toolbar()
    
    def _create_all_actions_tab(self) -> QWidget:
        """Create all actions tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Search and filter section
        search_layout = QHBoxLayout()
        
        # Search box
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search actions...")
        self.search_edit.textChanged.connect(self._on_search_changed)
        search_layout.addWidget(QLabel("Search:"))
        search_layout.addWidget(self.search_edit)
        
        # Category filter
        self.category_filter = QComboBox()
        self.category_filter.addItem("All Categories")
        self.category_filter.currentTextChanged.connect(self._on_category_filter_changed)
        search_layout.addWidget(QLabel("Category:"))
        search_layout.addWidget(self.category_filter)
        
        search_layout.addStretch()
        layout.addLayout(search_layout)
        
        # Actions grid
        self.actions_scroll = QScrollArea()
        self.actions_scroll.setWidgetResizable(True)
        self.actions_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.actions_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        actions_widget = QWidget()
        self.actions_layout = QGridLayout(actions_widget)
        self.actions_layout.setSpacing(10)
        
        self.actions_scroll.setWidget(actions_widget)
        layout.addWidget(self.actions_scroll)
        
        return widget

    def _create_toolbar(self) -> None:
        """Create toolbar with action management buttons."""
        toolbar_layout = QHBoxLayout()

        # New action button
        new_action_btn = QPushButton("➕ New Action")
        new_action_btn.clicked.connect(self._create_new_action)
        toolbar_layout.addWidget(new_action_btn)

        # Import/Export buttons
        import_btn = QPushButton("📥 Import")
        import_btn.clicked.connect(self._import_actions)
        toolbar_layout.addWidget(import_btn)

        export_btn = QPushButton("📤 Export")
        export_btn.clicked.connect(self._export_actions)
        toolbar_layout.addWidget(export_btn)

        toolbar_layout.addStretch()

        # Refresh button
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self._refresh_actions)
        toolbar_layout.addWidget(refresh_btn)

        # Add to main layout
        toolbar_widget = QWidget()
        toolbar_widget.setLayout(toolbar_layout)
        self.content_layout.insertWidget(0, toolbar_widget)

    def _setup_service(self) -> None:
        """Setup the quick actions service."""
        self.actions_service = service_manager.get_service("quick_actions")
        if not self.actions_service:
            self.actions_service = QuickActionsService()
            service_manager.register_service("quick_actions", self.actions_service)

        # Start service
        self.actions_service.start()

    def _connect_signals(self) -> None:
        """Connect service signals."""
        if self.actions_service:
            self.actions_service.data_updated.connect(self.update_data)
            self.actions_service.error_occurred.connect(self.show_error)

    def update_data(self, data: Dict[str, Any]) -> None:
        """Update the view with new actions data."""
        if not data:
            return

        self.current_data = data

        # Update category filter
        self._update_category_filter(data.get('categories', []))

        # Update actions grid
        self._update_actions_grid(data.get('actions', {}))

        # Update recent actions
        self._update_recent_actions(data.get('recent_actions', []))

        # Update favorite actions
        self._update_favorite_actions(data.get('favorite_actions', []))

    def _update_category_filter(self, categories: List[str]) -> None:
        """Update category filter dropdown."""
        if not self.category_filter:
            return

        current_text = self.category_filter.currentText()
        self.category_filter.clear()
        self.category_filter.addItem("All Categories")
        self.category_filter.addItems(categories)

        # Restore selection if possible
        index = self.category_filter.findText(current_text)
        if index >= 0:
            self.category_filter.setCurrentIndex(index)

    def _update_actions_grid(self, actions_by_category: Dict[str, List[Dict[str, Any]]]) -> None:
        """Update actions grid with action buttons."""
        if not self.actions_layout:
            return

        # Clear existing buttons
        while self.actions_layout.count():
            child = self.actions_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        # Get current filters
        search_query = self.search_edit.text().lower() if self.search_edit else ""
        category_filter = self.category_filter.currentText() if self.category_filter else "All Categories"

        # Add actions to grid
        row = 0
        col = 0
        max_cols = 4

        for category, actions in actions_by_category.items():
            # Apply category filter
            if category_filter != "All Categories" and category != category_filter:
                continue

            # Add category header
            if actions:
                category_label = QLabel(f"{category}")
                category_label.setFont(QFont("", 12, QFont.Weight.Bold))
                category_label.setStyleSheet("color: #0057D8; margin: 10px 0 5px 0;")
                self.actions_layout.addWidget(category_label, row, 0, 1, max_cols)
                row += 1

            # Add action buttons
            for action in actions:
                # Apply search filter
                if search_query and search_query not in action['name'].lower() and search_query not in action['description'].lower():
                    continue

                button = ActionButton(action, self)
                button.action_requested.connect(self._execute_action)
                button.context_menu_requested.connect(self._show_action_context_menu)

                self.actions_layout.addWidget(button, row, col)

                col += 1
                if col >= max_cols:
                    col = 0
                    row += 1

            # Add spacing after category
            if actions and col > 0:
                col = 0
                row += 1

        # Add stretch to fill remaining space
        self.actions_layout.setRowStretch(row, 1)

    def _update_recent_actions(self, recent_actions: List[Dict[str, Any]]) -> None:
        """Update recent actions list."""
        if not self.recent_list:
            return

        self.recent_list.clear()

        for action in recent_actions:
            item = QListWidgetItem(f"{action['icon']} {action['name']}")
            item.setData(Qt.ItemDataRole.UserRole, action)
            item.setToolTip(action['description'])
            self.recent_list.addItem(item)

    def _update_favorite_actions(self, favorite_actions: List[Dict[str, Any]]) -> None:
        """Update favorite actions list."""
        if not self.favorites_list:
            return

        self.favorites_list.clear()

        for action in favorite_actions:
            item = QListWidgetItem(f"{action['icon']} {action['name']}")
            item.setData(Qt.ItemDataRole.UserRole, action)
            item.setToolTip(action['description'])
            self.favorites_list.addItem(item)

    def _on_search_changed(self, text: str) -> None:
        """Handle search text change."""
        # Refresh grid with current data
        if self.current_data:
            self._update_actions_grid(self.current_data.get('actions', {}))

    def _on_category_filter_changed(self, category: str) -> None:
        """Handle category filter change."""
        # Refresh grid with current data
        if self.current_data:
            self._update_actions_grid(self.current_data.get('actions', {}))

    def _execute_action(self, action_id: str) -> None:
        """Execute a quick action."""
        if not self.actions_service:
            return

        # Find action data
        action_data = None
        for category_actions in self.current_data.get('actions', {}).values():
            for action in category_actions:
                if action['id'] == action_id:
                    action_data = action
                    break
            if action_data:
                break

        if not action_data:
            self.show_error(f"Action not found: {action_id}")
            return

        # Check for confirmation requirement
        if action_data.get('requires_confirmation', False):
            reply = QMessageBox.question(
                self,
                "Confirm Action",
                f"Are you sure you want to execute:\n\n{action_data['name']}\n\n{action_data['description']}",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if reply != QMessageBox.StandardButton.Yes:
                return

        # Execute action
        result = self.actions_service.execute_action(action_id)

        # Handle result
        if result.get('success'):
            self.show_info(result.get('message', 'Action executed successfully'))

            # Handle special internal actions
            if action_data.get('action_type') == 'internal':
                command = action_data.get('command')
                if command == 'switch_view':
                    view_name = action_data.get('parameters', {}).get('view', 'home')
                    self.view_switch_requested.emit(view_name)
                elif command == 'create_note':
                    self.view_switch_requested.emit('notes')
        else:
            self.show_error(result.get('error', 'Action execution failed'))

        # Emit signal
        self.action_executed.emit(action_id, result)

    def _show_action_context_menu(self, action_id: str, position) -> None:
        """Show context menu for action."""
        # Find action data
        action_data = None
        for category_actions in self.current_data.get('actions', {}).values():
            for action in category_actions:
                if action['id'] == action_id:
                    action_data = action
                    break
            if action_data:
                break

        if not action_data:
            return

        menu = QMenu(self)

        # Execute action
        execute_action = menu.addAction("▶️ Execute")
        execute_action.triggered.connect(lambda: self._execute_action(action_id))

        menu.addSeparator()

        # Edit action
        edit_action = menu.addAction("✏️ Edit")
        edit_action.triggered.connect(lambda: self._edit_action(action_data))

        # Toggle favorite
        is_favorite = any(fav['id'] == action_id for fav in self.current_data.get('favorite_actions', []))
        favorite_text = "💔 Remove from Favorites" if is_favorite else "❤️ Add to Favorites"
        favorite_action = menu.addAction(favorite_text)
        favorite_action.triggered.connect(lambda: self._toggle_favorite(action_id))

        menu.addSeparator()

        # Delete action (only for custom actions)
        if not action_id.startswith(('refresh_', 'open_', 'system_', 'switch_to_', 'new_')):
            delete_action = menu.addAction("🗑️ Delete")
            delete_action.triggered.connect(lambda: self._delete_action(action_id))

        # Show menu
        sender = self.sender()
        if hasattr(sender, 'mapToGlobal'):
            menu.exec(sender.mapToGlobal(position))

    def _on_recent_action_clicked(self, item: QListWidgetItem) -> None:
        """Handle recent action double-click."""
        action_data = item.data(Qt.ItemDataRole.UserRole)
        if action_data:
            self._execute_action(action_data['id'])

    def _on_favorite_action_clicked(self, item: QListWidgetItem) -> None:
        """Handle favorite action double-click."""
        action_data = item.data(Qt.ItemDataRole.UserRole)
        if action_data:
            self._execute_action(action_data['id'])

    def _create_new_action(self) -> None:
        """Create a new action."""
        dialog = ActionEditDialog(parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            action_data = dialog.get_action_data()

            # Validate required fields
            if not action_data['name'] or not action_data['command']:
                self.show_error("Name and command are required")
                return

            # Create action object
            action = QuickAction(**action_data)

            # Add to service
            if self.actions_service.add_action(action):
                self.show_info(f"Action '{action.name}' created successfully")
                self._refresh_actions()
            else:
                self.show_error("Failed to create action")

    def _edit_action(self, action_data: Dict[str, Any]) -> None:
        """Edit an existing action."""
        dialog = ActionEditDialog(action_data, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            updated_data = dialog.get_action_data()

            # Validate required fields
            if not updated_data['name'] or not updated_data['command']:
                self.show_error("Name and command are required")
                return

            # Create updated action object
            action = QuickAction(**updated_data)

            # Update in service
            if self.actions_service.update_action(action):
                self.show_info(f"Action '{action.name}' updated successfully")
                self._refresh_actions()
            else:
                self.show_error("Failed to update action")

    def _delete_action(self, action_id: str) -> None:
        """Delete an action."""
        reply = QMessageBox.question(
            self,
            "Delete Action",
            "Are you sure you want to delete this action?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            if self.actions_service.delete_action(action_id):
                self.show_info("Action deleted successfully")
                self._refresh_actions()
            else:
                self.show_error("Failed to delete action")

    def _toggle_favorite(self, action_id: str) -> None:
        """Toggle action favorite status."""
        if self.actions_service:
            is_favorite = self.actions_service.toggle_favorite(action_id)
            status = "added to" if is_favorite else "removed from"
            self.show_info(f"Action {status} favorites")
            self._refresh_actions()

    def _import_actions(self) -> None:
        """Import actions from file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Actions",
            "",
            "JSON Files (*.json);;All Files (*)"
        )

        if file_path and self.actions_service:
            result = self.actions_service.import_actions(file_path)

            if result.get('success'):
                imported = result.get('imported', 0)
                skipped = result.get('skipped', 0)
                self.show_info(f"Imported {imported} actions, skipped {skipped}")
                self._refresh_actions()
            else:
                self.show_error(f"Import failed: {result.get('error', 'Unknown error')}")

    def _export_actions(self) -> None:
        """Export actions to file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Actions",
            "topdeck_actions.json",
            "JSON Files (*.json);;All Files (*)"
        )

        if file_path and self.actions_service:
            if self.actions_service.export_actions(file_path):
                self.show_info(f"Actions exported to {file_path}")
            else:
                self.show_error("Export failed")

    def _refresh_actions(self) -> None:
        """Refresh actions data."""
        if self.actions_service:
            self.actions_service.refresh_now()
    
    def _create_recent_tab(self) -> QWidget:
        """Create recent actions tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        layout.addWidget(QLabel("Recently Used Actions"))
        
        self.recent_list = QListWidget()
        self.recent_list.itemDoubleClicked.connect(self._on_recent_action_clicked)
        layout.addWidget(self.recent_list)
        
        return widget
    
    def _create_favorites_tab(self) -> QWidget:
        """Create favorites tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        layout.addWidget(QLabel("Favorite Actions"))
        
        self.favorites_list = QListWidget()
        self.favorites_list.itemDoubleClicked.connect(self._on_favorite_action_clicked)
        layout.addWidget(self.favorites_list)
        
        return widget
