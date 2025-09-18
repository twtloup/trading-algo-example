#!/usr/bin/env python3
"""
Launch Rigorous Walk-Forward Analysis

This implements truly robust walk-forward testing to prevent overfitting.
"""

import time
from rigorous_walk_forward_optimizer import run_rigorous_walk_forward

def main():
    print("=" * 80)
    print("RIGOROUS WALK-FORWARD ANALYSIS")
    print("=" * 80)
    print()
    print("This analysis prevents overfitting through:")
    print("✓ Progressive parameter re-optimization")
    print("✓ Expanding training windows")
    print("✓ Out-of-sample validation")
    print("✓ True out-of-sample testing")
    print("✓ Parameter stability tracking")
    print("✓ Regime change detection")
    print()
    print("WARNING: This will take 2-4 hours to complete but provides")
    print("scientifically rigorous validation against overfitting.")
    print()

    confirm = input("Proceed with rigorous walk-forward analysis? (y/n): ").strip().lower()
    if confirm != 'y':
        print("Analysis cancelled.")
        return

    print("\nStarting rigorous walk-forward analysis...")
    print("=" * 80)

    start_time = time.time()

    try:
        results_dir = run_rigorous_walk_forward()

        end_time = time.time()
        duration = end_time - start_time
        hours = int(duration // 3600)
        minutes = int((duration % 3600) // 60)

        print(f"\n" + "=" * 80)
        print("RIGOROUS WALK-FORWARD ANALYSIS COMPLETED!")
        print("=" * 80)
        print(f"Runtime: {hours}h {minutes}m")
        print(f"Results saved to: {results_dir}")
        print("\nThis analysis provides true protection against parameter overfitting.")

    except Exception as e:
        print(f"\nError during analysis: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()