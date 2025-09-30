#!/usr/bin/env python3
"""
Time-Based Cross-Validation Module

This module implements time-based (non-shuffled) cross-validation to validate
strategy parameters across multiple out-of-sample periods.

Key differences from standard k-fold CV:
- Maintains temporal ordering (no shuffling)
- Uses overlapping or sequential time windows
- Provides multiple out-of-sample validation periods
- Assesses parameter consistency across different market regimes

This is complementary to walk-forward analysis and provides additional
validation that parameters are not overfit to a specific time period.
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, date, timedelta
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
class TimeBasedCVConfig:
    """Configuration for time-based cross-validation"""
    # CV configuration
    n_splits: int = 5  # Number of train/test splits
    test_period_months: int = 6  # Months of out-of-sample testing per split
    min_train_months: int = 12  # Minimum training period
    overlap_months: int = 3  # Overlap between consecutive training periods

    # Optimization settings
    n_trials_per_split: int = 50  # Bayesian trials per training period
    min_train_trades: int = 30  # Minimum trades required in training
    min_test_trades: int = 10  # Minimum trades required in testing

    # Consistency assessment
    consistency_threshold: float = 0.5  # Max CV for "consistent" performance
    min_profitable_splits: int = 3  # Minimum splits that must be profitable OOS

    # Resource management
    max_workers: Optional[int] = 2
    enable_progress_tracking: bool = True

    # Risk management (inherited settings)
    enable_risk_management: bool = True
    initial_capital: float = 100000


@dataclass
class CVSplit:
    """Represents a single cross-validation split"""
    split_id: int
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
class TimeBasedCVResults:
    """Results from time-based cross-validation"""
    splits: List[CVSplit]
    config: TimeBasedCVConfig

    # Aggregate metrics
    avg_train_sharpe: float = 0.0
    avg_test_sharpe: float = 0.0
    std_test_sharpe: float = 0.0
    performance_consistency: float = 0.0  # CV of test Sharpes

    # Parameter analysis
    parameter_consistency: Dict[str, float] = field(default_factory=dict)
    parameter_ranges: pd.DataFrame = field(default_factory=pd.DataFrame)

    # Overall assessment
    n_profitable_splits: int = 0
    is_consistent_performance: bool = False
    is_parameters_consistent: bool = False
    recommendation: str = ""


class TimeBasedCrossValidator:
    """
    Time-Based Cross-Validator for parameter validation

    This class implements proper time-based cross-validation with
    multiple overlapping train/test splits to assess parameter
    stability and performance consistency.
    """

    def __init__(self, config: TimeBasedCVConfig = None):
        """Initialize time-based cross-validator"""
        self.config = config or TimeBasedCVConfig()
        self.splits: List[CVSplit] = []
        self.preprocessed_data: Optional[List[PreprocessedDayData]] = None

        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )

        # Create results directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.results_dir = Path(f"time_based_cv_results_{timestamp}")
        self.results_dir.mkdir(exist_ok=True)

        logging.info("Time-Based Cross-Validator initialized")
        logging.info(f"  Number of splits: {self.config.n_splits}")
        logging.info(f"  Test period: {self.config.test_period_months} months")
        logging.info(f"  Min train period: {self.config.min_train_months} months")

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

    def create_cv_splits(self) -> List[CVSplit]:
        """
        Create overlapping time-based train/test splits

        Strategy:
        - Start with minimum training period
        - Create test period after training
        - Slide forward with overlap to create next split
        - Each split is independent and temporally ordered

        Returns list of CVSplit objects
        """
        if not self.preprocessed_data:
            raise ValueError("Data not loaded. Call load_data() first.")

        # Get date range
        start_date = self.preprocessed_data[0].date
        end_date = self.preprocessed_data[-1].date

        logging.info(f"Creating time-based CV splits from {start_date} to {end_date}")

        # Calculate total months available
        total_months = (end_date.year - start_date.year) * 12 + (end_date.month - start_date.month)
        logging.info(f"  Total months available: {total_months}")

        # Calculate split parameters
        min_months_per_split = self.config.min_train_months + self.config.test_period_months

        if total_months < min_months_per_split:
            raise ValueError(f"Insufficient data: need {min_months_per_split} months, have {total_months}")

        splits = []
        split_id = 1

        # Calculate step size based on overlap
        step_months = max(1, self.config.test_period_months - self.config.overlap_months)

        current_train_start = start_date

        while split_id <= self.config.n_splits:
            # Calculate training end date
            train_months = self.config.min_train_months + (split_id - 1) * step_months
            train_end = self._add_months(current_train_start, train_months)

            # Calculate test period
            test_start = train_end
            test_end = self._add_months(test_start, self.config.test_period_months)

            # Check if we have enough data
            if test_end > end_date:
                # Adjust test_end to available data
                test_end = end_date
                if test_end <= test_start:
                    logging.warning(f"Not enough data for split {split_id}")
                    break

            # Split data into train and test
            train_data = [day for day in self.preprocessed_data
                         if current_train_start <= day.date < train_end]
            test_data = [day for day in self.preprocessed_data
                        if test_start <= day.date < test_end]

            # Check minimum requirements
            if len(train_data) < 50 or len(test_data) < 20:
                logging.warning(f"Skipping split {split_id}: insufficient data")
                break

            # Create split
            split = CVSplit(
                split_id=split_id,
                train_start=current_train_start,
                train_end=train_end,
                test_start=test_start,
                test_end=test_end,
                train_data=train_data,
                test_data=test_data
            )

            splits.append(split)
            logging.info(f"Split {split_id}: Train {current_train_start} to {train_end} ({len(train_data)} days), "
                        f"Test {test_start} to {test_end} ({len(test_data)} days)")

            # Move to next split (start overlaps with previous test period)
            current_train_start = self._add_months(current_train_start, step_months)
            split_id += 1

            # Check if we've created enough splits
            if len(splits) >= self.config.n_splits:
                break

            # Safety check
            if split_id > 10:
                logging.warning("Maximum splits (10) reached")
                break

        self.splits = splits
        logging.info(f"Created {len(splits)} cross-validation splits")

        return splits

    def _add_months(self, start_date: date, months: int) -> date:
        """Add months to a date, handling month/year overflow"""
        month = start_date.month + months
        year = start_date.year + (month - 1) // 12
        month = ((month - 1) % 12) + 1

        # Handle day overflow (e.g., Jan 31 + 1 month = Feb 28/29)
        day = start_date.day
        while True:
            try:
                return date(year, month, day)
            except ValueError:
                day -= 1

    def optimize_split(self, split: CVSplit) -> Dict[str, float]:
        """
        Run Bayesian optimization on a single CV split's training data

        This ensures each split finds its own optimal parameters
        independently, allowing us to assess parameter stability.
        """
        logging.info(f"Optimizing split {split.split_id} on training data...")
        logging.info(f"  Training period: {split.train_start} to {split.train_end}")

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
        optimizer.preprocessed_data = split.train_data

        # Run Bayesian optimization
        best_params = optimizer.bayesian_optimization(n_trials=self.config.n_trials_per_split)

        # Calculate training metrics
        train_trades = optimizer.backtest_strategy_vectorized(best_params)
        train_metrics = optimizer.calculate_comprehensive_metrics_optimized(train_trades)

        logging.info(f"  Training Sharpe: {train_metrics['sharpe_ratio']:.3f}")
        logging.info(f"  Training trades: {len(train_trades)}")

        # Store results in split
        split.optimal_params = best_params
        split.train_metrics = train_metrics
        split.train_trades = train_trades

        return best_params

    def validate_split(self, split: CVSplit) -> Dict[str, float]:
        """
        Test optimized parameters on a single CV split's test data

        This provides out-of-sample validation for each split.
        """
        if not split.optimal_params:
            raise ValueError("Split has no optimal parameters. Run optimize_split() first.")

        logging.info(f"Validating split {split.split_id} on out-of-sample data...")
        logging.info(f"  Test period: {split.test_start} to {split.test_end}")

        # Create optimizer and inject ONLY test data
        opt_config = OptimizationConfig(
            sample_mode=False,
            enable_progress_tracking=False,
            create_results_dir=False
        )

        optimizer = EnhancedKrautGapOptimizer(opt_config)
        optimizer.preprocessed_data = split.test_data

        # Backtest with parameters found on training data
        test_trades = optimizer.backtest_strategy_vectorized(split.optimal_params)
        test_metrics = optimizer.calculate_comprehensive_metrics_optimized(test_trades)

        logging.info(f"  Test Sharpe: {test_metrics['sharpe_ratio']:.3f}")
        logging.info(f"  Test trades: {len(test_trades)}")

        # Store results
        split.test_metrics = test_metrics
        split.test_trades = test_trades

        return test_metrics

    def run_cross_validation(self) -> TimeBasedCVResults:
        """
        Execute complete time-based cross-validation

        Returns TimeBasedCVResults with all splits and aggregate metrics
        """
        logging.info("="*80)
        logging.info("STARTING TIME-BASED CROSS-VALIDATION")
        logging.info("="*80)

        # Load data if not already loaded
        if not self.preprocessed_data:
            self.load_data()

        # Create splits
        if not self.splits:
            self.create_cv_splits()

        if not self.splits:
            raise ValueError("No valid CV splits created")

        # Process each split
        for split in self.splits:
            logging.info(f"\n{'='*80}")
            logging.info(f"CV SPLIT {split.split_id}/{len(self.splits)}")
            logging.info(f"{'='*80}")

            # Optimize on training data
            self.optimize_split(split)

            # Validate on test data
            self.validate_split(split)

            # Calculate degradation
            train_sharpe = split.train_metrics['sharpe_ratio']
            test_sharpe = split.test_metrics['sharpe_ratio']
            degradation = ((train_sharpe - test_sharpe) / train_sharpe * 100) if train_sharpe != 0 else 0

            logging.info(f"\nSplit {split.split_id} Results:")
            logging.info(f"  In-sample Sharpe:  {train_sharpe:.3f}")
            logging.info(f"  Out-of-sample Sharpe: {test_sharpe:.3f}")
            logging.info(f"  Degradation: {degradation:+.1f}%")

        # Aggregate results
        results = self._aggregate_results()

        # Save results
        self._save_results(results)

        logging.info(f"\n{'='*80}")
        logging.info("TIME-BASED CROSS-VALIDATION COMPLETE")
        logging.info(f"{'='*80}")
        logging.info(f"Results saved to: {self.results_dir}")

        return results

    def _aggregate_results(self) -> TimeBasedCVResults:
        """Aggregate results across all CV splits"""
        logging.info("\nAggregating results across all CV splits...")

        # Calculate performance metrics
        train_sharpes = [s.train_metrics['sharpe_ratio'] for s in self.splits]
        test_sharpes = [s.test_metrics['sharpe_ratio'] for s in self.splits]

        avg_train = np.mean(train_sharpes)
        avg_test = np.mean(test_sharpes)
        std_test = np.std(test_sharpes)

        # Performance consistency (CV of test Sharpes)
        consistency = (std_test / avg_test) if avg_test != 0 else float('inf')

        # Count profitable splits
        n_profitable = sum(1 for s in test_sharpes if s > 0)

        # Analyze parameter consistency
        param_df = pd.DataFrame([s.optimal_params for s in self.splits])
        param_cv = {}
        for col in param_df.columns:
            cv = param_df[col].std() / param_df[col].mean() if param_df[col].mean() != 0 else 0
            param_cv[col] = cv

        # Determine if performance is consistent
        is_consistent_perf = consistency < self.config.consistency_threshold
        is_consistent_params = all(cv < 0.5 for cv in param_cv.values())
        is_profitable = n_profitable >= self.config.min_profitable_splits

        # Generate recommendation
        if is_profitable and is_consistent_perf and is_consistent_params:
            recommendation = "PASS: Strategy shows consistent profitable performance with stable parameters across time periods."
        elif is_profitable and is_consistent_perf:
            recommendation = "CAUTION: Profitable and consistent, but parameters vary across periods."
        elif is_profitable:
            recommendation = "CAUTION: Profitable on average but performance is inconsistent across periods."
        else:
            recommendation = "FAIL: Strategy does not show consistent profitability across time periods."

        results = TimeBasedCVResults(
            splits=self.splits,
            config=self.config,
            avg_train_sharpe=avg_train,
            avg_test_sharpe=avg_test,
            std_test_sharpe=std_test,
            performance_consistency=consistency,
            parameter_consistency=param_cv,
            parameter_ranges=param_df,
            n_profitable_splits=n_profitable,
            is_consistent_performance=is_consistent_perf,
            is_parameters_consistent=is_consistent_params,
            recommendation=recommendation
        )

        return results

    def _save_results(self, results: TimeBasedCVResults) -> None:
        """Save cross-validation results to files"""
        logging.info("Saving results...")

        # Summary JSON
        summary = {
            'config': {
                'n_splits': self.config.n_splits,
                'test_period_months': self.config.test_period_months,
                'min_train_months': self.config.min_train_months,
                'n_trials_per_split': self.config.n_trials_per_split
            },
            'aggregate_metrics': {
                'avg_train_sharpe': results.avg_train_sharpe,
                'avg_test_sharpe': results.avg_test_sharpe,
                'std_test_sharpe': results.std_test_sharpe,
                'performance_consistency_cv': results.performance_consistency
            },
            'parameter_consistency': results.parameter_consistency,
            'assessment': {
                'n_profitable_splits': results.n_profitable_splits,
                'is_consistent_performance': results.is_consistent_performance,
                'is_parameters_consistent': results.is_parameters_consistent,
                'recommendation': results.recommendation
            },
            'splits': []
        }

        # Add split details
        for split in results.splits:
            summary['splits'].append({
                'split_id': split.split_id,
                'train_period': f"{split.train_start} to {split.train_end}",
                'test_period': f"{split.test_start} to {split.test_end}",
                'optimal_params': split.optimal_params,
                'train_metrics': split.train_metrics,
                'test_metrics': split.test_metrics
            })

        # Save summary
        with open(self.results_dir / 'time_based_cv_summary.json', 'w') as f:
            json.dump(summary, f, indent=2, default=str)

        # Save parameter ranges
        results.parameter_ranges.to_csv(self.results_dir / 'parameter_ranges.csv', index=False)

        logging.info(f"  Saved: time_based_cv_summary.json")
        logging.info(f"  Saved: parameter_ranges.csv")


if __name__ == "__main__":
    """
    Standalone execution for testing
    """
    import sys

    print("="*80)
    print("TIME-BASED CROSS-VALIDATION")
    print("="*80)
    print()
    print("This validation approach prevents overfitting through:")
    print("  [+] Multiple independent train/test splits")
    print("  [+] Temporal ordering preservation")
    print("  [+] Overlapping time windows for robustness")
    print("  [+] Parameter consistency assessment")
    print("  [+] Performance stability analysis")
    print()
    print("Expected runtime: 20-40 minutes")
    print()

    # Configuration
    config = TimeBasedCVConfig(
        n_splits=5,
        test_period_months=6,
        min_train_months=12,
        overlap_months=3,
        n_trials_per_split=50,
        max_workers=2,
        enable_progress_tracking=True
    )

    print("Configuration:")
    print(f"  Number of splits: {config.n_splits}")
    print(f"  Test period: {config.test_period_months} months")
    print(f"  Min train period: {config.min_train_months} months")
    print(f"  Optimization trials per split: {config.n_trials_per_split}")
    print()

    try:
        # Create validator
        validator = TimeBasedCrossValidator(config)

        # Run full cross-validation
        results = validator.run_cross_validation()

        # Display summary
        print("\n" + "="*80)
        print("CROSS-VALIDATION RESULTS")
        print("="*80)
        print()
        print(f"Number of splits: {len(results.splits)}")
        print()
        print("Aggregate Performance:")
        print(f"  Average Train Sharpe:     {results.avg_train_sharpe:.3f}")
        print(f"  Average Test Sharpe:      {results.avg_test_sharpe:.3f}")
        print(f"  Std Dev Test Sharpe:      {results.std_test_sharpe:.3f}")
        print(f"  Performance Consistency:  {results.performance_consistency:.3f} (lower is better)")
        print()
        print("Parameter Consistency (Coefficient of Variation):")
        for param, cv in results.parameter_consistency.items():
            status = "[OK] Consistent" if cv < 0.5 else "[!] Variable"
            print(f"  {param:20s}: {cv:.3f} {status}")
        print()
        print("Assessment:")
        print(f"  Profitable Splits: {results.n_profitable_splits}/{len(results.splits)}")
        print(f"  Consistent Performance: {'[YES]' if results.is_consistent_performance else '[NO]'}")
        print(f"  Consistent Parameters: {'[YES]' if results.is_parameters_consistent else '[NO]'}")
        print()
        print("Recommendation:")
        print(f"  {results.recommendation}")
        print()
        print(f"Detailed results saved to: {validator.results_dir}")
        print("="*80)

        sys.exit(0)

    except Exception as e:
        print(f"\nError during cross-validation: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
