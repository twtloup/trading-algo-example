#!/usr/bin/env python3
"""
Walk-Forward Optimization Module

This module implements proper walk-forward analysis to prevent overfitting
and provide realistic out-of-sample performance expectations.

Key features:
- Time-based train/test splits (no data leakage)
- Progressive parameter optimization
- Out-of-sample validation
- Parameter stability tracking
- Performance degradation analysis
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, date
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
import json
from pathlib import Path

# Import the enhanced optimizer
try:
    from .enhanced_optimizer import EnhancedKrautGapOptimizer, OptimizationConfig, PreprocessedDayData
except ImportError:
    from enhanced_optimizer import EnhancedKrautGapOptimizer, OptimizationConfig, PreprocessedDayData


@dataclass
class WalkForwardConfig:
    """Configuration for walk-forward analysis"""
    # Window configuration
    train_period_years: int = 2  # Years of training data
    test_period_years: int = 1   # Years of out-of-sample testing
    window_type: str = "expanding"  # "expanding" or "rolling"

    # Optimization settings
    n_trials_per_window: int = 50  # Bayesian trials per training period
    min_train_trades: int = 30     # Minimum trades required in training
    min_test_trades: int = 10      # Minimum trades required in testing

    # Parameter stability
    stability_threshold: float = 0.3  # Max CV for "stable" parameters

    # Resource management
    max_workers: Optional[int] = 2
    enable_progress_tracking: bool = True

    # Risk management (inherited settings)
    enable_risk_management: bool = True
    initial_capital: float = 100000


@dataclass
class WalkForwardWindow:
    """Represents a single walk-forward window"""
    window_id: int
    train_start: date
    train_end: date
    test_start: date
    test_end: date
    train_data: List[PreprocessedDayData] = field(default_factory=list)
    test_data: List[PreprocessedDayData] = field(default_factory=list)

    # Results
    optimal_params: Optional[Dict[str, float]] = None
    train_metrics: Optional[Dict[str, float]] = None
    test_metrics: Optional[Dict[str, float]] = None
    train_trades: Optional[List[Dict]] = None
    test_trades: Optional[List[Dict]] = None


@dataclass
class WalkForwardResults:
    """Aggregated results from walk-forward analysis"""
    windows: List[WalkForwardWindow]
    config: WalkForwardConfig

    # Aggregate metrics
    avg_in_sample_sharpe: float = 0.0
    avg_out_of_sample_sharpe: float = 0.0
    performance_degradation: float = 0.0

    # Parameter stability
    parameter_stability: Dict[str, float] = field(default_factory=dict)
    parameter_evolution: pd.DataFrame = field(default_factory=pd.DataFrame)

    # Overall assessment
    is_profitable_oos: bool = False
    is_parameters_stable: bool = False
    recommendation: str = ""


class WalkForwardOptimizer:
    """
    Walk-Forward Optimizer for preventing overfitting

    This class implements proper time-based train/test splits with
    progressive parameter optimization and out-of-sample validation.
    """

    def __init__(self, config: WalkForwardConfig = None):
        """Initialize walk-forward optimizer"""
        self.config = config or WalkForwardConfig()
        self.windows: List[WalkForwardWindow] = []
        self.preprocessed_data: Optional[List[PreprocessedDayData]] = None

        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )

        # Create results directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.results_dir = Path(f"walk_forward_results_{timestamp}")
        self.results_dir.mkdir(exist_ok=True)

        logging.info("Walk-Forward Optimizer initialized")
        logging.info(f"  Train period: {self.config.train_period_years} years")
        logging.info(f"  Test period: {self.config.test_period_years} years")
        logging.info(f"  Window type: {self.config.window_type}")

    def load_data(self, data_directory: str = "dukas_copy") -> None:
        """
        Load and preprocess data using the enhanced optimizer
        """
        logging.info("Loading and preprocessing market data...")

        # Create temporary optimizer just for data loading
        opt_config = OptimizationConfig(
            sample_mode=False,  # Load all data
            enable_progress_tracking=False,
            create_results_dir=False
        )

        temp_optimizer = EnhancedKrautGapOptimizer(opt_config)
        self.preprocessed_data = temp_optimizer.preprocessed_data

        if not self.preprocessed_data:
            raise ValueError("Failed to load preprocessed data")

        # Sort by date
        self.preprocessed_data.sort(key=lambda x: x.date)

        logging.info(f"Loaded {len(self.preprocessed_data)} trading days")
        logging.info(f"  Date range: {self.preprocessed_data[0].date} to {self.preprocessed_data[-1].date}")

    def create_walk_forward_windows(self) -> List[WalkForwardWindow]:
        """
        Create time-based train/test windows

        Returns list of WalkForwardWindow objects with train/test splits
        """
        if not self.preprocessed_data:
            raise ValueError("Data not loaded. Call load_data() first.")

        # Get date range
        start_date = self.preprocessed_data[0].date
        end_date = self.preprocessed_data[-1].date

        logging.info(f"Creating walk-forward windows from {start_date} to {end_date}")

        windows = []
        window_id = 1

        # Calculate window boundaries
        current_train_start = start_date

        while True:
            # Calculate dates for this window
            train_end = date(
                current_train_start.year + self.config.train_period_years,
                current_train_start.month,
                current_train_start.day
            )

            test_start = train_end
            test_end = date(
                test_start.year + self.config.test_period_years,
                test_start.month,
                test_start.day
            )

            # Check if we have enough data
            if test_end > end_date:
                # Adjust test_end to available data
                test_end = end_date
                if test_end <= test_start:
                    break  # Not enough data for this window

            # Split data into train and test
            train_data = [day for day in self.preprocessed_data
                         if current_train_start <= day.date < train_end]
            test_data = [day for day in self.preprocessed_data
                        if test_start <= day.date < test_end]

            # Check minimum requirements
            if len(train_data) < 50 or len(test_data) < 20:
                logging.warning(f"Skipping window {window_id}: insufficient data")
                break

            # Create window
            window = WalkForwardWindow(
                window_id=window_id,
                train_start=current_train_start,
                train_end=train_end,
                test_start=test_start,
                test_end=test_end,
                train_data=train_data,
                test_data=test_data
            )

            windows.append(window)
            logging.info(f"Window {window_id}: Train {current_train_start} to {train_end}, Test {test_start} to {test_end}")
            logging.info(f"  Train days: {len(train_data)}, Test days: {len(test_data)}")

            # Move to next window
            if self.config.window_type == "rolling":
                # Rolling window: move start forward by test period
                current_train_start = test_start
            else:
                # Expanding window: move start forward by 1 year
                current_train_start = date(
                    current_train_start.year + 1,
                    current_train_start.month,
                    current_train_start.day
                )

            window_id += 1

            # Safety check
            if window_id > 10:
                logging.warning("Maximum windows (10) reached")
                break

        self.windows = windows
        logging.info(f"Created {len(windows)} walk-forward windows")

        return windows

    def optimize_on_training_data(self, window: WalkForwardWindow) -> Dict[str, float]:
        """
        Run Bayesian optimization on training data ONLY

        This ensures no data leakage - parameters are found using only
        the training period.
        """
        logging.info(f"Optimizing window {window.window_id} on training data...")
        logging.info(f"  Training period: {window.train_start} to {window.train_end}")

        # Create optimizer configuration
        opt_config = OptimizationConfig(
            sample_mode=False,
            max_workers=self.config.max_workers,
            enable_progress_tracking=self.config.enable_progress_tracking,
            enable_risk_management=self.config.enable_risk_management,
            create_results_dir=False
        )

        # Create optimizer and inject ONLY training data
        optimizer = EnhancedKrautGapOptimizer(opt_config)
        optimizer.preprocessed_data = window.train_data

        # Run Bayesian optimization
        best_params = optimizer.bayesian_optimization(n_trials=self.config.n_trials_per_window)

        # Calculate training metrics
        train_trades = optimizer.backtest_strategy_vectorized(best_params)
        train_metrics = optimizer.calculate_comprehensive_metrics_optimized(train_trades)

        logging.info(f"  Training Sharpe: {train_metrics['sharpe_ratio']:.3f}")
        logging.info(f"  Training trades: {len(train_trades)}")

        # Store results in window
        window.optimal_params = best_params
        window.train_metrics = train_metrics
        window.train_trades = train_trades

        return best_params

    def validate_on_test_data(self, window: WalkForwardWindow) -> Dict[str, float]:
        """
        Test optimized parameters on out-of-sample data

        This provides realistic performance expectations - the test data
        was never used during optimization.
        """
        if not window.optimal_params:
            raise ValueError("Window has no optimal parameters. Run optimize_on_training_data() first.")

        logging.info(f"Validating window {window.window_id} on out-of-sample data...")
        logging.info(f"  Test period: {window.test_start} to {window.test_end}")

        # Create optimizer and inject ONLY test data
        opt_config = OptimizationConfig(
            sample_mode=False,
            enable_progress_tracking=False,
            create_results_dir=False
        )

        optimizer = EnhancedKrautGapOptimizer(opt_config)
        optimizer.preprocessed_data = window.test_data

        # Backtest with parameters found on training data
        test_trades = optimizer.backtest_strategy_vectorized(window.optimal_params)
        test_metrics = optimizer.calculate_comprehensive_metrics_optimized(test_trades)

        logging.info(f"  Test Sharpe: {test_metrics['sharpe_ratio']:.3f}")
        logging.info(f"  Test trades: {len(test_trades)}")

        # Store results
        window.test_metrics = test_metrics
        window.test_trades = test_trades

        return test_metrics

    def run_walk_forward_analysis(self) -> WalkForwardResults:
        """
        Execute complete walk-forward analysis

        Returns WalkForwardResults with all windows and aggregate metrics
        """
        logging.info("="*80)
        logging.info("STARTING WALK-FORWARD ANALYSIS")
        logging.info("="*80)

        # Load data if not already loaded
        if not self.preprocessed_data:
            self.load_data()

        # Create windows
        if not self.windows:
            self.create_walk_forward_windows()

        if not self.windows:
            raise ValueError("No valid walk-forward windows created")

        # Process each window
        for window in self.windows:
            logging.info(f"\n{'='*80}")
            logging.info(f"WINDOW {window.window_id}/{len(self.windows)}")
            logging.info(f"{'='*80}")

            # Optimize on training data
            self.optimize_on_training_data(window)

            # Validate on test data
            self.validate_on_test_data(window)

            # Calculate degradation
            train_sharpe = window.train_metrics['sharpe_ratio']
            test_sharpe = window.test_metrics['sharpe_ratio']
            degradation = ((train_sharpe - test_sharpe) / train_sharpe * 100) if train_sharpe != 0 else 0

            logging.info(f"\nWindow {window.window_id} Results:")
            logging.info(f"  In-sample Sharpe:  {train_sharpe:.3f}")
            logging.info(f"  Out-of-sample Sharpe: {test_sharpe:.3f}")
            logging.info(f"  Degradation: {degradation:+.1f}%")

        # Aggregate results
        results = self._aggregate_results()

        # Save results
        self._save_results(results)

        logging.info(f"\n{'='*80}")
        logging.info("WALK-FORWARD ANALYSIS COMPLETE")
        logging.info(f"{'='*80}")
        logging.info(f"Results saved to: {self.results_dir}")

        return results

    def _aggregate_results(self) -> WalkForwardResults:
        """Aggregate results across all windows"""
        logging.info("\nAggregating results across all windows...")

        # Calculate average metrics
        in_sample_sharpes = [w.train_metrics['sharpe_ratio'] for w in self.windows]
        out_of_sample_sharpes = [w.test_metrics['sharpe_ratio'] for w in self.windows]

        avg_is = np.mean(in_sample_sharpes)
        avg_oos = np.mean(out_of_sample_sharpes)
        degradation = ((avg_is - avg_oos) / avg_is * 100) if avg_is != 0 else 0

        # Analyze parameter stability
        param_evolution = pd.DataFrame([w.optimal_params for w in self.windows])
        param_cv = {}
        for col in param_evolution.columns:
            cv = param_evolution[col].std() / param_evolution[col].mean() if param_evolution[col].mean() != 0 else 0
            param_cv[col] = cv

        # Determine if parameters are stable
        is_stable = all(cv < self.config.stability_threshold for cv in param_cv.values())

        # Determine if profitable out-of-sample
        is_profitable = avg_oos > 0

        # Generate recommendation
        if is_profitable and is_stable:
            recommendation = "PASS: Strategy shows positive out-of-sample performance with stable parameters."
        elif is_profitable and not is_stable:
            recommendation = "CAUTION: Profitable but parameters are unstable across time periods."
        elif not is_profitable and is_stable:
            recommendation = "FAIL: Stable parameters but unprofitable out-of-sample."
        else:
            recommendation = "FAIL: Unprofitable with unstable parameters. Strategy not recommended."

        results = WalkForwardResults(
            windows=self.windows,
            config=self.config,
            avg_in_sample_sharpe=avg_is,
            avg_out_of_sample_sharpe=avg_oos,
            performance_degradation=degradation,
            parameter_stability=param_cv,
            parameter_evolution=param_evolution,
            is_profitable_oos=is_profitable,
            is_parameters_stable=is_stable,
            recommendation=recommendation
        )

        return results

    def _save_results(self, results: WalkForwardResults) -> None:
        """Save walk-forward results to files"""
        logging.info("Saving results...")

        # Summary JSON
        summary = {
            'config': {
                'train_years': self.config.train_period_years,
                'test_years': self.config.test_period_years,
                'window_type': self.config.window_type,
                'n_trials': self.config.n_trials_per_window
            },
            'aggregate_metrics': {
                'avg_in_sample_sharpe': results.avg_in_sample_sharpe,
                'avg_out_of_sample_sharpe': results.avg_out_of_sample_sharpe,
                'performance_degradation_pct': results.performance_degradation
            },
            'parameter_stability': results.parameter_stability,
            'assessment': {
                'is_profitable_oos': results.is_profitable_oos,
                'is_parameters_stable': results.is_parameters_stable,
                'recommendation': results.recommendation
            },
            'windows': []
        }

        # Add window details
        for window in results.windows:
            summary['windows'].append({
                'window_id': window.window_id,
                'train_period': f"{window.train_start} to {window.train_end}",
                'test_period': f"{window.test_start} to {window.test_end}",
                'optimal_params': window.optimal_params,
                'train_metrics': window.train_metrics,
                'test_metrics': window.test_metrics
            })

        # Save summary
        with open(self.results_dir / 'walk_forward_summary.json', 'w') as f:
            json.dump(summary, f, indent=2, default=str)

        # Save parameter evolution
        results.parameter_evolution.to_csv(self.results_dir / 'parameter_evolution.csv', index=False)

        # Save detailed trade-by-trade CSVs
        self._save_detailed_trades(results)

        logging.info(f"  Saved: walk_forward_summary.json")
        logging.info(f"  Saved: parameter_evolution.csv")

    def _save_detailed_trades(self, results: WalkForwardResults) -> None:
        """
        Save detailed trade-by-trade CSV files with parameters

        Creates separate CSVs for in-sample and out-of-sample trades,
        plus a combined file with all trades across all windows.
        """
        all_train_trades = []
        all_test_trades = []

        # Create trades directory
        trades_dir = self.results_dir / 'trades'
        trades_dir.mkdir(exist_ok=True)

        # Process each window
        for window in results.windows:
            params = window.optimal_params

            # Process training trades
            if window.train_trades:
                for trade in window.train_trades:
                    trade_with_params = trade.copy()
                    # Add window information
                    trade_with_params['window_id'] = window.window_id
                    trade_with_params['window_type'] = 'in_sample'
                    trade_with_params['train_start'] = window.train_start
                    trade_with_params['train_end'] = window.train_end
                    trade_with_params['test_start'] = window.test_start
                    trade_with_params['test_end'] = window.test_end
                    # Add parameters used
                    for param_name, param_value in params.items():
                        trade_with_params[f'param_{param_name}'] = param_value
                    all_train_trades.append(trade_with_params)

            # Process test trades
            if window.test_trades:
                for trade in window.test_trades:
                    trade_with_params = trade.copy()
                    # Add window information
                    trade_with_params['window_id'] = window.window_id
                    trade_with_params['window_type'] = 'out_of_sample'
                    trade_with_params['train_start'] = window.train_start
                    trade_with_params['train_end'] = window.train_end
                    trade_with_params['test_start'] = window.test_start
                    trade_with_params['test_end'] = window.test_end
                    # Add parameters used
                    for param_name, param_value in params.items():
                        trade_with_params[f'param_{param_name}'] = param_value
                    all_test_trades.append(trade_with_params)

        # Define column order
        base_columns = [
            'date', 'weekday', 'direction', 'gap', 'gap_type',
            'prev_trading_date', 'prev_close_mid', 'current_open_mid',
            'first_high_ask', 'first_low_bid', 'entry_trigger',
            'target_exit', 'stop_loss', 'exit_price', 'exit_reason', 'pnl'
        ]

        # Save in-sample trades
        if all_train_trades:
            df_train = pd.DataFrame(all_train_trades)
            # Reorder columns: base columns first, then parameters, then window info
            param_cols = [col for col in df_train.columns if col.startswith('param_')]
            window_cols = ['window_id', 'window_type', 'train_start', 'train_end', 'test_start', 'test_end']
            ordered_cols = base_columns + param_cols + window_cols
            df_train = df_train[ordered_cols]

            train_file = trades_dir / 'in_sample_trades.csv'
            df_train.to_csv(train_file, index=False)
            logging.info(f"  Saved: trades/in_sample_trades.csv ({len(df_train)} trades)")

        # Save out-of-sample trades
        if all_test_trades:
            df_test = pd.DataFrame(all_test_trades)
            # Reorder columns: base columns first, then parameters, then window info
            param_cols = [col for col in df_test.columns if col.startswith('param_')]
            window_cols = ['window_id', 'window_type', 'train_start', 'train_end', 'test_start', 'test_end']
            ordered_cols = base_columns + param_cols + window_cols
            df_test = df_test[ordered_cols]

            test_file = trades_dir / 'out_of_sample_trades.csv'
            df_test.to_csv(test_file, index=False)
            logging.info(f"  Saved: trades/out_of_sample_trades.csv ({len(df_test)} trades)")

        # Save combined file
        all_trades = all_train_trades + all_test_trades
        if all_trades:
            df_all = pd.DataFrame(all_trades)
            # Reorder columns
            param_cols = [col for col in df_all.columns if col.startswith('param_')]
            window_cols = ['window_id', 'window_type', 'train_start', 'train_end', 'test_start', 'test_end']
            ordered_cols = base_columns + param_cols + window_cols
            df_all = df_all[ordered_cols]

            # Sort by date
            df_all = df_all.sort_values('date')

            combined_file = trades_dir / 'all_trades_combined.csv'
            df_all.to_csv(combined_file, index=False)
            logging.info(f"  Saved: trades/all_trades_combined.csv ({len(df_all)} trades)")

        # Save per-window trades for detailed analysis
        for window in results.windows:
            window_dir = trades_dir / f'window_{window.window_id}'
            window_dir.mkdir(exist_ok=True)

            params = window.optimal_params

            # Save window train trades
            if window.train_trades:
                df_window_train = pd.DataFrame(window.train_trades)
                # Add parameters
                for param_name, param_value in params.items():
                    df_window_train[f'param_{param_name}'] = param_value

                param_cols = [col for col in df_window_train.columns if col.startswith('param_')]
                ordered_cols = base_columns + param_cols
                df_window_train = df_window_train[ordered_cols]

                window_train_file = window_dir / f'window_{window.window_id}_train_trades.csv'
                df_window_train.to_csv(window_train_file, index=False)

            # Save window test trades
            if window.test_trades:
                df_window_test = pd.DataFrame(window.test_trades)
                # Add parameters
                for param_name, param_value in params.items():
                    df_window_test[f'param_{param_name}'] = param_value

                param_cols = [col for col in df_window_test.columns if col.startswith('param_')]
                ordered_cols = base_columns + param_cols
                df_window_test = df_window_test[ordered_cols]

                window_test_file = window_dir / f'window_{window.window_id}_test_trades.csv'
                df_window_test.to_csv(window_test_file, index=False)

            logging.info(f"  Saved: trades/window_{window.window_id}/ (train & test trades)")
