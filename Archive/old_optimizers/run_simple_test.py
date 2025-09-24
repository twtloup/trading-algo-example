#!/usr/bin/env python3
"""
Test script for the simple optimizer
"""

from simple_optimizer import SimpleKrautGapOptimizer
import time

def test_simple_optimizer():
    """Test the simple optimizer with sample data"""
    print("="*80)
    print("TESTING SIMPLE OPTIMIZER")
    print("="*80)

    start_time = time.time()

    try:
        # Test with sample mode
        print("Creating optimizer with sample data...")
        optimizer = SimpleKrautGapOptimizer(sample_mode=True, sample_months=3)

        print("\nTesting basic backtest...")
        trades = optimizer.backtest_strategy_enhanced(optimizer.base_params)
        print(f"Found {len(trades)} trades")

        if trades:
            print("Sample trade:", trades[0])

        print("\nTesting metrics calculation...")
        metrics = optimizer.calculate_comprehensive_metrics(trades)
        print(f"Total PnL: {metrics['total_pnl']:.2f}")
        print(f"Sharpe Ratio: {metrics['sharpe_ratio']:.3f}")
        print(f"Win Rate: {metrics['win_rate']:.1f}%")

        print("\nTesting small parameter optimization...")
        # Reduce parameter ranges for quick testing
        original_ranges = optimizer.parameter_ranges.copy()
        optimizer.parameter_ranges = {
            'gap_threshold': [10, 15, 20],
            'entry_offset': [1.0, 2.0, 3.0],
            'target_offset': [1.0, 2.0, 3.0],
            'initial_stop_loss': [40, 52, 70]
        }

        param_results = optimizer.optimize_parameters_simple()
        print(f"Tested {len(param_results)} parameter combinations")

        best_result = param_results.iloc[0]
        print(f"Best Sharpe: {best_result['sharpe_ratio']:.3f}")
        print(f"Best params: {best_result['parameters']}")

        # Restore original ranges
        optimizer.parameter_ranges = original_ranges

        elapsed = time.time() - start_time
        print(f"\nTest completed successfully in {elapsed:.1f}s")

        return True

    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_simple_optimizer()
    if success:
        print("\n" + "="*80)
        print("SIMPLE OPTIMIZER WORKS!")
        print("="*80)
        print("You can now run the full optimization with:")
        print("python simple_optimizer.py")
    else:
        print("\n" + "="*80)
        print("SIMPLE OPTIMIZER FAILED!")
        print("="*80)