#!/usr/bin/env python3
"""
Permutation Testing for Opening Range Strategy

Implements comprehensive statistical validation through 5 permutation tests:
1. Trade Date Shuffling - Tests if timing matters
2. Return Shuffling - Tests if strategy beats random returns
3. Parameter Randomization - Tests if optimized params beat random selection
4. Block Bootstrap - Preserves some time structure while testing
5. Monte Carlo Stability - Tests parameter stability

Strategy validates if ≥60% of tests show p < 0.05
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Tuple
import json
from pathlib import Path
from tqdm import tqdm

from .opening_range_optimizer import OpeningRangeOptimizer


class OpeningRangePermutationTester:
    """
    Comprehensive permutation testing for Opening Range strategy validation
    """

    def __init__(self, optimizer: OpeningRangeOptimizer, n_permutations: int = 1000,
                 confidence_level: float = 0.95, random_seed: int = 42):
        """
        Initialize permutation tester

        Args:
            optimizer: OpeningRangeOptimizer instance
            n_permutations: Number of permutations per test
            confidence_level: Confidence level (default 0.95)
            random_seed: Random seed for reproducibility
        """
        self.optimizer = optimizer
        self.n_permutations = n_permutations
        self.confidence_level = confidence_level
        self.alpha = 1 - confidence_level
        np.random.seed(random_seed)

        # Results storage
        self.test_results = {}

        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )

    def test_1_date_shuffling(self, trades_df: pd.DataFrame, best_params: Dict) -> Dict:
        """
        Test 1: Shuffle trade dates to test if timing matters

        Hypothesis: Strategy performance comes from timing, not random luck
        Null: Shuffled dates produce similar results
        """
        logging.info(f"Running Trade Date Shuffle Test ({self.n_permutations} permutations)...")

        if len(trades_df) == 0:
            return self._empty_test_result("trade_date_shuffle")

        # Calculate actual metrics
        actual_metrics = self.optimizer.calculate_metrics(trades_df.to_dict('records'))
        actual_sharpe = actual_metrics['sharpe_ratio']
        actual_pnl = actual_metrics['total_pnl']

        # Store original dates
        original_dates = trades_df['date'].values.copy()

        # Run permutations
        permuted_sharpes = []
        permuted_pnls = []

        for i in tqdm(range(self.n_permutations), desc="Date Shuffle", disable=False):
            # Shuffle the dates
            shuffled_dates = np.random.permutation(original_dates)

            # Create new trades with shuffled dates
            shuffled_trades = trades_df.copy()
            shuffled_trades['date'] = shuffled_dates

            # Calculate metrics
            metrics = self.optimizer.calculate_metrics(shuffled_trades.to_dict('records'))
            permuted_sharpes.append(metrics['sharpe_ratio'])
            permuted_pnls.append(metrics['total_pnl'])

        # Calculate p-values
        permuted_sharpes = np.array(permuted_sharpes)
        permuted_pnls = np.array(permuted_pnls)

        sharpe_p_value = np.mean(permuted_sharpes >= actual_sharpe)
        pnl_p_value = np.mean(permuted_pnls >= actual_pnl)

        result = {
            'test_name': 'Trade Date Shuffle',
            'actual_sharpe': actual_sharpe,
            'actual_pnl': actual_pnl,
            'sharpe_p_value': sharpe_p_value,
            'pnl_p_value': pnl_p_value,
            'sharpe_significant': sharpe_p_value < self.alpha,
            'pnl_significant': pnl_p_value < self.alpha,
            'interpretation': (
                "SIGNIFICANT: Timing matters" if sharpe_p_value < self.alpha
                else "NOT SIGNIFICANT: Timing doesn't matter"
            )
        }

        self.test_results['date_shuffling'] = result
        logging.info(f"  Sharpe p-value: {sharpe_p_value:.4f}")
        logging.info(f"  Result: {result['interpretation']}")

        return result

    def test_2_return_shuffling(self, trades_df: pd.DataFrame) -> Dict:
        """
        Test 2: Shuffle P&L returns while keeping trade structure

        Hypothesis: Strategy generates skill-based returns, not random walk
        Null: Random returns with same frequency produce similar metrics
        """
        logging.info(f"Running Return Shuffle Test ({self.n_permutations} permutations)...")

        if len(trades_df) == 0:
            return self._empty_test_result("return_shuffle")

        # Calculate actual metrics
        actual_metrics = self.optimizer.calculate_metrics(trades_df.to_dict('records'))
        actual_sharpe = actual_metrics['sharpe_ratio']
        actual_win_rate = actual_metrics['win_rate']

        # Store original returns
        original_returns = trades_df['pnl'].values.copy()

        # Run permutations
        permuted_sharpes = []
        permuted_win_rates = []

        for i in tqdm(range(self.n_permutations), desc="Return Shuffle", disable=False):
            # Shuffle the returns
            shuffled_returns = np.random.permutation(original_returns)

            # Create new trades with shuffled returns
            shuffled_trades = trades_df.copy()
            shuffled_trades['pnl'] = shuffled_returns

            # Calculate metrics
            metrics = self.optimizer.calculate_metrics(shuffled_trades.to_dict('records'))
            permuted_sharpes.append(metrics['sharpe_ratio'])
            permuted_win_rates.append(metrics['win_rate'])

        # Calculate p-values
        permuted_sharpes = np.array(permuted_sharpes)
        sharpe_p_value = np.mean(permuted_sharpes >= actual_sharpe)

        result = {
            'test_name': 'Return Shuffle',
            'actual_sharpe': actual_sharpe,
            'actual_win_rate': actual_win_rate,
            'sharpe_p_value': sharpe_p_value,
            'sharpe_significant': sharpe_p_value < self.alpha,
            'interpretation': (
                "SIGNIFICANT: Returns show skill" if sharpe_p_value < self.alpha
                else "NOT SIGNIFICANT: Returns are random"
            )
        }

        self.test_results['return_shuffling'] = result
        logging.info(f"  Sharpe p-value: {sharpe_p_value:.4f}")
        logging.info(f"  Result: {result['interpretation']}")

        return result

    def test_3_parameter_randomization(self, best_params: Dict, n_random_tests: int = 100) -> Dict:
        """
        Test 3: Compare optimized params vs random parameter selection

        Hypothesis: Optimized parameters outperform random selection
        Null: Random parameters perform similarly
        """
        logging.info(f"Running Parameter Randomization Test ({n_random_tests} random param sets)...")

        # Backtest with optimized parameters
        optimized_trades = self.optimizer.backtest_strategy(best_params)
        optimized_metrics = self.optimizer.calculate_metrics(optimized_trades)
        optimized_sharpe = optimized_metrics['sharpe_ratio']

        # Test random parameter combinations
        random_sharpes = []

        for i in tqdm(range(n_random_tests), desc="Random Params", disable=False):
            # Generate random parameters
            random_params = {
                'range_candles': np.random.choice([2, 3, 4, 5]),
                'entry_offset': np.random.choice([1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]),
                'stop_loss': np.random.choice([25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80]),
                'risk_reward_ratio': np.random.choice([1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0]),
                'trailing_type': 'none',
                'gap_threshold': 0,
                'gap_enforcement': 'track_only'
            }

            # Backtest
            random_trades = self.optimizer.backtest_strategy(random_params)
            random_metrics = self.optimizer.calculate_metrics(random_trades)
            random_sharpes.append(random_metrics['sharpe_ratio'])

        # Calculate p-value
        random_sharpes = np.array(random_sharpes)
        p_value = np.mean(random_sharpes >= optimized_sharpe)

        result = {
            'test_name': 'Parameter Randomization',
            'optimized_sharpe': optimized_sharpe,
            'mean_random_sharpe': np.mean(random_sharpes),
            'p_value': p_value,
            'significant': p_value < self.alpha,
            'interpretation': (
                "SIGNIFICANT: Optimization adds value" if p_value < self.alpha
                else "NOT SIGNIFICANT: Optimization doesn't help"
            )
        }

        self.test_results['parameter_randomization'] = result
        logging.info(f"  Optimized Sharpe: {optimized_sharpe:.3f}")
        logging.info(f"  Mean Random Sharpe: {np.mean(random_sharpes):.3f}")
        logging.info(f"  p-value: {p_value:.4f}")
        logging.info(f"  Result: {result['interpretation']}")

        return result

    def test_4_block_bootstrap(self, trades_df: pd.DataFrame, block_size: int = 20) -> Dict:
        """
        Test 4: Block bootstrap to preserve some time structure

        Hypothesis: Strategy performance is robust to temporal resampling
        Null: Performance degrades with block resampling
        """
        logging.info(f"Running Block Bootstrap Test ({self.n_permutations} permutations)...")

        if len(trades_df) == 0:
            return self._empty_test_result("block_bootstrap")

        # Calculate actual metrics
        actual_metrics = self.optimizer.calculate_metrics(trades_df.to_dict('records'))
        actual_sharpe = actual_metrics['sharpe_ratio']

        # Run block bootstrap
        bootstrap_sharpes = []

        for i in tqdm(range(self.n_permutations), desc="Block Bootstrap", disable=False):
            # Create bootstrap sample by selecting random blocks
            n_blocks = len(trades_df) // block_size
            bootstrap_indices = []

            for _ in range(n_blocks):
                start_idx = np.random.randint(0, max(1, len(trades_df) - block_size))
                block_indices = list(range(start_idx, min(start_idx + block_size, len(trades_df))))
                bootstrap_indices.extend(block_indices)

            # Ensure we have enough samples
            if len(bootstrap_indices) < len(trades_df) // 2:
                continue

            bootstrap_trades = trades_df.iloc[bootstrap_indices[:len(trades_df)]]
            metrics = self.optimizer.calculate_metrics(bootstrap_trades.to_dict('records'))
            bootstrap_sharpes.append(metrics['sharpe_ratio'])

        # Calculate p-value
        bootstrap_sharpes = np.array(bootstrap_sharpes)
        p_value = np.mean(bootstrap_sharpes >= actual_sharpe)

        result = {
            'test_name': 'Block Bootstrap',
            'actual_sharpe': actual_sharpe,
            'mean_bootstrap_sharpe': np.mean(bootstrap_sharpes),
            'p_value': p_value,
            'significant': p_value < self.alpha,
            'interpretation': (
                "SIGNIFICANT: Robust to resampling" if p_value < self.alpha
                else "NOT SIGNIFICANT: Performance not robust"
            )
        }

        self.test_results['block_bootstrap'] = result
        logging.info(f"  p-value: {p_value:.4f}")
        logging.info(f"  Result: {result['interpretation']}")

        return result

    def test_5_monte_carlo_stability(self, best_params: Dict, variation_pct: float = 0.1) -> Dict:
        """
        Test 5: Monte Carlo parameter stability test

        Hypothesis: Small parameter variations don't drastically change performance
        Null: Performance is unstable to small parameter changes
        """
        logging.info(f"Running Monte Carlo Stability Test ({self.n_permutations} variations)...")

        # Backtest with original parameters
        original_trades = self.optimizer.backtest_strategy(best_params)
        original_metrics = self.optimizer.calculate_metrics(original_trades)
        original_sharpe = original_metrics['sharpe_ratio']

        # Test parameter variations
        varied_sharpes = []

        for i in tqdm(range(self.n_permutations), desc="Parameter Variations", disable=False):
            # Create varied parameters
            varied_params = best_params.copy()

            # Vary numeric parameters by ±10%
            if 'entry_offset' in varied_params:
                varied_params['entry_offset'] = varied_params['entry_offset'] * (1 + np.random.uniform(-variation_pct, variation_pct))
            if 'stop_loss' in varied_params:
                varied_params['stop_loss'] = int(varied_params['stop_loss'] * (1 + np.random.uniform(-variation_pct, variation_pct)))

            # Backtest
            varied_trades = self.optimizer.backtest_strategy(varied_params)
            varied_metrics = self.optimizer.calculate_metrics(varied_trades)
            varied_sharpes.append(varied_metrics['sharpe_ratio'])

        # Calculate stability metrics
        varied_sharpes = np.array(varied_sharpes)
        mean_varied = np.mean(varied_sharpes)
        std_varied = np.std(varied_sharpes)
        cv = std_varied / abs(mean_varied) if mean_varied != 0 else float('inf')

        result = {
            'test_name': 'Monte Carlo Stability',
            'original_sharpe': original_sharpe,
            'mean_varied_sharpe': mean_varied,
            'std_varied_sharpe': std_varied,
            'coefficient_of_variation': cv,
            'stable': cv < 0.5,  # CV < 50% considered stable
            'interpretation': (
                "STABLE: Parameters robust to variations" if cv < 0.5
                else "UNSTABLE: Parameters sensitive to changes"
            )
        }

        self.test_results['monte_carlo_stability'] = result
        logging.info(f"  Original Sharpe: {original_sharpe:.3f}")
        logging.info(f"  Mean Varied Sharpe: {mean_varied:.3f} ± {std_varied:.3f}")
        logging.info(f"  CV: {cv:.3f}")
        logging.info(f"  Result: {result['interpretation']}")

        return result

    def run_all_tests(self, trades_df: pd.DataFrame, best_params: Dict) -> Dict:
        """
        Run all 5 permutation tests

        Args:
            trades_df: DataFrame of trades
            best_params: Best parameters from optimization

        Returns:
            Dictionary with all test results and overall assessment
        """
        logging.info("="*80)
        logging.info("RUNNING COMPREHENSIVE PERMUTATION TESTING")
        logging.info("="*80)

        # Run all tests
        test1 = self.test_1_date_shuffling(trades_df, best_params)
        test2 = self.test_2_return_shuffling(trades_df)
        test3 = self.test_3_parameter_randomization(best_params, n_random_tests=100)
        test4 = self.test_4_block_bootstrap(trades_df, block_size=20)
        test5 = self.test_5_monte_carlo_stability(best_params, variation_pct=0.1)

        # Overall assessment
        significant_tests = sum([
            test1.get('sharpe_significant', False),
            test2.get('sharpe_significant', False),
            test3.get('significant', False),
            test4.get('significant', False),
            test5.get('stable', False)
        ])

        passes_validation = significant_tests >= 3  # ≥60% of tests (3/5)

        overall_result = {
            'all_tests': {
                'test_1_date_shuffling': test1,
                'test_2_return_shuffling': test2,
                'test_3_parameter_randomization': test3,
                'test_4_block_bootstrap': test4,
                'test_5_monte_carlo_stability': test5
            },
            'summary': {
                'significant_tests': significant_tests,
                'total_tests': 5,
                'pass_rate': significant_tests / 5 * 100,
                'passes_validation': passes_validation,
                'recommendation': (
                    "PASS: Strategy validated by statistical testing" if passes_validation
                    else "FAIL: Strategy does not pass statistical validation"
                )
            }
        }

        logging.info("="*80)
        logging.info("PERMUTATION TESTING COMPLETE")
        logging.info(f"Significant tests: {significant_tests}/5 ({significant_tests/5*100:.0f}%)")
        logging.info(f"Result: {overall_result['summary']['recommendation']}")
        logging.info("="*80)

        return overall_result

    def _empty_test_result(self, test_name: str) -> Dict:
        """Return empty test result for when there are no trades"""
        return {
            'test_name': test_name,
            'error': 'No trades to test',
            'significant': False
        }

    def save_results(self, results: Dict, output_dir: Path):
        """Save test results to files"""
        output_dir.mkdir(parents=True, exist_ok=True)

        # Save JSON
        json_file = output_dir / "permutation_test_results.json"
        with open(json_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)

        # Save summary CSV
        summary_data = []
        for test_name, test_result in results['all_tests'].items():
            summary_data.append({
                'Test': test_result.get('test_name', test_name),
                'Significant': test_result.get('significant', test_result.get('stable', False)),
                'Interpretation': test_result.get('interpretation', 'N/A')
            })

        summary_df = pd.DataFrame(summary_data)
        csv_file = output_dir / "permutation_summary.csv"
        summary_df.to_csv(csv_file, index=False)

        logging.info(f"Results saved to: {output_dir}")


if __name__ == "__main__":
    """Test permutation testing module"""
    from ..core.data_processor import OpeningRangeDataProcessor
    from .opening_range_optimizer import OpeningRangeOptimizer, OptimizationConfig

    # Load sample data
    processor = OpeningRangeDataProcessor()
    data = processor.load_and_preprocess(sample_months=6)

    # Run quick optimization to get best params and trades
    config = OptimizationConfig(sample_mode=True, sample_months=6)
    optimizer = OpeningRangeOptimizer(processor, config)
    best_params = optimizer.run_all_phases()

    # Get trades
    trades = optimizer.backtest_strategy(best_params)
    trades_df = pd.DataFrame(trades)

    # Run permutation tests
    tester = OpeningRangePermutationTester(optimizer, n_permutations=100)
    results = tester.run_all_tests(trades_df, best_params)

    # Save results
    tester.save_results(results, Path("results/opening_range/permutation_tests"))

    print("\nPermutation testing complete!")
