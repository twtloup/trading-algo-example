#!/usr/bin/env python3
"""
Debug script to isolate issues in the comprehensive optimizer
"""

import sys
import time
from comprehensive_optimizer import ComprehensiveKrautGapOptimizer

def test_data_loading():
    """Test data loading functionality"""
    print("=" * 50)
    print("TEST 1: Data Loading")
    print("=" * 50)

    try:
        print("Creating optimizer with minimal settings...")
        optimizer = ComprehensiveKrautGapOptimizer(
            sample_mode=True,
            sample_months=1,
            max_workers=1,
            enable_progress_tracking=False
        )
        print(f"[OK] Data loaded successfully: {len(optimizer.daily_data)} trading days")
        return optimizer
    except Exception as e:
        print(f"[FAIL] Data loading failed: {e}")
        return None

def test_basic_backtest(optimizer):
    """Test basic backtest functionality"""
    print("\n" + "=" * 50)
    print("TEST 2: Basic Backtest")
    print("=" * 50)

    try:
        print("Running basic backtest...")
        trades = optimizer.backtest_strategy_enhanced(optimizer.base_params)
        print(f"[OK] Backtest completed: {len(trades)} trades found")

        if trades:
            print("Sample trade:", trades[0])

        return trades
    except Exception as e:
        print(f"[FAIL] Backtest failed: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_metrics_calculation(optimizer, trades):
    """Test metrics calculation"""
    print("\n" + "=" * 50)
    print("TEST 3: Metrics Calculation")
    print("=" * 50)

    try:
        print("Calculating metrics...")
        metrics = optimizer.calculate_comprehensive_metrics(trades)
        print(f"[OK] Metrics calculated successfully")
        print(f"  Total PnL: {metrics['total_pnl']:.2f}")
        print(f"  Total Trades: {metrics['total_trades']}")
        print(f"  Win Rate: {metrics['win_rate']:.1f}%")
        print(f"  Sharpe Ratio: {metrics['sharpe_ratio']:.3f}")
        return metrics
    except Exception as e:
        print(f"[FAIL] Metrics calculation failed: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_walk_forward_component(optimizer):
    """Test walk-forward analysis components"""
    print("\n" + "=" * 50)
    print("TEST 4: Walk-Forward Components")
    print("=" * 50)

    try:
        print("Testing walk-forward period creation...")
        periods = optimizer._create_walk_forward_periods()
        print(f"[OK] Created {len(periods)} periods")

        if periods:
            print(f"  First period: {periods[0]}")
            print(f"  Last period: {periods[-1]}")

        return periods
    except Exception as e:
        print(f"[FAIL] Walk-forward period creation failed: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_single_optimization(optimizer):
    """Test single parameter optimization"""
    print("\n" + "=" * 50)
    print("TEST 5: Single Parameter Optimization")
    print("=" * 50)

    try:
        print("Testing single parameter optimization...")
        # Reduce parameter ranges for testing
        original_ranges = optimizer.parameter_ranges.copy()
        optimizer.parameter_ranges = {
            'gap_threshold': [10, 15, 20],
            'entry_offset': [1.0, 2.0],
            'target_offset': [1.0, 2.0],
            'initial_stop_loss': [40, 52]
        }

        results = optimizer._optimize_single_parameter('gap_threshold', optimizer.base_params)
        print(f"[OK] Single optimization completed: {len(results)} results")

        # Restore original ranges
        optimizer.parameter_ranges = original_ranges

        return results
    except Exception as e:
        print(f"[FAIL] Single optimization failed: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_multiprocessing_simple():
    """Test if multiprocessing works at all"""
    print("\n" + "=" * 50)
    print("TEST 6: Basic Multiprocessing")
    print("=" * 50)

    try:
        from concurrent.futures import ProcessPoolExecutor
        import multiprocessing

        def simple_task(x):
            return x * x

        print("Testing basic multiprocessing...")
        with ProcessPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(simple_task, [1, 2, 3, 4]))

        print(f"[OK] Multiprocessing works: {results}")
        return True
    except Exception as e:
        print(f"[FAIL] Multiprocessing failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests to identify the issue"""
    print("COMPREHENSIVE OPTIMIZER DEBUG SUITE")
    print("=" * 60)

    # Test 1: Data Loading
    optimizer = test_data_loading()
    if not optimizer:
        print("\n[CRITICAL] Data loading failed. Cannot proceed.")
        return

    # Test 2: Basic Backtest
    trades = test_basic_backtest(optimizer)
    if trades is None:
        print("\n[CRITICAL] Backtest failed. Cannot proceed.")
        return

    # Test 3: Metrics
    metrics = test_metrics_calculation(optimizer, trades)
    if not metrics:
        print("\n[CRITICAL] Metrics calculation failed. Cannot proceed.")
        return

    # Test 4: Walk-forward components
    periods = test_walk_forward_component(optimizer)
    if not periods:
        print("\n[WARNING] Walk-forward period creation failed.")

    # Test 5: Single optimization
    opt_results = test_single_optimization(optimizer)
    if opt_results is None or (hasattr(opt_results, 'empty') and opt_results.empty):
        print("\n[WARNING] Single parameter optimization failed.")

    # Test 6: Multiprocessing
    mp_works = test_multiprocessing_simple()
    if not mp_works:
        print("\n[WARNING] Multiprocessing is not working.")

    print("\n" + "=" * 60)
    print("DEBUG SUMMARY")
    print("=" * 60)
    print(f"[CHECK] Data Loading: {'PASS' if optimizer else 'FAIL'}")
    print(f"[CHECK] Basic Backtest: {'PASS' if trades else 'FAIL'}")
    print(f"[CHECK] Metrics Calculation: {'PASS' if metrics else 'FAIL'}")
    print(f"[CHECK] Walk-Forward Components: {'PASS' if periods else 'FAIL'}")
    print(f"[CHECK] Single Optimization: {'PASS' if opt_results else 'FAIL'}")
    print(f"[CHECK] Multiprocessing: {'PASS' if mp_works else 'FAIL'}")

    if all([optimizer, trades, metrics]):
        print("\n[SUCCESS] CORE FUNCTIONALITY WORKS")
        print("The issue is likely in the comprehensive optimization method")
        print("or multiprocessing implementation.")
    else:
        print("\n[ERROR] CORE FUNCTIONALITY HAS ISSUES")
        print("Fix the basic components before testing comprehensive optimization.")

if __name__ == "__main__":
    main()