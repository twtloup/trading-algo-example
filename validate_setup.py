#!/usr/bin/env python3
"""
Validation script for Enhanced Kraut Gap Trading System setup

This script validates the project structure and basic functionality
without requiring external test dependencies.
"""

import sys
import os
import importlib.util
from pathlib import Path


def check_project_structure():
    """Check that the project structure is correct"""
    print("Checking project structure...")

    required_files = [
        'src/kraut_gap/__init__.py',
        'src/kraut_gap/optimization/__init__.py',
        'src/kraut_gap/optimization/enhanced_optimizer.py',
        'src/kraut_gap/risk/__init__.py',
        'src/kraut_gap/risk/advanced_risk_manager.py',
        'src/kraut_gap/risk/statistical_validator.py',
        'src/kraut_gap/cli.py',
        'setup.py',
        'requirements.txt',
        'pyproject.toml',
        'pytest.ini',
        'tests/__init__.py',
        'tests/conftest.py',
        'tests/unit/__init__.py',
        'tests/integration/__init__.py'
    ]

    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
        else:
            print(f"[OK] {file_path}")

    if missing_files:
        print(f"\n[ERROR] Missing files:")
        for file_path in missing_files:
            print(f"  - {file_path}")
        return False

    print("[SUCCESS] All required files present")
    return True


def check_imports():
    """Check that core modules can be imported"""
    print("\nChecking core module imports...")

    # Add src to path
    src_path = Path(__file__).parent / 'src'
    if str(src_path) not in sys.path:
        sys.path.insert(0, str(src_path))

    modules_to_check = [
        ('kraut_gap', 'Main package'),
        ('kraut_gap.optimization.enhanced_optimizer', 'Enhanced optimizer'),
        ('kraut_gap.risk.advanced_risk_manager', 'Risk manager'),
        ('kraut_gap.risk.statistical_validator', 'Statistical validator')
    ]

    failed_imports = []

    for module_name, description in modules_to_check:
        try:
            module = importlib.import_module(module_name)
            print(f"[OK] {description}: {module_name}")
        except ImportError as e:
            print(f"[ERROR] {description}: {module_name} - {e}")
            failed_imports.append((module_name, description, str(e)))

    if failed_imports:
        print(f"\n[ERROR] Failed imports:")
        for module_name, description, error in failed_imports:
            print(f"  - {description} ({module_name}): {error}")
        return False

    print("[SUCCESS] All core modules importable")
    return True


def check_basic_functionality():
    """Check basic functionality without external dependencies"""
    print("\nChecking basic functionality...")

    try:
        # Add src to path
        src_path = Path(__file__).parent / 'src'
        if str(src_path) not in sys.path:
            sys.path.insert(0, str(src_path))

        # Test configuration creation
        from kraut_gap.optimization.enhanced_optimizer import OptimizationConfig
        config = OptimizationConfig(sample_mode=True, sample_months=1)
        print("[OK] OptimizationConfig creation")

        # Test risk limits creation
        from kraut_gap.risk.advanced_risk_manager import RiskLimits
        risk_limits = RiskLimits(
            max_position_size=0.2,
            max_kelly_fraction=0.25,
            max_drawdown=0.15,
            max_var_95=0.05,
            risk_budget=0.10
        )
        print("[OK] RiskLimits creation")

        # Test statistical validator creation
        from kraut_gap.risk.statistical_validator import AdvancedStatisticalValidator
        validator = AdvancedStatisticalValidator()
        print("[OK] AdvancedStatisticalValidator creation")

        print("[SUCCESS] Basic functionality working")
        return True

    except Exception as e:
        print(f"[ERROR] Basic functionality check failed: {e}")
        return False


def check_test_structure():
    """Check test structure"""
    print("\nChecking test structure...")

    test_files = [
        'tests/unit/test_risk_management.py',
        'tests/unit/test_optimization.py',
        'tests/unit/test_statistical_validation.py',
        'tests/integration/test_end_to_end.py'
    ]

    missing_tests = []
    for test_file in test_files:
        if not Path(test_file).exists():
            missing_tests.append(test_file)
        else:
            print(f"[OK] {test_file}")

    if missing_tests:
        print(f"\n[ERROR] Missing test files:")
        for test_file in missing_tests:
            print(f"  - {test_file}")
        return False

    print("[SUCCESS] Test structure complete")
    return True


def main():
    """Main validation function"""
    print("Enhanced Kraut Gap Trading System - Setup Validation")
    print("=" * 60)

    checks = [
        ("Project Structure", check_project_structure),
        ("Core Imports", check_imports),
        ("Basic Functionality", check_basic_functionality),
        ("Test Structure", check_test_structure)
    ]

    results = []
    for check_name, check_func in checks:
        print(f"\n{'-' * 40}")
        print(f"Running: {check_name}")
        print(f"{'-' * 40}")

        try:
            result = check_func()
            results.append((check_name, result))
        except Exception as e:
            print(f"[ERROR] {check_name} failed with exception: {e}")
            results.append((check_name, False))

    # Summary
    print(f"\n{'=' * 60}")
    print("VALIDATION SUMMARY")
    print(f"{'=' * 60}")

    passed = 0
    total = len(results)

    for check_name, result in results:
        status = "PASSED" if result else "FAILED"
        print(f"{check_name:.<30} {status}")
        if result:
            passed += 1

    print(f"\nResults: {passed}/{total} checks passed")

    if passed == total:
        print("\n[SUCCESS] Enhanced Kraut Gap Trading System setup is complete!")
        print("Your professional quantitative trading system is ready.")
        print("\nNext steps:")
        print("1. Install test dependencies: pip install pytest pytest-cov")
        print("2. Run tests: python run_tests.py --quick")
        print("3. Start optimizing: python -m kraut_gap.cli --help")
        return True
    else:
        print(f"\n[ERROR] {total - passed} validation checks failed.")
        print("Please review the output above and fix any issues.")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)