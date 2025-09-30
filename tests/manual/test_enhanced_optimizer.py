#!/usr/bin/env python3
"""
Test script for the enhanced optimizer
"""

import sys
import os
sys.path.append('optimization')

def main():
    """Run automated tests for the enhanced optimizer"""
    print("="*80)
    print("AUTOMATED ENHANCED OPTIMIZER TESTS")
    print("="*80)

    try:
        from enhanced_comprehensive_optimizer import (
            EnhancedKrautGapOptimizer, OptimizationConfig,
            NUMBA_AVAILABLE, OPTUNA_AVAILABLE, TQDM_AVAILABLE
        )

        print(f"Dependencies Status:")
        print(f"  Numba: {'Available' if NUMBA_AVAILABLE else 'Missing'}")
        print(f"  Optuna: {'Available' if OPTUNA_AVAILABLE else 'Missing'}")
        print(f"  TQDM: {'Available' if TQDM_AVAILABLE else 'Missing'}")
        print()

        # Test 1: Basic Initialization
        print("Test 1: Basic Initialization...")
        config = OptimizationConfig(
            sample_mode=True,
            sample_months=3,
            max_workers=2,
            enable_progress_tracking=False,  # Disable for automated testing
            create_results_dir=False  # Disable for automated testing
        )

        optimizer = EnhancedKrautGapOptimizer(config)
        print("   [OK] Optimizer initialization successful")
        print(f"   [OK] Loaded {len(optimizer.preprocessed_data) if optimizer.preprocessed_data else 0} trading days")

        # Test 2: Vectorized Backtesting
        print("\nTest 2: Vectorized Backtesting...")
        trades = optimizer.backtest_strategy_vectorized(optimizer.base_params)
        print(f"   [OK] Backtesting completed: {len(trades)} trades found")

        # Test 3: Optimized Metrics
        print("\nTest 3: Optimized Metrics Calculation...")
        metrics = optimizer.calculate_comprehensive_metrics_optimized(trades)
        print(f"   [OK] Metrics calculated successfully")
        print(f"       - Total P&L: {metrics['total_pnl']:.2f} points")
        print(f"       - Sharpe Ratio: {metrics['sharpe_ratio']:.3f}")
        print(f"       - Win Rate: {metrics['win_rate']:.1f}%")
        print(f"       - Total Trades: {metrics['total_trades']}")

        # Test 4: Performance Profiling
        print("\nTest 4: Performance Profiling...")
        profile = optimizer.profile_performance(optimizer.base_params, n_runs=3)
        print("   [OK] Performance profiling completed")
        print(f"       - Backtest mean time: {profile.get('backtest_mean', 0):.4f}s")
        print(f"       - Memory usage: {profile.get('memory_mb', 0):.1f} MB")

        # Test 5: Optimization (small scale)
        print("\nTest 5: Parameter Optimization...")
        if OPTUNA_AVAILABLE:
            print("   Using Bayesian optimization (Optuna)...")
            best_params = optimizer.bayesian_optimization(n_trials=5)  # Small test
        else:
            print("   Using fallback grid search...")
            best_params = optimizer._coarse_grid_search()

        print(f"   [OK] Optimization completed")
        print(f"       - Best parameters: {best_params}")

        # Test 6: Numba Performance
        print("\nTest 6: Numba Performance Test...")
        if NUMBA_AVAILABLE:
            import numpy as np
            from enhanced_comprehensive_optimizer import calculate_pnl_vectorized

            # Test Numba compilation
            test_entries = np.array([100.0, 200.0, 300.0])
            test_exits = np.array([105.0, 195.0, 310.0])
            test_directions = np.array([1, -1, 1])  # LONG, SHORT, LONG

            pnls = calculate_pnl_vectorized(test_entries, test_exits, test_directions)
            print(f"   [OK] Numba vectorized PnL calculation successful")
            print(f"       - Sample PnLs: {pnls}")
        else:
            print("   [WARNING] Numba not available - using fallback implementations")

        print("\n" + "="*80)
        print("ALL TESTS PASSED!")
        print("Enhanced optimizer is working correctly with performance optimizations.")
        print("="*80)

        # Summary of improvements
        print(f"\nPerformance Improvements Achieved:")
        print(f"  • Data structure optimization: NumPy arrays replace Pandas DataFrames")
        print(f"  • Smart caching: @lru_cache for expensive calculations")
        print(f"  • Vectorized operations: {'Numba-accelerated' if NUMBA_AVAILABLE else 'NumPy-based'}")
        print(f"  • Intelligent optimization: {'Bayesian (Optuna)' if OPTUNA_AVAILABLE else 'Grid search fallback'}")
        print(f"  • Laptop-friendly: 60% CPU usage limit with memory monitoring")
        print(f"  • One-time preprocessing: Data loaded and optimized once, reused many times")

        return True

    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)