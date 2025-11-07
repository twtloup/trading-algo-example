#!/usr/bin/env python3
"""
Walk-Forward Analyzer for Opening Range Strategy

Implements time-based train/test splits to prevent overfitting and provide
realistic out-of-sample performance expectations.

Tests 3 configurations separately:
1. Core parameters only (Phase 2A winners)
2. Core + trailing (Phase 2A + 2B winners)
3. Full strategy (all parameters)
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, date
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import json
from pathlib import Path

from ..core.data_processor import OpeningRangeDataProcessor, PreprocessedDayData
from .opening_range_optimizer import OpeningRangeOptimizer, OptimizationConfig
from .opening_range_optimizer_gap_filtered import GapFilteredOptimizer


@dataclass
class WalkForwardConfig:
    """Configuration for walk-forward analysis"""
    train_period_months: int = 12  # Months of training data
    test_period_months: int = 1    # Months of out-of-sample testing (1 month)
    window_type: str = "rolling"   # "rolling" (roll forward by 1 month)
    min_train_trades: int = 20
    min_test_trades: int = 5
    use_gap_filter: bool = True  # Use gap-filtered optimizer (STRICT filtering)


@dataclass
class WalkForwardWindow:
    """Represents a single walk-forward window"""
    window_id: int
    train_start: date
    train_end: date
    test_start: date
    test_end: date
    train_data: List[PreprocessedDayData]
    test_data: List[PreprocessedDayData]

    # Results
    optimal_params: Optional[Dict] = None
    train_metrics: Optional[Dict] = None
    test_metrics: Optional[Dict] = None


class OpeningRangeWalkForward:
    """
    Walk-Forward Analyzer for Opening Range Strategy

    Provides time-based validation to prevent overfitting
    """

    def __init__(self, data_processor: OpeningRangeDataProcessor, config: WalkForwardConfig = None,
                 opt_config: OptimizationConfig = None):
        """
        Initialize walk-forward analyzer

        Args:
            data_processor: Data processor with loaded market data
            config: Walk-forward configuration
            opt_config: Optimization configuration (for ensemble settings, etc.)
        """
        self.data_processor = data_processor
        self.preprocessed_data = data_processor.preprocessed_data
        self.config = config or WalkForwardConfig()
        self.opt_config = opt_config or OptimizationConfig()
        self.windows: List[WalkForwardWindow] = []

        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )

        # Create results directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filter_suffix = "_gap_filtered" if self.config.use_gap_filter else "_unfiltered"
        ensemble_suffix = "_ensemble" if self.opt_config.use_ensemble else ""
        self.results_dir = Path(f"results/opening_range/walk_forward{filter_suffix}{ensemble_suffix}_{timestamp}")
        self.results_dir.mkdir(parents=True, exist_ok=True)

        logging.info("Walk-Forward Analyzer initialized")
        logging.info(f"  Strategy: {'Gap-Filtered (STRICT)' if self.config.use_gap_filter else 'Unfiltered'}")
        logging.info(f"  Train period: {self.config.train_period_months} months")
        logging.info(f"  Test period: {self.config.test_period_months} months")
        logging.info(f"  Window type: {self.config.window_type}")
        if self.opt_config.use_ensemble:
            logging.info(f"  Ensemble: {self.opt_config.ensemble_size} parameter sets")
            logging.info(f"  Min trades/month: {self.opt_config.min_trades_per_month}")

    def create_walk_forward_windows(self) -> List[WalkForwardWindow]:
        """
        Create time-based train/test windows

        Returns:
            List of WalkForwardWindow objects
        """
        if not self.preprocessed_data:
            raise ValueError("Data not loaded. Call load_data() first.")

        # Sort data by date
        sorted_data = sorted(self.preprocessed_data, key=lambda x: x.date)

        # Get date range
        start_date = sorted_data[0].date
        end_date = sorted_data[-1].date

        logging.info(f"Creating walk-forward windows from {start_date} to {end_date}")

        windows = []
        window_id = 1

        # Calculate window boundaries
        data_by_date = {day.date: day for day in sorted_data}
        all_dates = sorted(data_by_date.keys())

        # Calculate trading days per month (average)
        train_days = self.config.train_period_months * 21  # ~21 trading days/month
        test_days = self.config.test_period_months * 21
        roll_forward_days = 21  # Roll forward by 1 month (21 trading days)

        current_idx = 0

        while True:
            # Calculate train period indices
            train_start_idx = current_idx
            train_end_idx = current_idx + train_days

            # Calculate test period indices
            test_start_idx = train_end_idx
            test_end_idx = test_start_idx + test_days

            # Check if we have enough data
            if test_end_idx > len(all_dates):
                logging.info(f"Stopping: Not enough data for window {window_id}")
                break

            # Get dates for this window
            train_start_date = all_dates[train_start_idx]
            train_end_date = all_dates[train_end_idx - 1]
            test_start_date = all_dates[test_start_idx]
            test_end_date = all_dates[test_end_idx - 1]

            # Split data
            train_data = [data_by_date[d] for d in all_dates[train_start_idx:train_end_idx]]
            test_data = [data_by_date[d] for d in all_dates[test_start_idx:test_end_idx]]

            # Check minimum requirements
            if len(train_data) < 200:  # Need ~200 days for 12 months
                logging.warning(f"Skipping window {window_id}: insufficient training data ({len(train_data)} days)")
                break
            if len(test_data) < 15:  # Need ~15 days for 1 month
                logging.warning(f"Skipping window {window_id}: insufficient test data ({len(test_data)} days)")
                break

            # Create window
            window = WalkForwardWindow(
                window_id=window_id,
                train_start=train_start_date,
                train_end=train_end_date,
                test_start=test_start_date,
                test_end=test_end_date,
                train_data=train_data,
                test_data=test_data
            )

            windows.append(window)
            logging.info(f"Window {window_id}: Train {train_start_date} to {train_end_date}, "
                        f"Test {test_start_date} to {test_end_date}")
            logging.info(f"  Train days: {len(train_data)}, Test days: {len(test_data)}")

            # Roll forward by 1 month for next window
            current_idx += roll_forward_days
            window_id += 1

            # Safety check
            if window_id > 50:
                logging.warning("Maximum windows (50) reached")
                break

        self.windows = windows
        logging.info(f"Created {len(windows)} walk-forward windows")

        return windows

    def optimize_on_window(self, window: WalkForwardWindow, test_type: str = 'core_only') -> Dict:
        """
        Run optimization on training data for a single window

        Args:
            window: WalkForwardWindow object
            test_type: 'core_only', 'with_trailing', or 'full_strategy'

        Returns:
            Best parameters found on training data
        """
        logging.info(f"Optimizing window {window.window_id} ({test_type})...")

        # Create window-specific subdirectory
        window_dir = self.results_dir / "windows" / f"window_{window.window_id}"
        window_dir.mkdir(parents=True, exist_ok=True)

        # Save window info
        window_info = {
            'window_id': window.window_id,
            'train_start': str(window.train_start),
            'train_end': str(window.train_end),
            'test_start': str(window.test_start),
            'test_end': str(window.test_end),
            'train_days': len(window.train_data),
            'test_days': len(window.test_data)
        }

        with open(window_dir / 'window_info.json', 'w') as f:
            json.dump(window_info, f, indent=2)

        # Create temporary data processor with only training data
        temp_processor = OpeningRangeDataProcessor()
        temp_processor.preprocessed_data = window.train_data

        # Create optimizer config combining user settings with window-specific directory
        # Use window-specific directory for results
        config = OptimizationConfig(
            sample_mode=False,
            enable_progress_bars=False,
            results_dir=str(window_dir),  # Use window-specific directory
            use_ensemble=self.opt_config.use_ensemble,
            ensemble_size=self.opt_config.ensemble_size,
            min_trades_per_month=self.opt_config.min_trades_per_month
        )

        # Choose optimizer based on configuration
        if self.config.use_gap_filter:
            optimizer = GapFilteredOptimizer(temp_processor, config)
        else:
            optimizer = OpeningRangeOptimizer(temp_processor, config)

        # Run appropriate optimization based on test type
        if test_type == 'core_only':
            # Phase 2A only
            best_params, _ = optimizer.phase_2a_core_params()
        elif test_type == 'with_trailing':
            # Phase 2A + 2B
            best_core, _ = optimizer.phase_2a_core_params()
            best_params, _ = optimizer.phase_2b_trailing_params(best_core)
        else:  # full_strategy
            # All phases
            best_params = optimizer.run_all_phases()

        # Calculate training metrics
        train_trades = optimizer.backtest_strategy(best_params)
        train_metrics = optimizer.calculate_metrics(train_trades)

        window.optimal_params = best_params
        window.train_metrics = train_metrics

        logging.info(f"  Training Sharpe: {train_metrics['sharpe_ratio']:.3f}")
        logging.info(f"  Training trades: {train_metrics['total_trades']}")

        # Save training trades to CSV
        train_trades_file = window_dir / "training_trades.csv"
        optimizer.save_trades_to_csv(train_trades, train_trades_file)

        return best_params

    def validate_on_window(self, window: WalkForwardWindow) -> Dict:
        """
        Validate optimized parameters on out-of-sample test data

        Args:
            window: WalkForwardWindow with optimal_params set

        Returns:
            Test metrics
        """
        if not window.optimal_params:
            raise ValueError("Window has no optimal parameters. Run optimize_on_window() first.")

        logging.info(f"Validating window {window.window_id} on out-of-sample data...")

        # Create temporary data processor with only test data
        temp_processor = OpeningRangeDataProcessor()
        temp_processor.preprocessed_data = window.test_data

        # Create optimizer config
        # IMPORTANT: Use main results directory, don't create window subdirs
        config = OptimizationConfig(
            sample_mode=False,
            enable_progress_bars=False,
            results_dir=str(self.results_dir),  # Use main directory
            use_ensemble=self.opt_config.use_ensemble,
            ensemble_size=self.opt_config.ensemble_size,
            min_trades_per_month=self.opt_config.min_trades_per_month
        )

        # Choose optimizer based on configuration
        if self.config.use_gap_filter:
            optimizer = GapFilteredOptimizer(temp_processor, config)
        else:
            optimizer = OpeningRangeOptimizer(temp_processor, config)

        # Backtest with parameters found on training data
        test_trades = optimizer.backtest_strategy(window.optimal_params)
        test_metrics = optimizer.calculate_metrics(test_trades)

        window.test_metrics = test_metrics

        logging.info(f"  Test Sharpe: {test_metrics['sharpe_ratio']:.3f}")
        logging.info(f"  Test trades: {test_metrics['total_trades']}")

        # Save test trades to CSV
        window_dir = self.results_dir / "windows" / f"window_{window.window_id}"
        test_trades_file = window_dir / "test_trades.csv"
        optimizer.save_trades_to_csv(test_trades, test_trades_file)

        # Calculate degradation
        train_sharpe = window.train_metrics['sharpe_ratio']
        test_sharpe = test_metrics['sharpe_ratio']
        degradation = ((train_sharpe - test_sharpe) / train_sharpe * 100) if train_sharpe != 0 else 0
        logging.info(f"  Degradation: {degradation:+.1f}%")

        return test_metrics

    def run_walk_forward_analysis(self, test_type: str = 'full_strategy') -> pd.DataFrame:
        """
        Execute complete walk-forward analysis

        Args:
            test_type: 'core_only', 'with_trailing', or 'full_strategy'

        Returns:
            DataFrame with results
        """
        logging.info("="*80)
        logging.info(f"STARTING WALK-FORWARD ANALYSIS ({test_type.upper()})")
        logging.info("="*80)

        # Create windows if not already created
        if not self.windows:
            self.create_walk_forward_windows()

        if not self.windows:
            raise ValueError("No valid walk-forward windows created")

        # Process each window
        results = []
        for window in self.windows:
            logging.info(f"\n{'='*80}")
            logging.info(f"WINDOW {window.window_id}/{len(self.windows)}")
            logging.info(f"{'='*80}")

            # Optimize on training data
            self.optimize_on_window(window, test_type)

            # Validate on test data
            self.validate_on_window(window)

            # Store results
            results.append({
                'window_id': window.window_id,
                'train_start': window.train_start,
                'train_end': window.train_end,
                'test_start': window.test_start,
                'test_end': window.test_end,
                'train_sharpe': window.train_metrics['sharpe_ratio'],
                'test_sharpe': window.test_metrics['sharpe_ratio'],
                'train_pnl': window.train_metrics['total_pnl'],
                'test_pnl': window.test_metrics['total_pnl'],
                'train_trades': window.train_metrics['total_trades'],
                'test_trades': window.test_metrics['total_trades'],
                'degradation_pct': (
                    ((window.train_metrics['sharpe_ratio'] - window.test_metrics['sharpe_ratio']) /
                     window.train_metrics['sharpe_ratio'] * 100)
                    if window.train_metrics['sharpe_ratio'] != 0 else 0
                )
            })

        # Convert to DataFrame
        results_df = pd.DataFrame(results)

        # Calculate aggregate metrics
        avg_train_sharpe = results_df['train_sharpe'].mean()
        avg_test_sharpe = results_df['test_sharpe'].mean()
        avg_degradation = results_df['degradation_pct'].mean()

        logging.info(f"\n{'='*80}")
        logging.info("WALK-FORWARD ANALYSIS COMPLETE")
        logging.info(f"{'='*80}")
        logging.info(f"Average in-sample Sharpe: {avg_train_sharpe:.3f}")
        logging.info(f"Average out-of-sample Sharpe: {avg_test_sharpe:.3f}")
        logging.info(f"Average degradation: {avg_degradation:+.1f}%")

        # Create aggregate directory for summary files
        aggregate_dir = self.results_dir / "aggregate"
        aggregate_dir.mkdir(exist_ok=True)

        # Save results to aggregate directory
        results_file = aggregate_dir / "window_summary.csv"
        results_df.to_csv(results_file, index=False)
        logging.info(f"Results saved to: {results_file}")

        # Save summary to aggregate directory
        summary = {
            'test_type': test_type,
            'avg_train_sharpe': float(avg_train_sharpe),
            'avg_test_sharpe': float(avg_test_sharpe),
            'avg_degradation_pct': float(avg_degradation),
            'windows_tested': len(self.windows),
            'config': {
                'train_months': self.config.train_period_months,
                'test_months': self.config.test_period_months,
                'window_type': self.config.window_type
            }
        }

        summary_file = aggregate_dir / "walk_forward_summary.json"
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2, default=str)

        return results_df


if __name__ == "__main__":
    """Test walk-forward analyzer"""
    # Load data
    processor = OpeningRangeDataProcessor()
    data = processor.load_and_preprocess(sample_months=12)

    # Run walk-forward analysis
    config = WalkForwardConfig(
        train_period_months=6,
        test_period_months=2,
        window_type="expanding"
    )

    analyzer = OpeningRangeWalkForward(processor, config)

    # Test all three configurations
    for test_type in ['core_only', 'with_trailing', 'full_strategy']:
        print(f"\n{'='*80}")
        print(f"Testing: {test_type}")
        print(f"{'='*80}")
        results = analyzer.run_walk_forward_analysis(test_type)
        print(f"\nResults summary:")
        print(results[['window_id', 'train_sharpe', 'test_sharpe', 'degradation_pct']])
