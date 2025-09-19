#!/usr/bin/env python3
"""
Monitor Rigorous Walk-Forward Optimization Progress

This script monitors the rigorous optimization process and provides updates.
"""

import os
import time
import glob
from datetime import datetime

def find_latest_results_dir():
    """Find the most recent rigorous optimization results directory."""
    pattern = "rigorous_walkforward_*"
    dirs = glob.glob(pattern)
    if not dirs:
        return None
    return max(dirs, key=os.path.getctime)

def check_optimization_progress():
    """Check the current progress of the rigorous optimization."""
    print("=" * 80)
    print("RIGOROUS WALK-FORWARD OPTIMIZATION PROGRESS MONITOR")
    print("=" * 80)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # Check for results directory
    results_dir = find_latest_results_dir()
    if results_dir:
        print(f"Latest results directory: {results_dir}")

        # List files in the results directory
        files = os.listdir(results_dir)
        files.sort()

        print(f"Files created so far: {len(files)}")
        if files:
            print("Progress files:")
            for file in files:
                file_path = os.path.join(results_dir, file)
                size = os.path.getsize(file_path)
                mod_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                print(f"   - {file} ({size:,} bytes, {mod_time.strftime('%H:%M:%S')})")
        else:
            print("   - No files created yet (optimization starting up)")

        print()

        # Check for specific progress indicators
        expected_files = [
            "period_1_results.csv",
            "period_2_results.csv",
            "period_3_results.csv",
            "period_4_results.csv",
            "period_5_results.csv",
            "period_6_results.csv",
            "period_7_results.csv",
            "parameter_evolution.csv",
            "stability_analysis.csv",
            "regime_analysis.csv",
            "final_summary.csv"
        ]

        completed_periods = 0
        for i, expected_file in enumerate(expected_files[:7]):  # First 7 are periods
            if expected_file in files:
                completed_periods += 1

        print(f"Walk-forward periods completed: {completed_periods}/7")

        # Progress percentage (periods are the main work)
        if completed_periods > 0:
            progress_pct = (completed_periods / 7) * 100
            print(f"Estimated progress: {progress_pct:.1f}%")

            # Estimate remaining time
            if completed_periods < 7:
                # Rough estimate: each period takes 20-40 minutes
                avg_time_per_period = 30  # minutes
                remaining_periods = 7 - completed_periods
                estimated_remaining = remaining_periods * avg_time_per_period
                hours = estimated_remaining // 60
                minutes = estimated_remaining % 60
                print(f"Estimated time remaining: ~{hours}h {minutes}m")
        else:
            print("Status: Starting up (loading data and initializing)")

    else:
        print("No rigorous optimization results directory found yet.")
        print("The optimization may still be initializing...")

    print()
    print("=" * 80)

def monitor_continuously():
    """Monitor the optimization continuously with periodic updates."""
    print("Starting continuous monitoring (updates every 30 minutes)")
    print("Press Ctrl+C to stop monitoring")
    print()

    try:
        while True:
            check_optimization_progress()
            print("Next update in 30 minutes...")
            print()
            time.sleep(30 * 60)  # 30 minutes

    except KeyboardInterrupt:
        print("\nMonitoring stopped.")

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--continuous":
        monitor_continuously()
    else:
        check_optimization_progress()