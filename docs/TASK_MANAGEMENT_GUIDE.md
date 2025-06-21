# TopDeck Task Management System

## Overview

The TopDeck Task Management System provides comprehensive task scheduling, job queue management, workflow automation, and process monitoring capabilities. This system extends TopDeck's existing monitoring capabilities with powerful automation and task orchestration features.

## Architecture

### Core Components

1. **Task Scheduler Service** - Handles scheduled tasks with cron-like scheduling
2. **Job Queue Service** - Background job processing with priority handling
3. **Workflow Engine Service** - Complex task orchestration and conditional execution
4. **Process Automation Service** - Advanced process lifecycle management
5. **Task Persistence Service** - Database persistence for tasks and execution history
6. **Task Management Integration** - Coordinates all components with existing services

### Data Models

- **Task** - Core task definition with action, schedule, and configuration
- **TaskExecution** - Execution record with status, results, and metrics
- **Workflow** - Multi-step task orchestration with conditional logic
- **ProcessRule** - Process monitoring and automation rules
- **ProcessCondition** - Conditions for triggering automated actions

## Getting Started

### Installation

The task management system is integrated into TopDeck and requires no additional installation. All components are automatically initialized when TopDeck starts.

### Basic Usage

#### Creating a Simple Task

```python
from models.task import Task, TaskAction, TaskActionType

# Create a command task
action = TaskAction(
    action_type=TaskActionType.COMMAND,
    command="echo 'Hello, World!'"
)

task = Task(
    name="Hello World Task",
    action=action
)

# Schedule the task
task_scheduler.schedule_task(task)
```

#### Creating a Scheduled Task

```python
from models.task import Task, TaskAction, TaskActionType, TaskType, Schedule

# Create a scheduled task
action = TaskAction(
    action_type=TaskActionType.COMMAND,
    command="python /path/to/backup_script.py"
)

schedule = Schedule(cron_expression="0 2 * * *")  # Daily at 2 AM

task = Task(
    name="Daily Backup",
    task_type=TaskType.SCHEDULED,
    action=action,
    schedule=schedule
)

task_scheduler.schedule_task(task)
```

#### Creating a Python Task

```python
from models.task import Task, TaskAction, TaskActionType

# Create a Python code task
python_code = """
import datetime
print(f"Current time: {datetime.datetime.now()}")
execution.set_progress(0.5)
print("Task completed successfully")
"""

action = TaskAction(
    action_type=TaskActionType.PYTHON,
    command=python_code
)

task = Task(
    name="Python Time Task",
    action=action
)

task_scheduler.schedule_task(task)
```

## Task Types

### 1. Command Tasks

Execute shell commands with full environment control.

```python
action = TaskAction(
    action_type=TaskActionType.COMMAND,
    command="rsync -av /source/ /destination/",
    working_directory="/home/user",
    environment={"BACKUP_MODE": "full"},
    timeout=3600  # 1 hour timeout
)
```

### 2. Python Tasks

Execute Python code in a controlled environment.

```python
action = TaskAction(
    action_type=TaskActionType.PYTHON,
    command="""
# Access task and execution objects
print(f"Task ID: {task.id}")
print(f"Execution ID: {execution.id}")

# Update progress
execution.set_progress(0.25)

# Add custom logs
execution.add_log("Processing data...", "INFO")

# Access parameters
config = task.action.parameters.get('config', {})
""",
    parameters={"config": {"mode": "production"}}
)
```

### 3. Internal Tasks

Execute internal TopDeck functions.

```python
action = TaskAction(
    action_type=TaskActionType.INTERNAL,
    command="refresh_all_views",
    parameters={}
)
```

## Scheduling

### Cron Expressions

The task scheduler supports standard cron expressions with 5 fields:

```
* * * * *
│ │ │ │ │
│ │ │ │ └─── Day of week (0-6, Sunday=0)
│ │ │ └───── Month (1-12)
│ │ └─────── Day of month (1-31)
│ └───────── Hour (0-23)
└─────────── Minute (0-59)
```

#### Common Examples

- `* * * * *` - Every minute
- `0 * * * *` - Every hour
- `0 0 * * *` - Daily at midnight
- `0 0 * * 0` - Weekly on Sunday at midnight
- `0 2 1 * *` - Monthly on the 1st at 2 AM
- `*/15 * * * *` - Every 15 minutes
- `0 9-17 * * 1-5` - Every hour from 9 AM to 5 PM, Monday to Friday

### Schedule Configuration

```python
schedule = Schedule(
    cron_expression="0 */6 * * *",  # Every 6 hours
    timezone="America/New_York",
    start_date=datetime(2024, 1, 1),
    end_date=datetime(2024, 12, 31),
    max_runs=100
)
```

## Job Queue System

### Priority Levels

- **CRITICAL** - Highest priority, executed immediately
- **HIGH** - High priority, executed before normal tasks
- **NORMAL** - Standard priority (default)
- **LOW** - Lowest priority, executed when no other tasks

### Queuing Jobs

```python
# Queue a job with specific priority
job_id = job_queue.queue_job(task, TaskPriority.HIGH)

# Check job status
status = job_queue.get_job_status(job_id)
print(f"Job status: {status['status']}")

# Cancel a job
job_queue.cancel_job(job_id)
```

### Retry Configuration

```python
from models.task import RetryPolicy

retry_policy = RetryPolicy(
    max_attempts=3,
    initial_delay=60,  # 1 minute
    max_delay=3600,    # 1 hour
    backoff_multiplier=2.0,  # Exponential backoff
    retry_on_timeout=True,
    retry_on_error=True
)

task = Task(
    name="Retry Task",
    action=action,
    retry_policy=retry_policy
)
```

## Workflow Engine

### Creating Workflows

```python
from models.task import Workflow, WorkflowStep

# Create workflow steps
step1 = WorkflowStep(
    name="Data Preparation",
    task=prep_task,
    on_success="step2",
    on_failure="cleanup"
)

step2 = WorkflowStep(
    name="Data Processing",
    task=process_task,
    condition="variables['data_ready'] == True",
    on_success="step3",
    on_failure="cleanup"
)

step3 = WorkflowStep(
    name="Data Export",
    task=export_task,
    on_success=None,  # End workflow
    on_failure="cleanup"
)

cleanup = WorkflowStep(
    name="Cleanup",
    task=cleanup_task
)

# Create workflow
workflow = Workflow(
    name="Data Processing Pipeline",
    description="Complete data processing workflow",
    steps=[step1, step2, step3, cleanup],
    variables={"data_ready": False},
    start_step="step1"
)

# Execute workflow
execution_id = workflow_engine.execute_workflow(
    workflow.id,
    variables={"input_file": "/data/input.csv"}
)
```

### Conditional Execution

Workflow steps can include conditions for dynamic execution:

```python
step = WorkflowStep(
    name="Conditional Step",
    task=conditional_task,
    condition="variables['environment'] == 'production' and variables['data_size'] > 1000"
)
```

## Process Automation

### Creating Automation Rules

```python
from models.process_automation import (
    ProcessRule, ProcessCondition, ProcessAction,
    ProcessConditionType, ProcessActionType, ComparisonOperator
)

# Create condition for high CPU usage
cpu_condition = ProcessCondition(
    condition_type=ProcessConditionType.CPU_USAGE,
    operator=ComparisonOperator.GREATER_THAN,
    threshold=90.0,
    duration_seconds=300  # 5 minutes
)

# Create action to kill process
kill_action = ProcessAction(
    action_type=ProcessActionType.KILL
)

# Create rule
rule = ProcessRule(
    name="High CPU Killer",
    description="Kill processes using >90% CPU for 5+ minutes",
    process_pattern="python*",
    conditions=[cpu_condition],
    actions=[kill_action],
    cooldown_seconds=600  # 10 minutes between executions
)

# Add rule to automation service
process_automation.add_rule(rule)
```

### Available Conditions

- **CPU_USAGE** - Process CPU percentage
- **MEMORY_USAGE** - Process memory percentage
- **RUNTIME** - Process runtime in hours
- **STATUS** - Process status string
- **THREAD_COUNT** - Number of threads
- **FILE_DESCRIPTOR_COUNT** - Number of open file descriptors
- **CHILD_COUNT** - Number of child processes
- **CUSTOM** - Custom Python expression

### Available Actions

- **KILL** - Terminate process
- **SUSPEND** - Suspend process execution
- **RESUME** - Resume suspended process
- **RESTART** - Kill and restart process
- **CHANGE_PRIORITY** - Change process priority
- **SEND_SIGNAL** - Send custom signal
- **LOG_EVENT** - Log event message
- **ALERT** - Send alert notification
- **CUSTOM** - Execute custom Python code

## Data Persistence

### Database Schema

The task management system uses SQLite for data persistence with the following main tables:

- **tasks** - Task definitions and configuration
- **task_executions** - Execution records and results
- **task_execution_logs** - Detailed execution logs
- **workflows** - Workflow definitions
- **workflow_executions** - Workflow execution records
- **process_automation_rules** - Automation rules
- **process_automation_events** - Automation events
- **task_metrics** - Performance metrics and analytics

### Data Retention

Configure data retention policies:

```python
# Set retention period (default: 90 days)
task_persistence.retention_days = 30

# Set maximum logs per execution (default: 1000)
task_persistence.max_logs_per_execution = 500

# Enable/disable metrics aggregation
task_persistence.metrics_aggregation_enabled = True
```

## User Interface

### Task Management View

Access the task management interface through TopDeck's main navigation:

1. **Task Scheduler Tab** - Create, edit, and monitor scheduled tasks
2. **Job Queue Tab** - Monitor active and completed jobs
3. **Workflows Tab** - Design and execute complex workflows

### Creating Tasks via UI

1. Click "Add Task" in the Task Scheduler tab
2. Fill in task details:
   - Name and description
   - Task type (Immediate/Scheduled/Workflow)
   - Priority level
   - Action type and command/code
   - Schedule (for scheduled tasks)
3. Click "OK" to create the task

### Monitoring Execution

- View active executions in real-time
- Monitor progress bars for running tasks
- Check execution logs and results
- Review performance metrics and statistics

## API Reference

### Task Scheduler Service

```python
# Schedule a task
task_scheduler.schedule_task(task) -> bool

# Unschedule a task
task_scheduler.unschedule_task(task_id) -> bool

# Execute task immediately
task_scheduler.execute_task_now(task_id) -> TaskExecution

# Get task by ID
task_scheduler.get_task(task_id) -> Task

# Get task executions
task_scheduler.get_task_executions(task_id) -> List[TaskExecution]

# Cancel execution
task_scheduler.cancel_execution(execution_id) -> bool
```

### Job Queue Service

```python
# Queue a job
job_queue.queue_job(task, priority) -> str

# Cancel a job
job_queue.cancel_job(job_id) -> bool

# Get job status
job_queue.get_job_status(job_id) -> Dict[str, Any]
```

### Workflow Engine Service

```python
# Add workflow
workflow_engine.add_workflow(workflow) -> bool

# Execute workflow
workflow_engine.execute_workflow(workflow_id, variables) -> str

# Cancel workflow
workflow_engine.cancel_workflow(execution_id) -> bool

# Get workflow execution
workflow_engine.get_workflow_execution(execution_id) -> WorkflowExecution
```

## Best Practices

### Task Design

1. **Keep tasks atomic** - Each task should perform a single, well-defined operation
2. **Use appropriate timeouts** - Set realistic timeouts to prevent hanging tasks
3. **Handle errors gracefully** - Include proper error handling in task code
4. **Use meaningful names** - Give tasks descriptive names for easy identification
5. **Set appropriate priorities** - Use priority levels to ensure critical tasks run first

### Scheduling

1. **Avoid overlapping executions** - Ensure tasks complete before the next scheduled run
2. **Use appropriate intervals** - Don't schedule tasks more frequently than necessary
3. **Consider system load** - Schedule resource-intensive tasks during off-peak hours
4. **Test schedules** - Verify cron expressions work as expected

### Monitoring

1. **Monitor execution logs** - Regularly check task execution logs for issues
2. **Set up alerts** - Configure alerts for task failures and performance issues
3. **Review metrics** - Analyze task performance metrics to optimize execution
4. **Clean up old data** - Configure appropriate data retention policies

### Security

1. **Limit command execution** - Be cautious with shell command tasks
2. **Validate inputs** - Sanitize task parameters and user inputs
3. **Use least privilege** - Run tasks with minimal required permissions
4. **Audit task changes** - Monitor task creation and modification

## Troubleshooting

### Common Issues

#### Task Not Executing

1. Check if task is enabled
2. Verify cron expression syntax
3. Check service status
4. Review execution logs

#### High Memory Usage

1. Monitor task execution metrics
2. Check for memory leaks in task code
3. Adjust worker thread counts
4. Implement data cleanup

#### Performance Issues

1. Review task execution times
2. Optimize task code
3. Adjust scheduling intervals
4. Monitor system resources

### Debugging

Enable debug logging for detailed troubleshooting:

```python
import logging
logging.getLogger('task_scheduler').setLevel(logging.DEBUG)
logging.getLogger('job_queue').setLevel(logging.DEBUG)
logging.getLogger('workflow_engine').setLevel(logging.DEBUG)
```

## Configuration

### Service Configuration

Configure task management services through TopDeck's configuration system:

```json
{
  "task_management": {
    "scheduler": {
      "enabled": true,
      "max_concurrent_tasks": 10,
      "default_timeout": 300,
      "cleanup_interval": 3600
    },
    "job_queue": {
      "enabled": true,
      "max_queue_size": 1000,
      "worker_threads": 4,
      "retry_attempts": 3
    },
    "workflow": {
      "enabled": true,
      "max_workflow_depth": 10,
      "execution_timeout": 1800
    },
    "persistence": {
      "retention_days": 90,
      "max_log_size": 1048576,
      "cleanup_interval": 86400
    }
  }
}
```

## Support

For additional support and documentation:

1. Check TopDeck logs for error messages
2. Review task execution history
3. Monitor system resource usage
4. Consult TopDeck documentation
5. Contact support team for assistance
