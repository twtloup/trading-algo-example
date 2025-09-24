#!/usr/bin/env python3
"""
Full optimization runner for the Kraut Gap strategy

This script runs the complete optimization automatically without user input.
It's designed to work on Windows without multiprocessing issues.
"""

from simple_optimizer import SimpleKrautGapOptimizer
import time

def run_full_optimization():
    """Run the full optimization automatically"""
    print("="*80)
    print("FULL KRAUT GAP OPTIMIZATION")
    print("="*80)
    print("Running comprehensive optimization on the complete dataset")
    print("Single-threaded execution for Windows compatibility")
    print("="*80)

    start_time = time.time()

    try:
        # Create optimizer with full dataset
        print("Loading complete dataset...")
        optimizer = SimpleKrautGapOptimizer(sample_mode=False)

        print("\nStarting comprehensive optimization...")
        results = optimizer.comprehensive_optimization()

        end_time = time.time()
        duration = end_time - start_time
        hours = int(duration // 3600)
        minutes = int((duration % 3600) // 60)

        print(f"\n" + "="*80)
        print("OPTIMIZATION COMPLETED SUCCESSFULLY!")
        print("="*80)
        print(f"Total runtime: {hours}h {minutes}m")
        print(f"Results saved to: {results['results_dir']}")

        # Print key results
        print(f"\nBest Parameters Found:")
        best_params = results['best_params']
        for param, value in best_params.items():
            print(f"  {param}: {value}")

        print(f"\nFinal Performance Metrics:")
        final_metrics = results['final_metrics']
        print(f"  Total P&L: {final_metrics['total_pnl']:.2f} points")
        print(f"  Sharpe Ratio: {final_metrics['sharpe_ratio']:.3f}")
        print(f"  Win Rate: {final_metrics['win_rate']:.1f}%")
        print(f"  Max Drawdown: {final_metrics['max_drawdown']:.2f} points")
        print(f"  Total Trades: {final_metrics['total_trades']}")
        print(f"  Profit Factor: {final_metrics['profit_factor']:.2f}")

        print(f"\nOptimization Performance:")
        print(f"  Parameter combinations tested: {len(results['parameter_results']):,}")
        print(f"  Walk-forward periods: {len(results['walk_forward_results'])}")
        print(f"  Total optimization time: {duration:.1f}s")

        return results

    except Exception as e:
        print(f"\nError during optimization: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    print("Starting full DAX optimization...")
    print("This will test thousands of parameter combinations.")
    print("Expected runtime: 30-60 minutes depending on your system.")
    print()

    # Ask for confirmation before starting
    try:
        confirm = input("Do you want to proceed with the full optimization? (y/n): ").strip().lower()
        if confirm != 'y':
            print("Optimization cancelled.")
            exit()
    except EOFError:
        print("No input detected. Starting optimization automatically...")

    results = run_full_optimization()

    if results:
        print(f"\nAll results and charts saved to: {results['results_dir']}")
        print("Check the CSV files for detailed parameter analysis.")
    else:
        print("Optimization failed. Check the error messages above.")