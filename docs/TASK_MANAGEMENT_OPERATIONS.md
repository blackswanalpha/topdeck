# Task Management Operations Guide

## Quick Start

### Running Tests

Execute the comprehensive test suite:

```bash
cd /path/to/TopDeck
python scripts/run_task_management_tests.py
```

### Service Status Check

Check if all task management services are running:

```python
from core.service_manager import get_service_manager

service_manager = get_service_manager()
services = ['task_scheduler', 'job_queue', 'workflow_engine', 'process_automation', 'task_persistence']

for service_name in services:
    service = service_manager.get_service(service_name)
    status = "Running" if service and service.is_running() else "Stopped"
    print(f"{service_name}: {status}")
```

## Daily Operations

### Monitoring Tasks

1. **Check Active Tasks**
   ```python
   task_scheduler = service_manager.get_service("task_scheduler")
   data = task_scheduler.get_data()
   print(f"Active executions: {len(data['active_executions'])}")
   print(f"Upcoming tasks: {len(data['upcoming_tasks'])}")
   ```

2. **Monitor Job Queue**
   ```python
   job_queue = service_manager.get_service("job_queue")
   data = job_queue.get_data()
   queue_status = data['queue_status']
   print(f"Queued jobs: {queue_status['total_queued']}")
   print(f"Active jobs: {queue_status['active_jobs']}")
   ```

3. **Check Workflow Status**
   ```python
   workflow_engine = service_manager.get_service("workflow_engine")
   data = workflow_engine.get_data()
   print(f"Active workflows: {len(data['active_workflows'])}")
   ```

### Common Tasks

#### Create a Backup Task

```python
from models.task import Task, TaskAction, TaskActionType, TaskType, Schedule

action = TaskAction(
    action_type=TaskActionType.COMMAND,
    command="rsync -av /important/data/ /backup/location/",
    timeout=3600
)

schedule = Schedule(cron_expression="0 2 * * *")  # Daily at 2 AM

task = Task(
    name="Daily Data Backup",
    task_type=TaskType.SCHEDULED,
    action=action,
    schedule=schedule
)

task_scheduler.schedule_task(task)
```

#### Create a System Monitoring Task

```python
action = TaskAction(
    action_type=TaskActionType.PYTHON,
    command="""
import psutil
import datetime

# Check system resources
cpu_percent = psutil.cpu_percent(interval=1)
memory = psutil.virtual_memory()
disk = psutil.disk_usage('/')

# Log results
execution.add_log(f"CPU: {cpu_percent}%")
execution.add_log(f"Memory: {memory.percent}%")
execution.add_log(f"Disk: {disk.percent}%")

# Alert if resources are high
if cpu_percent > 90 or memory.percent > 90 or disk.percent > 90:
    execution.add_log("HIGH RESOURCE USAGE DETECTED", "WARN")
"""
)

schedule = Schedule(cron_expression="*/5 * * * *")  # Every 5 minutes

task = Task(
    name="System Resource Monitor",
    task_type=TaskType.SCHEDULED,
    action=action,
    schedule=schedule
)

task_scheduler.schedule_task(task)
```

## Maintenance Operations

### Database Cleanup

```python
# Manual cleanup of old data
task_persistence = service_manager.get_service("task_persistence")
task_persistence.cleanup_old_data()

# Check database size
data = task_persistence.get_data()
db_status = data['database_status']
print(f"Total executions: {db_status['total_executions']}")
print(f"Total logs: {db_status['total_logs']}")
```

### Service Restart

```python
# Restart a specific service
service = service_manager.get_service("task_scheduler")
if service:
    service.stop()
    service.start()
    print("Task scheduler restarted")

# Restart all task management services
services = ['task_scheduler', 'job_queue', 'workflow_engine', 'process_automation']
for service_name in services:
    service = service_manager.get_service(service_name)
    if service and service.is_running():
        service.stop()
        service.start()
        print(f"{service_name} restarted")
```

### Configuration Updates

```python
# Update service configuration
task_scheduler = service_manager.get_service("task_scheduler")
task_scheduler.max_concurrent_tasks = 20
task_scheduler.default_timeout = 600

job_queue = service_manager.get_service("job_queue")
job_queue.max_workers = 8
job_queue.max_queue_size = 2000
```

## Troubleshooting

### Task Not Executing

1. **Check Task Status**
   ```python
   task = task_scheduler.get_task(task_id)
   print(f"Enabled: {task.enabled}")
   print(f"Schedule: {task.schedule.cron_expression if task.schedule else 'None'}")
   ```

2. **Validate Cron Expression**
   ```python
   from core.cron_parser import validate_cron_expression
   valid, error = validate_cron_expression("0 */6 * * *")
   print(f"Valid: {valid}, Error: {error}")
   ```

3. **Check Execution History**
   ```python
   executions = task_scheduler.get_task_executions(task_id)
   for exec in executions[-5:]:  # Last 5 executions
       print(f"Status: {exec.status}, Started: {exec.started_at}, Error: {exec.error}")
   ```

### High Memory Usage

1. **Check Active Executions**
   ```python
   active_executions = task_scheduler.get_active_executions()
   print(f"Active executions: {len(active_executions)}")
   
   for exec_id, execution in active_executions.items():
       print(f"Task: {execution.task_id}, Progress: {execution.progress}")
   ```

2. **Monitor Job Queue**
   ```python
   job_queue = service_manager.get_service("job_queue")
   data = job_queue.get_data()
   
   # Check for stuck jobs
   for job in data['active_jobs']:
       print(f"Job: {job['job_id']}, Progress: {job['progress']}")
   ```

### Service Not Starting

1. **Check Dependencies**
   ```python
   # Ensure database is accessible
   task_persistence = service_manager.get_service("task_persistence")
   if task_persistence:
       data = task_persistence.get_data()
       print(f"Database connected: {data['database_status']['connected']}")
   ```

2. **Check Logs**
   ```python
   import logging
   
   # Enable debug logging
   logging.getLogger('task_scheduler').setLevel(logging.DEBUG)
   logging.getLogger('job_queue').setLevel(logging.DEBUG)
   
   # Try starting service
   service = service_manager.get_service("task_scheduler")
   result = service.start()
   print(f"Start result: {result}")
   ```

## Performance Optimization

### Task Scheduling

1. **Optimize Cron Expressions**
   - Use specific times instead of frequent intervals
   - Avoid overlapping executions
   - Distribute tasks across different times

2. **Set Appropriate Timeouts**
   ```python
   # For long-running tasks
   action.timeout = 3600  # 1 hour
   
   # For quick tasks
   action.timeout = 60    # 1 minute
   ```

### Job Queue Tuning

1. **Adjust Worker Count**
   ```python
   job_queue.max_workers = 8  # Based on CPU cores
   ```

2. **Set Queue Limits**
   ```python
   job_queue.max_queue_size = 1000  # Prevent memory issues
   ```

### Database Optimization

1. **Regular Cleanup**
   ```python
   # Set shorter retention for high-volume environments
   task_persistence.retention_days = 30
   ```

2. **Limit Log Size**
   ```python
   task_persistence.max_logs_per_execution = 500
   ```

## Security Considerations

### Command Execution

1. **Validate Commands**
   - Avoid user input in commands
   - Use parameterized commands
   - Sanitize file paths

2. **Limit Permissions**
   - Run tasks with minimal privileges
   - Use specific user accounts
   - Restrict file access

### Process Automation

1. **Careful Rule Design**
   ```python
   # Use specific process patterns
   rule.process_pattern = "specific_app_name"
   
   # Set reasonable cooldowns
   rule.cooldown_seconds = 600  # 10 minutes
   
   # Limit executions
   rule.max_executions = 10
   ```

2. **Monitor Automation Events**
   ```python
   process_automation = service_manager.get_service("process_automation")
   events = process_automation.get_events(limit=50)
   
   for event in events:
       if not event.success:
           print(f"Failed automation: {event.message}")
   ```

## Backup and Recovery

### Export Tasks

```python
# Export all tasks
tasks = task_scheduler.get_data()
import json

with open('tasks_backup.json', 'w') as f:
    json.dump(tasks, f, indent=2, default=str)
```

### Database Backup

```bash
# Backup SQLite database
cp topdeck_tasks.db topdeck_tasks_backup_$(date +%Y%m%d).db
```

### Recovery Procedures

1. **Restore from Backup**
   ```bash
   # Stop services
   # Restore database
   cp topdeck_tasks_backup_20240101.db topdeck_tasks.db
   # Restart services
   ```

2. **Recreate Tasks**
   ```python
   # If database is lost, recreate critical tasks
   # Use backup JSON or manual recreation
   ```

## Monitoring and Alerting

### Key Metrics

1. **Task Success Rate**
   ```python
   data = task_scheduler.get_data()
   stats = data['statistics']
   success_rate = stats['success_rate']
   print(f"Task success rate: {success_rate:.1f}%")
   ```

2. **Queue Health**
   ```python
   data = job_queue.get_data()
   queue_status = data['queue_status']
   
   if queue_status['total_queued'] > 100:
       print("WARNING: High queue backlog")
   ```

3. **Automation Activity**
   ```python
   data = process_automation.get_data()
   stats = data['statistics']
   
   if stats['failed_actions'] > 10:
       print("WARNING: High automation failure rate")
   ```

### Health Checks

```python
def health_check():
    """Comprehensive health check for task management."""
    issues = []
    
    # Check services
    services = ['task_scheduler', 'job_queue', 'workflow_engine', 'process_automation']
    for service_name in services:
        service = service_manager.get_service(service_name)
        if not service or not service.is_running():
            issues.append(f"Service {service_name} not running")
    
    # Check database
    task_persistence = service_manager.get_service("task_persistence")
    if task_persistence:
        data = task_persistence.get_data()
        if not data['database_status']['connected']:
            issues.append("Database not connected")
    
    # Check queue backlog
    job_queue = service_manager.get_service("job_queue")
    if job_queue:
        data = job_queue.get_data()
        if data['queue_status']['total_queued'] > 500:
            issues.append("High queue backlog")
    
    return issues

# Run health check
issues = health_check()
if issues:
    print("Health check issues:")
    for issue in issues:
        print(f"- {issue}")
else:
    print("All systems healthy")
```
