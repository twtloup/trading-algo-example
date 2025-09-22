#!/usr/bin/env python3
"""
Check Optimization Progress

Monitor the progress of the mathematical constraint optimization.
"""

import os
import time
from datetime import datetime

def check_progress():
    """Check the progress of optimization"""
    print("MATHEMATICAL OPTIMIZATION PROGRESS CHECK")
    print("="*60)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # Check for new results directories
    results_dirs = [d for d in os.listdir('.') if d.startswith('optimization_results_')]
    if results_dirs:
        latest_dir = sorted(results_dirs)[-1]
        print(f"Latest results directory: {latest_dir}")

        # Check what files exist
        files_in_dir = os.listdir(latest_dir)
        print(f"Files created so far: {len(files_in_dir)}")

        # Look for key files that indicate progress
        key_files = [
            'gap_threshold_optimization.csv',
            'entry_offset_optimization.csv',
            'target_offset_optimization.csv',
            'initial_stop_loss_optimization.csv',
            'core_params_optimization.csv',
            'eleven_am_params_optimization.csv',
            'final_optimized_params.json',
            'final_performance_metrics.csv'
        ]

        print("\nProgress indicators:")
        for key_file in key_files:
            if key_file in files_in_dir:
                file_path = os.path.join(latest_dir, key_file)
                size = os.path.getsize(file_path)
                mod_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                print(f"   ✓ {key_file} ({size:,} bytes, {mod_time.strftime('%H:%M:%S')})")
            else:
                print(f"   - {key_file} (not yet created)")

        # Try to estimate progress
        completed_stages = 0
        if 'initial_stop_loss_optimization.csv' in files_in_dir:
            completed_stages = 1
            print(f"\n   Stage 1 (Individual parameters): COMPLETED")

        if 'core_params_optimization.csv' in files_in_dir:
            completed_stages = 2
            print(f"   Stage 2 (Multi-parameter): COMPLETED")

        if 'walk_forward_analysis.csv' in files_in_dir:
            completed_stages = 3
            print(f"   Stage 3 (Walk-forward): COMPLETED")

        if 'permutation_test_results.json' in files_in_dir:
            completed_stages = 4
            print(f"   Stage 4 (Permutation testing): COMPLETED")

        if completed_stages < 4:
            print(f"\n   Currently on Stage {completed_stages + 1}/4")

    else:
        print("No optimization results directory found yet.")
        print("Optimization may still be in data loading phase.")

    print("\n" + "="*60)

if __name__ == "__main__":
    check_progress()