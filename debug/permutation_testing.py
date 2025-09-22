import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import warnings
from tqdm import tqdm
import json
from datetime import datetime
import os
warnings.filterwarnings('ignore')

class PermutationTester:
    """
    Comprehensive permutation testing for trading strategy validation

    Implements multiple permutation tests to validate optimization results:
    1. Trade Date Shuffling - Tests if timing matters
    2. Return Shuffling - Tests if strategy beats random returns
    3. Parameter Randomization - Tests if optimized params beat random selection
    4. Block Bootstrap - Preserves some time structure while testing
    5. Monte Carlo Validation - Tests parameter stability
    """

    def __init__(self, n_permutations=1000, confidence_level=0.95, random_seed=42):
        self.n_permutations = n_permutations
        self.confidence_level = confidence_level
        self.alpha = 1 - confidence_level
        np.random.seed(random_seed)

        # Store results for analysis
        self.permutation_results = {}

    def _convert_to_json_safe(self, value):
        """Recursively convert any value to JSON serializable format"""
        if isinstance(value, np.ndarray):
            return value.tolist()
        elif isinstance(value, (np.integer, np.int64, np.int32, np.int16, np.int8)):
            return int(value)
        elif isinstance(value, (np.floating, np.float64, np.float32, np.float16)):
            return float(value)
        elif isinstance(value, (np.bool_, bool)):
            return bool(value)
        elif hasattr(value, 'item'):  # numpy scalar
            return value.item()
        elif isinstance(value, list):
            return [self._convert_to_json_safe(item) for item in value]
        elif isinstance(value, dict):
            return {k: self._convert_to_json_safe(v) for k, v in value.items()}
        elif isinstance(value, tuple):
            return tuple(self._convert_to_json_safe(item) for item in value)
        else:
            return value

    def trade_date_shuffle_test(self, trades_df, optimizer, strategy_params):
        """
        Test 1: Shuffle trade dates to test if timing matters

        Hypothesis: Strategy performance comes from timing, not random luck
        Null: Shuffled dates produce similar results
        """
        print(f"Running Trade Date Shuffle Test ({self.n_permutations} permutations)...")

        if len(trades_df) == 0:
            return self._empty_test_result("trade_date_shuffle")

        # Calculate actual metrics
        actual_metrics = optimizer.calculate_comprehensive_metrics(trades_df.to_dict('records'))
        actual_sharpe = actual_metrics['sharpe_ratio']
        actual_pnl = actual_metrics['total_pnl']

        # Store original dates
        original_dates = trades_df['date'].copy()

        # Run permutations
        permuted_sharpes = []
        permuted_pnls = []

        print("  Shuffling trade dates...")
        for i in tqdm(range(self.n_permutations), desc="Date Shuffle"):
            # Shuffle the dates
            shuffled_dates = np.random.permutation(original_dates)

            # Create new trades with shuffled dates
            shuffled_trades = trades_df.copy()
            shuffled_trades['date'] = shuffled_dates

            # Calculate metrics
            metrics = optimizer.calculate_comprehensive_metrics(shuffled_trades.to_dict('records'))
            permuted_sharpes.append(metrics['sharpe_ratio'])
            permuted_pnls.append(metrics['total_pnl'])

        # Calculate p-values with error handling
        permuted_sharpes = np.array(permuted_sharpes)
        permuted_pnls = np.array(permuted_pnls)

        # Handle cases where all values might be invalid
        valid_sharpes = permuted_sharpes[np.isfinite(permuted_sharpes)]
        valid_pnls = permuted_pnls[np.isfinite(permuted_pnls)]

        if len(valid_sharpes) > 0:
            sharpe_p_value = np.mean(valid_sharpes >= actual_sharpe)
        else:
            sharpe_p_value = 1.0  # Conservative p-value

        if len(valid_pnls) > 0:
            pnl_p_value = np.mean(valid_pnls >= actual_pnl)
        else:
            pnl_p_value = 1.0  # Conservative p-value

        result = {
            'test_name': 'Trade Date Shuffle',
            'actual_sharpe': actual_sharpe,
            'actual_pnl': actual_pnl,
            'permuted_sharpes': permuted_sharpes,
            'permuted_pnls': permuted_pnls,
            'sharpe_p_value': sharpe_p_value,
            'pnl_p_value': pnl_p_value,
            'sharpe_significant': sharpe_p_value < self.alpha,
            'pnl_significant': pnl_p_value < self.alpha,
            'interpretation': self._interpret_date_shuffle(sharpe_p_value, pnl_p_value)
        }

        self.permutation_results['trade_date_shuffle'] = result
        return result

    def return_shuffle_test(self, trades_df, optimizer):
        """
        Test 2: Shuffle P&L returns while keeping trade structure

        Hypothesis: Strategy generates skill-based returns, not random walk
        Null: Random returns with same frequency produce similar metrics
        """
        print(f"Running Return Shuffle Test ({self.n_permutations} permutations)...")

        if len(trades_df) == 0:
            return self._empty_test_result("return_shuffle")

        # Calculate actual metrics
        actual_metrics = optimizer.calculate_comprehensive_metrics(trades_df.to_dict('records'))
        actual_sharpe = actual_metrics['sharpe_ratio']
        actual_win_rate = actual_metrics['win_rate']
        actual_profit_factor = actual_metrics['profit_factor']

        # Store original returns
        original_returns = trades_df['pnl'].copy()

        # Run permutations
        permuted_sharpes = []
        permuted_win_rates = []
        permuted_profit_factors = []

        print("  Shuffling returns...")
        for i in tqdm(range(self.n_permutations), desc="Return Shuffle"):
            # Shuffle the returns
            shuffled_returns = np.random.permutation(original_returns)

            # Create new trades with shuffled returns
            shuffled_trades = trades_df.copy()
            shuffled_trades['pnl'] = shuffled_returns

            # Calculate metrics
            metrics = optimizer.calculate_comprehensive_metrics(shuffled_trades.to_dict('records'))
            permuted_sharpes.append(metrics['sharpe_ratio'])
            permuted_win_rates.append(metrics['win_rate'])
            permuted_profit_factors.append(metrics['profit_factor'])

        # Calculate p-values with error handling
        permuted_sharpes = np.array(permuted_sharpes)
        permuted_win_rates = np.array(permuted_win_rates)
        permuted_profit_factors = np.array(permuted_profit_factors)

        # Handle invalid values
        valid_sharpes = permuted_sharpes[np.isfinite(permuted_sharpes)]
        valid_win_rates = permuted_win_rates[np.isfinite(permuted_win_rates)]
        valid_pf = permuted_profit_factors[np.isfinite(permuted_profit_factors)]

        sharpe_p_value = np.mean(valid_sharpes >= actual_sharpe) if len(valid_sharpes) > 0 else 1.0
        win_rate_p_value = np.mean(valid_win_rates >= actual_win_rate) if len(valid_win_rates) > 0 else 1.0
        pf_p_value = np.mean(valid_pf >= actual_profit_factor) if len(valid_pf) > 0 else 1.0

        result = {
            'test_name': 'Return Shuffle',
            'actual_sharpe': actual_sharpe,
            'actual_win_rate': actual_win_rate,
            'actual_profit_factor': actual_profit_factor,
            'permuted_sharpes': permuted_sharpes,
            'permuted_win_rates': permuted_win_rates,
            'permuted_profit_factors': permuted_profit_factors,
            'sharpe_p_value': sharpe_p_value,
            'win_rate_p_value': win_rate_p_value,
            'profit_factor_p_value': pf_p_value,
            'sharpe_significant': sharpe_p_value < self.alpha,
            'win_rate_significant': win_rate_p_value < self.alpha,
            'profit_factor_significant': pf_p_value < self.alpha,
            'interpretation': self._interpret_return_shuffle(sharpe_p_value, win_rate_p_value, pf_p_value)
        }

        self.permutation_results['return_shuffle'] = result
        return result

    def parameter_randomization_test(self, optimizer, optimized_params, parameter_ranges):
        """
        Test 3: Compare optimized parameters vs random parameter selection

        Hypothesis: Optimization found genuinely better parameters
        Null: Random parameters perform similarly
        """
        print(f"Running Parameter Randomization Test ({self.n_permutations} permutations)...")

        # Test optimized parameters
        optimized_trades = optimizer.backtest_strategy_enhanced(optimized_params)
        optimized_metrics = optimizer.calculate_comprehensive_metrics(optimized_trades)
        actual_sharpe = optimized_metrics['sharpe_ratio']
        actual_pnl = optimized_metrics['total_pnl']
        actual_max_dd = optimized_metrics['max_drawdown']

        # Run random parameter tests
        random_sharpes = []
        random_pnls = []
        random_max_dds = []
        random_params_tested = []

        print("  Testing random parameter combinations...")
        for i in tqdm(range(self.n_permutations), desc="Random Params"):
            # Generate random parameters
            random_params = {}
            for param, values in parameter_ranges.items():
                random_params[param] = np.random.choice(values)

            random_params_tested.append(random_params.copy())

            # Test random parameters
            random_trades = optimizer.backtest_strategy_enhanced(random_params)
            random_metrics = optimizer.calculate_comprehensive_metrics(random_trades)

            random_sharpes.append(random_metrics['sharpe_ratio'])
            random_pnls.append(random_metrics['total_pnl'])
            random_max_dds.append(random_metrics['max_drawdown'])

        # Calculate p-values
        sharpe_p_value = np.mean(np.array(random_sharpes) >= actual_sharpe)
        pnl_p_value = np.mean(np.array(random_pnls) >= actual_pnl)
        # For max drawdown, we want LOWER values, so test if random is worse
        dd_p_value = np.mean(np.array(random_max_dds) <= actual_max_dd)

        result = {
            'test_name': 'Parameter Randomization',
            'optimized_params': optimized_params,
            'actual_sharpe': actual_sharpe,
            'actual_pnl': actual_pnl,
            'actual_max_drawdown': actual_max_dd,
            'random_sharpes': random_sharpes,
            'random_pnls': random_pnls,
            'random_max_drawdowns': random_max_dds,
            'random_params_tested': random_params_tested,
            'sharpe_p_value': sharpe_p_value,
            'pnl_p_value': pnl_p_value,
            'max_drawdown_p_value': dd_p_value,
            'sharpe_significant': sharpe_p_value < self.alpha,
            'pnl_significant': pnl_p_value < self.alpha,
            'max_drawdown_significant': dd_p_value < self.alpha,
            'interpretation': self._interpret_parameter_randomization(sharpe_p_value, pnl_p_value, dd_p_value)
        }

        self.permutation_results['parameter_randomization'] = result
        return result

    def block_bootstrap_test(self, trades_df, optimizer, block_size=20):
        """
        Test 4: Block bootstrap preserving some time structure

        Hypothesis: Strategy performance isn't just due to favorable clustering
        Null: Time-structure preserved randomization produces similar results
        """
        print(f"Running Block Bootstrap Test ({self.n_permutations} permutations, block_size={block_size})...")

        if len(trades_df) < block_size * 2:
            print(f"  Warning: Not enough trades ({len(trades_df)}) for block size {block_size}")
            return self._empty_test_result("block_bootstrap")

        # Calculate actual metrics
        actual_metrics = optimizer.calculate_comprehensive_metrics(trades_df.to_dict('records'))
        actual_sharpe = actual_metrics['sharpe_ratio']
        actual_calmar = actual_metrics['calmar_ratio']

        # Sort trades by date
        sorted_trades = trades_df.sort_values('date').reset_index(drop=True)
        n_trades = len(sorted_trades)

        # Run block bootstrap permutations
        bootstrap_sharpes = []
        bootstrap_calmars = []

        print("  Running block bootstrap...")
        for i in tqdm(range(self.n_permutations), desc="Block Bootstrap"):
            # Create bootstrap sample
            bootstrap_trades = []
            current_pos = 0

            while current_pos < n_trades:
                # Choose random block start
                block_start = np.random.randint(0, max(1, n_trades - block_size + 1))
                block_end = min(block_start + block_size, n_trades)

                # Add block to bootstrap sample
                block = sorted_trades.iloc[block_start:block_end].copy()
                bootstrap_trades.append(block)

                current_pos += len(block)

            # Combine blocks and trim to original length
            if bootstrap_trades:
                bootstrap_df = pd.concat(bootstrap_trades, ignore_index=True)
                bootstrap_df = bootstrap_df.head(n_trades)

                # Calculate metrics
                metrics = optimizer.calculate_comprehensive_metrics(bootstrap_df.to_dict('records'))
                bootstrap_sharpes.append(metrics['sharpe_ratio'])
                bootstrap_calmars.append(metrics['calmar_ratio'])

        # Calculate p-values
        sharpe_p_value = np.mean(np.array(bootstrap_sharpes) >= actual_sharpe)
        calmar_p_value = np.mean(np.array(bootstrap_calmars) >= actual_calmar)

        result = {
            'test_name': 'Block Bootstrap',
            'block_size': block_size,
            'actual_sharpe': actual_sharpe,
            'actual_calmar': actual_calmar,
            'bootstrap_sharpes': bootstrap_sharpes,
            'bootstrap_calmars': bootstrap_calmars,
            'sharpe_p_value': sharpe_p_value,
            'calmar_p_value': calmar_p_value,
            'sharpe_significant': sharpe_p_value < self.alpha,
            'calmar_significant': calmar_p_value < self.alpha,
            'interpretation': self._interpret_block_bootstrap(sharpe_p_value, calmar_p_value)
        }

        self.permutation_results['block_bootstrap'] = result
        return result

    def monte_carlo_parameter_stability(self, optimizer, optimized_params, parameter_ranges, noise_level=0.1):
        """
        Test 5: Monte Carlo test of parameter stability

        Hypothesis: Small parameter changes don't dramatically affect performance
        Null: Performance is highly sensitive to exact parameter values (overfitted)
        """
        print(f"Running Monte Carlo Parameter Stability Test ({self.n_permutations} permutations)...")

        # Test base optimized parameters
        base_trades = optimizer.backtest_strategy_enhanced(optimized_params)
        base_metrics = optimizer.calculate_comprehensive_metrics(base_trades)
        base_sharpe = base_metrics['sharpe_ratio']
        base_pnl = base_metrics['total_pnl']

        # Run Monte Carlo with parameter noise
        noisy_sharpes = []
        noisy_pnls = []
        parameter_variations = []

        print(f"  Adding {noise_level*100}% noise to parameters...")
        for i in tqdm(range(self.n_permutations), desc="MC Stability"):
            # Add noise to parameters
            noisy_params = {}
            param_changes = {}

            for param, value in optimized_params.items():
                if param in parameter_ranges:
                    param_range = parameter_ranges[param]
                    param_std = np.std(param_range)

                    # Add Gaussian noise
                    noise = np.random.normal(0, param_std * noise_level)
                    noisy_value = value + noise

                    # Clamp to valid range
                    noisy_value = np.clip(noisy_value, min(param_range), max(param_range))
                    noisy_params[param] = noisy_value
                    param_changes[param] = noisy_value - value
                else:
                    noisy_params[param] = value
                    param_changes[param] = 0

            parameter_variations.append(param_changes)

            # Test noisy parameters
            noisy_trades = optimizer.backtest_strategy_enhanced(noisy_params)
            noisy_metrics = optimizer.calculate_comprehensive_metrics(noisy_trades)

            noisy_sharpes.append(noisy_metrics['sharpe_ratio'])
            noisy_pnls.append(noisy_metrics['total_pnl'])

        # Calculate stability metrics
        sharpe_std = np.std(noisy_sharpes)
        pnl_std = np.std(noisy_pnls)
        sharpe_cv = sharpe_std / abs(base_sharpe) if base_sharpe != 0 else float('inf')
        pnl_cv = pnl_std / abs(base_pnl) if base_pnl != 0 else float('inf')

        # Stability test: what % of noisy params perform within 10% of base
        sharpe_tolerance = 0.1
        stable_sharpe_count = np.sum(np.abs(np.array(noisy_sharpes) - base_sharpe) <= abs(base_sharpe) * sharpe_tolerance)
        stability_rate = stable_sharpe_count / self.n_permutations

        result = {
            'test_name': 'Monte Carlo Parameter Stability',
            'noise_level': noise_level,
            'base_sharpe': base_sharpe,
            'base_pnl': base_pnl,
            'noisy_sharpes': noisy_sharpes,
            'noisy_pnls': noisy_pnls,
            'parameter_variations': parameter_variations,
            'sharpe_std': sharpe_std,
            'pnl_std': pnl_std,
            'sharpe_cv': sharpe_cv,  # Coefficient of variation
            'pnl_cv': pnl_cv,
            'stability_rate': stability_rate,
            'is_stable': stability_rate > 0.7,  # 70% of variations perform similarly
            'interpretation': self._interpret_stability(stability_rate, sharpe_cv)
        }

        self.permutation_results['monte_carlo_stability'] = result
        return result

    def comprehensive_permutation_analysis(self, optimizer, optimized_params, trades_df, parameter_ranges):
        """
        Run all permutation tests and generate comprehensive report
        """
        print("="*80)
        print("COMPREHENSIVE PERMUTATION TESTING ANALYSIS")
        print("="*80)

        results = {}

        # Run all tests
        try:
            results['trade_date_shuffle'] = self.trade_date_shuffle_test(trades_df, optimizer, optimized_params)
        except Exception as e:
            print(f"Trade Date Shuffle Test failed: {e}")
            results['trade_date_shuffle'] = self._empty_test_result("trade_date_shuffle")

        try:
            results['return_shuffle'] = self.return_shuffle_test(trades_df, optimizer)
        except Exception as e:
            print(f"Return Shuffle Test failed: {e}")
            results['return_shuffle'] = self._empty_test_result("return_shuffle")

        try:
            results['parameter_randomization'] = self.parameter_randomization_test(optimizer, optimized_params, parameter_ranges)
        except Exception as e:
            print(f"Parameter Randomization Test failed: {e}")
            results['parameter_randomization'] = self._empty_test_result("parameter_randomization")

        try:
            results['block_bootstrap'] = self.block_bootstrap_test(trades_df, optimizer)
        except Exception as e:
            print(f"Block Bootstrap Test failed: {e}")
            results['block_bootstrap'] = self._empty_test_result("block_bootstrap")

        try:
            results['monte_carlo_stability'] = self.monte_carlo_parameter_stability(optimizer, optimized_params, parameter_ranges)
        except Exception as e:
            print(f"Monte Carlo Stability Test failed: {e}")
            results['monte_carlo_stability'] = self._empty_test_result("monte_carlo_stability")

        # Generate summary
        summary = self._generate_summary(results)

        return results, summary

    def create_permutation_visualizations(self, results, save_dir):
        """
        Create comprehensive visualizations of permutation test results
        """
        print("Creating permutation test visualizations...")

        # Main figure with all tests
        fig = plt.figure(figsize=(20, 15))

        # Test 1: Trade Date Shuffle
        if ('trade_date_shuffle' in results and
            results['trade_date_shuffle'] and
            'permuted_sharpes' in results['trade_date_shuffle'] and
            len(results['trade_date_shuffle']['permuted_sharpes']) > 0):

            ax1 = plt.subplot(3, 3, 1)
            data = results['trade_date_shuffle']
            self._plot_permutation_distribution(ax1, data['permuted_sharpes'], data['actual_sharpe'],
                                              'Trade Date Shuffle - Sharpe Ratio', data['sharpe_p_value'])

            ax2 = plt.subplot(3, 3, 2)
            self._plot_permutation_distribution(ax2, data['permuted_pnls'], data['actual_pnl'],
                                              'Trade Date Shuffle - Total P&L', data['pnl_p_value'])

        # Test 2: Return Shuffle
        if ('return_shuffle' in results and
            results['return_shuffle'] and
            'permuted_sharpes' in results['return_shuffle'] and
            len(results['return_shuffle']['permuted_sharpes']) > 0):

            ax3 = plt.subplot(3, 3, 3)
            data = results['return_shuffle']
            self._plot_permutation_distribution(ax3, data['permuted_sharpes'], data['actual_sharpe'],
                                              'Return Shuffle - Sharpe Ratio', data['sharpe_p_value'])

            ax4 = plt.subplot(3, 3, 4)
            self._plot_permutation_distribution(ax4, data['permuted_win_rates'], data['actual_win_rate'],
                                              'Return Shuffle - Win Rate', data['win_rate_p_value'])

        # Test 3: Parameter Randomization
        if ('parameter_randomization' in results and
            results['parameter_randomization'] and
            'random_sharpes' in results['parameter_randomization'] and
            len(results['parameter_randomization']['random_sharpes']) > 0):

            ax5 = plt.subplot(3, 3, 5)
            data = results['parameter_randomization']
            self._plot_permutation_distribution(ax5, data['random_sharpes'], data['actual_sharpe'],
                                              'Parameter Random - Sharpe Ratio', data['sharpe_p_value'])

            ax6 = plt.subplot(3, 3, 6)
            self._plot_permutation_distribution(ax6, data['random_pnls'], data['actual_pnl'],
                                              'Parameter Random - Total P&L', data['pnl_p_value'])

        # Test 4: Block Bootstrap
        if ('block_bootstrap' in results and
            results['block_bootstrap'] and
            'bootstrap_sharpes' in results['block_bootstrap'] and
            len(results['block_bootstrap']['bootstrap_sharpes']) > 0):

            ax7 = plt.subplot(3, 3, 7)
            data = results['block_bootstrap']
            self._plot_permutation_distribution(ax7, data['bootstrap_sharpes'], data['actual_sharpe'],
                                              'Block Bootstrap - Sharpe Ratio', data['sharpe_p_value'])

        # Test 5: Monte Carlo Stability
        if ('monte_carlo_stability' in results and
            results['monte_carlo_stability'] and
            'noisy_sharpes' in results['monte_carlo_stability'] and
            len(results['monte_carlo_stability']['noisy_sharpes']) > 0):
            ax8 = plt.subplot(3, 3, 8)
            data = results['monte_carlo_stability']
            self._plot_monte_carlo_stability(ax8, data['noisy_sharpes'], data['base_sharpe'],
                                           data['stability_rate'])

            # Parameter sensitivity heatmap
            ax9 = plt.subplot(3, 3, 9)
            self._plot_parameter_sensitivity(ax9, data['parameter_variations'], data['noisy_sharpes'])

        plt.suptitle('Comprehensive Permutation Testing Results', fontsize=16, fontweight='bold')
        plt.tight_layout()
        plt.savefig(f"{save_dir}/permutation_test_results.png", dpi=150, bbox_inches='tight')
        plt.close()

        # Create detailed summary plot
        self._create_summary_plot(results, save_dir)

        print(f"Permutation test visualizations saved to {save_dir}")

    def _plot_permutation_distribution(self, ax, permuted_values, actual_value, title, p_value):
        """Plot histogram of permuted values with actual value marked"""
        # Handle edge cases for histogram bins
        permuted_values = np.array(permuted_values)

        # Remove invalid values
        valid_values = permuted_values[np.isfinite(permuted_values)]

        if len(valid_values) == 0:
            ax.text(0.5, 0.5, 'No valid data', ha='center', va='center', transform=ax.transAxes)
            ax.set_title(f'{title}\nP-value: {p_value:.4f}', fontsize=10)
            return

        # Calculate adaptive number of bins
        n_values = len(valid_values)
        unique_values = len(np.unique(valid_values))

        # Adaptive bin calculation
        if unique_values <= 1:
            # All values are the same
            bins = 1
        elif unique_values <= 10:
            # Very few unique values
            bins = unique_values
        else:
            # Use Sturges' rule with maximum of 30 bins
            bins = min(30, max(5, int(np.ceil(np.log2(n_values) + 1))))

        try:
            ax.hist(valid_values, bins=bins, alpha=0.7, density=True, color='lightblue', edgecolor='black')
        except ValueError:
            try:
                # Fallback: use automatic binning
                ax.hist(valid_values, bins='auto', alpha=0.7, density=True, color='lightblue', edgecolor='black')
            except ValueError:
                # Final fallback: use fixed small number of bins
                actual_bins = min(3, len(np.unique(valid_values)))
                if actual_bins >= 1:
                    ax.hist(valid_values, bins=actual_bins, alpha=0.7, density=True, color='lightblue', edgecolor='black')
                else:
                    # If even that fails, just plot a simple line
                    ax.axvline(np.mean(valid_values), color='lightblue', alpha=0.7, label='Distribution')

        # Add actual value line
        if np.isfinite(actual_value):
            ax.axvline(actual_value, color='red', linestyle='--', linewidth=2, label=f'Actual: {actual_value:.3f}')

        ax.set_title(f'{title}\nP-value: {p_value:.4f}', fontsize=10)
        ax.set_xlabel('Value')
        ax.set_ylabel('Density')
        ax.legend()
        ax.grid(True, alpha=0.3)

        # Add significance annotation
        if p_value < 0.05:
            ax.text(0.05, 0.95, '**SIGNIFICANT**', transform=ax.transAxes,
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgreen"),
                   verticalalignment='top', fontweight='bold')
        else:
            ax.text(0.05, 0.95, 'Not Significant', transform=ax.transAxes,
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightcoral"),
                   verticalalignment='top')

    def _plot_monte_carlo_stability(self, ax, noisy_sharpes, base_sharpe, stability_rate):
        """Plot Monte Carlo stability results"""
        ax.scatter(range(len(noisy_sharpes)), noisy_sharpes, alpha=0.6, s=20)
        ax.axhline(base_sharpe, color='red', linestyle='--', linewidth=2, label=f'Base: {base_sharpe:.3f}')
        ax.axhline(base_sharpe * 0.9, color='orange', linestyle=':', alpha=0.7, label='±10% tolerance')
        ax.axhline(base_sharpe * 1.1, color='orange', linestyle=':', alpha=0.7)
        ax.set_title(f'Parameter Stability\nStability Rate: {stability_rate:.1%}', fontsize=10)
        ax.set_xlabel('Permutation')
        ax.set_ylabel('Sharpe Ratio')
        ax.legend()
        ax.grid(True, alpha=0.3)

    def _plot_parameter_sensitivity(self, ax, param_variations, sharpe_values):
        """Plot parameter sensitivity analysis"""
        if not param_variations:
            ax.text(0.5, 0.5, 'No parameter\nvariations data', ha='center', va='center', transform=ax.transAxes)
            ax.set_title('Parameter Sensitivity')
            return

        # Convert to DataFrame for easier plotting
        param_df = pd.DataFrame(param_variations)
        param_df['sharpe'] = sharpe_values

        # Calculate correlations
        correlations = param_df.corr()['sharpe'].drop('sharpe')

        # Plot correlation heatmap
        if len(correlations) > 0:
            correlations_sorted = correlations.abs().sort_values(ascending=True)
            colors = ['red' if x < 0 else 'blue' for x in correlations_sorted]

            ax.barh(range(len(correlations_sorted)), correlations_sorted.values, color=colors, alpha=0.7)
            ax.set_yticks(range(len(correlations_sorted)))
            ax.set_yticklabels(correlations_sorted.index, fontsize=8)
            ax.set_xlabel('Correlation with Sharpe')
            ax.set_title('Parameter Sensitivity', fontsize=10)
            ax.grid(True, alpha=0.3, axis='x')

    def _create_summary_plot(self, results, save_dir):
        """Create summary plot of all test results"""
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))

        # P-value summary
        test_names = []
        p_values = []
        significance = []

        for test_name, result in results.items():
            if result and 'sharpe_p_value' in result:
                test_names.append(test_name.replace('_', ' ').title())
                p_values.append(result['sharpe_p_value'])
                significance.append('Significant' if result['sharpe_p_value'] < 0.05 else 'Not Significant')

        if test_names:
            colors = ['green' if p < 0.05 else 'red' for p in p_values]
            ax1.barh(test_names, p_values, color=colors, alpha=0.7)
            ax1.axvline(0.05, color='black', linestyle='--', label='α = 0.05')
            ax1.set_xlabel('P-value')
            ax1.set_title('Statistical Significance Summary')
            ax1.legend()
            ax1.grid(True, alpha=0.3, axis='x')

        # Interpretation summary table
        interpretations = []
        for test_name, result in results.items():
            if result and 'interpretation' in result:
                interpretations.append([test_name.replace('_', ' ').title(), result['interpretation']])

        if interpretations:
            ax2.axis('tight')
            ax2.axis('off')
            table = ax2.table(cellText=interpretations,
                            colLabels=['Test', 'Interpretation'],
                            cellLoc='left',
                            loc='center')
            table.auto_set_font_size(False)
            table.set_fontsize(8)
            table.scale(1.2, 1.5)
            ax2.set_title('Test Interpretations')

        # Overall assessment
        significant_tests = sum(1 for _, result in results.items()
                              if result and result.get('sharpe_significant', False))
        total_tests = len([r for r in results.values() if r])

        overall_text = f"""
OVERALL ASSESSMENT

Tests Run: {total_tests}
Significant Results: {significant_tests}
Significance Rate: {significant_tests/total_tests*100:.1f}%

RECOMMENDATION:
"""

        if significant_tests >= total_tests * 0.6:
            overall_text += "✓ STRATEGY VALIDATED\nOptimization results are statistically robust"
            color = 'lightgreen'
        elif significant_tests >= total_tests * 0.3:
            overall_text += "⚠ MIXED RESULTS\nSome evidence of skill, proceed with caution"
            color = 'lightyellow'
        else:
            overall_text += "✗ INSUFFICIENT EVIDENCE\nResults may be due to overfitting or luck"
            color = 'lightcoral'

        ax3.text(0.05, 0.95, overall_text, transform=ax3.transAxes,
                verticalalignment='top', fontsize=10,
                bbox=dict(boxstyle="round,pad=0.5", facecolor=color))
        ax3.set_xlim(0, 1)
        ax3.set_ylim(0, 1)
        ax3.axis('off')
        ax3.set_title('Overall Assessment')

        # Hide unused subplot
        ax4.axis('off')

        plt.suptitle('Permutation Testing Summary Report', fontsize=14, fontweight='bold')
        plt.tight_layout()
        plt.savefig(f"{save_dir}/permutation_summary.png", dpi=150, bbox_inches='tight')
        plt.close()

    def save_results(self, results, summary, save_dir):
        """Save permutation test results to files"""

        # Save detailed results
        results_file = f"{save_dir}/permutation_test_results.json"
        with open(results_file, 'w') as f:
            # Convert numpy arrays and other types to JSON serializable formats
            json_results = {}
            for test_name, result in results.items():
                json_result = {}
                for key, value in result.items():
                    json_result[key] = self._convert_to_json_safe(value)
                json_results[test_name] = json_result

            json.dump(json_results, f, indent=2)

        # Save summary
        summary_file = f"{save_dir}/permutation_summary.json"
        with open(summary_file, 'w') as f:
            json_safe_summary = self._convert_to_json_safe(summary)
            json.dump(json_safe_summary, f, indent=2)

        # Save CSV summary for easy reading
        summary_rows = []
        for test_name, result in results.items():
            if result:
                summary_rows.append({
                    'test_name': test_name,
                    'sharpe_p_value': result.get('sharpe_p_value', 'N/A'),
                    'sharpe_significant': result.get('sharpe_significant', False),
                    'interpretation': result.get('interpretation', 'N/A')
                })

        summary_df = pd.DataFrame(summary_rows)
        summary_df.to_csv(f"{save_dir}/permutation_summary.csv", index=False)

        print(f"Permutation test results saved to {save_dir}")

    # Helper methods for interpretations
    def _interpret_date_shuffle(self, sharpe_p, pnl_p):
        if sharpe_p < 0.05 and pnl_p < 0.05:
            return "Strong evidence that timing matters - strategy has genuine skill"
        elif sharpe_p < 0.1 or pnl_p < 0.1:
            return "Moderate evidence of timing skill - borderline significant"
        else:
            return "No evidence that timing matters - results may be due to luck"

    def _interpret_return_shuffle(self, sharpe_p, wr_p, pf_p):
        significant_count = sum([p < 0.05 for p in [sharpe_p, wr_p, pf_p]])
        if significant_count >= 2:
            return "Strong evidence of skill - strategy generates non-random returns"
        elif significant_count == 1:
            return "Some evidence of skill in specific metrics"
        else:
            return "No evidence of skill - returns appear random"

    def _interpret_parameter_randomization(self, sharpe_p, pnl_p, dd_p):
        significant_count = sum([p < 0.05 for p in [sharpe_p, pnl_p, dd_p]])
        if significant_count >= 2:
            return "Optimization found genuinely superior parameters"
        elif significant_count == 1:
            return "Moderate evidence that optimization helped"
        else:
            return "No evidence that optimization beat random parameters"

    def _interpret_block_bootstrap(self, sharpe_p, calmar_p):
        if sharpe_p < 0.05 and calmar_p < 0.05:
            return "Performance is robust to time structure changes"
        elif sharpe_p < 0.1 or calmar_p < 0.1:
            return "Moderate robustness to time structure"
        else:
            return "Performance may depend on specific time ordering"

    def _interpret_stability(self, stability_rate, sharpe_cv):
        if stability_rate > 0.8 and sharpe_cv < 0.2:
            return "Highly stable parameters - low overfitting risk"
        elif stability_rate > 0.6 and sharpe_cv < 0.4:
            return "Moderately stable parameters"
        else:
            return "Unstable parameters - high overfitting risk"

    def _generate_summary(self, results):
        """Generate overall summary of all tests"""
        significant_tests = []
        non_significant_tests = []

        for test_name, result in results.items():
            if result and 'sharpe_significant' in result:
                if result['sharpe_significant']:
                    significant_tests.append(test_name)
                else:
                    non_significant_tests.append(test_name)

        total_tests = len(significant_tests) + len(non_significant_tests)
        significance_rate = len(significant_tests) / total_tests if total_tests > 0 else 0

        # Overall recommendation
        if significance_rate >= 0.6:
            recommendation = "STRATEGY VALIDATED - Optimization results are statistically robust"
            confidence = "High"
        elif significance_rate >= 0.3:
            recommendation = "MIXED RESULTS - Some evidence of skill, proceed with caution"
            confidence = "Medium"
        else:
            recommendation = "INSUFFICIENT EVIDENCE - Results may be due to overfitting"
            confidence = "Low"

        return {
            'total_tests': total_tests,
            'significant_tests': len(significant_tests),
            'significance_rate': significance_rate,
            'significant_test_names': significant_tests,
            'non_significant_test_names': non_significant_tests,
            'recommendation': recommendation,
            'confidence_level': confidence,
            'timestamp': datetime.now().isoformat()
        }

    def _empty_test_result(self, test_name):
        """Return empty result structure for failed tests"""
        return {
            'test_name': test_name,
            'error': 'Test failed or insufficient data',
            'sharpe_p_value': 1.0,
            'sharpe_significant': False,
            'interpretation': 'Test could not be completed'
        }