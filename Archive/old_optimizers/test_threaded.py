#!/usr/bin/env python3
"""
Test the threaded optimizer
"""

from threaded_optimizer import ThreadedKrautGapOptimizer
import time

def test_threaded_optimizer():
    """Test the threaded optimizer with sample data"""
    print("="*80)
    print("TESTING THREADED OPTIMIZER")
    print("="*80)

    start_time = time.time()

    try:
        # Test with sample mode and reduced threads for testing
        print("Creating threaded optimizer with sample data...")
        optimizer = ThreadedKrautGapOptimizer(sample_mode=True, sample_months=2, max_workers=4)

        print("\nTesting basic backtest...")
        trades = optimizer.backtest_strategy_enhanced(optimizer.base_params)
        print(f"Found {len(trades)} trades")

        print("\nTesting small threaded parameter optimization...")
        # Reduce parameter ranges for quick testing
        original_ranges = optimizer.parameter_ranges.copy()
        optimizer.parameter_ranges = {
            'gap_threshold': [10, 15, 20],
            'entry_offset': [1.0, 2.0, 3.0],
            'target_offset': [1.0, 2.0, 3.0],
            'initial_stop_loss': [40, 52, 70]
        }

        param_results = optimizer.threaded_parameter_optimization()
        print(f"Tested {len(param_results)} parameter combinations using threading")

        best_result = param_results.iloc[0]
        print(f"Best Sharpe: {best_result['sharpe_ratio']:.3f}")
        print(f"Best params: {best_result['parameters']}")

        # Restore original ranges
        optimizer.parameter_ranges = original_ranges

        elapsed = time.time() - start_time
        print(f"\nThreaded test completed successfully in {elapsed:.1f}s")

        return True

    except Exception as e:
        print(f"Threaded test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_threaded_optimizer()
    if success:
        print("\n" + "="*80)
        print("THREADED OPTIMIZER WORKS!")
        print("="*80)
        print("Threading provides parallel processing on Windows!")
        print("You can now run the full threaded optimization.")
    else:
        print("\n" + "="*80)
        print("THREADED OPTIMIZER FAILED!")
        print("="*80)