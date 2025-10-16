#!/usr/bin/env python3
"""
Opening Range Gap-Filtered Optimization Runner

Runs the gap-filtered optimization with STRICT conditional filtering:
- LONG trades: Only UP or FLAT gaps
- SHORT trades: Only FLAT gaps

Extended range periods: Tests 30-minute and 60-minute opening ranges
Comprehensive trailing stop comparison: none vs percentage vs fixed_distance

Usage:
    # Full optimization (3+ years of data)
    python run_opening_range_gap_filtered.py

    # Sample mode (6 months, faster)
    python run_opening_range_gap_filtered.py --sample

    # Skip validation tests (faster)
    python run_opening_range_gap_filtered.py --skip-validation

    # Custom sample size
    python run_opening_range_gap_filtered.py --sample --sample-months 12

Command-line options:
    --sample              Run with limited data (default: 6 months)
    --sample-months N     Number of months for sample mode
    --skip-validation     Skip walk-forward and permutation tests
    --skip-visualization  Skip chart generation
    --results-dir PATH    Custom results directory
"""

import sys
import argparse
import logging
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.opening_range.core.data_processor import OpeningRangeDataProcessor
from src.opening_range.optimization.opening_range_optimizer_gap_filtered import GapFilteredOptimizer, OptimizationConfig

# Optional imports (gracefully handle if not available)
try:
    from src.opening_range.optimization.permutation_testing import OpeningRangePermutationTester
    PERMUTATION_AVAILABLE = True
except ImportError:
    PERMUTATION_AVAILABLE = False

try:
    from src.opening_range.visualization.result_visualizer import ResultVisualizer
    VISUALIZATION_AVAILABLE = True
except ImportError:
    VISUALIZATION_AVAILABLE = False


def main():
    """Main optimization runner"""
    parser = argparse.ArgumentParser(
        description='Run gap-filtered opening range optimization with STRICT conditional filtering',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Full optimization with all features
  python run_opening_range_gap_filtered.py

  # Quick test with 6 months of data
  python run_opening_range_gap_filtered.py --sample

  # Full optimization, skip validation (faster)
  python run_opening_range_gap_filtered.py --skip-validation

Strategy Rules:
  - LONG trades:  Only after UP or FLAT gaps (rejects DOWN gaps)
  - SHORT trades: Only after FLAT gaps (rejects UP and DOWN gaps)
  - Tests: 10-60 minute opening ranges (2, 3, 4, 5, 6, 12 candles)
  - Compares: Gap filtered vs unfiltered performance
  - Evaluates: No trailing vs percentage trailing vs fixed distance trailing
        """
    )

    parser.add_argument(
        '--sample',
        action='store_true',
        help='Run with sample data (default: 6 months) for faster testing'
    )

    parser.add_argument(
        '--sample-months',
        type=int,
        default=6,
        help='Number of months to use in sample mode (default: 6)'
    )

    parser.add_argument(
        '--skip-validation',
        action='store_true',
        help='Skip walk-forward and permutation testing (faster)'
    )

    parser.add_argument(
        '--skip-visualization',
        action='store_true',
        help='Skip result visualization generation'
    )

    parser.add_argument(
        '--results-dir',
        type=str,
        default=None,
        help='Custom results directory (default: auto-generated with timestamp)'
    )

    args = parser.parse_args()

    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('gap_filtered_optimization.log')
        ]
    )

    logging.info("="*80)
    logging.info("OPENING RANGE GAP-FILTERED OPTIMIZATION")
    logging.info("="*80)
    logging.info(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logging.info("")
    logging.info("Strategy Configuration:")
    logging.info("  Filtering: STRICT gap-based conditional filtering")
    logging.info("  LONG trades:  Only UP or FLAT gaps")
    logging.info("  SHORT trades: Only FLAT gaps")
    logging.info("  Range periods: 10-60 minutes (2, 3, 4, 5, 6, 12 candles)")
    logging.info("")

    # =========================================================================
    # STEP 1: Load and preprocess data
    # =========================================================================
    logging.info("STEP 1: Loading DAX 5-minute data...")
    processor = OpeningRangeDataProcessor()

    if args.sample:
        logging.info(f"  Mode: SAMPLE ({args.sample_months} months)")
        data = processor.load_and_preprocess(sample_months=args.sample_months)
    else:
        logging.info("  Mode: FULL DATASET")
        data = processor.load_and_preprocess()

    if not data:
        logging.error("ERROR: No data loaded. Check dukas_copy directory.")
        return 1

    logging.info(f"  Loaded {len(data)} trading days")
    logging.info("")

    # =========================================================================
    # STEP 2: Run optimization
    # =========================================================================
    logging.info("STEP 2: Running gap-filtered optimization...")

    config = OptimizationConfig(
        sample_mode=args.sample,
        sample_months=args.sample_months if args.sample else None,
        enable_progress_bars=True,
        results_dir=args.results_dir
    )

    optimizer = GapFilteredOptimizer(processor, config)
    best_params = optimizer.run_all_phases()

    logging.info("")
    logging.info("Optimization complete!")
    logging.info(f"  Best Sharpe Ratio: {best_params.get('sharpe_ratio', 0):.3f}")
    logging.info(f"  Total Trades: {int(best_params.get('total_trades', 0))}")
    logging.info(f"  Total P&L: {best_params.get('total_pnl', 0):.2f} points")
    logging.info(f"  Gap Filter: {'ENABLED' if best_params.get('gap_filter_enabled') else 'DISABLED'}")
    logging.info(f"  Range Period: {int(best_params.get('range_candles', 0))} candles "
                f"({int(best_params.get('range_candles', 0)) * 5} minutes)")
    logging.info("")

    # =========================================================================
    # STEP 3: Validation (optional)
    # =========================================================================
    if not args.skip_validation:
        if PERMUTATION_AVAILABLE:
            logging.info("STEP 3: Running statistical validation...")

            # Permutation testing
            try:
                tester = OpeningRangePermutationTester(optimizer.results_dir)
                tester.run_all_tests(n_permutations=500)
                logging.info("  Permutation tests complete")
            except Exception as e:
                logging.warning(f"  Permutation testing failed: {e}")

            logging.info("")
        else:
            logging.info("STEP 3: Validation module not available (skipping)")
            logging.info("")
    else:
        logging.info("STEP 3: Validation skipped (--skip-validation flag)")
        logging.info("")

    # =========================================================================
    # STEP 4: Visualization (optional)
    # =========================================================================
    if not args.skip_visualization:
        if VISUALIZATION_AVAILABLE:
            logging.info("STEP 4: Generating visualizations...")

            try:
                visualizer = ResultVisualizer(optimizer.results_dir)
                visualizer.create_all_charts()
                logging.info("  Visualizations complete")
            except Exception as e:
                logging.warning(f"  Visualization generation failed: {e}")

            logging.info("")
        else:
            logging.info("STEP 4: Visualization module not available (skipping)")
            logging.info("")
    else:
        logging.info("STEP 4: Visualization skipped (--skip-visualization flag)")
        logging.info("")

    # =========================================================================
    # Summary
    # =========================================================================
    logging.info("="*80)
    logging.info("GAP-FILTERED OPTIMIZATION COMPLETE")
    logging.info("="*80)
    logging.info(f"Results directory: {optimizer.results_dir}")
    logging.info("")
    logging.info("Output files generated:")
    logging.info("  multi_phase/")
    logging.info("    - phase_2a_core_params.csv (all core parameter results)")
    logging.info("    - gap_filter_comparison.csv (filtered vs unfiltered)")
    logging.info("    - phase_2b_trailing_params.csv (trailing stop results)")
    logging.info("    - final_optimized_params.json (best parameters)")
    logging.info("  trades/")
    logging.info("    - final_optimized_trades.csv (individual trade details)")
    logging.info("    - final_performance_metrics.csv (summary statistics)")
    logging.info("    - gap_filter_impact_analysis.csv (direction/gap breakdown)")

    if not args.skip_validation:
        logging.info("  validation/")
        logging.info("    - permutation_test_results.json")
        logging.info("    - permutation_summary.csv")

    if not args.skip_visualization:
        logging.info("  visualizations/")
        logging.info("    - equity_curve_and_drawdown.png")
        logging.info("    - monthly_returns_heatmap.png")
        logging.info("    - trailing_stop_analysis.png")

    logging.info("")
    logging.info("Next steps:")
    logging.info("  1. Review results in results directory")
    logging.info("  2. Run analysis script:")
    logging.info(f"     python analyze_opening_range_detailed.py --results-dir \"{optimizer.results_dir}\"")
    logging.info("  3. Compare with unfiltered results")
    logging.info("  4. Consider walk-forward testing if validation passed")
    logging.info("")
    logging.info(f"End time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logging.info("="*80)

    return 0


if __name__ == "__main__":
    sys.exit(main())
