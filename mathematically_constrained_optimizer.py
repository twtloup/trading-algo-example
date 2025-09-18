#!/usr/bin/env python3
"""
Mathematically Constrained Kraut Gap Optimizer

This optimizer enforces ONLY mathematical constraints, allowing full exploration
of all implementable parameter combinations based on actual performance data.
"""

import time
import os
from comprehensive_optimizer import ComprehensiveKrautGapOptimizer
from mathematical_constraint_validator import validate_mathematical_possibility

class MathematicallyConstrainedOptimizer(ComprehensiveKrautGapOptimizer):
    """
    Enhanced optimizer that enforces only mathematical constraints
    """

    def __init__(self):
        super().__init__()

        # Expand parameter ranges to explore full mathematical space
        self.parameter_ranges = {
            'gap_threshold': list(range(5, 41, 2)),  # 5-40 points, step 2 (18 values)
            'entry_offset': [i*0.5 for i in range(1, 21)],  # 0.5-10.0 points (20 values)
            'target_offset': [i*0.5 for i in range(1, 41)],  # 0.5-20.0 points (40 values)
            'initial_stop_loss': list(range(15, 101, 3)),  # 15-100 points, step 3 (29 values)
            'eleven_am_profit_threshold': list(range(1, 31, 1)),  # 1-30 points (30 values)
            'eleven_am_loss_threshold': list(range(5, 101, 3)),  # 5-100 points, step 3 (32 values)
            'eleven_am_tight_stop': list(range(5, 101, 3))  # 5-100 points, step 3 (32 values)
        }

        # Track validation statistics
        self.validation_stats = {
            'total_tested': 0,
            'mathematically_possible': 0,
            'impossible_combinations': 0,
            'rejection_reasons': {}
        }

    def validate_parameters(self, params):
        """
        Validate that parameter combinations are mathematically possible
        """
        self.validation_stats['total_tested'] += 1

        is_possible, reason = validate_mathematical_possibility(params)

        if is_possible:
            self.validation_stats['mathematically_possible'] += 1
        else:
            self.validation_stats['impossible_combinations'] += 1
            # Track rejection reasons
            if reason not in self.validation_stats['rejection_reasons']:
                self.validation_stats['rejection_reasons'][reason] = 0
            self.validation_stats['rejection_reasons'][reason] += 1

        return is_possible, reason

    def backtest_strategy_enhanced(self, params, start_date=None, end_date=None):
        """
        Enhanced backtest that validates mathematical possibility first
        """
        valid, reason = self.validate_parameters(params)
        if not valid:
            # Return empty results for mathematically impossible combinations
            return []

        # Call the parent method if parameters are mathematically possible
        return super().backtest_strategy_enhanced(params, start_date, end_date)

    def _optimize_single_parameter(self, param_name, base_params):
        """
        Override to include mathematical validation and progress tracking
        """
        results = []
        param_values = self.parameter_ranges[param_name]

        print(f"  Testing {len(param_values)} values for {param_name}")

        for i, value in enumerate(param_values):
            if i % 10 == 0 or i == len(param_values) - 1:
                print(f"    Progress: {i+1}/{len(param_values)} ({(i+1)/len(param_values)*100:.1f}%)")

            test_params = base_params.copy()
            test_params[param_name] = value

            # Validate mathematical possibility before testing
            valid, reason = self.validate_parameters(test_params)
            if not valid:
                continue  # Skip mathematically impossible combinations

            trades = self.backtest_strategy_enhanced(test_params)
            metrics = self.calculate_comprehensive_metrics(trades)

            result = {param_name: value}
            result.update(metrics)
            results.append(result)

        import pandas as pd
        df_results = pd.DataFrame(results)

        # Report validation statistics for this parameter
        possible_combinations = len(results)
        total_combinations = len(param_values)
        rejection_rate = (total_combinations - possible_combinations) / total_combinations * 100

        print(f"    Mathematically possible: {possible_combinations}/{total_combinations} ({100-rejection_rate:.1f}%)")
        if rejection_rate > 0:
            print(f"    Rejected {rejection_rate:.1f}% as mathematically impossible")

        return df_results

    def print_validation_summary(self):
        """Print summary of validation statistics"""
        stats = self.validation_stats

        print(f"\n" + "="*70)
        print("MATHEMATICAL VALIDATION SUMMARY")
        print("="*70)
        print(f"Total combinations tested: {stats['total_tested']:,}")
        print(f"Mathematically possible: {stats['mathematically_possible']:,}")
        print(f"Mathematically impossible: {stats['impossible_combinations']:,}")

        if stats['total_tested'] > 0:
            possible_rate = stats['mathematically_possible'] / stats['total_tested'] * 100
            print(f"Success rate: {possible_rate:.1f}%")

        if stats['rejection_reasons']:
            print(f"\nRejection reasons:")
            for reason, count in stats['rejection_reasons'].items():
                print(f"  • {reason}: {count:,} combinations")

        print("="*70)

    def comprehensive_optimization(self):
        """
        Run comprehensive optimization with mathematical constraints
        """
        print("="*80)
        print("MATHEMATICALLY CONSTRAINED KRAUT GAP OPTIMIZATION")
        print("="*80)
        print("Constraints: ONLY mathematical impossibilities rejected")
        print("Philosophy: Let market data determine optimal risk/reward")
        print()

        # Show expanded parameter ranges
        print("Parameter ranges (exploring full mathematical space):")
        total_individual_tests = 0
        for param, values in self.parameter_ranges.items():
            print(f"   {param}: {len(values)} values")
            total_individual_tests += len(values)

        print(f"\nTotal individual parameter tests: {total_individual_tests}")
        print("Note: Only mathematically impossible combinations will be skipped\n")

        # Call parent optimization method
        result = super().comprehensive_optimization()

        # Print validation summary
        self.print_validation_summary()

        return result

def run_mathematical_optimization():
    """Run optimization with only mathematical constraints"""
    print("="*80)
    print("MATHEMATICAL CONSTRAINT OPTIMIZATION")
    print("="*80)
    print("This optimization enforces ONLY mathematical constraints:")
    print("- eleven_am_loss_threshold <= initial_stop_loss (rule must be reachable)")
    print("- eleven_am_tight_stop <= initial_stop_loss (must be able to tighten)")
    print()
    print("All other combinations are allowed - let performance data decide!")
    print("This may find unconventional but profitable parameter combinations.")
    print()

    confirm = input("Run mathematically-constrained optimization? (y/n): ").strip().lower()
    if confirm != 'y':
        print("Optimization cancelled.")
        return

    print("\n" + "="*80)
    print("STARTING MATHEMATICAL CONSTRAINT OPTIMIZATION")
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
        import json
        with open(f"{optimizer.results_dir}/final_optimized_params.json", 'r') as f:
            final_params = json.load(f)

        valid, reason = validate_mathematical_possibility(final_params)
        print(f"\nFinal parameters validation: {valid}")
        if not valid:
            print(f"ERROR: Final parameters are mathematically impossible: {reason}")
        else:
            print("All parameter combinations are mathematically implementable!")

        print(f"\nOptimized parameters:")
        for key, value in final_params.items():
            print(f"   {key}: {value}")

        print(f"\nReady for implementation - all rules can actually trigger!")

    except Exception as e:
        print(f"\nError during optimization: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_mathematical_optimization()