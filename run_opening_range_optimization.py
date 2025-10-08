#!/usr/bin/env python3
"""
Opening Range Breakout Strategy - Main Runner Script

This script runs the complete Opening Range optimization pipeline:
1. Load and preprocess DAX 5-minute BID/ASK data
2. Run 2-phase optimization (Core + Trailing)
3. Walk-forward analysis (optional)
4. Permutation testing (optional)
5. Generate visualizations

Gap information is recorded for analysis but NOT used for filtering.
Strategy takes FIRST breakout (LONG or SHORT) regardless of gap direction.

Usage:
    python run_opening_range_optimization.py                    # Full optimization
    python run_opening_range_optimization.py --sample            # Sample mode (6 months)
    python run_opening_range_optimization.py --skip-validation   # Skip walk-forward and permutation
"""

import sys
import argparse
import logging
from pathlib import Path
import pandas as pd

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.opening_range.core.data_processor import OpeningRangeDataProcessor
from src.opening_range.optimization.opening_range_optimizer import (
    OpeningRangeOptimizer, OptimizationConfig
)
from src.opening_range.optimization.walk_forward_optimizer import (
    OpeningRangeWalkForward, WalkForwardConfig
)
from src.opening_range.optimization.permutation_testing import OpeningRangePermutationTester
from src.opening_range.visualization.visualizer import OpeningRangeVisualizer


def main():
    """Main execution function"""
    # Parse arguments
    parser = argparse.ArgumentParser(description='Opening Range Breakout Optimization')
    parser.add_argument('--sample', action='store_true', help='Use sample data (6 months)')
    parser.add_argument('--skip-validation', action='store_true', help='Skip walk-forward and permutation testing')
    parser.add_argument('--skip-visualization', action='store_true', help='Skip visualization generation')
    args = parser.parse_args()

    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('opening_range_optimization.log'),
            logging.StreamHandler()
        ]
    )

    logging.info("="*80)
    logging.info("OPENING RANGE BREAKOUT STRATEGY OPTIMIZATION")
    logging.info("="*80)

    # =============================================================================
    # STEP 1: LOAD DATA
    # =============================================================================
    logging.info("\nSTEP 1: Loading market data...")
    processor = OpeningRangeDataProcessor()

    if args.sample:
        logging.info("  Mode: SAMPLE (6 months)")
        data = processor.load_and_preprocess(sample_months=6)
    else:
        logging.info("  Mode: FULL DATASET (3+ years)")
        data = processor.load_and_preprocess()

    if not data:
        logging.error("Failed to load data. Exiting.")
        return 1

    logging.info(f"  Loaded {len(data)} trading days")

    # =============================================================================
    # STEP 2: RUN 2-PHASE OPTIMIZATION
    # =============================================================================
    logging.info("\nSTEP 2: Running 2-phase optimization...")
    config = OptimizationConfig(
        sample_mode=args.sample,
        sample_months=6,
        enable_progress_bars=True
    )

    optimizer = OpeningRangeOptimizer(processor, config)
    best_params = optimizer.run_all_phases()

    logging.info(f"\nOptimization complete!")
    logging.info(f"Results directory: {optimizer.results_dir}")
    logging.info(f"Best Sharpe Ratio: {best_params.get('sharpe_ratio', 0):.3f}")

    # =============================================================================
    # STEP 3: WALK-FORWARD ANALYSIS (Optional)
    # =============================================================================
    if not args.skip_validation:
        logging.info("\nSTEP 3: Running walk-forward analysis...")
        wf_config = WalkForwardConfig(
            train_period_months=12 if not args.sample else 4,
            test_period_months=3 if not args.sample else 2,
            window_type="expanding"
        )

        analyzer = OpeningRangeWalkForward(processor, wf_config)

        # Test all 3 configurations
        for test_type in ['core_only', 'with_trailing', 'full_strategy']:
            logging.info(f"\n  Testing: {test_type}")
            analyzer.run_walk_forward_analysis(test_type)

        logging.info(f"\nWalk-forward analysis complete!")
        logging.info(f"Results directory: {analyzer.results_dir}")

    # =============================================================================
    # STEP 4: PERMUTATION TESTING (Optional)
    # =============================================================================
    if not args.skip_validation:
        logging.info("\nSTEP 4: Running permutation testing...")

        # Load final trades
        trades_file = optimizer.results_dir / "trades" / "final_optimized_trades.csv"
        if trades_file.exists():
            trades_df = pd.read_csv(trades_file)

            # Run permutation tests
            tester = OpeningRangePermutationTester(
                optimizer,
                n_permutations=1000 if not args.sample else 100
            )

            results = tester.run_all_tests(trades_df, best_params)

            # Save results
            validation_dir = optimizer.results_dir / "validation"
            tester.save_results(results, validation_dir)

            logging.info(f"\nPermutation testing complete!")
            logging.info(f"Pass rate: {results['summary']['pass_rate']:.0f}%")
            logging.info(f"Result: {results['summary']['recommendation']}")
        else:
            logging.warning("No trades file found, skipping permutation testing")

    # =============================================================================
    # STEP 5: GENERATE VISUALIZATIONS (Optional)
    # =============================================================================
    if not args.skip_visualization:
        logging.info("\nSTEP 5: Generating visualizations...")

        visualizer = OpeningRangeVisualizer(optimizer.results_dir)

        # Load trades if available
        trades_file = optimizer.results_dir / "trades" / "final_optimized_trades.csv"
        if trades_file.exists():
            trades_df = pd.read_csv(trades_file)
            visualizer.generate_all_visualizations(trades_df)
        else:
            visualizer.generate_all_visualizations()

        logging.info(f"\nVisualizations complete!")
        logging.info(f"Charts saved to: {visualizer.viz_dir}")

    # =============================================================================
    # COMPLETION
    # =============================================================================
    logging.info("\n" + "="*80)
    logging.info("OPTIMIZATION PIPELINE COMPLETE")
    logging.info("="*80)
    logging.info(f"\nAll results saved to: {optimizer.results_dir}")
    logging.info("\nNext steps:")
    logging.info("  1. Review optimization results in multi_phase/ directory")
    logging.info("  2. Examine trades in trades/ directory")
    logging.info("  3. Check visualizations in visualizations/ directory")
    if not args.skip_validation:
        logging.info("  4. Review walk-forward and permutation test results")
    logging.info("\n" + "="*80)

    return 0


if __name__ == "__main__":
    sys.exit(main())
