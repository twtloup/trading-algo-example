#!/usr/bin/env python3
"""
Quick start script for Enhanced Kraut Gap Optimization

This script provides a simple way to run the optimization
with recommended settings.
"""

import sys
import os
import time

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from kraut_gap.optimization.enhanced_optimizer import EnhancedKrautGapOptimizer, OptimizationConfig


def run_quick_optimization():
    """Run a quick optimization for testing"""
    print("=" * 80)
    print("ENHANCED KRAUT GAP TRADING SYSTEM - QUICK OPTIMIZATION")
    print("=" * 80)

    # Configuration for quick testing
    config = OptimizationConfig(
        sample_mode=True,           # Use sample data for faster testing
        sample_months=2,            # 2 months of data
        max_workers=2,              # Use 2 CPU cores
        enable_risk_management=True, # Enable Kelly Criterion & risk controls
        initial_capital=100000,     # $100k starting capital
        max_position_size=0.15,     # Max 15% position size
        enable_progress_tracking=True,
        create_results_dir=True     # Save results to files
    )

    n_trials = 25  # 25 optimization trials

    print("Configuration:")
    print(f"  Sample mode: {config.sample_mode} ({config.sample_months} months)")
    print(f"  Optimization trials: {n_trials}")
    print(f"  Risk management: {config.enable_risk_management}")
    print(f"  Initial capital: ${config.initial_capital:,}")
    print(f"  Max workers: {config.max_workers}")
    print()

    try:
        # Initialize and run optimizer
        print("Initializing Enhanced Kraut Gap Optimizer...")
        start_time = time.time()

        optimizer = EnhancedKrautGapOptimizer(config)
        init_time = time.time() - start_time

        print(f"Optimizer initialized in {init_time:.2f}s")
        if optimizer.preprocessed_data:
            print(f"Loaded {len(optimizer.preprocessed_data)} trading days")
        print()

        # Run Bayesian optimization
        print("Starting Bayesian optimization...")
        opt_start = time.time()

        best_params = optimizer.bayesian_optimization(n_trials=n_trials)

        opt_time = time.time() - opt_start
        print(f"Optimization completed in {opt_time:.2f}s")
        print()

        # Test optimized strategy
        print("Testing optimized strategy...")
        final_trades = optimizer.backtest_strategy_vectorized(best_params)
        final_metrics = optimizer.calculate_comprehensive_metrics_optimized(final_trades)

        # Display results
        print("=" * 80)
        print("OPTIMIZATION RESULTS")
        print("=" * 80)

        print("Best Parameters Found:")
        for param, value in best_params.items():
            if isinstance(value, float):
                print(f"  {param}: {value:.2f}")
            else:
                print(f"  {param}: {value}")
        print()

        print("Strategy Performance:")
        print(f"  Total trades: {len(final_trades)}")
        if len(final_trades) > 0:
            print(f"  Win rate: {final_metrics['win_rate']:.1f}%")
            print(f"  Total PnL: {final_metrics['total_pnl']:.2f} points")
            print(f"  Sharpe ratio: {final_metrics['sharpe_ratio']:.3f}")
            print(f"  Max drawdown: {final_metrics['max_drawdown']:.2f} points")
            print(f"  Profit factor: {final_metrics.get('profit_factor', 'N/A')}")
        else:
            print(f"  [INFO] No trades found in sample period - gap threshold too high or insufficient data")
        print()

        # Risk management results
        if optimizer.risk_manager and final_trades and len(final_trades) > 0:
            print("Risk Management Analysis:")
            risk_metrics = optimizer.calculate_risk_adjusted_metrics(final_trades)

            if 'error' not in risk_metrics:
                print(f"  Kelly fraction: {risk_metrics.get('kelly_fraction', 0):.3f}")
                print(f"  Recommended position size: {risk_metrics.get('optimal_position_size', 0):.1%}")
                print(f"  VaR (95%): {risk_metrics.get('var_95', 0):.1%}")
                print(f"  Risk violations: {len(risk_metrics.get('risk_violations', []))}")
                print(f"  Trading recommendation: {risk_metrics.get('trading_recommendation', 'N/A')[:80]}...")

        print()
        print("=" * 80)
        print("OPTIMIZATION COMPLETED SUCCESSFULLY!")
        print("=" * 80)

        return True

    except Exception as e:
        print(f"Error during optimization: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_full_optimization():
    """Run full optimization with all data and save comprehensive results"""
    print("=" * 80)
    print("ENHANCED KRAUT GAP TRADING SYSTEM - FULL OPTIMIZATION")
    print("=" * 80)

    # Configuration for full optimization
    config = OptimizationConfig(
        sample_mode=False,          # Use all available data
        max_workers=4,              # Use more CPU cores
        enable_risk_management=True,
        initial_capital=100000,
        max_position_size=0.2,
        target_volatility=0.15,
        enable_progress_tracking=True,
        create_results_dir=True     # This will create timestamped results directory
    )

    n_trials = 100  # More optimization trials

    print("Configuration:")
    print(f"  Sample mode: {config.sample_mode}")
    print(f"  Optimization trials: {n_trials}")
    print(f"  Max workers: {config.max_workers}")
    print(f"  Risk management: {config.enable_risk_management}")
    print()

    try:
        print("Initializing optimizer...")
        optimizer = EnhancedKrautGapOptimizer(config)
        print(f"Loaded {len(optimizer.preprocessed_data)} trading days")
        print()

        # Run Bayesian optimization
        print("Starting Bayesian optimization...")
        best_params = optimizer.bayesian_optimization(n_trials=n_trials)
        print()

        # Test with best parameters
        print("Running final backtest with optimized parameters...")
        final_trades = optimizer.backtest_strategy_vectorized(best_params)
        final_metrics = optimizer.calculate_comprehensive_metrics_optimized(final_trades)
        print(f"Generated {len(final_trades)} trades")
        print()

        # Statistical validation
        validation_results = None
        if optimizer.statistical_validator and final_trades:
            print("Running statistical validation...")
            validation_results = optimizer.run_statistical_validation(
                strategy_trades=final_trades,
                n_strategies_tested=100
            )

            if 'error' not in validation_results:
                summary = validation_results['validation_summary']
                print(f"Validation score: {summary['validation_score']:.3f}")
                print(f"Overall significant: {summary['overall_significant']}")
            print()

        # Risk analysis
        risk_metrics = None
        if optimizer.risk_manager and final_trades:
            print("Running risk analysis...")
            risk_metrics = optimizer.calculate_risk_adjusted_metrics(final_trades)
            if 'error' not in risk_metrics:
                print(f"Kelly fraction: {risk_metrics.get('kelly_fraction', 0):.3f}")
                print(f"Optimal position size: {risk_metrics.get('optimal_position_size', 0):.1%}")
            print()

        # Save comprehensive results
        print("Saving comprehensive results...")
        results_package = {
            'best_parameters': best_params,
            'final_metrics': final_metrics,
            'final_trades': final_trades,
            'trade_count': len(final_trades),
            'statistical_validation': validation_results,
            'risk_metrics': risk_metrics,
            'total_trading_days': len(optimizer.preprocessed_data)
        }

        optimizer._save_optimization_results(results_package)
        print(f"Results saved to: {optimizer.results_dir}")
        print()

        # Display summary
        print("=" * 80)
        print("OPTIMIZATION RESULTS SUMMARY")
        print("=" * 80)
        print(f"Best Sharpe ratio: {final_metrics['sharpe_ratio']:.3f}")
        print(f"Total trades: {len(final_trades)}")
        print(f"Win rate: {final_metrics['win_rate']:.1f}%")
        print(f"Total PnL: {final_metrics['total_pnl']:+.2f} points")
        print(f"Profit factor: {final_metrics.get('profit_factor', 0):.2f}")
        print(f"Max drawdown: {final_metrics['max_drawdown']:.2f} points")
        print()
        print(f"Results directory: {optimizer.results_dir}")
        print("=" * 80)

        return True

    except Exception as e:
        print(f"\nError during full optimization: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("Enhanced Kraut Gap Trading System")
    print("Choose optimization type:")
    print("1. Quick optimization (2 months, 25 trials) - Recommended for testing")
    print("2. Full optimization (all data, 100 trials) - For production")
    print()

    choice = input("Enter choice (1 or 2) [default: 1]: ").strip()

    if choice == "2":
        success = run_full_optimization()
    else:
        success = run_quick_optimization()

    if success:
        print("\nOptimization completed successfully!")
        print("Check the results directory for detailed output files.")
    else:
        print("\nOptimization failed. Please check the error messages above.")

    sys.exit(0 if success else 1)