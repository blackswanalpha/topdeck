"""Process monitoring and management view."""

from typing import Dict, Any, List, Optional
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, 
                            QTableWidgetItem, QHeaderView, QPushButton, QLabel, 
                            QLineEdit, QMessageBox, QFrame, QComboBox)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont

from ui.views.base_view import BaseView
from services.base_service import service_manager
from services.process_service import ProcessService


class ProcessTable(QTableWidget):
    """Custom table widget for displaying processes."""
    
    # Signals
    kill_requested = pyqtSignal(int)  # PID
    suspend_requested = pyqtSignal(int)  # PID
    resume_requested = pyqtSignal(int)  # PID
    
    def __init__(self, parent=None):
        """Initialize process table."""
        super().__init__(parent)
        self._setup_table()
        self._setup_context_menu()
    
    def _setup_table(self) -> None:
        """Setup table properties."""
        self.setColumnCount(8)
        self.setHorizontalHeaderLabels([
            "PID", "Name", "User", "Status", "CPU %", "Memory %", "Memory (MB)", "Command"
        ])
        
        # Configure headers
        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)  # PID
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)  # Name
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)  # Status
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)  # Command
        
        # Table properties
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.setSortingEnabled(True)
        
        # Enable sorting
        self.sortByColumn(4, Qt.SortOrder.DescendingOrder)  # Sort by CPU% initially
    
    def _setup_context_menu(self) -> None:
        """Setup context menu for process actions."""
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
    
    def _show_context_menu(self, position) -> None:
        """Show context menu at position."""
        item = self.itemAt(position)
        if item is None:
            return
        
        row = item.row()
        pid_item = self.item(row, 0)
        if pid_item is None:
            return
        
        try:
            pid = int(pid_item.text())
            status_item = self.item(row, 3)
            status = status_item.text() if status_item else ""
            
            # Create context menu
            from PyQt6.QtWidgets import QMenu
            menu = QMenu(self)
            
            # Kill action
            kill_action = menu.addAction("Kill Process")
            kill_action.triggered.connect(lambda: self.kill_requested.emit(pid))
            
            # Suspend/Resume action
            if status.lower() == "sleeping" or status.lower() == "stopped":
                resume_action = menu.addAction("Resume Process")
                resume_action.triggered.connect(lambda: self.resume_requested.emit(pid))
            else:
                suspend_action = menu.addAction("Suspend Process")
                suspend_action.triggered.connect(lambda: self.suspend_requested.emit(pid))
            
            menu.exec(self.mapToGlobal(position))
            
        except ValueError:
            pass  # Invalid PID


class ProcessView(BaseView):
    """View for monitoring and managing system processes."""
    
    def __init__(self, parent=None):
        """Initialize process view."""
        # Service
        self.process_service = None

        # UI components
        self.search_edit = None
        self.process_table = None
        self.summary_frame = None
        self.cpu_label = None
        self.memory_label = None
        self.process_count_label = None
        self.sort_combo = None

        # Data
        self._all_processes = []
        self._filtered_processes = []

        # Initialize UI first
        super().__init__("Task Manager", parent)

        # Setup service after UI is ready
        self._setup_service()
        self._connect_signals()
    
    def init_ui(self) -> None:
        """Initialize the process view UI."""
        # Summary section
        self._create_summary_section()
        
        # Search and filter section
        self._create_search_section()
        
        # Process table
        self._create_process_table()
        
        # Action buttons
        self._create_action_buttons()
    
    def _create_summary_section(self) -> None:
        """Create the system summary section."""
        self.summary_frame = QFrame()
        self.summary_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        self.summary_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        
        summary_layout = QHBoxLayout(self.summary_frame)
        
        # CPU usage
        cpu_widget = QWidget()
        cpu_layout = QVBoxLayout(cpu_widget)
        cpu_layout.setContentsMargins(0, 0, 0, 0)
        
        cpu_title = QLabel("CPU Usage")
        cpu_title.setFont(QFont("", 10, QFont.Weight.Bold))
        cpu_layout.addWidget(cpu_title)
        
        self.cpu_label = QLabel("--")
        self.cpu_label.setFont(QFont("", 16, QFont.Weight.Bold))
        self.cpu_label.setStyleSheet("color: #0057D8;")
        cpu_layout.addWidget(self.cpu_label)
        
        summary_layout.addWidget(cpu_widget)
        
        # Memory usage
        memory_widget = QWidget()
        memory_layout = QVBoxLayout(memory_widget)
        memory_layout.setContentsMargins(0, 0, 0, 0)
        
        memory_title = QLabel("Memory Usage")
        memory_title.setFont(QFont("", 10, QFont.Weight.Bold))
        memory_layout.addWidget(memory_title)
        
        self.memory_label = QLabel("--")
        self.memory_label.setFont(QFont("", 16, QFont.Weight.Bold))
        self.memory_label.setStyleSheet("color: #20C997;")
        memory_layout.addWidget(self.memory_label)
        
        summary_layout.addWidget(memory_widget)
        
        # Process count
        count_widget = QWidget()
        count_layout = QVBoxLayout(count_widget)
        count_layout.setContentsMargins(0, 0, 0, 0)
        
        count_title = QLabel("Processes")
        count_title.setFont(QFont("", 10, QFont.Weight.Bold))
        count_layout.addWidget(count_title)
        
        self.process_count_label = QLabel("--")
        self.process_count_label.setFont(QFont("", 16, QFont.Weight.Bold))
        self.process_count_label.setStyleSheet("color: #FD7E14;")
        count_layout.addWidget(self.process_count_label)
        
        summary_layout.addWidget(count_widget)
        
        summary_layout.addStretch()
        
        self.content_layout.addWidget(self.summary_frame)
    
    def _create_search_section(self) -> None:
        """Create search and filter section."""
        search_layout = QHBoxLayout()
        
        # Search box
        search_label = QLabel("Search:")
        search_layout.addWidget(search_label)
        
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Filter processes by name or PID...")
        self.search_edit.textChanged.connect(self._filter_processes)
        search_layout.addWidget(self.search_edit)
        
        # Sort by combo
        sort_label = QLabel("Sort by:")
        search_layout.addWidget(sort_label)
        
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["CPU %", "Memory %", "Name", "PID"])
        self.sort_combo.currentTextChanged.connect(self._sort_processes)
        search_layout.addWidget(self.sort_combo)
        
        search_widget = QWidget()
        search_widget.setLayout(search_layout)
        self.content_layout.addWidget(search_widget)
    
    def _create_process_table(self) -> None:
        """Create the process table."""
        self.process_table = ProcessTable()
        
        # Connect signals
        self.process_table.kill_requested.connect(self._kill_process)
        self.process_table.suspend_requested.connect(self._suspend_process)
        self.process_table.resume_requested.connect(self._resume_process)
        
        self.content_layout.addWidget(self.process_table)
    
    def _create_action_buttons(self) -> None:
        """Create action buttons."""
        buttons_layout = QHBoxLayout()
        
        # Refresh button
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self._refresh_data)
        buttons_layout.addWidget(refresh_btn)
        
        # Kill selected button
        kill_btn = QPushButton("Kill Selected")
        kill_btn.clicked.connect(self._kill_selected)
        kill_btn.setStyleSheet("QPushButton { background-color: #dc3545; color: white; }")
        buttons_layout.addWidget(kill_btn)
        
        buttons_layout.addStretch()
        
        # Auto-refresh toggle
        auto_refresh_btn = QPushButton("Auto-refresh: ON")
        auto_refresh_btn.setCheckable(True)
        auto_refresh_btn.setChecked(True)
        auto_refresh_btn.clicked.connect(self._toggle_auto_refresh)
        buttons_layout.addWidget(auto_refresh_btn)
        
        buttons_widget = QWidget()
        buttons_widget.setLayout(buttons_layout)
        self.content_layout.addWidget(buttons_widget)
    
    def _setup_service(self) -> None:
        """Setup the process service."""
        try:
            self.process_service = service_manager.get_service("process")
            if not self.process_service:
                self.process_service = ProcessService()
                service_manager.register_service("process", self.process_service)

            # Start service only if UI components are ready
            if self.process_table is not None:
                self.process_service.start()
                self.logger.info("Process service started successfully")
            else:
                self.logger.warning("UI not ready, delaying service start")
                # Use a timer to retry service start after UI is ready
                from PyQt6.QtCore import QTimer
                QTimer.singleShot(100, self._delayed_service_start)
        except Exception as e:
            self.logger.error(f"Error setting up process service: {e}")
            self.show_error(f"Failed to setup process service: {e}")

    def _delayed_service_start(self) -> None:
        """Start the service after a delay to ensure UI is ready."""
        if self.process_service and self.process_table is not None:
            try:
                self.process_service.start()
                self.logger.info("Process service started after delay")
            except Exception as e:
                self.logger.error(f"Error starting delayed process service: {e}")
        else:
            self.logger.warning("UI still not ready or service not available")
    
    def _connect_signals(self) -> None:
        """Connect service signals."""
        if self.process_service:
            try:
                self.process_service.data_updated.connect(self.update_data)
                self.process_service.error_occurred.connect(self.show_error)
                self.logger.info("Process service signals connected")
            except Exception as e:
                self.logger.error(f"Error connecting process service signals: {e}")
    
    def update_data(self, *args) -> None:
        """Update the view with new process data.

        Args:
            *args: Either (data) for old BaseService or (service_name, data) for new BaseService
        """
        # Handle both old and new BaseService signal formats
        if len(args) == 1:
            # Old BaseService format: data_updated.emit(data)
            data = args[0]
        elif len(args) == 2:
            # New BaseService format: data_updated.emit(service_name, data)
            service_name, data = args
        else:
            self.logger.error(f"Unexpected number of arguments in update_data: {len(args)}")
            return
        if not data:
            return

        # Handle case where data might be a string (error message)
        if isinstance(data, str):
            self.logger.warning(f"Received string data instead of dict: {data}")
            return

        # Ensure data is a dictionary
        if not isinstance(data, dict):
            self.logger.error(f"Expected dict data, got {type(data)}: {data}")
            return

        try:
            # Update summary
            self._update_summary(data.get('system_stats', {}))

            # Update process list
            self._all_processes = data.get('processes', [])
            self._filter_processes()

            # Update process count
            count = data.get('process_count', 0)
            if self.process_count_label:
                self.process_count_label.setText(str(count))

        except Exception as e:
            self.logger.error(f"Error updating process view data: {e}")
            # Provide fallback empty data
            self._all_processes = []
            self._filter_processes()
            if self.process_count_label:
                self.process_count_label.setText("0")
    
    def _update_summary(self, stats: Dict[str, Any]) -> None:
        """Update the summary section.

        Args:
            stats: System statistics
        """
        # Check if UI components are initialized
        if not self.cpu_label or not self.memory_label:
            return

        # CPU usage
        cpu_percent = stats.get('cpu_percent', 0)
        self.cpu_label.setText(f"{cpu_percent:.1f}%")

        # Memory usage
        memory_percent = stats.get('memory_percent', 0)
        memory_used = stats.get('memory_used_gb', 0)
        memory_total = stats.get('memory_total_gb', 0)
        self.memory_label.setText(f"{memory_percent:.1f}%\n({memory_used:.1f}/{memory_total:.1f} GB)")
    
    def _filter_processes(self) -> None:
        """Filter processes based on search text."""
        # Safety check: ensure search_edit is initialized
        if not self.search_edit:
            self.logger.warning("Search edit not initialized, using empty search")
            search_text = ""
        else:
            search_text = self.search_edit.text().lower()

        if not search_text:
            self._filtered_processes = self._all_processes[:]
        else:
            self._filtered_processes = []
            for process in self._all_processes:
                name = process.get('name', '').lower()
                pid = str(process.get('pid', ''))
                cmdline = process.get('cmdline', '').lower()

                if (search_text in name or
                    search_text in pid or
                    search_text in cmdline):
                    self._filtered_processes.append(process)

        self._update_process_table()
    
    def _sort_processes(self) -> None:
        """Sort processes based on selected criteria."""
        if not self.sort_combo:
            self.logger.warning("Sort combo not initialized, skipping sort")
            return

        sort_by = self.sort_combo.currentText()
        reverse = True  # Default to descending

        if sort_by == "CPU %":
            self._filtered_processes.sort(key=lambda x: x.get('cpu_percent', 0), reverse=reverse)
        elif sort_by == "Memory %":
            self._filtered_processes.sort(key=lambda x: x.get('memory_percent', 0), reverse=reverse)
        elif sort_by == "Name":
            self._filtered_processes.sort(key=lambda x: x.get('name', '').lower(), reverse=False)
        elif sort_by == "PID":
            self._filtered_processes.sort(key=lambda x: x.get('pid', 0), reverse=False)

        self._update_process_table()
    
    def _update_process_table(self) -> None:
        """Update the process table with filtered data."""
        if not self.process_table:
            self.logger.warning("Process table not initialized, skipping update")
            return

        self.process_table.setRowCount(len(self._filtered_processes))
        
        for row, process in enumerate(self._filtered_processes):
            try:
                # PID
                self.process_table.setItem(row, 0, QTableWidgetItem(str(process.get('pid', ''))))
                
                # Name
                self.process_table.setItem(row, 1, QTableWidgetItem(process.get('name', '')))
                
                # User
                self.process_table.setItem(row, 2, QTableWidgetItem(process.get('username', '')))
                
                # Status
                self.process_table.setItem(row, 3, QTableWidgetItem(process.get('status', '')))
                
                # CPU %
                cpu_item = QTableWidgetItem(f"{process.get('cpu_percent', 0):.1f}")
                cpu_item.setData(Qt.ItemDataRole.UserRole, process.get('cpu_percent', 0))
                self.process_table.setItem(row, 4, cpu_item)
                
                # Memory %
                mem_item = QTableWidgetItem(f"{process.get('memory_percent', 0):.1f}")
                mem_item.setData(Qt.ItemDataRole.UserRole, process.get('memory_percent', 0))
                self.process_table.setItem(row, 5, mem_item)
                
                # Memory MB
                mem_mb_item = QTableWidgetItem(f"{process.get('memory_mb', 0):.1f}")
                mem_mb_item.setData(Qt.ItemDataRole.UserRole, process.get('memory_mb', 0))
                self.process_table.setItem(row, 6, mem_mb_item)
                
                # Command
                self.process_table.setItem(row, 7, QTableWidgetItem(process.get('cmdline', '')))
                
            except Exception as e:
                self.logger.error(f"Error updating process row {row}: {e}")
    
    def _kill_process(self, pid: int) -> None:
        """Kill a process by PID.
        
        Args:
            pid: Process ID to kill
        """
        reply = QMessageBox.question(
            self, 
            "Confirm Kill Process",
            f"Are you sure you want to kill process {pid}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if self.process_service and self.process_service.kill_process(pid):
                self.show_info(f"Process {pid} killed successfully")
                self._refresh_data()
            else:
                self.show_error(f"Failed to kill process {pid}")
    
    def _suspend_process(self, pid: int) -> None:
        """Suspend a process by PID.
        
        Args:
            pid: Process ID to suspend
        """
        if self.process_service and self.process_service.suspend_process(pid):
            self.show_info(f"Process {pid} suspended")
            self._refresh_data()
        else:
            self.show_error(f"Failed to suspend process {pid}")
    
    def _resume_process(self, pid: int) -> None:
        """Resume a process by PID.
        
        Args:
            pid: Process ID to resume
        """
        if self.process_service and self.process_service.resume_process(pid):
            self.show_info(f"Process {pid} resumed")
            self._refresh_data()
        else:
            self.show_error(f"Failed to resume process {pid}")
    
    def _kill_selected(self) -> None:
        """Kill the currently selected process."""
        # Safety check: ensure process_table is initialized
        if not self.process_table:
            self.show_error("Process table not initialized")
            return

        current_row = self.process_table.currentRow()
        if current_row >= 0:
            pid_item = self.process_table.item(current_row, 0)
            if pid_item:
                try:
                    pid = int(pid_item.text())
                    self._kill_process(pid)
                except ValueError:
                    self.show_error("Invalid process ID")
        else:
            self.show_info("Please select a process to kill")
    
    def _refresh_data(self) -> None:
        """Refresh process data."""
        if self.process_service:
            self.process_service.refresh_now()
            self.show_info("Refreshing process data...")
    
    def _toggle_auto_refresh(self) -> None:
        """Toggle auto-refresh mode."""
        sender = self.sender()
        if sender.isChecked():
            sender.setText("Auto-refresh: ON")
            self.set_auto_refresh(True)
        else:
            sender.setText("Auto-refresh: OFF")
            self.set_auto_refresh(False)
