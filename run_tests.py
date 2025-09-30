#!/usr/bin/env python3
"""
Test runner for Enhanced Kraut Gap Trading System

This script provides an easy way to run different categories of tests
with appropriate configurations and reporting.
"""

import sys
import os
import subprocess
import argparse
from pathlib import Path


def run_command(cmd, description):
    """Run a command and handle output"""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {' '.join(cmd)}")
    print(f"{'='*60}")

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=Path(__file__).parent)

        if result.returncode == 0:
            print("[SUCCESS]")
            if result.stdout:
                print("\nOutput:")
                print(result.stdout)
        else:
            print("[FAILED]")
            if result.stderr:
                print("\nError output:")
                print(result.stderr)
            if result.stdout:
                print("\nStandard output:")
                print(result.stdout)

        return result.returncode == 0

    except FileNotFoundError:
        print(f"[FAILED]: pytest not found. Please install with: pip install pytest")
        return False

    except Exception as e:
        print(f"[FAILED]: {e}")
        return False


def check_dependencies():
    """Check if required test dependencies are available"""
    print("Checking test dependencies...")

    required_packages = [
        'pytest',
        'numpy',
        'pandas'
    ]

    optional_packages = [
        'pytest-cov',
        'pytest-xdist',
        'pytest-timeout',
        'pytest-mock'
    ]

    all_available = True

    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"[OK] {package}: Available")
        except ImportError:
            print(f"[MISSING] {package}: Missing (required)")
            all_available = False

    for package in optional_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"[OK] {package}: Available")
        except ImportError:
            print(f"[OPTIONAL] {package}: Missing (optional)")

    return all_available


def run_unit_tests():
    """Run unit tests"""
    cmd = [
        sys.executable, '-m', 'pytest',
        'tests/unit/',
        '-v',
        '--tb=short',
        '-m', 'not slow'
    ]
    return run_command(cmd, "Unit Tests")


def run_integration_tests():
    """Run integration tests"""
    cmd = [
        sys.executable, '-m', 'pytest',
        'tests/integration/',
        '-v',
        '--tb=short'
    ]
    return run_command(cmd, "Integration Tests")


def run_all_tests():
    """Run all tests"""
    cmd = [
        sys.executable, '-m', 'pytest',
        'tests/',
        '-v',
        '--tb=short'
    ]
    return run_command(cmd, "All Tests")


def run_quick_tests():
    """Run quick tests only (exclude slow tests)"""
    cmd = [
        sys.executable, '-m', 'pytest',
        'tests/',
        '-v',
        '--tb=short',
        '-m', 'not slow'
    ]
    return run_command(cmd, "Quick Tests")


def run_performance_tests():
    """Run performance tests"""
    cmd = [
        sys.executable, '-m', 'pytest',
        'tests/',
        '-v',
        '--tb=short',
        '-m', 'performance'
    ]
    return run_command(cmd, "Performance Tests")


def run_coverage_tests():
    """Run tests with coverage reporting"""
    cmd = [
        sys.executable, '-m', 'pytest',
        'tests/',
        '--cov=src/kraut_gap',
        '--cov-report=html',
        '--cov-report=term-missing',
        '--cov-report=xml',
        '-v'
    ]
    return run_command(cmd, "Tests with Coverage")


def run_specific_test(test_path):
    """Run a specific test file or test function"""
    cmd = [
        sys.executable, '-m', 'pytest',
        test_path,
        '-v',
        '--tb=long'
    ]
    return run_command(cmd, f"Specific Test: {test_path}")


def main():
    """Main test runner function"""
    parser = argparse.ArgumentParser(
        description="Test runner for Enhanced Kraut Gap Trading System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_tests.py --unit                    # Run unit tests only
  python run_tests.py --integration             # Run integration tests only
  python run_tests.py --all                     # Run all tests
  python run_tests.py --quick                   # Run quick tests (exclude slow)
  python run_tests.py --coverage                # Run with coverage report
  python run_tests.py --specific tests/unit/test_risk_management.py
        """
    )

    parser.add_argument('--unit', action='store_true',
                       help='Run unit tests')
    parser.add_argument('--integration', action='store_true',
                       help='Run integration tests')
    parser.add_argument('--all', action='store_true',
                       help='Run all tests')
    parser.add_argument('--quick', action='store_true',
                       help='Run quick tests (exclude slow tests)')
    parser.add_argument('--performance', action='store_true',
                       help='Run performance tests')
    parser.add_argument('--coverage', action='store_true',
                       help='Run tests with coverage reporting')
    parser.add_argument('--specific', type=str,
                       help='Run specific test file or function')
    parser.add_argument('--check-deps', action='store_true',
                       help='Check test dependencies')

    args = parser.parse_args()

    print("Enhanced Kraut Gap Trading System - Test Runner")
    print("=" * 60)

    # Check dependencies first
    if args.check_deps or not any(vars(args).values()):
        if not check_dependencies():
            print("\nPlease install missing required dependencies:")
            print("pip install pytest numpy pandas")
            return 1

        if not any(vars(args).values()):
            print("\nDependencies check complete. Use --help for test options.")
            return 0

    success = True

    # Run specific test category
    if args.unit:
        success &= run_unit_tests()
    elif args.integration:
        success &= run_integration_tests()
    elif args.all:
        success &= run_all_tests()
    elif args.quick:
        success &= run_quick_tests()
    elif args.performance:
        success &= run_performance_tests()
    elif args.coverage:
        success &= run_coverage_tests()
    elif args.specific:
        success &= run_specific_test(args.specific)
    else:
        # Default to quick tests
        print("No specific test category specified. Running quick tests...")
        success &= run_quick_tests()

    # Final summary
    print(f"\n{'='*60}")
    if success:
        print("ALL TESTS PASSED!")
        print("Your Enhanced Kraut Gap Trading System is ready for use.")
    else:
        print("SOME TESTS FAILED")
        print("Please review the output above and fix any issues.")
    print(f"{'='*60}")

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())