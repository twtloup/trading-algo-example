#!/usr/bin/env python3
"""
Walk-Forward Analysis for Opening Range Gap-Filtered Strategy

Runs time-based walk-forward validation to prevent overfitting and provide
realistic out-of-sample performance expectations for the gap-filtered strategy.

The gap-filtered strategy uses STRICT conditional filtering:
- LONG trades: Only UP or FLAT gaps
- SHORT trades: Only FLAT gaps

This script tests the strategy across multiple time windows to ensure:
1. Parameters are stable across different market conditions
2. Performance is consistent out-of-sample
3. No overfitting to specific historical periods

Usage:
    # Full walk-forward analysis (default: 12-month train, 3-month test)
    python run_walk_forward_gap_filtered.py

    # Custom window sizes
    python run_walk_forward_gap_filtered.py --train-months 18 --test-months 6

    # Sample mode for quick testing
    python run_walk_forward_gap_filtered.py --sample --sample-months 24
"""

import sys
import argparse
import logging
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.opening_range.core.data_processor import OpeningRangeDataProcessor
from src.opening_range.optimization.walk_forward_optimizer import (
    OpeningRangeWalkForward,
    WalkForwardConfig
)


def main():
    """Main walk-forward analysis runner"""
    parser = argparse.ArgumentParser(
        description='Run walk-forward analysis for gap-filtered opening range strategy',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Full walk-forward analysis with default settings
  python run_walk_forward_gap_filtered.py

  # Custom train/test periods
  python run_walk_forward_gap_filtered.py --train-months 18 --test-months 6

  # Sample mode for quick testing
  python run_walk_forward_gap_filtered.py --sample --sample-months 24

  # Expanding windows (default) vs rolling windows
  python run_walk_forward_gap_filtered.py --window-type rolling

Walk-Forward Configuration:
  - Train period: Optimize parameters on this historical data
  - Test period: Validate parameters on unseen future data
  - Expanding windows: Each window includes more training data
  - Rolling windows: Fixed-size windows that slide forward
        """
    )

    parser.add_argument(
        '--train-months',
        type=int,
        default=12,
        help='Training period in months (default: 12)'
    )

    parser.add_argument(
        '--test-months',
        type=int,
        default=1,
        help='Test period in months (default: 1)'
    )

    parser.add_argument(
        '--window-type',
        type=str,
        default='rolling',
        choices=['expanding', 'rolling'],
        help='Window type: rolling (roll forward 1 month each window) (default: rolling)'
    )

    parser.add_argument(
        '--sample',
        action='store_true',
        help='Run with sample data for faster testing'
    )

    parser.add_argument(
        '--sample-months',
        type=int,
        default=24,
        help='Number of months to use in sample mode (default: 24)'
    )

    args = parser.parse_args()

    # Setup logging
    log_file = f'walk_forward_gap_filtered_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(log_file)
        ]
    )

    logging.info("="*80)
    logging.info("WALK-FORWARD ANALYSIS - GAP-FILTERED OPENING RANGE STRATEGY")
    logging.info("="*80)
    logging.info(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logging.info("")
    logging.info("Strategy Configuration:")
    logging.info("  Filtering: STRICT gap-based conditional filtering")
    logging.info("  LONG trades:  Only UP or FLAT gaps")
    logging.info("  SHORT trades: Only FLAT gaps")
    logging.info("")
    logging.info("Walk-Forward Configuration:")
    logging.info(f"  Training period: {args.train_months} months")
    logging.info(f"  Test period: {args.test_months} month(s)")
    logging.info(f"  Window type: {args.window_type}")
    logging.info(f"  Roll forward: 1 month per window")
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
    start_date = min(d.date for d in data)
    end_date = max(d.date for d in data)
    logging.info(f"  Date range: {start_date} to {end_date}")
    logging.info("")

    # =========================================================================
    # STEP 2: Configure walk-forward analysis
    # =========================================================================
    logging.info("STEP 2: Setting up walk-forward analyzer...")

    config = WalkForwardConfig(
        train_period_months=args.train_months,
        test_period_months=args.test_months,
        window_type=args.window_type,
        min_train_trades=20,
        min_test_trades=5,
        use_gap_filter=True  # Enable gap-filtered optimizer
    )

    analyzer = OpeningRangeWalkForward(processor, config)
    logging.info("  Walk-forward analyzer initialized")
    logging.info("")

    # =========================================================================
    # STEP 3: Run walk-forward analysis
    # =========================================================================
    logging.info("STEP 3: Running walk-forward analysis...")
    logging.info("  This will:")
    logging.info("    1. Create time-based train/test windows")
    logging.info("    2. Optimize parameters on each training period")
    logging.info("    3. Validate parameters on each test period")
    logging.info("    4. Track performance degradation")
    logging.info("    5. Assess parameter stability")
    logging.info("")
    logging.info("  Expected runtime: 1-3 hours (depending on number of windows)")
    logging.info("")

    try:
        # Run full strategy walk-forward analysis (includes gap filtering)
        results_df = analyzer.run_walk_forward_analysis(test_type='full_strategy')

        # Display summary
        logging.info("")
        logging.info("="*80)
        logging.info("WALK-FORWARD ANALYSIS COMPLETE")
        logging.info("="*80)
        logging.info("")
        logging.info("Results Summary:")
        logging.info(f"  Number of windows tested: {len(results_df)}")
        logging.info(f"  Average in-sample Sharpe: {results_df['train_sharpe'].mean():.3f}")
        logging.info(f"  Average out-of-sample Sharpe: {results_df['test_sharpe'].mean():.3f}")
        logging.info(f"  Average degradation: {results_df['degradation_pct'].mean():+.1f}%")
        logging.info("")

        # Check if strategy passes validation
        avg_oos_sharpe = results_df['test_sharpe'].mean()
        avg_degradation = results_df['degradation_pct'].mean()

        if avg_oos_sharpe > 0 and avg_degradation < 100:
            logging.info("Assessment: ✅ PASS")
            logging.info("  Strategy shows positive out-of-sample performance")
            logging.info("  Degradation is acceptable")
        elif avg_oos_sharpe > 0:
            logging.info("Assessment: ⚠️  CAUTION")
            logging.info("  Strategy is profitable but shows high degradation")
            logging.info("  Consider reducing complexity or using more data")
        else:
            logging.info("Assessment: ❌ FAIL")
            logging.info("  Strategy is unprofitable out-of-sample")
            logging.info("  Consider redesigning or abandoning strategy")

        logging.info("")
        logging.info(f"Detailed results saved to: {analyzer.results_dir}")
        logging.info(f"Log file: {log_file}")
        logging.info("")
        logging.info("Output files:")
        logging.info("  - walk_forward_full_strategy.csv (window-by-window results)")
        logging.info("  - walk_forward_full_strategy_summary.json (aggregate metrics)")
        logging.info("  - window_N/ (individual window optimization results)")
        logging.info("")
        logging.info(f"End time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logging.info("="*80)

        return 0

    except Exception as e:
        logging.error(f"\nError during walk-forward analysis: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
