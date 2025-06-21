"""Task management data models."""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
from enum import Enum
import uuid


class TaskType(Enum):
    """Task execution types."""
    SCHEDULED = "scheduled"      # Recurring scheduled task
    IMMEDIATE = "immediate"      # One-time immediate execution
    WORKFLOW = "workflow"        # Multi-step workflow
    CONDITIONAL = "conditional"  # Conditional execution


class TaskPriority(Enum):
    """Task priority levels."""
    CRITICAL = 0
    HIGH = 1
    NORMAL = 2
    LOW = 3


class ExecutionStatus(Enum):
    """Task execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"
    RETRYING = "retrying"


class TaskActionType(Enum):
    """Types of task actions."""
    COMMAND = "command"          # Shell command
    PYTHON = "python"           # Python code
    INTERNAL = "internal"       # Internal function call
    WORKFLOW = "workflow"       # Workflow execution
    PROCESS_ACTION = "process"  # Process management action


@dataclass
class RetryPolicy:
    """Task retry configuration."""
    max_attempts: int = 3
    initial_delay: int = 60  # seconds
    max_delay: int = 3600   # seconds
    backoff_multiplier: float = 2.0
    retry_on_timeout: bool = True
    retry_on_error: bool = True


@dataclass
class ExecutionMetrics:
    """Task execution performance metrics."""
    cpu_time: float = 0.0
    memory_peak: int = 0
    disk_io: int = 0
    network_io: int = 0
    execution_time: float = 0.0


@dataclass
class Schedule:
    """Task scheduling configuration."""
    cron_expression: str
    timezone: str = "UTC"
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    max_runs: Optional[int] = None
    run_count: int = 0
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    enabled: bool = True


@dataclass
class TaskAction:
    """Task action definition."""
    action_type: TaskActionType
    command: str = ""
    parameters: Dict[str, Any] = field(default_factory=dict)
    timeout: Optional[int] = None
    working_directory: Optional[str] = None
    environment: Dict[str, str] = field(default_factory=dict)
    run_as_user: Optional[str] = None


@dataclass
class TaskDependency:
    """Task dependency definition."""
    task_id: str
    required: bool = True
    wait_for_completion: bool = True
    condition: Optional[str] = None  # Optional condition expression


@dataclass
class Task:
    """Core task definition."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    task_type: TaskType = TaskType.IMMEDIATE
    action: TaskAction = field(default_factory=lambda: TaskAction(TaskActionType.COMMAND))
    schedule: Optional[Schedule] = None
    dependencies: List[TaskDependency] = field(default_factory=list)
    priority: TaskPriority = TaskPriority.NORMAL
    retry_policy: RetryPolicy = field(default_factory=RetryPolicy)
    tags: List[str] = field(default_factory=list)
    category: str = "General"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str = "system"
    modified_at: Optional[datetime] = None
    modified_by: Optional[str] = None
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Post-initialization processing."""
        if not self.name:
            self.name = f"Task-{self.id[:8]}"


@dataclass
class TaskExecution:
    """Task execution record."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str = ""
    status: ExecutionStatus = ExecutionStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    scheduled_at: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None
    logs: List[str] = field(default_factory=list)
    metrics: ExecutionMetrics = field(default_factory=ExecutionMetrics)
    attempt_number: int = 1
    worker_id: Optional[str] = None
    progress: float = 0.0  # 0.0 to 1.0
    output: Optional[str] = None

    def add_log(self, message: str, level: str = "INFO") -> None:
        """Add a log entry."""
        timestamp = datetime.now(timezone.utc).isoformat()
        log_entry = f"[{timestamp}] {level}: {message}"
        self.logs.append(log_entry)

    def set_progress(self, progress: float) -> None:
        """Set execution progress (0.0 to 1.0)."""
        self.progress = max(0.0, min(1.0, progress))

    def mark_started(self) -> None:
        """Mark execution as started."""
        self.status = ExecutionStatus.RUNNING
        self.started_at = datetime.now(timezone.utc)
        self.add_log("Task execution started")

    def mark_completed(self, result: Optional[Dict[str, Any]] = None) -> None:
        """Mark execution as completed."""
        self.status = ExecutionStatus.COMPLETED
        self.completed_at = datetime.now(timezone.utc)
        self.progress = 1.0
        if result:
            self.result = result
        self.add_log("Task execution completed successfully")

    def mark_failed(self, error: str, error_details: Optional[Dict[str, Any]] = None) -> None:
        """Mark execution as failed."""
        self.status = ExecutionStatus.FAILED
        self.completed_at = datetime.now(timezone.utc)
        self.error = error
        if error_details:
            self.error_details = error_details
        self.add_log(f"Task execution failed: {error}", "ERROR")

    def mark_cancelled(self) -> None:
        """Mark execution as cancelled."""
        self.status = ExecutionStatus.CANCELLED
        self.completed_at = datetime.now(timezone.utc)
        self.add_log("Task execution cancelled", "WARN")

    def mark_timeout(self) -> None:
        """Mark execution as timed out."""
        self.status = ExecutionStatus.TIMEOUT
        self.completed_at = datetime.now(timezone.utc)
        self.add_log("Task execution timed out", "ERROR")

    @property
    def duration(self) -> Optional[float]:
        """Get execution duration in seconds."""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None

    @property
    def is_finished(self) -> bool:
        """Check if execution is finished."""
        return self.status in [
            ExecutionStatus.COMPLETED,
            ExecutionStatus.FAILED,
            ExecutionStatus.CANCELLED,
            ExecutionStatus.TIMEOUT
        ]


@dataclass
class WorkflowStep:
    """Workflow step definition."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    task: Task = field(default_factory=Task)
    condition: Optional[str] = None  # Condition expression
    on_success: Optional[str] = None  # Next step on success
    on_failure: Optional[str] = None  # Next step on failure
    parallel: bool = False
    timeout: Optional[int] = None
    retry_policy: Optional[RetryPolicy] = None


@dataclass
class Workflow:
    """Workflow definition."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    steps: List[WorkflowStep] = field(default_factory=list)
    variables: Dict[str, Any] = field(default_factory=dict)
    start_step: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str = "system"
    enabled: bool = True
    version: int = 1

    def get_step(self, step_id: str) -> Optional[WorkflowStep]:
        """Get workflow step by ID."""
        for step in self.steps:
            if step.id == step_id:
                return step
        return None

    def get_first_step(self) -> Optional[WorkflowStep]:
        """Get the first step to execute."""
        if self.start_step:
            return self.get_step(self.start_step)
        elif self.steps:
            return self.steps[0]
        return None


# Utility functions for task management
def create_cron_task(name: str, cron_expression: str, action: TaskAction, 
                    description: str = "", priority: TaskPriority = TaskPriority.NORMAL) -> Task:
    """Create a scheduled task with cron expression."""
    schedule = Schedule(cron_expression=cron_expression)
    return Task(
        name=name,
        description=description,
        task_type=TaskType.SCHEDULED,
        action=action,
        schedule=schedule,
        priority=priority
    )


def create_immediate_task(name: str, action: TaskAction, 
                         description: str = "", priority: TaskPriority = TaskPriority.NORMAL) -> Task:
    """Create an immediate execution task."""
    return Task(
        name=name,
        description=description,
        task_type=TaskType.IMMEDIATE,
        action=action,
        priority=priority
    )
