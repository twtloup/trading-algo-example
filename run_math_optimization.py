#!/usr/bin/env python3
"""
Run Mathematical Optimization - Non-interactive

Automatically runs the mathematically-constrained optimization without user prompts.
"""

import time
import json
from mathematically_constrained_optimizer import MathematicallyConstrainedOptimizer
from mathematical_constraint_validator import validate_mathematical_possibility

def run_mathematical_optimization_auto():
    """Run optimization with only mathematical constraints (non-interactive)"""
    print("="*80)
    print("MATHEMATICAL CONSTRAINT OPTIMIZATION - AUTO RUN")
    print("="*80)
    print("Constraints enforced:")
    print("- eleven_am_loss_threshold <= initial_stop_loss (rule must be reachable)")
    print("- eleven_am_tight_stop <= initial_stop_loss (must be able to tighten)")
    print()
    print("All other combinations allowed - let performance data decide!")
    print()

    print("Starting mathematically-constrained optimization...")
    print("="*80)

    start_time = time.time()

    try:
        # Initialize mathematically-constrained optimizer
        optimizer = MathematicallyConstrainedOptimizer()

        # Test validation with known impossible combination
        print("Testing validation with known impossible parameters...")
        test_params = {
            'gap_threshold': 28, 'entry_offset': 0.5, 'target_offset': 0.5,
            'initial_stop_loss': 20, 'eleven_am_profit_threshold': 4,
            'eleven_am_loss_threshold': 39, 'eleven_am_tight_stop': 8
        }

        valid, reason = optimizer.validate_parameters(test_params)
        print(f"Known impossible params: {valid} ({reason})")

        if valid:
            print("ERROR: Validator should have rejected these parameters!")
            return

        print("Validation working correctly")
        print()

        # Run the optimization
        print("Running mathematically-constrained optimization...")
        print("This will explore the full space of implementable parameters")
        print()

        optimizer.comprehensive_optimization()

        end_time = time.time()
        duration = end_time - start_time
        hours = int(duration // 3600)
        minutes = int((duration % 3600) // 60)

        print(f"\n" + "="*80)
        print("MATHEMATICAL CONSTRAINT OPTIMIZATION COMPLETED!")
        print("="*80)
        print(f"Runtime: {hours}h {minutes}m")
        print(f"Results saved to: {optimizer.results_dir}")

        # Load and validate final parameters
        with open(f"{optimizer.results_dir}/final_optimized_params.json", 'r') as f:
            final_params = json.load(f)

        valid, reason = validate_mathematical_possibility(final_params)
        print(f"\nFinal parameters validation: {valid}")
        if not valid:
            print(f"ERROR: Final parameters are mathematically impossible: {reason}")
            return False
        else:
            print("All parameter combinations are mathematically implementable!")

        print(f"\nOptimized parameters:")
        for key, value in final_params.items():
            print(f"   {key}: {value}")

        print(f"\nReady for implementation - all rules can actually trigger!")

        return True

    except Exception as e:
        print(f"\nError during optimization: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = run_mathematical_optimization_auto()
    if success:
        print("\n" + "="*80)
        print("SUCCESS: Mathematical optimization completed with valid parameters!")
        print("="*80)
    else:
        print("\n" + "="*80)
        print("FAILED: Optimization did not complete successfully")
        print("="*80)