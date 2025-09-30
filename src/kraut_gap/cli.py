#!/usr/bin/env python3
"""
Command Line Interface for Enhanced Kraut Gap Trading System
"""

import sys
import argparse
import time
from pathlib import Path

from .optimization.enhanced_optimizer import EnhancedKrautGapOptimizer, OptimizationConfig


def create_parser():
    """Create command line argument parser"""
    parser = argparse.ArgumentParser(
        description="Enhanced Kraut Gap Trading System - Professional Quantitative Trading",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Quick optimization with sample data
  kraut-gap-optimize --sample-months 2 --trials 20

  # Full optimization with risk management
  kraut-gap-optimize --enable-risk-management --max-workers 4

  # Bayesian optimization with custom parameters
  kraut-gap-optimize --use-bayesian --trials 100 --initial-capital 100000
        """
    )

    # Data options
    data_group = parser.add_argument_group('Data Options')
    data_group.add_argument(
        '--sample-mode', action='store_true',
        help='Use sample mode for testing (faster)'
    )
    data_group.add_argument(
        '--sample-months', type=int, default=6,
        help='Number of months to sample (default: 6)'
    )
    data_group.add_argument(
        '--data-path', type=str, default='dukas_copy',
        help='Path to data directory (default: dukas_copy)'
    )

    # Optimization options
    opt_group = parser.add_argument_group('Optimization Options')
    opt_group.add_argument(
        '--use-bayesian', action='store_true', default=True,
        help='Use Bayesian optimization (default: True)'
    )
    opt_group.add_argument(
        '--trials', type=int, default=50,
        help='Number of optimization trials (default: 50)'
    )
    opt_group.add_argument(
        '--max-workers', type=int, default=None,
        help='Maximum worker processes (default: auto-detect)'
    )

    # Risk management options
    risk_group = parser.add_argument_group('Risk Management Options')
    risk_group.add_argument(
        '--enable-risk-management', action='store_true',
        help='Enable advanced risk management'
    )
    risk_group.add_argument(
        '--initial-capital', type=float, default=100000,
        help='Initial capital for risk calculations (default: 100000)'
    )
    risk_group.add_argument(
        '--max-position-size', type=float, default=0.2,
        help='Maximum position size as fraction (default: 0.2)'
    )
    risk_group.add_argument(
        '--target-volatility', type=float, default=0.15,
        help='Target portfolio volatility (default: 0.15)'
    )

    # Output options
    output_group = parser.add_argument_group('Output Options')
    output_group.add_argument(
        '--output-dir', type=str, default='results',
        help='Output directory for results (default: results)'
    )
    output_group.add_argument(
        '--verbose', action='store_true',
        help='Enable verbose output'
    )
    output_group.add_argument(
        '--quiet', action='store_true',
        help='Reduce output (overrides verbose)'
    )

    return parser


def main():
    """Main CLI entry point"""
    parser = create_parser()
    args = parser.parse_args()

    # Configure output level
    if args.quiet:
        enable_progress = False
        profiling = False
    else:
        enable_progress = True
        profiling = args.verbose

    # Create optimization configuration
    config = OptimizationConfig(
        sample_mode=args.sample_mode,
        sample_months=args.sample_months,
        data_directory=args.data_path,
        use_bayesian_optimization=args.use_bayesian,
        n_trials=args.trials,
        max_workers=args.max_workers,
        enable_risk_management=args.enable_risk_management,
        initial_capital=args.initial_capital,
        max_position_size=args.max_position_size,
        target_volatility=args.target_volatility,
        results_directory=args.output_dir,
        enable_progress_tracking=enable_progress,
        profiling_enabled=profiling,
        create_results_dir=True
    )

    print("=" * 80)
    print("ENHANCED KRAUT GAP TRADING SYSTEM")
    print("Professional Quantitative Trading Optimization")
    print("=" * 80)
    print()

    if not args.quiet:
        print("Configuration:")
        print(f"  Sample mode: {config.sample_mode}")
        if config.sample_mode:
            print(f"  Sample months: {config.sample_months}")
        print(f"  Bayesian optimization: {config.use_bayesian_optimization}")
        print(f"  Optimization trials: {config.n_trials}")
        print(f"  Max workers: {config.max_workers or 'auto-detect'}")
        print(f"  Risk management: {config.enable_risk_management}")
        if config.enable_risk_management:
            print(f"  Initial capital: ${config.initial_capital:,.0f}")
            print(f"  Max position size: {config.max_position_size:.1%}")
        print()

    try:
        # Initialize optimizer
        start_time = time.time()

        if not args.quiet:
            print("Initializing enhanced optimizer...")

        optimizer = EnhancedKrautGapOptimizer(config)
        init_time = time.time() - start_time

        if not args.quiet:
            print(f"✓ Optimizer initialized in {init_time:.2f}s")
            if optimizer.preprocessed_data:
                print(f"✓ Loaded {len(optimizer.preprocessed_data)} trading days")
            print()

        # Run optimization
        if not args.quiet:
            print("Starting optimization process...")
            print()

        opt_start_time = time.time()

        if config.use_bayesian_optimization:
            best_params = optimizer.bayesian_optimization(n_trials=config.n_trials)
        else:
            best_params = optimizer._coarse_grid_search()

        opt_time = time.time() - opt_start_time

        # Calculate final results
        final_trades = optimizer.backtest_strategy_vectorized(best_params)
        final_metrics = optimizer.calculate_comprehensive_metrics_optimized(final_trades)

        # Display results
        print("=" * 80)
        print("OPTIMIZATION RESULTS")
        print("=" * 80)
        print()

        print("Optimal Parameters:")
        for param, value in best_params.items():
            print(f"  {param}: {value}")
        print()

        print("Performance Metrics:")
        print(f"  Total trades: {len(final_trades)}")
        print(f"  Win rate: {final_metrics['win_rate']:.1f}%")
        print(f"  Sharpe ratio: {final_metrics['sharpe_ratio']:.3f}")
        print(f"  Total return: {final_metrics['total_return']:.2f}%")
        print(f"  Max drawdown: {final_metrics['max_drawdown']:.2f}%")
        print(f"  Profit factor: {final_metrics.get('profit_factor', 0):.2f}")
        print()

        print("Performance Summary:")
        print(f"  Optimization time: {opt_time:.2f} seconds")
        print(f"  Total execution time: {time.time() - start_time:.2f} seconds")

        # Risk management summary
        if optimizer.risk_manager and final_trades:
            risk_metrics = optimizer.calculate_risk_adjusted_metrics(final_trades)
            if 'error' not in risk_metrics:
                print()
                print("Risk Management Summary:")
                print(f"  Kelly fraction: {risk_metrics['kelly_fraction']:.3f}")
                print(f"  Recommended position: {risk_metrics['optimal_position_size']:.1%}")
                print(f"  VaR (95%): {risk_metrics['var_95']:.1%}")
                print(f"  Risk violations: {len(risk_metrics['risk_violations'])}")

        print()
        print("=" * 80)
        print("OPTIMIZATION COMPLETED SUCCESSFULLY!")
        print("=" * 80)

        return 0

    except KeyboardInterrupt:
        print("\nOptimization interrupted by user")
        return 1

    except Exception as e:
        print(f"\nError during optimization: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())