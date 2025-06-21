"""Workflow automation engine for complex task orchestration."""

import threading
import time
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional, Set
from dataclasses import asdict
from enum import Enum
from PyQt6.QtCore import pyqtSignal

from core.service_base import BaseService, ServicePriority
from models.task import (
    Task, TaskExecution, Workflow, WorkflowStep, ExecutionStatus,
    TaskActionType, TaskPriority
)
from core.logger import get_logger


class WorkflowExecutionStatus(Enum):
    """Workflow execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class StepExecutionStatus(Enum):
    """Workflow step execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"


class WorkflowExecution:
    """Workflow execution state."""
    
    def __init__(self, workflow: Workflow):
        """Initialize workflow execution.
        
        Args:
            workflow: Workflow to execute
        """
        self.id = f"wf_exec_{int(datetime.now().timestamp())}"
        self.workflow = workflow
        self.status = WorkflowExecutionStatus.PENDING
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.current_step: Optional[str] = None
        self.step_executions: Dict[str, Dict[str, Any]] = {}
        self.variables: Dict[str, Any] = workflow.variables.copy()
        self.error: Optional[str] = None
        self.logs: List[str] = []
        
        # Initialize step executions
        for step in workflow.steps:
            self.step_executions[step.id] = {
                'status': StepExecutionStatus.PENDING,
                'started_at': None,
                'completed_at': None,
                'result': None,
                'error': None,
                'task_execution': None
            }
    
    def add_log(self, message: str, level: str = "INFO") -> None:
        """Add log entry."""
        timestamp = datetime.now(timezone.utc).isoformat()
        log_entry = f"[{timestamp}] {level}: {message}"
        self.logs.append(log_entry)
    
    def set_variable(self, name: str, value: Any) -> None:
        """Set workflow variable."""
        self.variables[name] = value
    
    def get_variable(self, name: str, default: Any = None) -> Any:
        """Get workflow variable."""
        return self.variables.get(name, default)


class WorkflowEngineService(BaseService):
    """Service for executing complex workflows with conditional logic."""
    
    # Signals
    workflow_started = pyqtSignal(str)  # workflow_execution_id
    workflow_completed = pyqtSignal(str, bool)  # workflow_execution_id, success
    step_started = pyqtSignal(str, str)  # workflow_execution_id, step_id
    step_completed = pyqtSignal(str, str, bool)  # workflow_execution_id, step_id, success
    
    def __init__(self, refresh_interval: float = 10.0):
        """Initialize workflow engine service.
        
        Args:
            refresh_interval: Engine check interval in seconds
        """
        super().__init__(
            name="workflow_engine",
            priority=ServicePriority.NORMAL,
            update_interval=refresh_interval,
            auto_start=True
        )
        
        # Workflow storage
        self.workflows: Dict[str, Workflow] = {}
        self.active_executions: Dict[str, WorkflowExecution] = {}
        self.completed_executions: List[WorkflowExecution] = []
        self.failed_executions: List[WorkflowExecution] = []
        
        # Configuration
        self.max_concurrent_workflows = 5
        self.max_execution_history = 100
        self.max_workflow_depth = 10
        self.execution_timeout = 3600  # 1 hour default
        
        # Thread safety
        self._lock = threading.RLock()
        
        # Statistics
        self.total_executions = 0
        self.successful_executions = 0
        self.failed_executions_count = 0
        
        self._logger.info("WorkflowEngineService initialized")
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect workflow engine data for base service."""
        return self.get_data()
    
    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        """Validate workflow engine configuration.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            True if configuration is valid
        """
        # Validate max_concurrent_workflows
        if 'max_concurrent_workflows' in config:
            if not isinstance(config['max_concurrent_workflows'], int) or config['max_concurrent_workflows'] < 1:
                return False
        
        return True
    
    def get_data(self) -> Dict[str, Any]:
        """Get current workflow engine data.
        
        Returns:
            Dictionary containing engine status and statistics
        """
        with self._lock:
            # Get active workflow info
            active_workflows = []
            for execution in self.active_executions.values():
                active_workflows.append({
                    'execution_id': execution.id,
                    'workflow_id': execution.workflow.id,
                    'workflow_name': execution.workflow.name,
                    'status': execution.status.value,
                    'current_step': execution.current_step,
                    'started_at': execution.started_at.isoformat() if execution.started_at else None,
                    'steps_completed': len([s for s in execution.step_executions.values() 
                                          if s['status'] == StepExecutionStatus.COMPLETED]),
                    'total_steps': len(execution.workflow.steps)
                })
            
            # Get recent completed workflows
            recent_completed = []
            for execution in self.completed_executions[-10:]:
                recent_completed.append({
                    'execution_id': execution.id,
                    'workflow_name': execution.workflow.name,
                    'status': execution.status.value,
                    'completed_at': execution.completed_at.isoformat() if execution.completed_at else None,
                    'duration': (execution.completed_at - execution.started_at).total_seconds() 
                               if execution.completed_at and execution.started_at else None
                })
            
            # Get available workflows
            available_workflows = []
            for workflow in self.workflows.values():
                if workflow.enabled:
                    available_workflows.append({
                        'workflow_id': workflow.id,
                        'name': workflow.name,
                        'description': workflow.description,
                        'steps_count': len(workflow.steps),
                        'version': workflow.version
                    })
            
            return {
                'engine_status': {
                    'active_executions': len(self.active_executions),
                    'available_workflows': len([w for w in self.workflows.values() if w.enabled]),
                    'total_workflows': len(self.workflows)
                },
                'active_workflows': active_workflows,
                'recent_completed': recent_completed,
                'available_workflows': available_workflows,
                'statistics': {
                    'total_executions': self.total_executions,
                    'successful_executions': self.successful_executions,
                    'failed_executions': self.failed_executions_count,
                    'success_rate': (self.successful_executions / max(self.total_executions, 1)) * 100
                },
                'last_updated': datetime.now(timezone.utc).isoformat()
            }
    
    def start(self) -> bool:
        """Start the workflow engine service."""
        if not super().start():
            return False
        
        self._logger.info("Workflow engine started")
        return True
    
    def stop(self) -> bool:
        """Stop the workflow engine service."""
        # Cancel active executions
        with self._lock:
            for execution in list(self.active_executions.values()):
                execution.status = WorkflowExecutionStatus.CANCELLED
                execution.completed_at = datetime.now(timezone.utc)
                execution.add_log("Workflow cancelled due to service shutdown", "WARN")
            self.active_executions.clear()
        
        return super().stop()
    
    def add_workflow(self, workflow: Workflow) -> bool:
        """Add a workflow to the engine.
        
        Args:
            workflow: Workflow to add
            
        Returns:
            True if added successfully
        """
        try:
            with self._lock:
                if not workflow.name:
                    workflow.name = f"Workflow-{workflow.id[:8]}"
                
                # Validate workflow
                if not self._validate_workflow(workflow):
                    return False
                
                self.workflows[workflow.id] = workflow
                
                self._logger.info(f"Added workflow: {workflow.name}")
                return True
                
        except Exception as e:
            self._logger.error(f"Failed to add workflow: {e}")
            return False
    
    def remove_workflow(self, workflow_id: str) -> bool:
        """Remove a workflow from the engine.
        
        Args:
            workflow_id: Workflow ID to remove
            
        Returns:
            True if removed successfully
        """
        with self._lock:
            if workflow_id in self.workflows:
                workflow = self.workflows[workflow_id]
                del self.workflows[workflow_id]
                self._logger.info(f"Removed workflow: {workflow.name}")
                return True
            
            return False
    
    def execute_workflow(self, workflow_id: str, variables: Dict[str, Any] = None) -> Optional[str]:
        """Execute a workflow.
        
        Args:
            workflow_id: Workflow ID to execute
            variables: Initial workflow variables
            
        Returns:
            Workflow execution ID or None if failed
        """
        with self._lock:
            if workflow_id not in self.workflows:
                self._logger.error(f"Workflow not found: {workflow_id}")
                return None
            
            workflow = self.workflows[workflow_id]
            
            if not workflow.enabled:
                self._logger.error(f"Workflow is disabled: {workflow.name}")
                return None
            
            # Check concurrent execution limit
            if len(self.active_executions) >= self.max_concurrent_workflows:
                self._logger.warning("Maximum concurrent workflows reached")
                return None
            
            # Create execution
            execution = WorkflowExecution(workflow)
            
            # Set initial variables
            if variables:
                execution.variables.update(variables)
            
            # Add to active executions
            self.active_executions[execution.id] = execution
            
            # Start execution in background thread
            execution_thread = threading.Thread(
                target=self._execute_workflow_thread,
                args=(execution,),
                daemon=True
            )
            execution_thread.start()
            
            self.total_executions += 1
            self.workflow_started.emit(execution.id)
            
            self._logger.info(f"Started workflow execution: {workflow.name} ({execution.id})")
            return execution.id

    def cancel_workflow(self, execution_id: str) -> bool:
        """Cancel a running workflow.

        Args:
            execution_id: Workflow execution ID to cancel

        Returns:
            True if cancelled successfully
        """
        with self._lock:
            if execution_id in self.active_executions:
                execution = self.active_executions[execution_id]
                execution.status = WorkflowExecutionStatus.CANCELLED
                execution.completed_at = datetime.now(timezone.utc)
                execution.add_log("Workflow cancelled by user", "WARN")

                self._logger.info(f"Cancelled workflow execution: {execution_id}")
                return True

            return False

    def get_workflow_execution(self, execution_id: str) -> Optional[WorkflowExecution]:
        """Get workflow execution by ID.

        Args:
            execution_id: Execution ID

        Returns:
            WorkflowExecution or None if not found
        """
        # Check active executions
        if execution_id in self.active_executions:
            return self.active_executions[execution_id]

        # Check completed executions
        for execution in self.completed_executions:
            if execution.id == execution_id:
                return execution

        # Check failed executions
        for execution in self.failed_executions:
            if execution.id == execution_id:
                return execution

        return None

    def get_workflows(self) -> List[Workflow]:
        """Get all workflows.

        Returns:
            List of workflows
        """
        with self._lock:
            return list(self.workflows.values())

    def _validate_workflow(self, workflow: Workflow) -> bool:
        """Validate workflow structure.

        Args:
            workflow: Workflow to validate

        Returns:
            True if valid
        """
        if not workflow.steps:
            self._logger.error("Workflow must have at least one step")
            return False

        # Check for circular dependencies
        if self._has_circular_dependencies(workflow):
            self._logger.error("Workflow has circular dependencies")
            return False

        # Validate step references
        step_ids = {step.id for step in workflow.steps}
        for step in workflow.steps:
            if step.on_success and step.on_success not in step_ids:
                self._logger.error(f"Invalid on_success reference: {step.on_success}")
                return False
            if step.on_failure and step.on_failure not in step_ids:
                self._logger.error(f"Invalid on_failure reference: {step.on_failure}")
                return False

        return True

    def _has_circular_dependencies(self, workflow: Workflow) -> bool:
        """Check for circular dependencies in workflow.

        Args:
            workflow: Workflow to check

        Returns:
            True if circular dependencies exist
        """
        # Build dependency graph
        dependencies = {}
        for step in workflow.steps:
            dependencies[step.id] = []
            if step.on_success:
                dependencies[step.id].append(step.on_success)
            if step.on_failure:
                dependencies[step.id].append(step.on_failure)

        # Check for cycles using DFS
        visited = set()
        rec_stack = set()

        def has_cycle(node):
            visited.add(node)
            rec_stack.add(node)

            for neighbor in dependencies.get(node, []):
                if neighbor not in visited:
                    if has_cycle(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True

            rec_stack.remove(node)
            return False

        for step_id in dependencies:
            if step_id not in visited:
                if has_cycle(step_id):
                    return True

        return False

    def _execute_workflow_thread(self, execution: WorkflowExecution) -> None:
        """Execute workflow in background thread.

        Args:
            execution: Workflow execution to run
        """
        try:
            execution.status = WorkflowExecutionStatus.RUNNING
            execution.started_at = datetime.now(timezone.utc)
            execution.add_log(f"Started workflow: {execution.workflow.name}")

            # Get first step
            first_step = execution.workflow.get_first_step()
            if not first_step:
                raise ValueError("No first step found in workflow")

            # Execute workflow
            success = self._execute_step(execution, first_step.id)

            # Mark completion
            execution.completed_at = datetime.now(timezone.utc)

            if success and execution.status != WorkflowExecutionStatus.CANCELLED:
                execution.status = WorkflowExecutionStatus.COMPLETED
                execution.add_log("Workflow completed successfully")
                self.successful_executions += 1
            else:
                execution.status = WorkflowExecutionStatus.FAILED
                execution.add_log("Workflow failed or was cancelled")
                self.failed_executions_count += 1

            self.workflow_completed.emit(execution.id, success)

        except Exception as e:
            execution.status = WorkflowExecutionStatus.FAILED
            execution.completed_at = datetime.now(timezone.utc)
            execution.error = str(e)
            execution.add_log(f"Workflow failed with error: {e}", "ERROR")
            self.failed_executions_count += 1
            self.workflow_completed.emit(execution.id, False)
            self._logger.error(f"Workflow execution failed: {e}")

        finally:
            # Move to completed/failed list
            with self._lock:
                if execution.id in self.active_executions:
                    del self.active_executions[execution.id]

                if execution.status == WorkflowExecutionStatus.COMPLETED:
                    self.completed_executions.append(execution)
                    # Limit history
                    if len(self.completed_executions) > self.max_execution_history:
                        self.completed_executions = self.completed_executions[-self.max_execution_history:]
                else:
                    self.failed_executions.append(execution)
                    # Limit history
                    if len(self.failed_executions) > self.max_execution_history:
                        self.failed_executions = self.failed_executions[-self.max_execution_history:]

    def _execute_step(self, execution: WorkflowExecution, step_id: str) -> bool:
        """Execute a workflow step.

        Args:
            execution: Workflow execution
            step_id: Step ID to execute

        Returns:
            True if step executed successfully
        """
        if execution.status == WorkflowExecutionStatus.CANCELLED:
            return False

        step = execution.workflow.get_step(step_id)
        if not step:
            execution.add_log(f"Step not found: {step_id}", "ERROR")
            return False

        execution.current_step = step_id
        step_exec = execution.step_executions[step_id]

        try:
            # Check condition if specified
            if step.condition and not self._evaluate_condition(step.condition, execution):
                step_exec['status'] = StepExecutionStatus.SKIPPED
                execution.add_log(f"Step {step.name} skipped due to condition")

                # Continue to next step based on condition result
                next_step_id = step.on_failure if step.on_failure else None
                if next_step_id:
                    return self._execute_step(execution, next_step_id)
                return True

            # Execute step
            step_exec['status'] = StepExecutionStatus.RUNNING
            step_exec['started_at'] = datetime.now(timezone.utc)

            execution.add_log(f"Executing step: {step.name}")
            self.step_started.emit(execution.id, step_id)

            # Get task executor
            success = self._execute_step_task(execution, step)

            # Mark step completion
            step_exec['completed_at'] = datetime.now(timezone.utc)

            if success:
                step_exec['status'] = StepExecutionStatus.COMPLETED
                execution.add_log(f"Step {step.name} completed successfully")
                self.step_completed.emit(execution.id, step_id, True)

                # Continue to next step on success
                next_step_id = step.on_success
            else:
                step_exec['status'] = StepExecutionStatus.FAILED
                execution.add_log(f"Step {step.name} failed", "ERROR")
                self.step_completed.emit(execution.id, step_id, False)

                # Continue to next step on failure
                next_step_id = step.on_failure

            # Execute next step if specified
            if next_step_id:
                return self._execute_step(execution, next_step_id)

            return success

        except Exception as e:
            step_exec['status'] = StepExecutionStatus.FAILED
            step_exec['completed_at'] = datetime.now(timezone.utc)
            step_exec['error'] = str(e)
            execution.add_log(f"Step {step.name} failed with error: {e}", "ERROR")
            self.step_completed.emit(execution.id, step_id, False)

            # Continue to failure step if specified
            if step.on_failure:
                return self._execute_step(execution, step.on_failure)

            return False

    def _execute_step_task(self, execution: WorkflowExecution, step: WorkflowStep) -> bool:
        """Execute the task for a workflow step.

        Args:
            execution: Workflow execution
            step: Workflow step

        Returns:
            True if task executed successfully
        """
        try:
            # Get task scheduler service for task execution
            from core.service_manager import get_service_manager
            service_manager = get_service_manager()

            # Try task scheduler first
            task_scheduler = service_manager.get_service("task_scheduler")
            if task_scheduler:
                task_execution = task_scheduler._execute_task(step.task)
                if task_execution:
                    # Wait for completion
                    timeout = step.timeout or 300  # 5 minutes default
                    start_time = datetime.now()

                    while not task_execution.is_finished:
                        if (datetime.now() - start_time).total_seconds() > timeout:
                            task_execution.mark_timeout()
                            break
                        time.sleep(1)

                    # Store task execution reference
                    execution.step_executions[step.id]['task_execution'] = task_execution

                    return task_execution.status == ExecutionStatus.COMPLETED

            # Fallback to job queue
            job_queue = service_manager.get_service("job_queue")
            if job_queue:
                job_id = job_queue.queue_job(step.task)
                if job_id:
                    # Wait for completion
                    timeout = step.timeout or 300
                    start_time = datetime.now()

                    while True:
                        job_status = job_queue.get_job_status(job_id)
                        if not job_status:
                            break

                        if job_status['status'] in ['completed', 'failed', 'cancelled']:
                            return job_status['status'] == 'completed'

                        if (datetime.now() - start_time).total_seconds() > timeout:
                            job_queue.cancel_job(job_id)
                            break

                        time.sleep(1)

            # No execution service available
            execution.add_log("No task execution service available", "ERROR")
            return False

        except Exception as e:
            execution.add_log(f"Error executing step task: {e}", "ERROR")
            return False

    def _evaluate_condition(self, condition: str, execution: WorkflowExecution) -> bool:
        """Evaluate a workflow condition.

        Args:
            condition: Condition expression
            execution: Workflow execution context

        Returns:
            True if condition is met
        """
        try:
            # Create safe evaluation environment
            safe_globals = {
                "__builtins__": {},
                "variables": execution.variables,
                "len": len,
                "str": str,
                "int": int,
                "float": float,
                "bool": bool
            }

            return bool(eval(condition, safe_globals))

        except Exception as e:
            execution.add_log(f"Error evaluating condition '{condition}': {e}", "ERROR")
            return False

    def update_data(self) -> None:
        """Override base service update to process workflows."""
        # Call parent update first
        super().update_data()

        # Check for timed out executions
        self._check_execution_timeouts()

    def _check_execution_timeouts(self) -> None:
        """Check for and handle execution timeouts."""
        now = datetime.now(timezone.utc)
        timeout_threshold = timedelta(seconds=self.execution_timeout)

        with self._lock:
            timed_out_executions = []

            for execution in self.active_executions.values():
                if execution.started_at and (now - execution.started_at) > timeout_threshold:
                    timed_out_executions.append(execution)

            for execution in timed_out_executions:
                execution.status = WorkflowExecutionStatus.FAILED
                execution.completed_at = now
                execution.error = "Workflow execution timed out"
                execution.add_log("Workflow execution timed out", "ERROR")

                self._logger.warning(f"Workflow execution timed out: {execution.id}")
                self.workflow_completed.emit(execution.id, False)
