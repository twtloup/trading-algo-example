#!/usr/bin/env python3
"""
Complete comprehensive DAX optimization runner

This runs the FULL comprehensive optimization with ALL features:
- Parameter optimization (8,100 combinations)
- Monte Carlo validation (1,000 simulations)
- Walk-forward analysis (multiple time periods)
- Parameter stability analysis
- Regime change detection
- Statistical significance testing

Uses threading for Windows compatibility and speed.
"""

from complete_threaded_optimizer import CompleteThreadedKrautGapOptimizer
import time

def run_complete_comprehensive_optimization():
    """Run the complete comprehensive optimization automatically"""
    print("="*80)
    print("COMPLETE COMPREHENSIVE DAX OPTIMIZATION")
    print("="*80)
    print("Full-featured optimization with ALL advanced analysis techniques")
    print("Windows-compatible threading for maximum performance")
    print("Features: Parameter optimization, Monte Carlo, Walk-forward,")
    print("          Stability analysis, Regime detection, Statistical testing")
    print("="*80)

    start_time = time.time()

    try:
        # Create optimizer with full dataset and optimal settings
        print("Creating complete comprehensive optimizer...")
        optimizer = CompleteThreadedKrautGapOptimizer(
            sample_mode=False,          # Full dataset
            max_workers=None,           # Auto-detect optimal threads
            enable_progress_tracking=True
        )

        print("\nStarting complete comprehensive optimization...")
        print("This includes ALL features from the original comprehensive optimizer")
        print("but using threading instead of multiprocessing for Windows compatibility.")
        print()

        results = optimizer.complete_comprehensive_optimization()

        end_time = time.time()
        duration = end_time - start_time
        hours = int(duration // 3600)
        minutes = int((duration % 3600) // 60)

        print(f"\n" + "="*80)
        print("COMPLETE COMPREHENSIVE OPTIMIZATION SUCCESSFUL!")
        print("="*80)
        print(f"Total runtime: {hours}h {minutes}m")
        print(f"Threading speedup: ~{results['performance_metrics']['threading_speedup_estimate']:.1f}x")
        print(f"Results directory: {results['results_dir']}")

        # Detailed results summary
        print(f"\n" + "="*60)
        print("COMPREHENSIVE RESULTS SUMMARY")
        print("="*60)

        # Best parameters
        best_params = results['final_params']
        print(f"Best Parameters Found:")
        for param, value in best_params.items():
            print(f"  {param}: {value}")

        # Final performance
        final_metrics = results['final_metrics']
        print(f"\nFinal Performance Metrics:")
        print(f"  Total P&L: {final_metrics['total_pnl']:.2f} points")
        print(f"  Sharpe Ratio: {final_metrics['sharpe_ratio']:.3f}")
        print(f"  Win Rate: {final_metrics['win_rate']:.1f}%")
        print(f"  Max Drawdown: {final_metrics['max_drawdown']:.2f} points")
        print(f"  Total Trades: {final_metrics['total_trades']}")
        print(f"  Profit Factor: {final_metrics['profit_factor']:.2f}")
        print(f"  Target Hit Rate: {final_metrics['target_rate']:.1f}%")
        print(f"  Stop Loss Rate: {final_metrics['stop_rate']:.1f}%")

        # Analysis summary
        print(f"\nAdvanced Analysis Summary:")
        print(f"  Parameter combinations tested: {len(results['parameter_results']):,}")
        mc_results = results['monte_carlo_results']
        print(f"  Monte Carlo simulations: {mc_results.get('simulations_completed', 0):,}")
        print(f"  Monte Carlo mean Sharpe: {mc_results.get('mean_sharpe', 0):.3f}")
        print(f"  Walk-forward periods: {len(results['walk_forward_results'])}")

        # Statistical validation
        significance = results['statistical_significance']
        print(f"  Statistical significance: {'YES' if significance.get('significant', False) else 'NO'}")
        if significance.get('p_value'):
            print(f"  P-value: {significance['p_value']:.4f}")

        # Parameter stability
        stability_scores = results['stability_scores']
        if stability_scores:
            stable_params = [p for p, s in stability_scores.items() if s.get('stable', False)]
            print(f"  Stable parameters: {len(stable_params)}/{len(stability_scores)}")

        # Regime changes
        regime_changes = results['regime_changes']
        print(f"  Regime changes detected: {len(regime_changes)}")

        # Performance metrics
        perf = results['performance_metrics']
        print(f"\nOptimization Performance:")
        print(f"  Total time: {perf['total_time_seconds']:.1f}s")
        print(f"  Parameter optimization: {perf['parameter_time']:.1f}s")
        print(f"  Monte Carlo validation: {perf['monte_carlo_time']:.1f}s")
        print(f"  Walk-forward analysis: {perf['walk_forward_time']:.1f}s")
        print(f"  Threads used: {perf['threads_used']}")
        print(f"  Threading speedup: ~{perf['threading_speedup_estimate']:.1f}x")

        print(f"\n" + "="*80)
        print("ALL RESULTS SAVED TO FILES:")
        print("="*80)
        print(f"Results directory: {results['results_dir']}")
        print("Key files created:")
        print("  - complete_comprehensive_results.json (all results)")
        print("  - complete_parameter_results.csv (parameter optimization)")
        print("  - monte_carlo_results.json (Monte Carlo validation)")
        print("  - walk_forward_results.csv (walk-forward analysis)")
        print("  - optimization.log (detailed log)")

        return results

    except Exception as e:
        print(f"\nError during optimization: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    print("Starting COMPLETE comprehensive DAX optimization...")
    print("This will test 8,100+ parameter combinations with full analysis.")
    print("Expected runtime: 15-45 minutes depending on your system.")
    print("All CPU cores will be utilized via threading.")
    print()

    # Ask for confirmation before starting
    try:
        confirm = input("Do you want to proceed with the COMPLETE comprehensive optimization? (y/n): ").strip().lower()
        if confirm != 'y':
            print("Optimization cancelled.")
            exit()
    except EOFError:
        print("No input detected. Starting optimization automatically...")

    print("\nStarting complete comprehensive optimization...")
    results = run_complete_comprehensive_optimization()

    if results:
        print(f"\n🎉 SUCCESS! Complete comprehensive optimization finished!")
        print(f"All advanced analysis completed and saved to: {results['results_dir']}")
        print("\nThis gives you the same results as the comprehensive optimizer,")
        print("but actually works on Windows with threading instead of multiprocessing!")
    else:
        print("\n❌ FAILED! Optimization encountered errors. Check the output above.")