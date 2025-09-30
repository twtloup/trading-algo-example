#!/usr/bin/env python3
"""
Simple test for core functions without data loading
"""

import sys
sys.path.append('optimization')

def test_core_functions():
    """Test core functions without requiring market data"""
    print("="*80)
    print("TESTING CORE ENHANCED OPTIMIZER FUNCTIONS")
    print("="*80)

    try:
        from enhanced_comprehensive_optimizer import (
            NUMBA_AVAILABLE, OPTUNA_AVAILABLE, calculate_pnl_vectorized
        )
        import numpy as np

        print(f"Dependencies:")
        print(f"  Numba: {'Available' if NUMBA_AVAILABLE else 'Missing'}")
        print(f"  Optuna: {'Available' if OPTUNA_AVAILABLE else 'Missing'}")
        print()

        # Test 1: Numba PnL Calculation
        print("Test 1: Vectorized PnL Calculation...")
        test_entries = np.array([100.0, 200.0, 300.0, 400.0, 500.0])
        test_exits = np.array([105.0, 195.0, 310.0, 380.0, 520.0])
        test_directions = np.array([1, -1, 1, -1, 1])  # LONG, SHORT, LONG, SHORT, LONG

        pnls = calculate_pnl_vectorized(test_entries, test_exits, test_directions)
        print(f"   [OK] Vectorized PnL calculation successful")
        print(f"       Entry prices: {test_entries}")
        print(f"       Exit prices:  {test_exits}")
        print(f"       Directions:   {test_directions} (1=LONG, -1=SHORT)")
        print(f"       Calculated PnLs: {pnls}")

        # Verify calculations manually
        expected_pnls = []
        for i in range(len(test_entries)):
            if test_directions[i] == 1:  # LONG
                pnl = test_exits[i] - test_entries[i]
            else:  # SHORT
                pnl = test_entries[i] - test_exits[i]
            pnl -= 1.5  # Transaction costs
            expected_pnls.append(pnl)

        expected_pnls = np.array(expected_pnls)
        print(f"       Expected PnLs:   {expected_pnls}")

        # Check if calculations match
        if np.allclose(pnls, expected_pnls):
            print("   [OK] PnL calculations are correct!")
        else:
            print("   [ERROR] PnL calculations don't match expected values")
            return False

        # Test 2: Performance timing
        print("\nTest 2: Performance Timing...")
        import time

        # Generate larger test data
        n_trades = 10000
        large_entries = np.random.uniform(100, 500, n_trades)
        large_exits = large_entries + np.random.uniform(-50, 50, n_trades)
        large_directions = np.random.choice([-1, 1], n_trades)

        start_time = time.time()
        large_pnls = calculate_pnl_vectorized(large_entries, large_exits, large_directions)
        end_time = time.time()

        calculation_time = (end_time - start_time) * 1000  # Convert to milliseconds
        print(f"   [OK] Calculated {n_trades:,} PnLs in {calculation_time:.2f}ms")
        print(f"       Performance: {n_trades / (calculation_time/1000):,.0f} calculations/second")

        # Test 3: Data structure imports
        print("\nTest 3: Data Structure Classes...")
        from enhanced_comprehensive_optimizer import PreprocessedDayData, OptimizationConfig

        # Test configuration
        config = OptimizationConfig(
            sample_mode=True,
            max_workers=2,
            use_bayesian_optimization=True
        )
        print(f"   [OK] OptimizationConfig created successfully")
        print(f"       Sample mode: {config.sample_mode}")
        print(f"       Max workers: {config.max_workers}")
        print(f"       Bayesian opt: {config.use_bayesian_optimization}")

        print("\n" + "="*80)
        print("CORE FUNCTION TESTS PASSED!")
        print("="*80)
        print(f"\nKey Achievements:")
        print(f"  • Vectorized calculations: {'Numba-accelerated' if NUMBA_AVAILABLE else 'NumPy-based'}")
        print(f"  • Performance: {n_trades / (calculation_time/1000):,.0f} PnL calculations per second")
        print(f"  • Data structures: Properly defined and importable")
        print(f"  • Configuration: Flexible and extensible")
        print(f"  • Dependencies: {'All available' if NUMBA_AVAILABLE and OPTUNA_AVAILABLE else 'Partial (fallbacks available)'}")

        return True

    except Exception as e:
        print(f"\n[ERROR] Core function test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_core_functions()
    sys.exit(0 if success else 1)