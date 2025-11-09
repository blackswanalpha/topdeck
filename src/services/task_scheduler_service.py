"""Task scheduler service for managing scheduled tasks and cron jobs."""

import threading
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import asdict
from PyQt6.QtCore import QTimer, pyqtSignal

from core.service_base import BaseService, ServicePriority
from models.task import (
    Task, TaskExecution, TaskType, ExecutionStatus, 
    TaskActionType, TaskPriority
)
from core.cron_parser import CronExpression, parse_cron_expression, CronParseError
from core.logger import get_logger


class TaskSchedulerService(BaseService):
    """Service for scheduling and executing tasks based on cron expressions."""
    
    # Signals
    task_scheduled = pyqtSignal(str)  # task_id
    task_executed = pyqtSignal(str, dict)  # task_id, execution_data
    task_failed = pyqtSignal(str, str)  # task_id, error_message
    schedule_updated = pyqtSignal()
    
    def __init__(self, refresh_interval: float = 60.0):  # Check every minute
        """Initialize task scheduler service.

        Args:
            refresh_interval: Scheduler check interval in seconds
        """
        super().__init__(
            name="task_scheduler",
            priority=ServicePriority.NORMAL,
            update_interval=refresh_interval,
            auto_start=True
        )
        
        # Task storage
        self.scheduled_tasks: Dict[str, Task] = {}
        self.task_executions: Dict[str, List[TaskExecution]] = {}
        self.active_executions: Dict[str, TaskExecution] = {}
        
        # Scheduler state
        self._scheduler_running = False
        self._scheduler_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        
        # Configuration
        self.max_concurrent_tasks = 10
        self.max_execution_history = 100
        self.default_timeout = 300  # 5 minutes
        
        # Task executors
        self.task_executors: Dict[TaskActionType, Callable] = {}
        self._setup_default_executors()
        
        # Metrics
        self.total_executions = 0
        self.successful_executions = 0
        self.failed_executions = 0
        
        self._logger.info("TaskSchedulerService initialized")

    def collect_data(self) -> Dict[str, Any]:
        """Collect scheduler data for base service."""
        return self.get_data()

    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        """Validate scheduler configuration.

        Args:
            config: Configuration dictionary

        Returns:
            True if configuration is valid
        """
        # Validate max_concurrent_tasks
        if 'max_concurrent_tasks' in config:
            if not isinstance(config['max_concurrent_tasks'], int) or config['max_concurrent_tasks'] < 1:
                return False

        # Validate default_timeout
        if 'default_timeout' in config:
            if not isinstance(config['default_timeout'], int) or config['default_timeout'] < 1:
                return False

        return True
    
    def get_data(self) -> Dict[str, Any]:
        """Get current scheduler data.
        
        Returns:
            Dictionary containing scheduler status and statistics
        """
        # Get upcoming tasks (next 24 hours)
        now = datetime.now(timezone.utc)
        upcoming_tasks = []
        
        for task in self.scheduled_tasks.values():
            if task.enabled and task.schedule:
                try:
                    cron = parse_cron_expression(task.schedule.cron_expression)
                    next_runs = cron.get_next_runs(now, 5)
                    if next_runs:
                        upcoming_tasks.append({
                            'task_id': task.id,
                            'task_name': task.name,
                            'next_run': next_runs[0].isoformat(),
                            'priority': task.priority.value
                        })
                except CronParseError:
                    continue
        
        # Sort by next run time
        upcoming_tasks.sort(key=lambda x: x['next_run'])
        
        # Get recent executions
        recent_executions = []
        for executions in self.task_executions.values():
            recent_executions.extend(executions[-5:])  # Last 5 per task
        
        recent_executions.sort(key=lambda x: x.started_at or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        recent_executions = recent_executions[:20]  # Top 20 most recent
        
        return {
            'scheduler_running': self._scheduler_running,
            'total_scheduled_tasks': len(self.scheduled_tasks),
            'enabled_tasks': len([t for t in self.scheduled_tasks.values() if t.enabled]),
            'active_executions': len(self.active_executions),
            'upcoming_tasks': upcoming_tasks[:10],  # Next 10 tasks
            'recent_executions': [
                {
                    'execution_id': exec.id,
                    'task_id': exec.task_id,
                    'status': exec.status.value,
                    'started_at': exec.started_at.isoformat() if exec.started_at else None,
                    'duration': exec.duration,
                    'error': exec.error
                }
                for exec in recent_executions
            ],
            'statistics': {
                'total_executions': self.total_executions,
                'successful_executions': self.successful_executions,
                'failed_executions': self.failed_executions,
                'success_rate': (self.successful_executions / max(self.total_executions, 1)) * 100
            },
            'last_updated': datetime.now(timezone.utc).isoformat()
        }
    
    def start(self) -> bool:
        """Start the task scheduler service."""
        if not super().start():
            return False
        
        # Start scheduler thread
        self._stop_event.clear()
        self._scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self._scheduler_thread.start()
        self._scheduler_running = True
        
        self._logger.info("Task scheduler started")
        return True
    
    def stop(self) -> bool:
        """Stop the task scheduler service."""
        # Stop scheduler thread
        self._stop_event.set()
        self._scheduler_running = False
        
        if self._scheduler_thread and self._scheduler_thread.is_alive():
            self._scheduler_thread.join(timeout=5)
        
        # Cancel active executions
        for execution in list(self.active_executions.values()):
            execution.mark_cancelled()
        self.active_executions.clear()
        
        return super().stop()
    
    def schedule_task(self, task: Task) -> bool:
        """Schedule a task for execution.
        
        Args:
            task: Task to schedule
            
        Returns:
            True if scheduled successfully, False otherwise
        """
        try:
            # Validate task
            if not self._validate_task(task):
                return False
            
            # Validate cron expression if scheduled task
            if task.task_type == TaskType.SCHEDULED and task.schedule:
                try:
                    parse_cron_expression(task.schedule.cron_expression)
                except CronParseError as e:
                    self._logger.error(f"Invalid cron expression for task {task.id}: {e}")
                    return False

            # Store task
            self.scheduled_tasks[task.id] = task

            # Initialize execution history
            if task.id not in self.task_executions:
                self.task_executions[task.id] = []

            self.task_scheduled.emit(task.id)
            self.schedule_updated.emit()

            self._logger.info(f"Scheduled task: {task.name} ({task.id})")
            return True

        except Exception as e:
            self._logger.error(f"Failed to schedule task {task.id}: {e}")
            return False
    
    def unschedule_task(self, task_id: str) -> bool:
        """Remove a task from the schedule.
        
        Args:
            task_id: ID of task to unschedule
            
        Returns:
            True if unscheduled successfully, False otherwise
        """
        if task_id not in self.scheduled_tasks:
            return False
        
        # Cancel active execution if running
        if task_id in self.active_executions:
            self.active_executions[task_id].mark_cancelled()
            del self.active_executions[task_id]
        
        # Remove from schedule
        del self.scheduled_tasks[task_id]
        self.schedule_updated.emit()
        
        self._logger.info(f"Unscheduled task: {task_id}")
        return True

    def execute_task_now(self, task_id: str) -> Optional[TaskExecution]:
        """Execute a task immediately.

        Args:
            task_id: ID of task to execute

        Returns:
            TaskExecution object or None if failed
        """
        if task_id not in self.scheduled_tasks:
            self._logger.error(f"Task not found: {task_id}")
            return None
        
        task = self.scheduled_tasks[task_id]
        return self._execute_task(task)
    
    def get_task(self, task_id: str) -> Optional[Task]:
        """Get a scheduled task by ID.
        
        Args:
            task_id: Task ID
            
        Returns:
            Task object or None if not found
        """
        return self.scheduled_tasks.get(task_id)
    
    def get_task_executions(self, task_id: str) -> List[TaskExecution]:
        """Get execution history for a task.
        
        Args:
            task_id: Task ID
            
        Returns:
            List of task executions
        """
        return self.task_executions.get(task_id, [])
    
    def get_active_executions(self) -> Dict[str, TaskExecution]:
        """Get currently active task executions.
        
        Returns:
            Dictionary of active executions
        """
        return self.active_executions.copy()
    
    def cancel_execution(self, execution_id: str) -> bool:
        """Cancel an active task execution.
        
        Args:
            execution_id: Execution ID to cancel
            
        Returns:
            True if cancelled successfully, False otherwise
        """
        for task_id, execution in self.active_executions.items():
            if execution.id == execution_id:
                execution.mark_cancelled()
                del self.active_executions[task_id]
                self._logger.info(f"Cancelled execution: {execution_id}")
                return True

        return False

    def _validate_task(self, task: Task) -> bool:
        """Validate task configuration.

        Args:
            task: Task to validate

        Returns:
            True if valid, False otherwise
        """
        if not task.name:
            self._logger.error("Task name is required")
            return False

        if not task.action.command and task.action.action_type != TaskActionType.INTERNAL:
            self._logger.error("Task command is required")
            return False

        if task.task_type == TaskType.SCHEDULED and not task.schedule:
            self._logger.error("Schedule is required for scheduled tasks")
            return False

        return True

    def _scheduler_loop(self) -> None:
        """Main scheduler loop running in background thread."""
        self._logger.info("Scheduler loop started")

        while not self._stop_event.is_set():
            try:
                self._check_and_execute_tasks()

                # Sleep for 30 seconds between checks
                if self._stop_event.wait(30):
                    break

            except Exception as e:
                self._logger.error(f"Error in scheduler loop: {e}")
                time.sleep(60)  # Wait longer on error

        self._logger.info("Scheduler loop stopped")

    def _check_and_execute_tasks(self) -> None:
        """Check for tasks that need to be executed."""
        now = datetime.now(timezone.utc)

        for task in list(self.scheduled_tasks.values()):
            if not task.enabled:
                continue

            # Check if task should run
            should_run = False

            if task.task_type == TaskType.IMMEDIATE:
                # Execute immediate tasks once
                should_run = task.id not in self.task_executions or not self.task_executions[task.id]

            elif task.task_type == TaskType.SCHEDULED and task.schedule:
                try:
                    cron = parse_cron_expression(task.schedule.cron_expression)
                    last_run = task.schedule.last_run
                    should_run = cron.is_due(now, last_run)
                except CronParseError:
                    continue

            # Execute if due and not already running
            if should_run and task.id not in self.active_executions:
                if len(self.active_executions) < self.max_concurrent_tasks:
                    self._execute_task(task)
                else:
                    self._logger.warning(f"Max concurrent tasks reached, skipping {task.id}")

    def _execute_task(self, task: Task) -> Optional[TaskExecution]:
        """Execute a task.

        Args:
            task: Task to execute

        Returns:
            TaskExecution object or None if failed to start
        """
        try:
            # Create execution record
            execution = TaskExecution(
                task_id=task.id,
                scheduled_at=datetime.now(timezone.utc)
            )

            # Add to active executions
            self.active_executions[task.id] = execution

            # Start execution in thread
            execution_thread = threading.Thread(
                target=self._run_task_execution,
                args=(task, execution),
                daemon=True
            )
            execution_thread.start()

            self._logger.info(f"Started execution of task: {task.name} ({execution.id})")
            return execution

        except Exception as e:
            self._logger.error(f"Failed to start task execution {task.id}: {e}")
            return None

    def _run_task_execution(self, task: Task, execution: TaskExecution) -> None:
        """Run task execution in background thread.

        Args:
            task: Task to execute
            execution: Execution record
        """
        try:
            execution.mark_started()

            # Get executor for task action type
            executor = self.task_executors.get(task.action.action_type)
            if not executor:
                raise ValueError(f"No executor for action type: {task.action.action_type}")

            # Execute task with timeout
            timeout = task.action.timeout or self.default_timeout
            result = self._execute_with_timeout(executor, task, execution, timeout)

            # Mark as completed
            execution.mark_completed(result)
            self.successful_executions += 1

            # Update schedule for scheduled tasks
            if task.task_type == TaskType.SCHEDULED and task.schedule:
                task.schedule.last_run = execution.started_at
                task.schedule.run_count += 1

            self.task_executed.emit(task.id, asdict(execution))

        except Exception as e:
            execution.mark_failed(str(e))
            self.failed_executions += 1
            self.task_failed.emit(task.id, str(e))
            self._logger.error(f"Task execution failed {task.id}: {e}")

        finally:
            # Clean up
            self.total_executions += 1

            # Move to execution history
            if task.id not in self.task_executions:
                self.task_executions[task.id] = []

            self.task_executions[task.id].append(execution)

            # Limit history size
            if len(self.task_executions[task.id]) > self.max_execution_history:
                self.task_executions[task.id] = self.task_executions[task.id][-self.max_execution_history:]

            # Remove from active executions
            if task.id in self.active_executions:
                del self.active_executions[task.id]

    def _execute_with_timeout(self, executor: Callable, task: Task,
                            execution: TaskExecution, timeout: int) -> Any:
        """Execute task with timeout.

        Args:
            executor: Task executor function
            task: Task to execute
            execution: Execution record
            timeout: Timeout in seconds

        Returns:
            Execution result
        """
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor() as executor_pool:
            future = executor_pool.submit(executor, task, execution)
            try:
                return future.result(timeout=timeout)
            except concurrent.futures.TimeoutError:
                execution.mark_timeout()
                raise TimeoutError(f"Task execution timed out after {timeout} seconds")

    def _setup_default_executors(self) -> None:
        """Setup default task executors."""
        self.task_executors[TaskActionType.COMMAND] = self._execute_command
        self.task_executors[TaskActionType.PYTHON] = self._execute_python
        self.task_executors[TaskActionType.INTERNAL] = self._execute_internal

    def _execute_command(self, task: Task, execution: TaskExecution) -> Dict[str, Any]:
        """Execute shell command task.

        Args:
            task: Task to execute
            execution: Execution record

        Returns:
            Execution result

        SECURITY NOTE: Commands are executed with shell=True to support shell features
        (pipes, redirects, environment variables, etc.). Commands should only come from
        trusted sources (scheduled task definitions, not untrusted user input at runtime).
        Ensure proper validation of task commands before scheduling them.
        """
        import subprocess
        import os

        execution.add_log(f"Executing command: {task.action.command}")

        try:
            # Validate command is not empty
            if not task.action.command or not task.action.command.strip():
                raise ValueError("Task command is empty")

            result = subprocess.run(
                task.action.command,
                shell=True,
                capture_output=True,
                text=True,
                cwd=task.action.working_directory,
                env={**os.environ, **task.action.environment} if task.action.environment else None,
                timeout=task.action.timeout
            )

            execution.output = result.stdout
            if result.stderr:
                execution.add_log(f"STDERR: {result.stderr}", "WARN")

            if result.returncode == 0:
                execution.add_log("Command completed successfully")
                return {
                    "return_code": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr
                }
            else:
                raise subprocess.CalledProcessError(result.returncode, task.action.command, result.stdout, result.stderr)

        except subprocess.TimeoutExpired:
            execution.mark_timeout()
            raise TimeoutError(f"Command timed out: {task.action.command}")
        except Exception as e:
            execution.add_log(f"Command failed: {e}", "ERROR")
            raise

    def _execute_python(self, task: Task, execution: TaskExecution) -> Dict[str, Any]:
        """Execute Python code task.

        Args:
            task: Task to execute
            execution: Execution record

        Returns:
            Execution result
        """
        execution.add_log(f"Executing Python code")

        try:
            # Create safe execution environment
            safe_globals = {
                "__builtins__": {
                    "print": print,
                    "len": len,
                    "str": str,
                    "int": int,
                    "float": float,
                    "bool": bool,
                    "list": list,
                    "dict": dict,
                    "tuple": tuple,
                    "set": set,
                    "range": range,
                    "enumerate": enumerate,
                    "zip": zip
                },
                "execution": execution,  # Allow access to execution object
                "task": task,           # Allow access to task object
                **task.action.parameters  # Include task parameters
            }

            # Execute Python code
            exec(task.action.command, safe_globals)

            execution.add_log("Python code executed successfully")
            return {"status": "completed"}

        except Exception as e:
            execution.add_log(f"Python execution failed: {e}", "ERROR")
            raise

    def _execute_internal(self, task: Task, execution: TaskExecution) -> Dict[str, Any]:
        """Execute internal function task.

        Args:
            task: Task to execute
            execution: Execution record

        Returns:
            Execution result
        """
        execution.add_log(f"Executing internal function: {task.action.command}")

        try:
            # Get internal function handler
            from core.service_manager import get_service_manager
            service_manager = get_service_manager()

            # Try to get handler from quick actions service
            quick_actions = service_manager.get_service("quick_actions")
            if quick_actions and hasattr(quick_actions, 'internal_handlers'):
                handler = quick_actions.internal_handlers.get(task.action.command)
                if handler:
                    result = handler(task.action.parameters)
                    execution.add_log("Internal function executed successfully")
                    return {"result": result}

            # Fallback to built-in handlers
            if task.action.command == "refresh_all_views":
                # Refresh all monitoring services
                for service_name in ["cpu", "memory", "disk", "network", "process"]:
                    service = service_manager.get_service(service_name)
                    if service and hasattr(service, 'force_update'):
                        service.force_update()

                execution.add_log("Refreshed all monitoring views")
                return {"status": "completed", "refreshed_services": 5}

            else:
                raise ValueError(f"Unknown internal function: {task.action.command}")

        except Exception as e:
            execution.add_log(f"Internal function failed: {e}", "ERROR")
            raise
