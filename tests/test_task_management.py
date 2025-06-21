"""Comprehensive tests for task management components."""

import unittest
import tempfile
import os
from datetime import datetime, timezone, timedelta
from unittest.mock import Mock, patch, MagicMock

# Import task management components
from models.task import (
    Task, TaskExecution, TaskType, TaskPriority, TaskActionType,
    TaskAction, Schedule, RetryPolicy, ExecutionStatus
)
from models.process_automation import (
    ProcessRule, ProcessCondition, ProcessAction, ProcessConditionType,
    ProcessActionType, ComparisonOperator
)
from core.cron_parser import CronExpression, parse_cron_expression, validate_cron_expression
from services.task_scheduler_service import TaskSchedulerService
from services.job_queue_service import JobQueueService
from services.workflow_engine_service import WorkflowEngineService
from services.process_automation_service import ProcessAutomationService
from services.task_persistence_service import TaskPersistenceService


class TestTaskModels(unittest.TestCase):
    """Test task data models."""
    
    def test_task_creation(self):
        """Test task creation with default values."""
        action = TaskAction(TaskActionType.COMMAND, command="echo 'test'")
        task = Task(name="Test Task", action=action)
        
        self.assertEqual(task.name, "Test Task")
        self.assertEqual(task.task_type, TaskType.IMMEDIATE)
        self.assertEqual(task.priority, TaskPriority.NORMAL)
        self.assertTrue(task.enabled)
        self.assertIsNotNone(task.id)
        self.assertIsNotNone(task.created_at)
    
    def test_task_with_schedule(self):
        """Test task with cron schedule."""
        action = TaskAction(TaskActionType.COMMAND, command="echo 'scheduled'")
        schedule = Schedule(cron_expression="0 */6 * * *")
        task = Task(
            name="Scheduled Task",
            task_type=TaskType.SCHEDULED,
            action=action,
            schedule=schedule
        )
        
        self.assertEqual(task.task_type, TaskType.SCHEDULED)
        self.assertIsNotNone(task.schedule)
        self.assertEqual(task.schedule.cron_expression, "0 */6 * * *")
    
    def test_task_execution_lifecycle(self):
        """Test task execution state transitions."""
        execution = TaskExecution(task_id="test-task")
        
        # Initial state
        self.assertEqual(execution.status, ExecutionStatus.PENDING)
        self.assertIsNone(execution.started_at)
        
        # Mark started
        execution.mark_started()
        self.assertEqual(execution.status, ExecutionStatus.RUNNING)
        self.assertIsNotNone(execution.started_at)
        
        # Mark completed
        execution.mark_completed({"result": "success"})
        self.assertEqual(execution.status, ExecutionStatus.COMPLETED)
        self.assertIsNotNone(execution.completed_at)
        self.assertEqual(execution.result["result"], "success")
        self.assertTrue(execution.is_finished)
    
    def test_task_execution_failure(self):
        """Test task execution failure handling."""
        execution = TaskExecution(task_id="test-task")
        execution.mark_started()
        
        # Mark failed
        execution.mark_failed("Test error", {"code": 1})
        self.assertEqual(execution.status, ExecutionStatus.FAILED)
        self.assertEqual(execution.error, "Test error")
        self.assertEqual(execution.error_details["code"], 1)
        self.assertTrue(execution.is_finished)


class TestCronParser(unittest.TestCase):
    """Test cron expression parsing."""
    
    def test_basic_cron_expressions(self):
        """Test basic cron expression parsing."""
        # Every minute
        cron = parse_cron_expression("* * * * *")
        self.assertIsNotNone(cron)
        
        # Every hour
        cron = parse_cron_expression("0 * * * *")
        self.assertIsNotNone(cron)
        
        # Daily at midnight
        cron = parse_cron_expression("0 0 * * *")
        self.assertIsNotNone(cron)
    
    def test_cron_validation(self):
        """Test cron expression validation."""
        # Valid expressions
        valid, error = validate_cron_expression("0 */6 * * *")
        self.assertTrue(valid)
        self.assertIsNone(error)
        
        # Invalid expressions
        valid, error = validate_cron_expression("invalid")
        self.assertFalse(valid)
        self.assertIsNotNone(error)
    
    def test_cron_next_run_calculation(self):
        """Test next run time calculation."""
        cron = parse_cron_expression("0 12 * * *")  # Daily at noon
        now = datetime(2024, 1, 1, 10, 0, 0, tzinfo=timezone.utc)
        
        next_run = cron.next_run_time(now)
        self.assertIsNotNone(next_run)
        self.assertEqual(next_run.hour, 12)
        self.assertEqual(next_run.minute, 0)


class TestProcessAutomation(unittest.TestCase):
    """Test process automation models."""
    
    def test_process_condition_evaluation(self):
        """Test process condition evaluation."""
        condition = ProcessCondition(
            condition_type=ProcessConditionType.CPU_USAGE,
            operator=ComparisonOperator.GREATER_THAN,
            threshold=80.0,
            duration_seconds=60
        )
        
        # Test with high CPU
        process_data = {"cpu_percent": 90.0}
        result = condition.evaluate(process_data, duration=120)  # 2 minutes
        self.assertTrue(result)
        
        # Test with low CPU
        process_data = {"cpu_percent": 50.0}
        result = condition.evaluate(process_data, duration=120)
        self.assertFalse(result)
        
        # Test with insufficient duration
        process_data = {"cpu_percent": 90.0}
        result = condition.evaluate(process_data, duration=30)  # 30 seconds
        self.assertFalse(result)
    
    def test_process_rule_matching(self):
        """Test process rule pattern matching."""
        rule = ProcessRule(
            name="Test Rule",
            process_pattern="python*"
        )
        
        # Should match
        self.assertTrue(rule.matches_process("python"))
        self.assertTrue(rule.matches_process("python3"))
        self.assertTrue(rule.matches_process("python_script.py"))
        
        # Should not match
        self.assertFalse(rule.matches_process("java"))
        self.assertFalse(rule.matches_process("node"))


class TestTaskSchedulerService(unittest.TestCase):
    """Test task scheduler service."""
    
    def setUp(self):
        """Set up test environment."""
        self.scheduler = TaskSchedulerService(refresh_interval=1.0)
    
    def tearDown(self):
        """Clean up test environment."""
        if self.scheduler.is_running():
            self.scheduler.stop()
    
    def test_service_lifecycle(self):
        """Test service start/stop lifecycle."""
        # Start service
        self.assertTrue(self.scheduler.start())
        self.assertTrue(self.scheduler.is_running())
        
        # Stop service
        self.assertTrue(self.scheduler.stop())
        self.assertFalse(self.scheduler.is_running())
    
    def test_task_scheduling(self):
        """Test task scheduling functionality."""
        action = TaskAction(TaskActionType.COMMAND, command="echo 'test'")
        task = Task(name="Test Task", action=action)
        
        # Schedule task
        result = self.scheduler.schedule_task(task)
        self.assertTrue(result)
        
        # Check task is scheduled
        scheduled_task = self.scheduler.get_task(task.id)
        self.assertIsNotNone(scheduled_task)
        self.assertEqual(scheduled_task.name, "Test Task")
    
    def test_task_unscheduling(self):
        """Test task unscheduling."""
        action = TaskAction(TaskActionType.COMMAND, command="echo 'test'")
        task = Task(name="Test Task", action=action)
        
        # Schedule and unschedule task
        self.scheduler.schedule_task(task)
        result = self.scheduler.unschedule_task(task.id)
        self.assertTrue(result)
        
        # Check task is removed
        scheduled_task = self.scheduler.get_task(task.id)
        self.assertIsNone(scheduled_task)


class TestJobQueueService(unittest.TestCase):
    """Test job queue service."""
    
    def setUp(self):
        """Set up test environment."""
        self.job_queue = JobQueueService(refresh_interval=1.0)
    
    def tearDown(self):
        """Clean up test environment."""
        if self.job_queue.is_running():
            self.job_queue.stop()
    
    def test_service_lifecycle(self):
        """Test service start/stop lifecycle."""
        # Start service
        self.assertTrue(self.job_queue.start())
        self.assertTrue(self.job_queue.is_running())
        
        # Stop service
        self.assertTrue(self.job_queue.stop())
        self.assertFalse(self.job_queue.is_running())
    
    def test_job_queuing(self):
        """Test job queuing functionality."""
        action = TaskAction(TaskActionType.COMMAND, command="echo 'test'")
        task = Task(name="Test Job", action=action)
        
        # Queue job
        job_id = self.job_queue.queue_job(task, TaskPriority.NORMAL)
        self.assertIsNotNone(job_id)
        
        # Check job status
        status = self.job_queue.get_job_status(job_id)
        self.assertIsNotNone(status)
        self.assertEqual(status['task_name'], "Test Job")


class TestTaskPersistence(unittest.TestCase):
    """Test task persistence service."""
    
    def setUp(self):
        """Set up test environment."""
        # Use temporary database
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        
        self.persistence = TaskPersistenceService(
            database_url=f"sqlite:///{self.temp_db.name}",
            refresh_interval=60.0
        )
        self.persistence.start()
    
    def tearDown(self):
        """Clean up test environment."""
        if self.persistence.is_running():
            self.persistence.stop()
        
        # Remove temporary database
        try:
            os.unlink(self.temp_db.name)
        except:
            pass
    
    def test_task_persistence(self):
        """Test task save/load functionality."""
        action = TaskAction(TaskActionType.COMMAND, command="echo 'test'")
        task = Task(name="Persistent Task", action=action)
        
        # Save task
        result = self.persistence.save_task(task)
        self.assertTrue(result)
        
        # Load task
        loaded_task = self.persistence.load_task(task.id)
        self.assertIsNotNone(loaded_task)
        self.assertEqual(loaded_task.name, "Persistent Task")
        self.assertEqual(loaded_task.action.command, "echo 'test'")
    
    def test_execution_persistence(self):
        """Test execution save/load functionality."""
        execution = TaskExecution(task_id="test-task")
        execution.mark_started()
        execution.mark_completed({"result": "success"})
        execution.add_log("Test log message")
        
        # Save execution
        result = self.persistence.save_task_execution(execution)
        self.assertTrue(result)
        
        # Load executions
        executions = self.persistence.load_task_executions("test-task")
        self.assertEqual(len(executions), 1)
        self.assertEqual(executions[0].task_id, "test-task")
        self.assertEqual(executions[0].status, ExecutionStatus.COMPLETED)


class TestIntegrationScenarios(unittest.TestCase):
    """Test integration scenarios between components."""
    
    def setUp(self):
        """Set up integration test environment."""
        # Create temporary database
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        
        # Initialize services
        self.persistence = TaskPersistenceService(
            database_url=f"sqlite:///{self.temp_db.name}",
            refresh_interval=60.0
        )
        self.scheduler = TaskSchedulerService(refresh_interval=1.0)
        self.job_queue = JobQueueService(refresh_interval=1.0)
        
        # Start services
        self.persistence.start()
        self.scheduler.start()
        self.job_queue.start()
    
    def tearDown(self):
        """Clean up integration test environment."""
        # Stop services
        for service in [self.scheduler, self.job_queue, self.persistence]:
            if service.is_running():
                service.stop()
        
        # Remove temporary database
        try:
            os.unlink(self.temp_db.name)
        except:
            pass
    
    def test_end_to_end_task_execution(self):
        """Test complete task lifecycle from scheduling to persistence."""
        # Create task
        action = TaskAction(TaskActionType.COMMAND, command="echo 'integration test'")
        task = Task(name="Integration Test Task", action=action)
        
        # Schedule task
        self.assertTrue(self.scheduler.schedule_task(task))
        
        # Persist task
        self.assertTrue(self.persistence.save_task(task))
        
        # Verify task can be loaded
        loaded_task = self.persistence.load_task(task.id)
        self.assertIsNotNone(loaded_task)
        self.assertEqual(loaded_task.name, "Integration Test Task")
        
        # Execute task immediately
        execution = self.scheduler.execute_task_now(task.id)
        self.assertIsNotNone(execution)
        
        # Wait for execution to complete (with timeout)
        import time
        timeout = 10  # 10 seconds
        start_time = time.time()
        
        while not execution.is_finished and (time.time() - start_time) < timeout:
            time.sleep(0.1)
        
        # Verify execution completed
        self.assertTrue(execution.is_finished)
        
        # Persist execution
        self.assertTrue(self.persistence.save_task_execution(execution))
        
        # Verify execution can be loaded
        executions = self.persistence.load_task_executions(task.id)
        self.assertEqual(len(executions), 1)
        self.assertEqual(executions[0].task_id, task.id)


if __name__ == '__main__':
    # Run all tests
    unittest.main(verbosity=2)
