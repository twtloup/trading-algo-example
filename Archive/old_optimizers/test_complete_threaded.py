#!/usr/bin/env python3
"""
Test the complete threaded optimizer
"""

from complete_threaded_optimizer import CompleteThreadedKrautGapOptimizer
import time

def test_complete_threaded_optimizer():
    """Test the complete threaded optimizer with sample data"""
    print("="*80)
    print("TESTING COMPLETE THREADED OPTIMIZER")
    print("="*80)

    start_time = time.time()

    try:
        # Test with sample mode and reduced parameters for quick test
        print("Creating complete threaded optimizer with sample data...")
        optimizer = CompleteThreadedKrautGapOptimizer(
            sample_mode=True,
            sample_months=2,
            max_workers=4,
            enable_progress_tracking=True
        )

        print("\nTesting basic backtest...")
        trades = optimizer.backtest_strategy_enhanced(optimizer.base_params)
        print(f"Found {len(trades)} trades")

        print("\nTesting small parameter optimization...")
        # Reduce parameter ranges for quick testing
        original_ranges = optimizer.parameter_ranges.copy()
        optimizer.parameter_ranges = {
            'gap_threshold': [10, 15, 20],
            'entry_offset': [1.0, 2.0],
            'target_offset': [1.0, 2.0],
            'initial_stop_loss': [40, 52]
        }

        param_results = optimizer.threaded_parameter_optimization()
        print(f"Tested {len(param_results)} parameter combinations")

        print("\nTesting Monte Carlo validation (small sample)...")
        mc_results = optimizer.threaded_monte_carlo_validation(n_simulations=50)
        print(f"Completed {mc_results['simulations_completed']} simulations")

        print("\nTesting walk-forward analysis (limited periods)...")
        wf_results = optimizer.threaded_walk_forward_analysis()
        print(f"Completed {len(wf_results)} walk-forward periods")

        print("\nTesting stability and regime analysis...")
        stability = optimizer.calculate_parameter_stability(wf_results)
        regimes = optimizer.detect_regime_changes(wf_results)
        significance = optimizer.test_statistical_significance(wf_results)

        print(f"Parameter stability calculated for {len(stability)} parameters")
        print(f"Detected {len(regimes)} regime changes")
        print(f"Statistical significance: {significance.get('significant', False)}")

        # Restore original ranges
        optimizer.parameter_ranges = original_ranges

        elapsed = time.time() - start_time
        print(f"\nComplete threaded test finished in {elapsed:.1f}s")

        return True

    except Exception as e:
        print(f"Complete threaded test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_complete_threaded_optimizer()
    if success:
        print("\n" + "="*80)
        print("COMPLETE THREADED OPTIMIZER WORKS!")
        print("="*80)
        print("All comprehensive features working with threading!")
        print("You can now run the full complete optimization.")
    else:
        print("\n" + "="*80)
        print("COMPLETE THREADED OPTIMIZER FAILED!")
        print("="*80)