"""Task management integration service for coordinating all task-related services."""

import threading
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from dataclasses import asdict

from core.service_base import BaseService, ServicePriority
from core.logger import get_logger


class TaskManagementIntegration(BaseService):
    """Service for integrating task management components with existing services."""
    
    def __init__(self, refresh_interval: float = 60.0):
        """Initialize task management integration service.
        
        Args:
            refresh_interval: Integration check interval in seconds
        """
        super().__init__(
            name="task_management_integration",
            priority=ServicePriority.HIGH,
            update_interval=refresh_interval,
            auto_start=True
        )
        
        # Service references
        self.task_scheduler = None
        self.job_queue = None
        self.workflow_engine = None
        self.process_automation = None
        self.task_persistence = None
        self.alert_service = None
        self.notification_service = None
        
        # Integration state
        self.services_initialized = False
        self.integration_active = False
        
        # Configuration
        self.auto_persist_tasks = True
        self.auto_persist_executions = True
        self.send_alerts_on_failure = True
        self.send_notifications_on_completion = False
        
        # Statistics
        self.total_integrations = 0
        self.successful_integrations = 0
        self.failed_integrations = 0
        
        self._logger.info("TaskManagementIntegration initialized")
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect integration data for base service."""
        return self.get_data()
    
    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        """Validate integration configuration.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            True if configuration is valid
        """
        return True  # Basic validation for now
    
    def get_data(self) -> Dict[str, Any]:
        """Get current integration data.
        
        Returns:
            Dictionary containing integration status and statistics
        """
        # Get service status
        service_status = {}
        for service_name in ['task_scheduler', 'job_queue', 'workflow_engine', 
                           'process_automation', 'task_persistence']:
            service = getattr(self, service_name, None)
            service_status[service_name] = {
                'available': service is not None,
                'running': service.is_running() if service else False
            }
        
        return {
            'integration_status': {
                'services_initialized': self.services_initialized,
                'integration_active': self.integration_active,
                'service_status': service_status
            },
            'configuration': {
                'auto_persist_tasks': self.auto_persist_tasks,
                'auto_persist_executions': self.auto_persist_executions,
                'send_alerts_on_failure': self.send_alerts_on_failure,
                'send_notifications_on_completion': self.send_notifications_on_completion
            },
            'statistics': {
                'total_integrations': self.total_integrations,
                'successful_integrations': self.successful_integrations,
                'failed_integrations': self.failed_integrations,
                'success_rate': (self.successful_integrations / max(self.total_integrations, 1)) * 100
            },
            'last_updated': datetime.now(timezone.utc).isoformat()
        }
    
    def start(self) -> bool:
        """Start the integration service."""
        if not super().start():
            return False
        
        # Initialize service references
        self._initialize_services()
        
        # Setup integrations
        self._setup_integrations()
        
        self.integration_active = True
        self._logger.info("Task management integration started")
        return True
    
    def stop(self) -> bool:
        """Stop the integration service."""
        self.integration_active = False
        self._cleanup_integrations()
        
        return super().stop()
    
    def _initialize_services(self) -> None:
        """Initialize references to task management services."""
        try:
            from core.service_manager import get_service_manager
            service_manager = get_service_manager()
            
            # Get task management services
            self.task_scheduler = service_manager.get_service("task_scheduler")
            self.job_queue = service_manager.get_service("job_queue")
            self.workflow_engine = service_manager.get_service("workflow_engine")
            self.process_automation = service_manager.get_service("process_automation")
            self.task_persistence = service_manager.get_service("task_persistence")
            
            # Get existing services
            self.alert_service = service_manager.get_service("alerts")
            self.notification_service = service_manager.get_service("notifications")
            
            self.services_initialized = True
            self._logger.info("Task management services initialized")
            
        except Exception as e:
            self._logger.error(f"Error initializing services: {e}")
    
    def _setup_integrations(self) -> None:
        """Setup integrations between services."""
        try:
            # Task Scheduler integrations
            if self.task_scheduler:
                self.task_scheduler.task_executed.connect(self._on_task_executed)
                self.task_scheduler.task_failed.connect(self._on_task_failed)
                self.task_scheduler.task_scheduled.connect(self._on_task_scheduled)
            
            # Job Queue integrations
            if self.job_queue:
                self.job_queue.job_completed.connect(self._on_job_completed)
                self.job_queue.job_failed.connect(self._on_job_failed)
                self.job_queue.job_queued.connect(self._on_job_queued)
            
            # Workflow Engine integrations
            if self.workflow_engine:
                self.workflow_engine.workflow_completed.connect(self._on_workflow_completed)
                self.workflow_engine.workflow_started.connect(self._on_workflow_started)
                self.workflow_engine.step_completed.connect(self._on_workflow_step_completed)
            
            # Process Automation integrations
            if self.process_automation:
                self.process_automation.rule_triggered.connect(self._on_automation_rule_triggered)
                self.process_automation.action_executed.connect(self._on_automation_action_executed)
            
            self._logger.info("Task management integrations setup complete")
            
        except Exception as e:
            self._logger.error(f"Error setting up integrations: {e}")
    
    def _cleanup_integrations(self) -> None:
        """Cleanup integrations."""
        try:
            # Disconnect signals
            if self.task_scheduler:
                self.task_scheduler.task_executed.disconnect(self._on_task_executed)
                self.task_scheduler.task_failed.disconnect(self._on_task_failed)
                self.task_scheduler.task_scheduled.disconnect(self._on_task_scheduled)
            
            if self.job_queue:
                self.job_queue.job_completed.disconnect(self._on_job_completed)
                self.job_queue.job_failed.disconnect(self._on_job_failed)
                self.job_queue.job_queued.disconnect(self._on_job_queued)
            
            if self.workflow_engine:
                self.workflow_engine.workflow_completed.disconnect(self._on_workflow_completed)
                self.workflow_engine.workflow_started.disconnect(self._on_workflow_started)
                self.workflow_engine.step_completed.disconnect(self._on_workflow_step_completed)
            
            if self.process_automation:
                self.process_automation.rule_triggered.disconnect(self._on_automation_rule_triggered)
                self.process_automation.action_executed.disconnect(self._on_automation_action_executed)
            
            self._logger.info("Task management integrations cleaned up")
            
        except Exception as e:
            self._logger.error(f"Error cleaning up integrations: {e}")
    
    # Event handlers
    def _on_task_scheduled(self, task_id: str) -> None:
        """Handle task scheduled event."""
        try:
            self.total_integrations += 1
            
            # Persist task if enabled
            if self.auto_persist_tasks and self.task_persistence and self.task_scheduler:
                task = self.task_scheduler.get_task(task_id)
                if task:
                    if self.task_persistence.save_task(task):
                        self.successful_integrations += 1
                    else:
                        self.failed_integrations += 1
            
            self._logger.debug(f"Task scheduled: {task_id}")
            
        except Exception as e:
            self._logger.error(f"Error handling task scheduled event: {e}")
            self.failed_integrations += 1
    
    def _on_task_executed(self, task_id: str, execution_data: Dict[str, Any]) -> None:
        """Handle task executed event."""
        try:
            self.total_integrations += 1
            
            # Persist execution if enabled
            if self.auto_persist_executions and self.task_persistence:
                # Convert execution data to TaskExecution object
                from models.task import TaskExecution, ExecutionStatus
                
                execution = TaskExecution(
                    id=execution_data.get('id', ''),
                    task_id=task_id,
                    status=ExecutionStatus(execution_data.get('status', 'completed')),
                    started_at=datetime.fromisoformat(execution_data.get('started_at', '')) if execution_data.get('started_at') else None,
                    completed_at=datetime.fromisoformat(execution_data.get('completed_at', '')) if execution_data.get('completed_at') else None,
                    result=execution_data.get('result'),
                    output=execution_data.get('output'),
                    logs=execution_data.get('logs', [])
                )
                
                if self.task_persistence.save_task_execution(execution):
                    self.successful_integrations += 1
                else:
                    self.failed_integrations += 1
            
            # Send notification if enabled
            if self.send_notifications_on_completion and self.notification_service:
                self._send_completion_notification(task_id, execution_data, success=True)
            
            self._logger.debug(f"Task executed: {task_id}")
            
        except Exception as e:
            self._logger.error(f"Error handling task executed event: {e}")
            self.failed_integrations += 1
    
    def _on_task_failed(self, task_id: str, error_message: str) -> None:
        """Handle task failed event."""
        try:
            self.total_integrations += 1
            
            # Send alert if enabled
            if self.send_alerts_on_failure and self.alert_service:
                self._send_failure_alert(task_id, error_message, "task")
            
            self._logger.debug(f"Task failed: {task_id} - {error_message}")
            self.successful_integrations += 1
            
        except Exception as e:
            self._logger.error(f"Error handling task failed event: {e}")
            self.failed_integrations += 1
    
    def _on_job_queued(self, job_id: str) -> None:
        """Handle job queued event."""
        self._logger.debug(f"Job queued: {job_id}")
    
    def _on_job_completed(self, job_id: str, execution_data: Dict[str, Any]) -> None:
        """Handle job completed event."""
        try:
            # Send notification if enabled
            if self.send_notifications_on_completion and self.notification_service:
                self._send_completion_notification(job_id, execution_data, success=True, job_type="job")
            
            self._logger.debug(f"Job completed: {job_id}")
            
        except Exception as e:
            self._logger.error(f"Error handling job completed event: {e}")
    
    def _on_job_failed(self, job_id: str, error_message: str) -> None:
        """Handle job failed event."""
        try:
            # Send alert if enabled
            if self.send_alerts_on_failure and self.alert_service:
                self._send_failure_alert(job_id, error_message, "job")
            
            self._logger.debug(f"Job failed: {job_id} - {error_message}")
            
        except Exception as e:
            self._logger.error(f"Error handling job failed event: {e}")
    
    def _on_workflow_started(self, workflow_execution_id: str) -> None:
        """Handle workflow started event."""
        self._logger.debug(f"Workflow started: {workflow_execution_id}")
    
    def _on_workflow_completed(self, workflow_execution_id: str, success: bool) -> None:
        """Handle workflow completed event."""
        try:
            if success:
                # Send notification if enabled
                if self.send_notifications_on_completion and self.notification_service:
                    self._send_completion_notification(workflow_execution_id, {}, success=True, job_type="workflow")
            else:
                # Send alert if enabled
                if self.send_alerts_on_failure and self.alert_service:
                    self._send_failure_alert(workflow_execution_id, "Workflow execution failed", "workflow")
            
            self._logger.debug(f"Workflow completed: {workflow_execution_id} (success: {success})")
            
        except Exception as e:
            self._logger.error(f"Error handling workflow completed event: {e}")
    
    def _on_workflow_step_completed(self, workflow_execution_id: str, step_id: str, success: bool) -> None:
        """Handle workflow step completed event."""
        self._logger.debug(f"Workflow step completed: {workflow_execution_id}/{step_id} (success: {success})")
    
    def _on_automation_rule_triggered(self, rule_id: str, pid: int, action_type: str) -> None:
        """Handle automation rule triggered event."""
        self._logger.debug(f"Automation rule triggered: {rule_id} for PID {pid}")
    
    def _on_automation_action_executed(self, action_id: str, pid: int, success: bool) -> None:
        """Handle automation action executed event."""
        self._logger.debug(f"Automation action executed: {action_id} for PID {pid} (success: {success})")
    
    # Helper methods
    def _send_failure_alert(self, item_id: str, error_message: str, item_type: str) -> None:
        """Send failure alert."""
        try:
            if self.alert_service:
                alert_data = {
                    'title': f'{item_type.title()} Failure',
                    'message': f'{item_type.title()} {item_id} failed: {error_message}',
                    'severity': 'error',
                    'category': 'task_management',
                    'timestamp': datetime.now(timezone.utc).isoformat()
                }
                
                # Send alert (implementation depends on alert service interface)
                self._logger.warning(f"Alert: {alert_data['message']}")
                
        except Exception as e:
            self._logger.error(f"Error sending failure alert: {e}")
    
    def _send_completion_notification(self, item_id: str, execution_data: Dict[str, Any], 
                                    success: bool, job_type: str = "task") -> None:
        """Send completion notification."""
        try:
            if self.notification_service:
                notification_data = {
                    'title': f'{job_type.title()} Completed',
                    'message': f'{job_type.title()} {item_id} completed {"successfully" if success else "with errors"}',
                    'category': 'task_management',
                    'timestamp': datetime.now(timezone.utc).isoformat()
                }
                
                # Send notification (implementation depends on notification service interface)
                self._logger.info(f"Notification: {notification_data['message']}")
                
        except Exception as e:
            self._logger.error(f"Error sending completion notification: {e}")
    
    def update_data(self) -> None:
        """Override base service update to check service health."""
        super().update_data()
        
        # Check if services are still available
        if self.services_initialized:
            self._check_service_health()
    
    def _check_service_health(self) -> None:
        """Check health of integrated services."""
        try:
            from core.service_manager import get_service_manager
            service_manager = get_service_manager()
            
            # Check each service
            services_to_check = [
                ('task_scheduler', 'task_scheduler'),
                ('job_queue', 'job_queue'),
                ('workflow_engine', 'workflow_engine'),
                ('process_automation', 'process_automation'),
                ('task_persistence', 'task_persistence')
            ]
            
            for attr_name, service_name in services_to_check:
                current_service = getattr(self, attr_name)
                available_service = service_manager.get_service(service_name)
                
                if current_service != available_service:
                    self._logger.info(f"Service {service_name} reference updated")
                    setattr(self, attr_name, available_service)
                    
        except Exception as e:
            self._logger.error(f"Error checking service health: {e}")
