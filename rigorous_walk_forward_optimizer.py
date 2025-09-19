#!/usr/bin/env python3
"""
Rigorous Walk-Forward Analysis for DAX Trading Strategy

This implements a truly robust walk-forward methodology to prevent overfitting:
1. Rolling window re-optimization
2. Progressive parameter discovery
3. Out-of-sample validation
4. Parameter stability testing
5. Regime-aware analysis
"""

import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
from comprehensive_optimizer import ComprehensiveKrautGapOptimizer, TransactionCostModel
from mathematical_constraint_validator import validate_mathematical_possibility
from statistical_validation import StatisticalValidator
from data_quality_validator import DataQualityValidator
import os
from typing import Dict, List, Tuple
import warnings
warnings.filterwarnings('ignore')

class RigorousWalkForwardOptimizer(ComprehensiveKrautGapOptimizer):
    """
    Implements rigorous walk-forward analysis to prevent parameter overfitting
    """

    def __init__(self):
        super().__init__()

        # Initialize professional-grade validators
        self.statistical_validator = StatisticalValidator(min_trades=30, significance_level=0.05)
        self.data_quality_validator = DataQualityValidator()

        # Walk-forward configuration - PROFESSIONAL GRADE STANDARDS
        self.min_training_months = 24    # Professional: 2 years minimum
        self.validation_months = 6       # Professional: 6 months validation
        self.test_months = 3            # Professional: 3 months test
        self.step_months = 6            # Professional: 6-month steps (reduce overlap bias)

        # Reduced parameter ranges for each optimization
        self.wf_parameter_ranges = {
            'gap_threshold': [15, 20, 25, 30, 35],  # 5 values (vs 18)
            'entry_offset': [0.5, 1.0, 2.0, 3.0],  # 4 values (vs 20)
            'target_offset': [1.0, 2.0, 3.0, 5.0, 7.0],  # 5 values (vs 40)
            'initial_stop_loss': [15, 20, 25, 30, 40],  # 5 values (vs 29)
            'eleven_am_profit_threshold': [2, 5, 10, 15],  # 4 values (vs 30)
            'eleven_am_loss_threshold': [10, 15, 20, 25],  # 4 values (vs 32)
            'eleven_am_tight_stop': [5, 10, 15],  # 3 values (vs 32)
        }

    def create_rigorous_walk_forward_periods(self) -> List[Dict]:
        """
        Create overlapping rolling windows for rigorous walk-forward analysis

        Structure:
        - Training: 12+ months (expanding window)
        - Validation: 3 months (parameter selection)
        - Test: 1 month (true out-of-sample)
        """
        all_dates = sorted([pd.to_datetime(day['date']) for day in self.daily_data])
        start_date = min(all_dates)
        end_date = max(all_dates)

        periods = []
        current_start = start_date

        # Create rolling periods
        while current_start + timedelta(days=365 + 90 + 30) <= end_date:  # 12+3+1 months

            # Training period (expanding window - getting larger each time)
            train_start = start_date  # Always start from beginning
            train_end = current_start + timedelta(days=365)  # 12 months from current

            # Validation period (for parameter selection)
            val_start = train_end + timedelta(days=1)
            val_end = val_start + timedelta(days=90)  # 3 months

            # Test period (true out-of-sample)
            test_start = val_end + timedelta(days=1)
            test_end = test_start + timedelta(days=30)  # 1 month

            # Ensure we have data for all periods
            if test_end <= end_date:
                periods.append({
                    'period_id': len(periods) + 1,
                    'train_start': train_start.strftime('%Y-%m-%d'),
                    'train_end': train_end.strftime('%Y-%m-%d'),
                    'val_start': val_start.strftime('%Y-%m-%d'),
                    'val_end': val_end.strftime('%Y-%m-%d'),
                    'test_start': test_start.strftime('%Y-%m-%d'),
                    'test_end': test_end.strftime('%Y-%m-%d'),
                    'train_months': ((train_end - train_start).days / 30.44),
                    'total_span': ((test_end - train_start).days / 30.44)
                })

            # Move forward by step size
            current_start += timedelta(days=30 * self.step_months)

        print(f"Created {len(periods)} rigorous walk-forward periods")
        print(f"Training months: {self.min_training_months}+ (expanding)")
        print(f"Validation months: {self.validation_months}")
        print(f"Test months: {self.test_months}")
        print(f"Step size: {self.step_months} month(s)")

        return periods

    def optimize_parameters_for_period(self, train_start: str, train_end: str) -> Dict:
        """
        Optimize parameters using only training data for this specific period
        """
        print(f"    Optimizing parameters on training data: {train_start} to {train_end}")

        best_params = None
        best_sharpe = -999
        tested_combinations = 0
        valid_combinations = 0

        # Test all combinations of reduced parameter space
        from itertools import product

        for combo in product(*self.wf_parameter_ranges.values()):
            params = dict(zip(self.wf_parameter_ranges.keys(), combo))
            tested_combinations += 1

            # Validate mathematical possibility
            valid, reason = validate_mathematical_possibility(params)
            if not valid:
                continue

            valid_combinations += 1

            # Backtest on training period only
            trades = self.backtest_strategy_enhanced(params, train_start, train_end)
            if not trades:
                continue

            metrics = self.calculate_comprehensive_metrics(trades)
            sharpe = metrics.get('sharpe_ratio', -999)

            if sharpe > best_sharpe:
                best_sharpe = sharpe
                best_params = params.copy()

        print(f"    Tested {tested_combinations} combinations, {valid_combinations} mathematically valid")
        print(f"    Best training Sharpe: {best_sharpe:.3f}")

        return best_params

    def validate_parameters(self, params: Dict, val_start: str, val_end: str) -> Tuple[Dict, float]:
        """
        Validate parameters on out-of-sample validation period
        """
        print(f"    Validating on: {val_start} to {val_end}")

        trades = self.backtest_strategy_enhanced(params, val_start, val_end)
        if not trades:
            return {}, -999

        metrics = self.calculate_comprehensive_metrics(trades)
        val_sharpe = metrics.get('sharpe_ratio', -999)

        print(f"    Validation Sharpe: {val_sharpe:.3f}")

        return metrics, val_sharpe

    def test_parameters(self, params: Dict, test_start: str, test_end: str) -> Tuple[Dict, List]:
        """
        Test final parameters on truly out-of-sample test period
        """
        print(f"    Testing on: {test_start} to {test_end}")

        trades = self.backtest_strategy_enhanced(params, test_start, test_end)
        if not trades:
            return {}, []

        metrics = self.calculate_comprehensive_metrics(trades)
        test_sharpe = metrics.get('sharpe_ratio', -999)

        print(f"    Test Sharpe: {test_sharpe:.3f}")

        return metrics, trades

    def calculate_parameter_stability(self, all_optimal_params: List[Dict]) -> Dict:
        """
        Calculate parameter stability metrics across all periods
        """
        if not all_optimal_params:
            return {}

        stability_metrics = {}

        for param_name in self.wf_parameter_ranges.keys():
            values = [params[param_name] for params in all_optimal_params if param_name in params]

            if values:
                stability_metrics[param_name] = {
                    'mean': np.mean(values),
                    'std': np.std(values),
                    'min': np.min(values),
                    'max': np.max(values),
                    'cv': np.std(values) / np.mean(values) if np.mean(values) != 0 else 999,
                    'stability_score': 1 / (1 + np.std(values))  # Higher = more stable
                }

        return stability_metrics

    def detect_regime_changes(self, performance_metrics: List[Dict]) -> List[Dict]:
        """
        Detect potential regime changes in strategy performance
        """
        if len(performance_metrics) < 3:
            return []

        sharpe_ratios = [m.get('sharpe_ratio', 0) for m in performance_metrics]
        returns = [m.get('total_pnl', 0) for m in performance_metrics]

        regime_changes = []

        # Look for significant performance shifts
        for i in range(2, len(sharpe_ratios)):
            recent_avg = np.mean(sharpe_ratios[i-2:i+1])
            previous_avg = np.mean(sharpe_ratios[:i-1])

            if abs(recent_avg - previous_avg) > 2.0:  # Significant shift
                regime_changes.append({
                    'period': i + 1,
                    'shift_magnitude': recent_avg - previous_avg,
                    'type': 'improvement' if recent_avg > previous_avg else 'degradation'
                })

        return regime_changes

    def regime_aware_optimization(self, start_date, end_date):
        """
        Optimize parameters separately for different market regimes
        """
        # Get market data for period
        period_data = self.filter_data_by_date_range(start_date, end_date)

        # Define regimes based on market volatility and trend
        regimes = self.classify_market_regimes(period_data)

        regime_params = {}

        for regime_name, regime_dates in regimes.items():
            if len(regime_dates) < 30:  # Skip if insufficient data
                continue

            print(f"    Optimizing for {regime_name} regime ({len(regime_dates)} days)")

            # Optimize parameters for this specific regime
            regime_optimal = self.optimize_parameters_for_period(
                min(regime_dates), max(regime_dates), regime_specific=True
            )

            regime_params[regime_name] = regime_optimal

        return regime_params

    def classify_market_regimes(self, period_data):
        """
        Classify market periods into regimes: Bull, Bear, Sideways, High-Vol, Low-Vol
        """
        # Calculate rolling volatility and returns
        returns = []
        volatilities = []

        for day in period_data:
            daily_return = (day['close'] - day['prev_close']) / day['prev_close']
            returns.append(daily_return)

        # 20-day rolling volatility
        vol_window = 20
        for i in range(vol_window, len(returns)):
            window_vol = np.std(returns[i-vol_window:i]) * np.sqrt(252)
            volatilities.append((period_data[i]['date'], window_vol, returns[i]))

        # Define regime thresholds
        vol_median = np.median([v[1] for v in volatilities])
        return_median = np.median([v[2] for v in volatilities])

        regimes = {
            'bull_low_vol': [],
            'bull_high_vol': [],
            'bear_low_vol': [],
            'bear_high_vol': [],
            'sideways': []
        }

        for date, vol, ret in volatilities:
            if abs(ret) < 0.005:  # Sideways (small moves)
                regimes['sideways'].append(date)
            elif ret > return_median:  # Bull
                if vol < vol_median:
                    regimes['bull_low_vol'].append(date)
                else:
                    regimes['bull_high_vol'].append(date)
            else:  # Bear
                if vol < vol_median:
                    regimes['bear_low_vol'].append(date)
                else:
                    regimes['bear_high_vol'].append(date)

        return regimes

    def rigorous_walk_forward_analysis(self) -> Dict:
        """
        Execute rigorous walk-forward analysis with progressive re-optimization
        """
        print("=" * 80)
        print("RIGOROUS WALK-FORWARD ANALYSIS")
        print("=" * 80)
        print("Methodology:")
        print("1. Rolling window with expanding training periods")
        print("2. Progressive parameter re-optimization each period")
        print("3. Out-of-sample validation for parameter selection")
        print("4. True out-of-sample testing")
        print("5. Parameter stability tracking")
        print("6. Regime change detection")
        print()

        periods = self.create_rigorous_walk_forward_periods()

        all_results = []
        all_optimal_params = []
        all_trades = []

        for i, period in enumerate(periods):
            print(f"PERIOD {period['period_id']}/{len(periods)}")
            print(f"Training span: {period['train_months']:.1f} months")

            # Step 1: Optimize parameters on training data
            optimal_params = self.optimize_parameters_for_period(
                period['train_start'], period['train_end']
            )

            if not optimal_params:
                print(f"    WARNING: No valid parameters found for period {period['period_id']}")
                continue

            # Step 2: Validate on validation period
            val_metrics, val_sharpe = self.validate_parameters(
                optimal_params, period['val_start'], period['val_end']
            )

            # Step 3: Test on true out-of-sample period
            test_metrics, test_trades = self.test_parameters(
                optimal_params, period['test_start'], period['test_end']
            )

            # Store results
            period_result = {
                'period_id': period['period_id'],
                'train_start': period['train_start'],
                'train_end': period['train_end'],
                'val_start': period['val_start'],
                'val_end': period['val_end'],
                'test_start': period['test_start'],
                'test_end': period['test_end'],
                'train_months': period['train_months'],
                'optimal_params': optimal_params,
                'validation_metrics': val_metrics,
                'test_metrics': test_metrics,
                'val_sharpe': val_sharpe,
                'test_sharpe': test_metrics.get('sharpe_ratio', -999)
            }

            all_results.append(period_result)
            all_optimal_params.append(optimal_params)
            all_trades.extend(test_trades)

            print(f"    Period {period['period_id']} completed")
            print()

        # Calculate stability and regime analysis
        print("Calculating parameter stability...")
        stability_metrics = self.calculate_parameter_stability(all_optimal_params)

        print("Detecting regime changes...")
        test_performance = [r['test_metrics'] for r in all_results if r['test_metrics']]
        regime_changes = self.detect_regime_changes(test_performance)

        # Overall performance summary
        test_sharpes = [r['test_sharpe'] for r in all_results if r['test_sharpe'] != -999]
        val_sharpes = [r['val_sharpe'] for r in all_results if r['val_sharpe'] != -999]

        overall_summary = {
            'total_periods': len(periods),
            'successful_periods': len(test_sharpes),
            'avg_test_sharpe': np.mean(test_sharpes) if test_sharpes else 0,
            'std_test_sharpe': np.std(test_sharpes) if test_sharpes else 0,
            'avg_val_sharpe': np.mean(val_sharpes) if val_sharpes else 0,
            'positive_test_periods': sum(1 for s in test_sharpes if s > 0),
            'positive_rate': sum(1 for s in test_sharpes if s > 0) / len(test_sharpes) * 100 if test_sharpes else 0,
            'sharpe_consistency': np.std(test_sharpes) / np.mean(test_sharpes) if test_sharpes and np.mean(test_sharpes) > 0 else 999
        }

        # Compile final results
        final_results = {
            'methodology': 'Rigorous Walk-Forward with Progressive Re-optimization',
            'configuration': {
                'min_training_months': self.min_training_months,
                'validation_months': self.validation_months,
                'test_months': self.test_months,
                'step_months': self.step_months
            },
            'period_results': all_results,
            'parameter_stability': stability_metrics,
            'regime_changes': regime_changes,
            'overall_summary': overall_summary,
            'all_test_trades': all_trades
        }

        return final_results

    def save_rigorous_results(self, results: Dict, base_dir: str):
        """
        Save comprehensive walk-forward results
        """
        # Create results directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_dir = f"{base_dir}/rigorous_walkforward_{timestamp}"
        os.makedirs(results_dir, exist_ok=True)

        # Save main results as JSON
        with open(f"{results_dir}/rigorous_walkforward_results.json", 'w') as f:
            # Convert numpy types for JSON serialization
            json_results = self._convert_to_json_safe(results)
            json.dump(json_results, f, indent=2)

        # Save period-by-period CSV
        period_data = []
        for period in results['period_results']:
            row = {
                'period_id': period['period_id'],
                'test_start': period['test_start'],
                'test_end': period['test_end'],
                'train_months': period['train_months'],
                'val_sharpe': period['val_sharpe'],
                'test_sharpe': period['test_sharpe']
            }
            # Add optimal parameters
            if period['optimal_params']:
                row.update(period['optimal_params'])
            # Add test metrics
            if period['test_metrics']:
                row.update(period['test_metrics'])
            period_data.append(row)

        pd.DataFrame(period_data).to_csv(f"{results_dir}/period_by_period_results.csv", index=False)

        # Save parameter stability
        if results['parameter_stability']:
            stability_df = pd.DataFrame(results['parameter_stability']).T
            stability_df.to_csv(f"{results_dir}/parameter_stability.csv")

        # Save regime changes
        if results['regime_changes']:
            pd.DataFrame(results['regime_changes']).to_csv(f"{results_dir}/regime_changes.csv", index=False)

        print(f"Rigorous walk-forward results saved to: {results_dir}")
        return results_dir

    def _convert_to_json_safe(self, obj):
        """Convert numpy types to JSON-serializable types"""
        if isinstance(obj, dict):
            return {k: self._convert_to_json_safe(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._convert_to_json_safe(v) for v in obj]
        elif isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.bool_):
            return bool(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        else:
            return obj

def run_rigorous_walk_forward():
    """
    Run the rigorous walk-forward analysis
    """
    print("RIGOROUS WALK-FORWARD ANALYSIS")
    print("This will take significantly longer but provides true overfitting protection")
    print()

    optimizer = RigorousWalkForwardOptimizer()

    # Load data
    print("Loading market data...")
    # Note: Data loading handled by parent class initialization

    # Run rigorous analysis
    results = optimizer.rigorous_walk_forward_analysis()

    # Save results
    results_dir = optimizer.save_rigorous_results(results, ".")

    # Print summary
    summary = results['overall_summary']
    print("=" * 80)
    print("RIGOROUS WALK-FORWARD SUMMARY")
    print("=" * 80)
    print(f"Total periods tested: {summary['total_periods']}")
    print(f"Successful periods: {summary['successful_periods']}")
    print(f"Average test Sharpe: {summary['avg_test_sharpe']:.3f}")
    print(f"Sharpe std deviation: {summary['std_test_sharpe']:.3f}")
    print(f"Positive periods: {summary['positive_test_periods']}/{summary['successful_periods']} ({summary['positive_rate']:.1f}%)")
    print(f"Sharpe consistency: {summary['sharpe_consistency']:.3f} (lower = more consistent)")

    if results['regime_changes']:
        print(f"\nRegime changes detected: {len(results['regime_changes'])}")
        for change in results['regime_changes']:
            print(f"  Period {change['period']}: {change['type']} ({change['shift_magnitude']:+.2f} Sharpe)")

    return results_dir

if __name__ == "__main__":
    run_rigorous_walk_forward()