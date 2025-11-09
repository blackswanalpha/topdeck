"""Job queue service for background task execution with priority handling."""

import threading
import time
import queue
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from PyQt6.QtCore import pyqtSignal

from core.service_base import BaseService, ServicePriority
from models.task import (
    Task, TaskExecution, ExecutionStatus, TaskPriority, 
    TaskActionType, RetryPolicy
)
from core.logger import get_logger


class JobStatus(Enum):
    """Job status in the queue."""
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


@dataclass
class QueuedJob:
    """Job in the execution queue."""
    id: str
    task: Task
    execution: TaskExecution
    priority: TaskPriority
    queued_at: datetime
    attempts: int = 0
    max_attempts: int = 3
    retry_delay: int = 60  # seconds
    next_retry: Optional[datetime] = None
    status: JobStatus = JobStatus.QUEUED
    worker_id: Optional[str] = None
    
    def should_retry(self) -> bool:
        """Check if job should be retried."""
        return (self.status == JobStatus.FAILED and 
                self.attempts < self.max_attempts and
                self.next_retry and
                datetime.now(timezone.utc) >= self.next_retry)
    
    def schedule_retry(self, delay: int = None) -> None:
        """Schedule job for retry."""
        if delay is None:
            delay = self.retry_delay * (2 ** self.attempts)  # Exponential backoff
        
        self.next_retry = datetime.now(timezone.utc) + timedelta(seconds=delay)
        self.status = JobStatus.RETRYING


class JobWorker(threading.Thread):
    """Worker thread for executing jobs."""
    
    def __init__(self, worker_id: str, job_queue: 'JobQueueService'):
        """Initialize job worker.
        
        Args:
            worker_id: Unique worker identifier
            job_queue: Reference to job queue service
        """
        super().__init__(daemon=True)
        self.worker_id = worker_id
        self.job_queue = job_queue
        self._stop_event = threading.Event()
        self._logger = get_logger(f"job_worker.{worker_id}")
        
    def stop(self) -> None:
        """Stop the worker thread."""
        self._stop_event.set()
    
    def run(self) -> None:
        """Main worker loop."""
        self._logger.info(f"Job worker {self.worker_id} started")
        
        while not self._stop_event.is_set():
            try:
                # Get next job from queue
                job = self.job_queue._get_next_job()
                
                if job is None:
                    # No jobs available, wait a bit
                    if self._stop_event.wait(1):
                        break
                    continue
                
                # Execute the job
                self._execute_job(job)
                
            except Exception as e:
                self._logger.error(f"Worker {self.worker_id} error: {e}")
                time.sleep(5)  # Wait before continuing
        
        self._logger.info(f"Job worker {self.worker_id} stopped")
    
    def _execute_job(self, job: QueuedJob) -> None:
        """Execute a job.
        
        Args:
            job: Job to execute
        """
        try:
            job.status = JobStatus.RUNNING
            job.worker_id = self.worker_id
            job.execution.mark_started()
            job.attempts += 1
            
            self._logger.info(f"Executing job {job.id} (attempt {job.attempts})")
            
            # Get executor for task action type
            executor = self.job_queue.task_executors.get(job.task.action.action_type)
            if not executor:
                raise ValueError(f"No executor for action type: {job.task.action.action_type}")
            
            # Execute task
            result = executor(job.task, job.execution)
            
            # Mark as completed
            job.execution.mark_completed(result)
            job.status = JobStatus.COMPLETED
            
            self.job_queue.job_completed.emit(job.id, asdict(job.execution))
            self._logger.info(f"Job {job.id} completed successfully")
            
        except Exception as e:
            job.execution.mark_failed(str(e))
            
            # Check if should retry
            if job.attempts < job.max_attempts:
                job.schedule_retry()
                self.job_queue._requeue_job(job)
                self._logger.warning(f"Job {job.id} failed, scheduled for retry: {e}")
            else:
                job.status = JobStatus.FAILED
                self.job_queue.job_failed.emit(job.id, str(e))
                self._logger.error(f"Job {job.id} failed permanently: {e}")
        
        finally:
            # Clean up
            self.job_queue._complete_job(job)


class JobQueueService(BaseService):
    """Service for managing background job execution with priority queues."""
    
    # Signals
    job_queued = pyqtSignal(str)  # job_id
    job_started = pyqtSignal(str, str)  # job_id, worker_id
    job_completed = pyqtSignal(str, dict)  # job_id, execution_data
    job_failed = pyqtSignal(str, str)  # job_id, error_message
    queue_status_changed = pyqtSignal()
    
    def __init__(self, refresh_interval: float = 30.0):
        """Initialize job queue service.
        
        Args:
            refresh_interval: Status update interval in seconds
        """
        super().__init__(
            name="job_queue",
            priority=ServicePriority.NORMAL,
            update_interval=refresh_interval,
            auto_start=True
        )
        
        # Job queues by priority
        self.job_queues: Dict[TaskPriority, queue.PriorityQueue] = {
            TaskPriority.CRITICAL: queue.PriorityQueue(),
            TaskPriority.HIGH: queue.PriorityQueue(),
            TaskPriority.NORMAL: queue.PriorityQueue(),
            TaskPriority.LOW: queue.PriorityQueue()
        }
        
        # Job tracking
        self.active_jobs: Dict[str, QueuedJob] = {}
        self.completed_jobs: List[QueuedJob] = []
        self.failed_jobs: List[QueuedJob] = []
        self.retry_queue: List[QueuedJob] = []
        
        # Workers
        self.workers: List[JobWorker] = []
        self.max_workers = 4
        self.max_queue_size = 1000
        self.max_history_size = 500
        
        # Task executors (shared with scheduler)
        self.task_executors: Dict[TaskActionType, Callable] = {}
        self._setup_default_executors()
        
        # Statistics
        self.total_jobs = 0
        self.completed_count = 0
        self.failed_count = 0
        
        # Thread safety
        self._lock = threading.RLock()
        
        self._logger.info("JobQueueService initialized")
    
    def collect_data(self) -> Dict[str, Any]:
        """Collect job queue data for base service."""
        return self.get_data()
    
    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        """Validate job queue configuration.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            True if configuration is valid
        """
        # Validate max_workers
        if 'max_workers' in config:
            if not isinstance(config['max_workers'], int) or config['max_workers'] < 1:
                return False
        
        # Validate max_queue_size
        if 'max_queue_size' in config:
            if not isinstance(config['max_queue_size'], int) or config['max_queue_size'] < 1:
                return False
        
        return True
    
    def get_data(self) -> Dict[str, Any]:
        """Get current job queue data.
        
        Returns:
            Dictionary containing queue status and statistics
        """
        with self._lock:
            # Count queued jobs by priority
            queued_counts = {}
            total_queued = 0
            
            for priority, job_queue in self.job_queues.items():
                count = job_queue.qsize()
                queued_counts[priority.name] = count
                total_queued += count
            
            # Get active job info
            active_job_info = []
            for job in self.active_jobs.values():
                active_job_info.append({
                    'job_id': job.id,
                    'task_name': job.task.name,
                    'priority': job.priority.name,
                    'worker_id': job.worker_id,
                    'started_at': job.execution.started_at.isoformat() if job.execution.started_at else None,
                    'progress': job.execution.progress
                })
            
            # Get recent completed jobs
            recent_completed = []
            for job in self.completed_jobs[-10:]:
                recent_completed.append({
                    'job_id': job.id,
                    'task_name': job.task.name,
                    'completed_at': job.execution.completed_at.isoformat() if job.execution.completed_at else None,
                    'duration': job.execution.duration,
                    'attempts': job.attempts
                })
            
            # Get recent failed jobs
            recent_failed = []
            for job in self.failed_jobs[-10:]:
                recent_failed.append({
                    'job_id': job.id,
                    'task_name': job.task.name,
                    'failed_at': job.execution.completed_at.isoformat() if job.execution.completed_at else None,
                    'error': job.execution.error,
                    'attempts': job.attempts
                })
            
            return {
                'queue_status': {
                    'total_queued': total_queued,
                    'queued_by_priority': queued_counts,
                    'active_jobs': len(self.active_jobs),
                    'retry_queue': len(self.retry_queue),
                    'active_workers': len([w for w in self.workers if w.is_alive()])
                },
                'active_jobs': active_job_info,
                'recent_completed': recent_completed,
                'recent_failed': recent_failed,
                'statistics': {
                    'total_jobs': self.total_jobs,
                    'completed_count': self.completed_count,
                    'failed_count': self.failed_count,
                    'success_rate': (self.completed_count / max(self.total_jobs, 1)) * 100
                },
                'last_updated': datetime.now(timezone.utc).isoformat()
            }

    def start(self) -> bool:
        """Start the job queue service."""
        if not super().start():
            return False

        # Start worker threads
        for i in range(self.max_workers):
            worker = JobWorker(f"worker-{i}", self)
            worker.start()
            self.workers.append(worker)

        self._logger.info(f"Job queue started with {self.max_workers} workers")
        return True

    def stop(self) -> bool:
        """Stop the job queue service."""
        # Stop all workers
        for worker in self.workers:
            worker.stop()

        # Wait for workers to finish
        for worker in self.workers:
            worker.join(timeout=5)

        self.workers.clear()

        # Cancel active jobs
        with self._lock:
            for job in self.active_jobs.values():
                job.execution.mark_cancelled()
                job.status = JobStatus.CANCELLED
            self.active_jobs.clear()

        return super().stop()

    def queue_job(self, task: Task, priority: TaskPriority = None) -> Optional[str]:
        """Queue a job for execution.

        Args:
            task: Task to execute
            priority: Job priority (uses task priority if None)

        Returns:
            Job ID if queued successfully, None otherwise
        """
        if priority is None:
            priority = task.priority

        try:
            with self._lock:
                # Check queue size limit
                total_queued = sum(q.qsize() for q in self.job_queues.values())
                if total_queued >= self.max_queue_size:
                    self._logger.warning("Job queue is full, rejecting job")
                    return None

                # Create job
                execution = TaskExecution(task_id=task.id)
                job = QueuedJob(
                    id=execution.id,
                    task=task,
                    execution=execution,
                    priority=priority,
                    queued_at=datetime.now(timezone.utc),
                    max_attempts=task.retry_policy.max_attempts,
                    retry_delay=task.retry_policy.initial_delay
                )

                # Add to appropriate priority queue
                priority_value = priority.value
                self.job_queues[priority].put((priority_value, job.queued_at.timestamp(), job))

                self.total_jobs += 1
                self.job_queued.emit(job.id)
                self.queue_status_changed.emit()

                self._logger.info(f"Queued job {job.id} with priority {priority.name}")
                return job.id

        except Exception as e:
            self._logger.error(f"Failed to queue job: {e}")
            return None

    def cancel_job(self, job_id: str) -> bool:
        """Cancel a queued or active job.

        Args:
            job_id: Job ID to cancel

        Returns:
            True if cancelled successfully, False otherwise
        """
        with self._lock:
            # Check if job is active
            if job_id in self.active_jobs:
                job = self.active_jobs[job_id]
                job.execution.mark_cancelled()
                job.status = JobStatus.CANCELLED
                del self.active_jobs[job_id]
                self._logger.info(f"Cancelled active job: {job_id}")
                return True

            # Check queues for the job (this is expensive but necessary)
            for priority_queue in self.job_queues.values():
                temp_jobs = []
                found = False

                # Extract all jobs from queue
                while not priority_queue.empty():
                    try:
                        priority_val, timestamp, job = priority_queue.get_nowait()
                        if job.id == job_id:
                            job.execution.mark_cancelled()
                            job.status = JobStatus.CANCELLED
                            found = True
                            self._logger.info(f"Cancelled queued job: {job_id}")
                        else:
                            temp_jobs.append((priority_val, timestamp, job))
                    except queue.Empty:
                        break

                # Put back remaining jobs
                for item in temp_jobs:
                    priority_queue.put(item)

                if found:
                    self.queue_status_changed.emit()
                    return True

            return False

    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific job.

        Args:
            job_id: Job ID

        Returns:
            Job status dictionary or None if not found
        """
        with self._lock:
            # Check active jobs
            if job_id in self.active_jobs:
                job = self.active_jobs[job_id]
                return {
                    'job_id': job.id,
                    'status': job.status.value,
                    'task_name': job.task.name,
                    'priority': job.priority.name,
                    'worker_id': job.worker_id,
                    'attempts': job.attempts,
                    'queued_at': job.queued_at.isoformat(),
                    'started_at': job.execution.started_at.isoformat() if job.execution.started_at else None,
                    'progress': job.execution.progress,
                    'error': job.execution.error
                }

            # Check completed jobs
            for job in self.completed_jobs:
                if job.id == job_id:
                    return {
                        'job_id': job.id,
                        'status': job.status.value,
                        'task_name': job.task.name,
                        'priority': job.priority.name,
                        'attempts': job.attempts,
                        'queued_at': job.queued_at.isoformat(),
                        'completed_at': job.execution.completed_at.isoformat() if job.execution.completed_at else None,
                        'duration': job.execution.duration,
                        'result': job.execution.result
                    }

            # Check failed jobs
            for job in self.failed_jobs:
                if job.id == job_id:
                    return {
                        'job_id': job.id,
                        'status': job.status.value,
                        'task_name': job.task.name,
                        'priority': job.priority.name,
                        'attempts': job.attempts,
                        'queued_at': job.queued_at.isoformat(),
                        'failed_at': job.execution.completed_at.isoformat() if job.execution.completed_at else None,
                        'error': job.execution.error
                    }

            return None

    def _get_next_job(self) -> Optional[QueuedJob]:
        """Get next job from priority queues.

        Returns:
            Next job to execute or None if no jobs available
        """
        with self._lock:
            # Check retry queue first
            self._process_retry_queue()

            # Check priority queues in order
            for priority in [TaskPriority.CRITICAL, TaskPriority.HIGH, TaskPriority.NORMAL, TaskPriority.LOW]:
                job_queue = self.job_queues[priority]

                if not job_queue.empty():
                    try:
                        priority_val, timestamp, job = job_queue.get_nowait()
                        self.active_jobs[job.id] = job
                        self.job_started.emit(job.id, "")  # Worker ID will be set later
                        return job
                    except queue.Empty:
                        continue

            return None

    def _process_retry_queue(self) -> None:
        """Process jobs in retry queue."""
        now = datetime.now(timezone.utc)
        ready_jobs = []

        # Find jobs ready for retry
        for job in self.retry_queue[:]:
            if job.next_retry and now >= job.next_retry:
                ready_jobs.append(job)
                self.retry_queue.remove(job)

        # Re-queue ready jobs
        for job in ready_jobs:
            job.status = JobStatus.QUEUED
            job.next_retry = None
            priority_value = job.priority.value
            self.job_queues[job.priority].put((priority_value, job.queued_at.timestamp(), job))

    def _requeue_job(self, job: QueuedJob) -> None:
        """Re-queue a job for retry.

        Args:
            job: Job to re-queue
        """
        with self._lock:
            if job.id in self.active_jobs:
                del self.active_jobs[job.id]

            self.retry_queue.append(job)

    def _complete_job(self, job: QueuedJob) -> None:
        """Complete a job and move to appropriate history.

        Args:
            job: Completed job
        """
        with self._lock:
            # Remove from active jobs
            if job.id in self.active_jobs:
                del self.active_jobs[job.id]

            # Add to appropriate history
            if job.status == JobStatus.COMPLETED:
                self.completed_jobs.append(job)
                self.completed_count += 1

                # Limit history size
                if len(self.completed_jobs) > self.max_history_size:
                    self.completed_jobs = self.completed_jobs[-self.max_history_size:]

            elif job.status == JobStatus.FAILED:
                self.failed_jobs.append(job)
                self.failed_count += 1

                # Limit history size
                if len(self.failed_jobs) > self.max_history_size:
                    self.failed_jobs = self.failed_jobs[-self.max_history_size:]

            self.queue_status_changed.emit()

    def _setup_default_executors(self) -> None:
        """Setup default task executors."""
        self.task_executors[TaskActionType.COMMAND] = self._execute_command
        self.task_executors[TaskActionType.PYTHON] = self._execute_python
        self.task_executors[TaskActionType.INTERNAL] = self._execute_internal

    def _execute_command(self, task: Task, execution: TaskExecution) -> Dict[str, Any]:
        """Execute shell command task.

        SECURITY NOTE: Commands are executed with shell=True to support shell features
        (pipes, redirects, environment variables, etc.). Commands should only come from
        trusted sources (task definitions, not untrusted user input at runtime).
        Ensure proper validation of task commands before adding them to the queue.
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
        """Execute Python code task."""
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
                "execution": execution,
                "task": task,
                **task.action.parameters
            }

            # Execute Python code
            exec(task.action.command, safe_globals)

            execution.add_log("Python code executed successfully")
            return {"status": "completed"}

        except Exception as e:
            execution.add_log(f"Python execution failed: {e}", "ERROR")
            raise

    def _execute_internal(self, task: Task, execution: TaskExecution) -> Dict[str, Any]:
        """Execute internal function task."""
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
