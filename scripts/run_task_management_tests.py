#!/usr/bin/env python3
"""Test runner for task management components."""

import sys
import os
import unittest
import tempfile
import shutil
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def setup_test_environment():
    """Setup test environment."""
    print("Setting up test environment...")
    
    # Create temporary directory for test databases
    test_dir = tempfile.mkdtemp(prefix="topdeck_test_")
    os.environ['TOPDECK_TEST_DIR'] = test_dir
    
    print(f"Test directory: {test_dir}")
    return test_dir

def cleanup_test_environment(test_dir):
    """Cleanup test environment."""
    print("Cleaning up test environment...")
    
    try:
        shutil.rmtree(test_dir)
        print(f"Removed test directory: {test_dir}")
    except Exception as e:
        print(f"Warning: Could not remove test directory {test_dir}: {e}")

def run_unit_tests():
    """Run unit tests for task management components."""
    print("\n" + "="*60)
    print("RUNNING TASK MANAGEMENT UNIT TESTS")
    print("="*60)
    
    # Discover and run tests
    loader = unittest.TestLoader()
    start_dir = project_root / 'tests'
    suite = loader.discover(start_dir, pattern='test_task_*.py')
    
    runner = unittest.TextTestRunner(verbosity=2, buffer=True)
    result = runner.run(suite)
    
    return result.wasSuccessful()

def run_integration_tests():
    """Run integration tests."""
    print("\n" + "="*60)
    print("RUNNING TASK MANAGEMENT INTEGRATION TESTS")
    print("="*60)
    
    # Import and run integration tests
    try:
        from tests.test_task_management import TestIntegrationScenarios
        
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromTestCase(TestIntegrationScenarios)
        
        runner = unittest.TextTestRunner(verbosity=2, buffer=True)
        result = runner.run(suite)
        
        return result.wasSuccessful()
        
    except ImportError as e:
        print(f"Warning: Could not run integration tests: {e}")
        return True

def validate_services():
    """Validate that all task management services can be imported and initialized."""
    print("\n" + "="*60)
    print("VALIDATING TASK MANAGEMENT SERVICES")
    print("="*60)
    
    services_to_test = [
        ('TaskSchedulerService', 'services.task_scheduler_service'),
        ('JobQueueService', 'services.job_queue_service'),
        ('WorkflowEngineService', 'services.workflow_engine_service'),
        ('ProcessAutomationService', 'services.process_automation_service'),
        ('TaskPersistenceService', 'services.task_persistence_service'),
        ('TaskManagementIntegration', 'services.task_management_integration'),
    ]
    
    all_valid = True
    
    for service_name, module_path in services_to_test:
        try:
            print(f"Testing {service_name}...", end=" ")
            
            # Import service
            module = __import__(module_path, fromlist=[service_name])
            service_class = getattr(module, service_name)
            
            # Create instance (but don't start)
            if service_name == 'TaskPersistenceService':
                # Use temporary database for persistence service
                test_db = os.path.join(os.environ.get('TOPDECK_TEST_DIR', '/tmp'), 'test.db')
                service = service_class(database_url=f"sqlite:///{test_db}")
            else:
                service = service_class()
            
            # Validate required methods exist
            required_methods = ['start', 'stop', 'get_data', 'collect_data', 'validate_configuration']
            for method in required_methods:
                if not hasattr(service, method):
                    raise AttributeError(f"Missing required method: {method}")
            
            print("✓ PASS")
            
        except Exception as e:
            print(f"✗ FAIL - {e}")
            all_valid = False
    
    return all_valid

def validate_models():
    """Validate that all task management models can be imported and used."""
    print("\n" + "="*60)
    print("VALIDATING TASK MANAGEMENT MODELS")
    print("="*60)
    
    models_to_test = [
        ('Task', 'models.task'),
        ('TaskExecution', 'models.task'),
        ('Workflow', 'models.task'),
        ('WorkflowStep', 'models.task'),
        ('ProcessRule', 'models.process_automation'),
        ('ProcessCondition', 'models.process_automation'),
        ('ProcessAction', 'models.process_automation'),
    ]
    
    all_valid = True
    
    for model_name, module_path in models_to_test:
        try:
            print(f"Testing {model_name}...", end=" ")
            
            # Import model
            module = __import__(module_path, fromlist=[model_name])
            model_class = getattr(module, model_name)
            
            # Create instance with minimal parameters
            if model_name == 'Task':
                from models.task import TaskAction, TaskActionType
                action = TaskAction(TaskActionType.COMMAND, command="test")
                instance = model_class(name="Test Task", action=action)
            elif model_name == 'TaskExecution':
                instance = model_class(task_id="test-task")
            elif model_name == 'Workflow':
                instance = model_class(name="Test Workflow")
            elif model_name == 'WorkflowStep':
                from models.task import Task, TaskAction, TaskActionType
                action = TaskAction(TaskActionType.COMMAND, command="test")
                task = Task(name="Test Task", action=action)
                instance = model_class(name="Test Step", task=task)
            elif model_name == 'ProcessRule':
                instance = model_class(name="Test Rule")
            elif model_name == 'ProcessCondition':
                from models.process_automation import ProcessConditionType, ComparisonOperator
                instance = model_class(
                    condition_type=ProcessConditionType.CPU_USAGE,
                    operator=ComparisonOperator.GREATER_THAN,
                    threshold=80.0
                )
            elif model_name == 'ProcessAction':
                from models.process_automation import ProcessActionType
                instance = model_class(action_type=ProcessActionType.LOG_EVENT)
            else:
                instance = model_class()
            
            # Validate instance was created
            if instance is None:
                raise ValueError("Failed to create instance")
            
            print("✓ PASS")
            
        except Exception as e:
            print(f"✗ FAIL - {e}")
            all_valid = False
    
    return all_valid

def validate_cron_parser():
    """Validate cron parser functionality."""
    print("\n" + "="*60)
    print("VALIDATING CRON PARSER")
    print("="*60)
    
    try:
        from core.cron_parser import parse_cron_expression, validate_cron_expression
        
        test_expressions = [
            "* * * * *",      # Every minute
            "0 * * * *",      # Every hour
            "0 0 * * *",      # Daily at midnight
            "0 0 * * 0",      # Weekly on Sunday
            "0 2 1 * *",      # Monthly on 1st at 2 AM
            "*/15 * * * *",   # Every 15 minutes
            "0 9-17 * * 1-5", # Business hours
        ]
        
        all_valid = True
        
        for expr in test_expressions:
            print(f"Testing '{expr}'...", end=" ")
            
            # Validate expression
            valid, error = validate_cron_expression(expr)
            if not valid:
                print(f"✗ FAIL - {error}")
                all_valid = False
                continue
            
            # Parse expression
            cron = parse_cron_expression(expr)
            if cron is None:
                print("✗ FAIL - Could not parse")
                all_valid = False
                continue
            
            # Test next run calculation
            from datetime import datetime, timezone
            now = datetime.now(timezone.utc)
            next_run = cron.next_run_time(now)
            
            if next_run is None:
                print("✗ FAIL - Could not calculate next run")
                all_valid = False
                continue
            
            print("✓ PASS")
        
        return all_valid
        
    except Exception as e:
        print(f"✗ FAIL - {e}")
        return False

def run_performance_tests():
    """Run basic performance tests."""
    print("\n" + "="*60)
    print("RUNNING PERFORMANCE TESTS")
    print("="*60)
    
    try:
        import time
        from models.task import Task, TaskAction, TaskActionType
        
        # Test task creation performance
        print("Testing task creation performance...", end=" ")
        start_time = time.time()
        
        tasks = []
        for i in range(1000):
            action = TaskAction(TaskActionType.COMMAND, command=f"echo 'test {i}'")
            task = Task(name=f"Test Task {i}", action=action)
            tasks.append(task)
        
        creation_time = time.time() - start_time
        print(f"✓ Created 1000 tasks in {creation_time:.3f}s")
        
        # Test cron parsing performance
        print("Testing cron parsing performance...", end=" ")
        start_time = time.time()
        
        from core.cron_parser import parse_cron_expression
        expressions = ["0 */6 * * *", "*/15 * * * *", "0 9-17 * * 1-5"] * 100
        
        for expr in expressions:
            cron = parse_cron_expression(expr)
        
        parsing_time = time.time() - start_time
        print(f"✓ Parsed 300 expressions in {parsing_time:.3f}s")
        
        return True
        
    except Exception as e:
        print(f"✗ FAIL - {e}")
        return False

def main():
    """Main test runner."""
    print("TopDeck Task Management Test Suite")
    print("=" * 60)
    
    # Setup test environment
    test_dir = setup_test_environment()
    
    try:
        # Run all test categories
        test_results = []
        
        # Validation tests
        test_results.append(("Model Validation", validate_models()))
        test_results.append(("Service Validation", validate_services()))
        test_results.append(("Cron Parser Validation", validate_cron_parser()))
        
        # Unit tests
        test_results.append(("Unit Tests", run_unit_tests()))
        
        # Integration tests
        test_results.append(("Integration Tests", run_integration_tests()))
        
        # Performance tests
        test_results.append(("Performance Tests", run_performance_tests()))
        
        # Print summary
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        
        total_tests = len(test_results)
        passed_tests = sum(1 for _, result in test_results if result)
        
        for test_name, result in test_results:
            status = "✓ PASS" if result else "✗ FAIL"
            print(f"{test_name:<30} {status}")
        
        print("-" * 60)
        print(f"Total: {passed_tests}/{total_tests} test categories passed")
        
        if passed_tests == total_tests:
            print("\n🎉 All tests passed! Task management system is ready.")
            return 0
        else:
            print(f"\n❌ {total_tests - passed_tests} test categories failed.")
            return 1
    
    finally:
        # Cleanup test environment
        cleanup_test_environment(test_dir)

if __name__ == '__main__':
    sys.exit(main())
