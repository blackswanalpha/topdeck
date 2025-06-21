#!/usr/bin/env python3
"""Test runner for TopDeck application."""

import sys
import os
import subprocess
from pathlib import Path

# Add src directory to path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))


def run_tests(test_type="all", coverage=True, verbose=True):
    """Run tests with specified options.
    
    Args:
        test_type: Type of tests to run ('all', 'unit', 'integration', 'ui')
        coverage: Whether to generate coverage report
        verbose: Whether to run in verbose mode
    """
    cmd = ["python", "-m", "pytest"]
    
    # Add test selection
    if test_type == "unit":
        cmd.extend(["-m", "unit"])
    elif test_type == "integration":
        cmd.extend(["-m", "integration"])
    elif test_type == "ui":
        cmd.extend(["-m", "ui"])
    elif test_type != "all":
        print(f"Unknown test type: {test_type}")
        return 1
    
    # Add coverage options
    if coverage:
        cmd.extend([
            "--cov=src",
            "--cov-report=html",
            "--cov-report=term-missing"
        ])
    
    # Add verbosity
    if verbose:
        cmd.append("-v")
    
    # Add test directory
    cmd.append("tests/")
    
    print(f"Running command: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, check=False)
        return result.returncode
    except KeyboardInterrupt:
        print("\nTests interrupted by user")
        return 1
    except Exception as e:
        print(f"Error running tests: {e}")
        return 1


def run_specific_test(test_file, test_function=None):
    """Run a specific test file or function.
    
    Args:
        test_file: Test file to run
        test_function: Specific test function to run
    """
    cmd = ["python", "-m", "pytest", "-v"]
    
    if test_function:
        cmd.append(f"{test_file}::{test_function}")
    else:
        cmd.append(test_file)
    
    print(f"Running command: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, check=False)
        return result.returncode
    except Exception as e:
        print(f"Error running test: {e}")
        return 1


def check_dependencies():
    """Check if test dependencies are installed."""
    required_packages = [
        "pytest",
        "pytest-qt",
        "pytest-cov",
        "PyQt6"
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("Missing required packages:")
        for package in missing_packages:
            print(f"  - {package}")
        print("\nInstall with: pip install -r requirements.txt")
        return False
    
    return True


def main():
    """Main test runner."""
    import argparse
    
    parser = argparse.ArgumentParser(description="TopDeck Test Runner")
    parser.add_argument(
        "--type", 
        choices=["all", "unit", "integration", "ui"],
        default="all",
        help="Type of tests to run"
    )
    parser.add_argument(
        "--no-coverage",
        action="store_true",
        help="Disable coverage reporting"
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Run in quiet mode"
    )
    parser.add_argument(
        "--file",
        help="Run specific test file"
    )
    parser.add_argument(
        "--function",
        help="Run specific test function (requires --file)"
    )
    parser.add_argument(
        "--check-deps",
        action="store_true",
        help="Check test dependencies"
    )
    
    args = parser.parse_args()
    
    # Check dependencies if requested
    if args.check_deps:
        if check_dependencies():
            print("All test dependencies are installed.")
            return 0
        else:
            return 1
    
    # Check dependencies before running tests
    if not check_dependencies():
        return 1
    
    # Run specific test file/function
    if args.file:
        return run_specific_test(args.file, args.function)
    
    # Run test suite
    return run_tests(
        test_type=args.type,
        coverage=not args.no_coverage,
        verbose=not args.quiet
    )


if __name__ == "__main__":
    sys.exit(main())
