"""Task persistence service for database operations."""

import threading
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import asdict
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func

from core.service_base import BaseService, ServicePriority
from models.task_database import (
    TaskModel, TaskExecutionModel, TaskExecutionLogModel,
    WorkflowModel, WorkflowExecutionModel, WorkflowExecutionLogModel,
    ProcessAutomationRuleModel, ProcessAutomationEventModel,
    TaskMetricsModel, init_task_database
)
from models.task import Task, TaskExecution, Workflow
from models.process_automation import ProcessRule, ProcessAutomationEvent
from core.logger import get_logger


class TaskPersistenceService(BaseService):
    """Service for persisting task management data to database."""
    
    def __init__(self, database_url: str = "sqlite:///topdeck_tasks.db", refresh_interval: float = 300.0):
        """Initialize task persistence service.
        
        Args:
            database_url: Database connection URL
            refresh_interval: Cleanup interval in seconds
        """
        super().__init__(
            name="task_persistence",
            priority=ServicePriority.LOW,
            update_interval=refresh_interval,
            auto_start=True
        )
        
        # Database setup
        self.database_url = database_url
        self.engine = None
        self.session_factory = None
        
        # Configuration
        self.retention_days = 90
        self.max_logs_per_execution = 1000
        self.metrics_aggregation_enabled = True
        
        # Thread safety
        self._lock = threading.RLock()
        
        # Statistics
        self.total_tasks_saved = 0
        self.total_executions_saved = 0
        self.total_logs_saved = 0
        
        self._logger.info("TaskPersistenceService initialized")
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect persistence data for base service."""
        return self.get_data()
    
    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        """Validate persistence configuration.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            True if configuration is valid
        """
        # Validate retention_days
        if 'retention_days' in config:
            if not isinstance(config['retention_days'], int) or config['retention_days'] < 1:
                return False
        
        return True
    
    def get_data(self) -> Dict[str, Any]:
        """Get current persistence data.
        
        Returns:
            Dictionary containing persistence status and statistics
        """
        try:
            with self._get_session() as session:
                # Count records
                task_count = session.query(TaskModel).count()
                execution_count = session.query(TaskExecutionModel).count()
                log_count = session.query(TaskExecutionLogModel).count()
                workflow_count = session.query(WorkflowModel).count()
                rule_count = session.query(ProcessAutomationRuleModel).count()
                
                # Recent activity
                recent_executions = session.query(TaskExecutionModel)\
                    .filter(TaskExecutionModel.started_at >= datetime.now(timezone.utc) - timedelta(hours=24))\
                    .count()
                
                return {
                    'database_status': {
                        'connected': self.engine is not None,
                        'database_url': self.database_url.split('://')[0] + '://...',  # Hide credentials
                        'total_tasks': task_count,
                        'total_executions': execution_count,
                        'total_logs': log_count,
                        'total_workflows': workflow_count,
                        'total_automation_rules': rule_count,
                        'recent_executions_24h': recent_executions
                    },
                    'statistics': {
                        'total_tasks_saved': self.total_tasks_saved,
                        'total_executions_saved': self.total_executions_saved,
                        'total_logs_saved': self.total_logs_saved
                    },
                    'configuration': {
                        'retention_days': self.retention_days,
                        'max_logs_per_execution': self.max_logs_per_execution,
                        'metrics_aggregation_enabled': self.metrics_aggregation_enabled
                    },
                    'last_updated': datetime.now(timezone.utc).isoformat()
                }
                
        except Exception as e:
            self._logger.error(f"Error getting persistence data: {e}")
            return {
                'database_status': {'connected': False, 'error': str(e)},
                'statistics': {},
                'configuration': {},
                'last_updated': datetime.now(timezone.utc).isoformat()
            }
    
    def start(self) -> bool:
        """Start the persistence service."""
        if not super().start():
            return False
        
        try:
            # Initialize database
            self.engine, self.session_factory = init_task_database(self.database_url)
            self._logger.info(f"Connected to task database: {self.database_url}")
            return True
            
        except Exception as e:
            self._logger.error(f"Failed to initialize database: {e}")
            return False
    
    def stop(self) -> bool:
        """Stop the persistence service."""
        if self.engine:
            self.engine.dispose()
            self.engine = None
            self.session_factory = None
        
        return super().stop()
    
    def _get_session(self) -> Session:
        """Get database session."""
        if not self.session_factory:
            raise RuntimeError("Database not initialized")
        return self.session_factory()
    
    # Task persistence methods
    def save_task(self, task: Task) -> bool:
        """Save task to database.
        
        Args:
            task: Task to save
            
        Returns:
            True if saved successfully
        """
        try:
            with self._get_session() as session:
                # Check if task exists
                existing = session.query(TaskModel).filter(TaskModel.id == task.id).first()
                
                if existing:
                    # Update existing task
                    self._update_task_model(existing, task)
                    existing.modified_at = datetime.now(timezone.utc)
                else:
                    # Create new task
                    task_model = self._task_to_model(task)
                    session.add(task_model)
                    self.total_tasks_saved += 1
                
                session.commit()
                return True
                
        except Exception as e:
            self._logger.error(f"Error saving task {task.id}: {e}")
            return False
    
    def load_task(self, task_id: str) -> Optional[Task]:
        """Load task from database.
        
        Args:
            task_id: Task ID
            
        Returns:
            Task object or None if not found
        """
        try:
            with self._get_session() as session:
                task_model = session.query(TaskModel).filter(TaskModel.id == task_id).first()
                if task_model:
                    return self._model_to_task(task_model)
                return None
                
        except Exception as e:
            self._logger.error(f"Error loading task {task_id}: {e}")
            return None
    
    def load_all_tasks(self, enabled_only: bool = False) -> List[Task]:
        """Load all tasks from database.
        
        Args:
            enabled_only: Only load enabled tasks
            
        Returns:
            List of tasks
        """
        try:
            with self._get_session() as session:
                query = session.query(TaskModel)
                if enabled_only:
                    query = query.filter(TaskModel.enabled == True)
                
                task_models = query.all()
                return [self._model_to_task(model) for model in task_models]
                
        except Exception as e:
            self._logger.error(f"Error loading tasks: {e}")
            return []
    
    def delete_task(self, task_id: str) -> bool:
        """Delete task from database.
        
        Args:
            task_id: Task ID
            
        Returns:
            True if deleted successfully
        """
        try:
            with self._get_session() as session:
                task_model = session.query(TaskModel).filter(TaskModel.id == task_id).first()
                if task_model:
                    session.delete(task_model)
                    session.commit()
                    return True
                return False
                
        except Exception as e:
            self._logger.error(f"Error deleting task {task_id}: {e}")
            return False
    
    # Task execution persistence methods
    def save_task_execution(self, execution: TaskExecution) -> bool:
        """Save task execution to database.
        
        Args:
            execution: Task execution to save
            
        Returns:
            True if saved successfully
        """
        try:
            with self._get_session() as session:
                # Check if execution exists
                existing = session.query(TaskExecutionModel).filter(TaskExecutionModel.id == execution.id).first()
                
                if existing:
                    # Update existing execution
                    self._update_execution_model(existing, execution)
                else:
                    # Create new execution
                    execution_model = self._execution_to_model(execution)
                    session.add(execution_model)
                    self.total_executions_saved += 1
                
                # Save logs
                if execution.logs:
                    self._save_execution_logs(session, execution)
                
                session.commit()
                return True
                
        except Exception as e:
            self._logger.error(f"Error saving execution {execution.id}: {e}")
            return False
    
    def load_task_executions(self, task_id: str, limit: int = 100) -> List[TaskExecution]:
        """Load task executions from database.
        
        Args:
            task_id: Task ID
            limit: Maximum number of executions to load
            
        Returns:
            List of task executions
        """
        try:
            with self._get_session() as session:
                execution_models = session.query(TaskExecutionModel)\
                    .filter(TaskExecutionModel.task_id == task_id)\
                    .order_by(desc(TaskExecutionModel.started_at))\
                    .limit(limit)\
                    .all()
                
                executions = []
                for model in execution_models:
                    execution = self._model_to_execution(model)
                    # Load logs
                    logs = session.query(TaskExecutionLogModel)\
                        .filter(TaskExecutionLogModel.execution_id == execution.id)\
                        .order_by(TaskExecutionLogModel.timestamp)\
                        .all()
                    execution.logs = [f"[{log.timestamp}] {log.level}: {log.message}" for log in logs]
                    executions.append(execution)
                
                return executions
                
        except Exception as e:
            self._logger.error(f"Error loading executions for task {task_id}: {e}")
            return []

    def _save_execution_logs(self, session: Session, execution: TaskExecution) -> None:
        """Save execution logs to database."""
        # Delete existing logs
        session.query(TaskExecutionLogModel)\
            .filter(TaskExecutionLogModel.execution_id == execution.id)\
            .delete()

        # Add new logs
        for log_entry in execution.logs[-self.max_logs_per_execution:]:
            # Parse log entry
            parts = log_entry.split('] ', 1)
            if len(parts) == 2:
                timestamp_level = parts[0][1:]  # Remove leading [
                message = parts[1]

                # Extract timestamp and level
                timestamp_parts = timestamp_level.split(' ')
                if len(timestamp_parts) >= 2:
                    timestamp_str = timestamp_parts[0]
                    level = timestamp_parts[1].rstrip(':')

                    try:
                        timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                    except:
                        timestamp = datetime.now(timezone.utc)
                else:
                    timestamp = datetime.now(timezone.utc)
                    level = 'INFO'
            else:
                timestamp = datetime.now(timezone.utc)
                level = 'INFO'
                message = log_entry

            log_model = TaskExecutionLogModel(
                execution_id=execution.id,
                timestamp=timestamp,
                level=level,
                message=message
            )
            session.add(log_model)
            self.total_logs_saved += 1

    def _update_task_model(self, model: TaskModel, task: Task) -> None:
        """Update task model with task data."""
        model.name = task.name
        model.description = task.description
        model.task_type = task.task_type.value
        model.action_type = task.action.action_type.value
        model.command = task.action.command
        model.parameters = task.action.parameters
        model.priority = task.priority.value
        model.enabled = task.enabled
        # Add other fields as needed

    def _update_execution_model(self, model: TaskExecutionModel, execution: TaskExecution) -> None:
        """Update execution model with execution data."""
        model.status = execution.status.value
        model.started_at = execution.started_at
        model.completed_at = execution.completed_at
        model.result = execution.result
        model.output = execution.output
        model.error = execution.error
        model.progress = execution.progress
        # Add other fields as needed

    def cleanup_old_data(self) -> None:
        """Clean up old data based on retention policy."""
        try:
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=self.retention_days)

            with self._get_session() as session:
                # Delete old execution logs
                deleted_logs = session.query(TaskExecutionLogModel)\
                    .filter(TaskExecutionLogModel.timestamp < cutoff_date)\
                    .delete()

                # Delete old executions
                deleted_executions = session.query(TaskExecutionModel)\
                    .filter(TaskExecutionModel.completed_at < cutoff_date)\
                    .delete()

                # Delete old automation events
                deleted_events = session.query(ProcessAutomationEventModel)\
                    .filter(ProcessAutomationEventModel.timestamp < cutoff_date)\
                    .delete()

                session.commit()

                if deleted_logs or deleted_executions or deleted_events:
                    self._logger.info(f"Cleaned up old data: {deleted_logs} logs, {deleted_executions} executions, {deleted_events} events")

        except Exception as e:
            self._logger.error(f"Error cleaning up old data: {e}")

    def update_data(self) -> None:
        """Override base service update to perform cleanup."""
        super().update_data()

        # Perform cleanup
        self.cleanup_old_data()
