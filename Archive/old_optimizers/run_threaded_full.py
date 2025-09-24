#!/usr/bin/env python3
"""
Full threaded optimization runner

Runs the complete DAX optimization using threading for Windows compatibility.
"""

from threaded_optimizer import ThreadedKrautGapOptimizer
import time

def run_threaded_full_optimization():
    """Run the full optimization using threading"""
    print("="*80)
    print("FULL THREADED DAX OPTIMIZATION")
    print("="*80)
    print("Running comprehensive optimization with threading")
    print("Windows-compatible parallel processing")
    print("="*80)

    start_time = time.time()

    try:
        # Create optimizer with full dataset and optimal threading
        print("Creating threaded optimizer with full dataset...")
        optimizer = ThreadedKrautGapOptimizer(
            sample_mode=False,  # Full dataset
            max_workers=12,     # Use more threads for full optimization
            enable_progress_tracking=True
        )

        print("\nStarting comprehensive threaded optimization...")
        results = optimizer.comprehensive_threaded_optimization()

        end_time = time.time()
        duration = end_time - start_time
        hours = int(duration // 3600)
        minutes = int((duration % 3600) // 60)

        print(f"\n" + "="*80)
        print("THREADED OPTIMIZATION COMPLETED SUCCESSFULLY!")
        print("="*80)
        print(f"Total runtime: {hours}h {minutes}m")
        print(f"Threading speedup: {results.get('threading_speedup', 'Unknown')}")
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
        print(f"  Total optimization time: {duration:.1f}s")
        print(f"  Performance improvement vs single-thread: {results.get('threading_speedup', 'Unknown')}")

        return results

    except Exception as e:
        print(f"\nError during optimization: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    print("Starting full DAX optimization with threading...")
    print("This will test thousands of parameter combinations using all CPU cores.")
    print("Expected runtime: 10-20 minutes with threading speedup.")
    print()

    # Ask for confirmation before starting
    try:
        confirm = input("Do you want to proceed with the full threaded optimization? (y/n): ").strip().lower()
        if confirm != 'y':
            print("Optimization cancelled.")
            exit()
    except EOFError:
        print("No input detected. Starting optimization automatically...")

    results = run_threaded_full_optimization()

    if results:
        print(f"\nAll results and analysis saved to: {results['results_dir']}")
        print("Check the CSV files for detailed parameter analysis.")
        print("Threading has significantly accelerated the optimization process!")
    else:
        print("Optimization failed. Check the error messages above.")