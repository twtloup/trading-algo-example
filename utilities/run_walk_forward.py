#!/usr/bin/env python3
"""
Run Walk-Forward Analysis

This script executes proper walk-forward optimization to provide
realistic out-of-sample performance expectations and prevent overfitting.
"""

import sys
from pathlib import Path

# Add src to path (go up to project root first)
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from kraut_gap.optimization.walk_forward_optimizer import (
    WalkForwardOptimizer,
    WalkForwardConfig
)


def main():
    print("=" * 80)
    print("WALK-FORWARD OPTIMIZATION ANALYSIS")
    print("=" * 80)
    print()
    print("This analysis prevents overfitting through:")
    print("  [+] Time-based train/test splits (no data leakage)")
    print("  [+] Progressive parameter optimization")
    print("  [+] Out-of-sample validation")
    print("  [+] Parameter stability tracking")
    print("  [+] Performance degradation analysis")
    print()
    print("Expected runtime: 30-60 minutes")
    print()

    # Configuration
    config = WalkForwardConfig(
        train_period_years=2,
        test_period_years=1,
        window_type="expanding",  # Use expanding window
        n_trials_per_window=50,   # 50 Bayesian trials per window
        min_train_trades=30,
        min_test_trades=10,
        stability_threshold=0.3,
        max_workers=2,
        enable_progress_tracking=True
    )

    print("Configuration:")
    print(f"  Train period: {config.train_period_years} years")
    print(f"  Test period: {config.test_period_years} year")
    print(f"  Window type: {config.window_type}")
    print(f"  Optimization trials per window: {config.n_trials_per_window}")
    print()

    try:
        # Create optimizer
        optimizer = WalkForwardOptimizer(config)

        # Run full analysis
        results = optimizer.run_walk_forward_analysis()

        # Display summary
        print("\n" + "=" * 80)
        print("WALK-FORWARD ANALYSIS RESULTS")
        print("=" * 80)
        print()
        print(f"Number of windows: {len(results.windows)}")
        print()
        print("Aggregate Performance:")
        print(f"  Average In-Sample Sharpe:     {results.avg_in_sample_sharpe:.3f}")
        print(f"  Average Out-of-Sample Sharpe: {results.avg_out_of_sample_sharpe:.3f}")
        print(f"  Performance Degradation:      {results.performance_degradation:+.1f}%")
        print()
        print("Parameter Stability (Coefficient of Variation):")
        for param, cv in results.parameter_stability.items():
            status = "[OK] Stable" if cv < config.stability_threshold else "[!] Unstable"
            print(f"  {param:20s}: {cv:.3f} {status}")
        print()
        print("Assessment:")
        print(f"  Profitable OOS: {'[YES]' if results.is_profitable_oos else '[NO]'}")
        print(f"  Parameters Stable: {'[YES]' if results.is_parameters_stable else '[NO]'}")
        print()
        print("Recommendation:")
        print(f"  {results.recommendation}")
        print()
        print(f"Detailed results saved to: {optimizer.results_dir}")
        print("=" * 80)

        return 0

    except Exception as e:
        print(f"\nError during walk-forward analysis: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
