"""Task management view for scheduling, monitoring, and workflow management."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QTableWidget, 
    QTableWidgetItem, QPushButton, QLabel, QComboBox, QLineEdit,
    QTextEdit, QGroupBox, QFormLayout, QSpinBox, QCheckBox,
    QProgressBar, QSplitter, QTreeWidget, QTreeWidgetItem,
    QHeaderView, QMessageBox, QDialog, QDialogButtonBox
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QPixmap, QPainter, QColor
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

from ui.components.base_view import BaseView
from models.task import Task, TaskType, TaskPriority, TaskActionType, Schedule
from core.logger import get_logger


class TaskSchedulerWidget(QWidget):
    """Widget for task scheduling management."""
    
    task_created = pyqtSignal(dict)  # task_data
    task_updated = pyqtSignal(str, dict)  # task_id, task_data
    task_deleted = pyqtSignal(str)  # task_id
    
    def __init__(self):
        super().__init__()
        self.logger = get_logger("task_scheduler_widget")
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the task scheduler UI."""
        layout = QVBoxLayout(self)
        
        # Header
        header_layout = QHBoxLayout()
        header_label = QLabel("Task Scheduler")
        header_label.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        header_layout.addWidget(header_label)
        header_layout.addStretch()
        
        # Add task button
        add_task_btn = QPushButton("Add Task")
        add_task_btn.clicked.connect(self.show_add_task_dialog)
        header_layout.addWidget(add_task_btn)
        
        layout.addLayout(header_layout)
        
        # Task table
        self.task_table = QTableWidget()
        self.task_table.setColumnCount(7)
        self.task_table.setHorizontalHeaderLabels([
            "Name", "Type", "Priority", "Schedule", "Status", "Last Run", "Actions"
        ])
        
        # Configure table
        header = self.task_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        
        self.task_table.setAlternatingRowColors(True)
        self.task_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        
        layout.addWidget(self.task_table)
        
    def show_add_task_dialog(self):
        """Show dialog to add new task."""
        dialog = TaskEditDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            task_data = dialog.get_task_data()
            self.task_created.emit(task_data)
    
    def update_tasks(self, tasks: List[Dict[str, Any]]):
        """Update the task table with new data."""
        self.task_table.setRowCount(len(tasks))
        
        for row, task in enumerate(tasks):
            # Name
            self.task_table.setItem(row, 0, QTableWidgetItem(task.get('name', '')))
            
            # Type
            self.task_table.setItem(row, 1, QTableWidgetItem(task.get('type', '')))
            
            # Priority
            priority_item = QTableWidgetItem(task.get('priority', ''))
            if task.get('priority') == 'CRITICAL':
                priority_item.setBackground(QColor(255, 200, 200))
            elif task.get('priority') == 'HIGH':
                priority_item.setBackground(QColor(255, 230, 200))
            self.task_table.setItem(row, 2, priority_item)
            
            # Schedule
            schedule = task.get('schedule', 'N/A')
            self.task_table.setItem(row, 3, QTableWidgetItem(schedule))
            
            # Status
            status_item = QTableWidgetItem(task.get('status', 'Unknown'))
            if task.get('enabled', True):
                status_item.setBackground(QColor(200, 255, 200))
            else:
                status_item.setBackground(QColor(220, 220, 220))
            self.task_table.setItem(row, 4, status_item)
            
            # Last Run
            last_run = task.get('last_run', 'Never')
            if last_run != 'Never':
                try:
                    dt = datetime.fromisoformat(last_run.replace('Z', '+00:00'))
                    last_run = dt.strftime('%Y-%m-%d %H:%M')
                except:
                    pass
            self.task_table.setItem(row, 5, QTableWidgetItem(last_run))
            
            # Actions
            actions_widget = self.create_actions_widget(task.get('id', ''))
            self.task_table.setCellWidget(row, 6, actions_widget)
    
    def create_actions_widget(self, task_id: str) -> QWidget:
        """Create actions widget for task row."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(2, 2, 2, 2)
        
        # Edit button
        edit_btn = QPushButton("Edit")
        edit_btn.setMaximumWidth(50)
        edit_btn.clicked.connect(lambda: self.edit_task(task_id))
        layout.addWidget(edit_btn)
        
        # Delete button
        delete_btn = QPushButton("Delete")
        delete_btn.setMaximumWidth(60)
        delete_btn.clicked.connect(lambda: self.delete_task(task_id))
        layout.addWidget(delete_btn)
        
        return widget
    
    def edit_task(self, task_id: str):
        """Edit a task."""
        # TODO: Implement task editing
        self.logger.info(f"Edit task: {task_id}")
    
    def delete_task(self, task_id: str):
        """Delete a task."""
        reply = QMessageBox.question(
            self, "Confirm Delete",
            "Are you sure you want to delete this task?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.task_deleted.emit(task_id)


class JobQueueWidget(QWidget):
    """Widget for job queue monitoring."""
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the job queue UI."""
        layout = QVBoxLayout(self)
        
        # Header
        header_layout = QHBoxLayout()
        header_label = QLabel("Job Queue")
        header_label.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        header_layout.addWidget(header_label)
        header_layout.addStretch()
        
        # Queue stats
        self.stats_label = QLabel("Queue: 0 | Active: 0 | Completed: 0")
        header_layout.addWidget(self.stats_label)
        
        layout.addLayout(header_layout)
        
        # Splitter for queue sections
        splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Active jobs
        active_group = QGroupBox("Active Jobs")
        active_layout = QVBoxLayout(active_group)
        
        self.active_jobs_table = QTableWidget()
        self.active_jobs_table.setColumnCount(6)
        self.active_jobs_table.setHorizontalHeaderLabels([
            "Job ID", "Task", "Priority", "Worker", "Progress", "Started"
        ])
        self.active_jobs_table.setMaximumHeight(200)
        active_layout.addWidget(self.active_jobs_table)
        
        splitter.addWidget(active_group)
        
        # Recent jobs
        recent_group = QGroupBox("Recent Jobs")
        recent_layout = QVBoxLayout(recent_group)
        
        self.recent_jobs_table = QTableWidget()
        self.recent_jobs_table.setColumnCount(6)
        self.recent_jobs_table.setHorizontalHeaderLabels([
            "Job ID", "Task", "Status", "Duration", "Completed", "Error"
        ])
        recent_layout.addWidget(self.recent_jobs_table)
        
        splitter.addWidget(recent_group)
        layout.addWidget(splitter)
    
    def update_queue_data(self, data: Dict[str, Any]):
        """Update job queue display with new data."""
        # Update stats
        queue_status = data.get('queue_status', {})
        stats_text = (
            f"Queue: {queue_status.get('total_queued', 0)} | "
            f"Active: {queue_status.get('active_jobs', 0)} | "
            f"Workers: {queue_status.get('active_workers', 0)}"
        )
        self.stats_label.setText(stats_text)
        
        # Update active jobs
        active_jobs = data.get('active_jobs', [])
        self.active_jobs_table.setRowCount(len(active_jobs))
        
        for row, job in enumerate(active_jobs):
            self.active_jobs_table.setItem(row, 0, QTableWidgetItem(job.get('job_id', '')[:8]))
            self.active_jobs_table.setItem(row, 1, QTableWidgetItem(job.get('task_name', '')))
            self.active_jobs_table.setItem(row, 2, QTableWidgetItem(job.get('priority', '')))
            self.active_jobs_table.setItem(row, 3, QTableWidgetItem(job.get('worker_id', '')))
            
            # Progress bar
            progress = job.get('progress', 0) * 100
            progress_bar = QProgressBar()
            progress_bar.setValue(int(progress))
            self.active_jobs_table.setCellWidget(row, 4, progress_bar)
            
            # Started time
            started = job.get('started_at', '')
            if started:
                try:
                    dt = datetime.fromisoformat(started.replace('Z', '+00:00'))
                    started = dt.strftime('%H:%M:%S')
                except:
                    pass
            self.active_jobs_table.setItem(row, 5, QTableWidgetItem(started))
        
        # Update recent jobs
        recent_jobs = data.get('recent_completed', []) + data.get('recent_failed', [])
        recent_jobs.sort(key=lambda x: x.get('completed_at', ''), reverse=True)
        
        self.recent_jobs_table.setRowCount(len(recent_jobs))
        
        for row, job in enumerate(recent_jobs):
            self.recent_jobs_table.setItem(row, 0, QTableWidgetItem(job.get('job_id', '')[:8]))
            self.recent_jobs_table.setItem(row, 1, QTableWidgetItem(job.get('task_name', '')))
            
            # Status with color
            status = job.get('status', 'unknown')
            status_item = QTableWidgetItem(status)
            if 'error' in job:
                status_item.setBackground(QColor(255, 200, 200))
            else:
                status_item.setBackground(QColor(200, 255, 200))
            self.recent_jobs_table.setItem(row, 2, status_item)
            
            # Duration
            duration = job.get('duration', 0)
            if duration:
                duration_str = f"{duration:.1f}s"
            else:
                duration_str = "N/A"
            self.recent_jobs_table.setItem(row, 3, QTableWidgetItem(duration_str))
            
            # Completed time
            completed = job.get('completed_at', job.get('failed_at', ''))
            if completed:
                try:
                    dt = datetime.fromisoformat(completed.replace('Z', '+00:00'))
                    completed = dt.strftime('%H:%M:%S')
                except:
                    pass
            self.recent_jobs_table.setItem(row, 4, QTableWidgetItem(completed))
            
            # Error
            error = job.get('error', '')
            if len(error) > 50:
                error = error[:47] + "..."
            self.recent_jobs_table.setItem(row, 5, QTableWidgetItem(error))


class TaskEditDialog(QDialog):
    """Dialog for creating/editing tasks."""
    
    def __init__(self, parent=None, task_data=None):
        super().__init__(parent)
        self.task_data = task_data
        self.setup_ui()
        
        if task_data:
            self.load_task_data(task_data)
    
    def setup_ui(self):
        """Setup the task edit dialog UI."""
        self.setWindowTitle("Task Editor")
        self.setModal(True)
        self.resize(500, 600)
        
        layout = QVBoxLayout(self)
        
        # Form layout
        form_layout = QFormLayout()
        
        # Task name
        self.name_edit = QLineEdit()
        form_layout.addRow("Name:", self.name_edit)
        
        # Task type
        self.type_combo = QComboBox()
        self.type_combo.addItems(["IMMEDIATE", "SCHEDULED", "WORKFLOW"])
        form_layout.addRow("Type:", self.type_combo)
        
        # Priority
        self.priority_combo = QComboBox()
        self.priority_combo.addItems(["LOW", "NORMAL", "HIGH", "CRITICAL"])
        self.priority_combo.setCurrentText("NORMAL")
        form_layout.addRow("Priority:", self.priority_combo)
        
        # Action type
        self.action_type_combo = QComboBox()
        self.action_type_combo.addItems(["COMMAND", "PYTHON", "INTERNAL"])
        form_layout.addRow("Action Type:", self.action_type_combo)
        
        # Command/Code
        self.command_edit = QTextEdit()
        self.command_edit.setMaximumHeight(100)
        form_layout.addRow("Command/Code:", self.command_edit)
        
        # Schedule (for scheduled tasks)
        self.schedule_edit = QLineEdit()
        self.schedule_edit.setPlaceholderText("Cron expression (e.g., 0 */6 * * *)")
        form_layout.addRow("Schedule:", self.schedule_edit)
        
        # Enabled
        self.enabled_check = QCheckBox()
        self.enabled_check.setChecked(True)
        form_layout.addRow("Enabled:", self.enabled_check)
        
        layout.addLayout(form_layout)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
    
    def get_task_data(self) -> Dict[str, Any]:
        """Get task data from form."""
        return {
            'name': self.name_edit.text(),
            'type': self.type_combo.currentText(),
            'priority': self.priority_combo.currentText(),
            'action_type': self.action_type_combo.currentText(),
            'command': self.command_edit.toPlainText(),
            'schedule': self.schedule_edit.text() if self.schedule_edit.text() else None,
            'enabled': self.enabled_check.isChecked()
        }
    
    def load_task_data(self, task_data: Dict[str, Any]):
        """Load task data into form."""
        self.name_edit.setText(task_data.get('name', ''))
        self.type_combo.setCurrentText(task_data.get('type', 'IMMEDIATE'))
        self.priority_combo.setCurrentText(task_data.get('priority', 'NORMAL'))
        self.action_type_combo.setCurrentText(task_data.get('action_type', 'COMMAND'))
        self.command_edit.setPlainText(task_data.get('command', ''))
        self.schedule_edit.setText(task_data.get('schedule', ''))
        self.enabled_check.setChecked(task_data.get('enabled', True))


class WorkflowWidget(QWidget):
    """Widget for workflow management."""

    def __init__(self):
        super().__init__()
        self.setup_ui()

    def setup_ui(self):
        """Setup the workflow UI."""
        layout = QVBoxLayout(self)

        # Header
        header_layout = QHBoxLayout()
        header_label = QLabel("Workflow Engine")
        header_label.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        header_layout.addWidget(header_label)
        header_layout.addStretch()

        # Add workflow button
        add_workflow_btn = QPushButton("Create Workflow")
        header_layout.addWidget(add_workflow_btn)

        layout.addLayout(header_layout)

        # Splitter for workflow sections
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Available workflows
        workflows_group = QGroupBox("Available Workflows")
        workflows_layout = QVBoxLayout(workflows_group)

        self.workflows_tree = QTreeWidget()
        self.workflows_tree.setHeaderLabels(["Name", "Steps", "Status"])
        workflows_layout.addWidget(self.workflows_tree)

        splitter.addWidget(workflows_group)

        # Active executions
        executions_group = QGroupBox("Active Executions")
        executions_layout = QVBoxLayout(executions_group)

        self.executions_table = QTableWidget()
        self.executions_table.setColumnCount(5)
        self.executions_table.setHorizontalHeaderLabels([
            "Execution ID", "Workflow", "Status", "Current Step", "Progress"
        ])
        executions_layout.addWidget(self.executions_table)

        splitter.addWidget(executions_group)
        layout.addWidget(splitter)

    def update_workflow_data(self, data: Dict[str, Any]):
        """Update workflow display with new data."""
        # Update available workflows
        self.workflows_tree.clear()

        for workflow in data.get('available_workflows', []):
            item = QTreeWidgetItem([
                workflow.get('name', ''),
                str(workflow.get('steps_count', 0)),
                "Enabled"
            ])
            self.workflows_tree.addTopLevelItem(item)

        # Update active executions
        active_workflows = data.get('active_workflows', [])
        self.executions_table.setRowCount(len(active_workflows))

        for row, execution in enumerate(active_workflows):
            self.executions_table.setItem(row, 0, QTableWidgetItem(execution.get('execution_id', '')[:8]))
            self.executions_table.setItem(row, 1, QTableWidgetItem(execution.get('workflow_name', '')))
            self.executions_table.setItem(row, 2, QTableWidgetItem(execution.get('status', '')))
            self.executions_table.setItem(row, 3, QTableWidgetItem(execution.get('current_step', 'N/A')))

            # Progress
            completed = execution.get('steps_completed', 0)
            total = execution.get('total_steps', 1)
            progress = (completed / total) * 100 if total > 0 else 0

            progress_bar = QProgressBar()
            progress_bar.setValue(int(progress))
            progress_bar.setFormat(f"{completed}/{total}")
            self.executions_table.setCellWidget(row, 4, progress_bar)


class TaskManagementView(BaseView):
    """Main task management view with tabs for different components."""

    def __init__(self):
        super().__init__()
        self.logger = get_logger("task_management_view")
        self.setup_ui()
        self.setup_connections()

        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_data)
        self.update_timer.start(5000)  # Update every 5 seconds

    def setup_ui(self):
        """Setup the main task management UI."""
        layout = QVBoxLayout(self)

        # Title
        title_label = QLabel("Task Management")
        title_label.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        # Tab widget
        self.tab_widget = QTabWidget()

        # Task Scheduler tab
        self.scheduler_widget = TaskSchedulerWidget()
        self.tab_widget.addTab(self.scheduler_widget, "Task Scheduler")

        # Job Queue tab
        self.queue_widget = JobQueueWidget()
        self.tab_widget.addTab(self.queue_widget, "Job Queue")

        # Workflow Engine tab
        self.workflow_widget = WorkflowWidget()
        self.tab_widget.addTab(self.workflow_widget, "Workflows")

        layout.addWidget(self.tab_widget)

    def setup_connections(self):
        """Setup signal connections."""
        # Task scheduler connections
        self.scheduler_widget.task_created.connect(self.create_task)
        self.scheduler_widget.task_updated.connect(self.update_task)
        self.scheduler_widget.task_deleted.connect(self.delete_task)

    def update_data(self):
        """Update all components with latest data."""
        try:
            # Get services
            from core.service_manager import get_service_manager
            service_manager = get_service_manager()

            # Update task scheduler
            task_scheduler = service_manager.get_service("task_scheduler")
            if task_scheduler:
                scheduler_data = task_scheduler.get_data()
                self.update_scheduler_data(scheduler_data)

            # Update job queue
            job_queue = service_manager.get_service("job_queue")
            if job_queue:
                queue_data = job_queue.get_data()
                self.queue_widget.update_queue_data(queue_data)

            # Update workflow engine
            workflow_engine = service_manager.get_service("workflow_engine")
            if workflow_engine:
                workflow_data = workflow_engine.get_data()
                self.workflow_widget.update_workflow_data(workflow_data)

        except Exception as e:
            self.logger.error(f"Error updating task management data: {e}")

    def update_scheduler_data(self, data: Dict[str, Any]):
        """Update scheduler widget with data."""
        # Convert upcoming tasks to display format
        tasks = []
        for task in data.get('upcoming_tasks', []):
            tasks.append({
                'id': task.get('task_id', ''),
                'name': task.get('task_name', ''),
                'type': 'SCHEDULED',
                'priority': task.get('priority', 'NORMAL'),
                'schedule': task.get('next_run', 'N/A'),
                'status': 'Enabled',
                'last_run': 'N/A',
                'enabled': True
            })

        self.scheduler_widget.update_tasks(tasks)

    def create_task(self, task_data: Dict[str, Any]):
        """Create a new task."""
        try:
            from core.service_manager import get_service_manager
            service_manager = get_service_manager()
            task_scheduler = service_manager.get_service("task_scheduler")

            if task_scheduler:
                # Convert UI data to task model
                from models.task import Task, TaskType, TaskPriority, TaskAction, TaskActionType, Schedule

                # Create task action
                action = TaskAction(
                    action_type=TaskActionType(task_data['action_type'].lower()),
                    command=task_data['command']
                )

                # Create task
                task = Task(
                    name=task_data['name'],
                    task_type=TaskType(task_data['type'].lower()),
                    action=action,
                    priority=TaskPriority(task_data['priority'].lower()),
                    enabled=task_data['enabled']
                )

                # Add schedule if needed
                if task_data.get('schedule') and task.task_type == TaskType.SCHEDULED:
                    task.schedule = Schedule(cron_expression=task_data['schedule'])

                # Schedule the task
                if task_scheduler.schedule_task(task):
                    self.logger.info(f"Created task: {task.name}")
                    QMessageBox.information(self, "Success", "Task created successfully!")
                else:
                    QMessageBox.warning(self, "Error", "Failed to create task!")

        except Exception as e:
            self.logger.error(f"Error creating task: {e}")
            QMessageBox.critical(self, "Error", f"Failed to create task: {e}")

    def update_task(self, task_id: str, task_data: Dict[str, Any]):
        """Update an existing task."""
        # TODO: Implement task updating
        self.logger.info(f"Update task {task_id}: {task_data}")

    def delete_task(self, task_id: str):
        """Delete a task."""
        try:
            from core.service_manager import get_service_manager
            service_manager = get_service_manager()
            task_scheduler = service_manager.get_service("task_scheduler")

            if task_scheduler:
                if task_scheduler.unschedule_task(task_id):
                    self.logger.info(f"Deleted task: {task_id}")
                    QMessageBox.information(self, "Success", "Task deleted successfully!")
                else:
                    QMessageBox.warning(self, "Error", "Failed to delete task!")

        except Exception as e:
            self.logger.error(f"Error deleting task: {e}")
            QMessageBox.critical(self, "Error", f"Failed to delete task: {e}")

    def get_data(self) -> Dict[str, Any]:
        """Get view data for base view."""
        return {
            'view_name': 'Task Management',
            'active_tab': self.tab_widget.currentIndex(),
            'last_updated': datetime.now(timezone.utc).isoformat()
        }
