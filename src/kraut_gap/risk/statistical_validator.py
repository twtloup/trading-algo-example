#!/usr/bin/env python3
"""
Advanced Statistical Validation for Trading Strategies

This module implements institutional-grade statistical validation methods:
- White's Reality Check for multiple testing bias
- Hansen's Superior Predictive Ability (SPA) test
- Deflated Sharpe Ratio to account for backtest overfitting
- Probabilistic Sharpe Ratio (PSR) for strategy selection
- Monte Carlo permutation tests
- Parameter stability analysis

Based on academic research and industry best practices.
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional, Union, Any
import warnings
from scipy import stats
from dataclasses import dataclass
import logging

try:
    from scipy.stats import skew, kurtosis
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    warnings.warn("SciPy not available. Some statistical tests will be disabled.")


@dataclass
class ValidationResults:
    """Results from statistical validation tests"""
    test_name: str
    statistic: float
    p_value: float
    critical_value: Optional[float]
    significant: bool
    confidence_level: float
    interpretation: str
    additional_stats: Optional[Dict[str, Any]] = None


class AdvancedStatisticalValidator:
    """
    Comprehensive statistical validation for trading strategies

    Implements multiple testing corrections, overfitting adjustments,
    and robustness checks to ensure strategy performance is statistically significant.
    """

    def __init__(self, confidence_level: float = 0.05):
        """
        Initialize the statistical validator

        Args:
            confidence_level: Significance level for tests (default 5%)
        """
        self.confidence_level = confidence_level
        self.alpha = confidence_level
        self.logger = logging.getLogger(__name__)

    def whites_reality_check(self, returns: np.ndarray, benchmark_returns: np.ndarray,
                           n_strategies_tested: int, bootstrap_samples: int = 10000) -> ValidationResults:
        """
        White's Reality Check for multiple testing bias

        Tests whether the best strategy from a universe of strategies is genuinely superior
        to a benchmark after accounting for data snooping bias.

        Args:
            returns: Strategy returns
            benchmark_returns: Benchmark returns (e.g., buy-and-hold)
            n_strategies_tested: Total number of strategies tested
            bootstrap_samples: Number of bootstrap iterations

        Returns:
            ValidationResults with test statistics and significance
        """
        if not SCIPY_AVAILABLE:
            return ValidationResults(
                test_name="White's Reality Check",
                statistic=0.0,
                p_value=1.0,
                critical_value=None,
                significant=False,
                confidence_level=self.confidence_level,
                interpretation="SciPy not available - test skipped"
            )

        excess_returns = returns - benchmark_returns
        n_obs = len(excess_returns)

        if n_obs < 30:
            warnings.warn("Insufficient data for reliable Reality Check (need at least 30 observations)")

        # Original test statistic
        mean_excess = np.mean(excess_returns)
        std_excess = np.std(excess_returns, ddof=1)
        t_stat_original = np.sqrt(n_obs) * mean_excess / std_excess

        # Bootstrap distribution under null hypothesis
        bootstrap_stats = []
        centered_excess = excess_returns - mean_excess  # Center at zero under null

        np.random.seed(42)  # For reproducibility
        for _ in range(bootstrap_samples):
            # Bootstrap sample
            bootstrap_indices = np.random.choice(n_obs, n_obs, replace=True)
            bootstrap_returns = centered_excess[bootstrap_indices]

            # Calculate test statistic for bootstrap sample
            bootstrap_mean = np.mean(bootstrap_returns)
            bootstrap_std = np.std(bootstrap_returns, ddof=1)

            if bootstrap_std > 0:
                bootstrap_t = np.sqrt(n_obs) * bootstrap_mean / bootstrap_std
                bootstrap_stats.append(bootstrap_t)

        bootstrap_stats = np.array(bootstrap_stats)

        # Adjust for multiple testing using max statistic
        # This accounts for testing n_strategies_tested strategies
        max_bootstrap_stats = []
        for i in range(1000):  # Sub-sampling for computational efficiency
            sample_indices = np.random.choice(len(bootstrap_stats),
                                            min(n_strategies_tested, len(bootstrap_stats)),
                                            replace=False)
            max_stat = np.max(bootstrap_stats[sample_indices])
            max_bootstrap_stats.append(max_stat)

        max_bootstrap_stats = np.array(max_bootstrap_stats)

        # P-value is the proportion of max bootstrap statistics exceeding our test statistic
        p_value = np.mean(max_bootstrap_stats >= t_stat_original)

        # Critical value at given confidence level
        critical_value = np.percentile(max_bootstrap_stats, 100 * (1 - self.alpha))

        significant = p_value <= self.alpha

        interpretation = (
            f"Strategy {'passes' if significant else 'fails'} White's Reality Check. "
            f"After accounting for testing {n_strategies_tested} strategies, "
            f"the probability of achieving this performance by chance is {p_value:.3f}"
        )

        return ValidationResults(
            test_name="White's Reality Check",
            statistic=t_stat_original,
            p_value=p_value,
            critical_value=critical_value,
            significant=significant,
            confidence_level=self.confidence_level,
            interpretation=interpretation,
            additional_stats={
                'n_strategies_tested': n_strategies_tested,
                'bootstrap_samples': bootstrap_samples,
                'mean_excess_return': mean_excess,
                'excess_return_volatility': std_excess
            }
        )

    def hansens_spa_test(self, returns: np.ndarray, benchmark_returns: np.ndarray,
                        alternative_returns: List[np.ndarray],
                        bootstrap_samples: int = 5000) -> ValidationResults:
        """
        Hansen's Superior Predictive Ability (SPA) test

        More refined version of White's Reality Check that uses a different null hypothesis
        and bootstrap procedure.

        Args:
            returns: Best strategy returns
            benchmark_returns: Benchmark returns
            alternative_returns: List of all alternative strategy returns tested
            bootstrap_samples: Number of bootstrap iterations

        Returns:
            ValidationResults with SPA test statistics
        """
        if not SCIPY_AVAILABLE:
            return ValidationResults(
                test_name="Hansen's SPA Test",
                statistic=0.0,
                p_value=1.0,
                critical_value=None,
                significant=False,
                confidence_level=self.confidence_level,
                interpretation="SciPy not available - test skipped"
            )

        n_obs = len(returns)
        n_alternatives = len(alternative_returns)

        # Calculate relative performance vs benchmark
        excess_returns = returns - benchmark_returns
        mean_excess = np.mean(excess_returns)
        std_excess = np.std(excess_returns, ddof=1)

        # Original test statistic
        t_stat = np.sqrt(n_obs) * mean_excess / std_excess if std_excess > 0 else 0

        # Calculate relative performance of all alternatives
        alternative_excess = []
        for alt_returns in alternative_returns:
            if len(alt_returns) == n_obs:
                alt_excess = alt_returns - benchmark_returns
                alternative_excess.append(alt_excess)

        if len(alternative_excess) == 0:
            return ValidationResults(
                test_name="Hansen's SPA Test",
                statistic=t_stat,
                p_value=1.0,
                critical_value=None,
                significant=False,
                confidence_level=self.confidence_level,
                interpretation="No valid alternative strategies for comparison"
            )

        alternative_excess = np.array(alternative_excess)

        # Bootstrap under null hypothesis
        bootstrap_max_stats = []
        np.random.seed(42)

        for _ in range(bootstrap_samples):
            # Bootstrap indices
            boot_indices = np.random.choice(n_obs, n_obs, replace=True)

            # Bootstrap statistics for all strategies
            boot_stats = []
            for i in range(len(alternative_excess)):
                boot_excess = alternative_excess[i][boot_indices]
                boot_excess_centered = boot_excess - np.mean(alternative_excess[i])  # Center under null

                boot_mean = np.mean(boot_excess_centered)
                boot_std = np.std(boot_excess_centered, ddof=1)

                if boot_std > 0:
                    boot_t = np.sqrt(n_obs) * boot_mean / boot_std
                    boot_stats.append(boot_t)

            if boot_stats:
                bootstrap_max_stats.append(np.max(boot_stats))

        bootstrap_max_stats = np.array(bootstrap_max_stats)

        # P-value
        p_value = np.mean(bootstrap_max_stats >= t_stat)

        # Critical value
        critical_value = np.percentile(bootstrap_max_stats, 100 * (1 - self.alpha))

        significant = p_value <= self.alpha

        interpretation = (
            f"Strategy {'has' if significant else 'lacks'} Superior Predictive Ability. "
            f"Among {n_alternatives} alternatives tested, this strategy "
            f"{'significantly outperforms' if significant else 'does not significantly outperform'} "
            f"the benchmark (p-value: {p_value:.3f})"
        )

        return ValidationResults(
            test_name="Hansen's SPA Test",
            statistic=t_stat,
            p_value=p_value,
            critical_value=critical_value,
            significant=significant,
            confidence_level=self.confidence_level,
            interpretation=interpretation,
            additional_stats={
                'n_alternatives': n_alternatives,
                'bootstrap_samples': bootstrap_samples
            }
        )

    def deflated_sharpe_ratio(self, sharpe_ratio: float, n_trials: int,
                             skewness: Optional[float] = None,
                             kurtosis: Optional[float] = None) -> ValidationResults:
        """
        Deflated Sharpe Ratio (DSR) calculation

        Adjusts the Sharpe ratio for the number of trials conducted to find it,
        accounting for multiple testing bias and higher moments.

        Args:
            sharpe_ratio: Observed Sharpe ratio
            n_trials: Number of trials/strategies tested
            skewness: Skewness of returns (optional)
            kurtosis: Excess kurtosis of returns (optional)

        Returns:
            ValidationResults with deflated Sharpe ratio
        """
        if n_trials <= 1:
            return ValidationResults(
                test_name="Deflated Sharpe Ratio",
                statistic=sharpe_ratio,
                p_value=0.0,
                critical_value=None,
                significant=True,
                confidence_level=self.confidence_level,
                interpretation="Only one trial - no deflation needed"
            )

        # Expected maximum Sharpe ratio under null hypothesis
        # Based on extreme value theory
        euler_gamma = 0.5772156649015329  # Euler-Mascheroni constant

        expected_max_sharpe = (
            (1 - euler_gamma) * stats.norm.ppf(1 - 1/n_trials) +
            euler_gamma * stats.norm.ppf(1 - 1/(n_trials * np.e))
        )

        # Variance of maximum Sharpe ratio
        # Adjust for higher moments if provided
        if skewness is not None and kurtosis is not None:
            # Cornish-Fisher expansion for higher moments
            var_adjustment = (1 +
                            (skewness**2)/6 +
                            (kurtosis**2)/24 +
                            (skewness**2 * kurtosis)/36)
        else:
            var_adjustment = 1.0

        variance_max_sharpe = var_adjustment * (1 + (sharpe_ratio**2)/4)

        # Deflated Sharpe Ratio statistic
        if variance_max_sharpe > 0:
            dsr_statistic = (sharpe_ratio - expected_max_sharpe) / np.sqrt(variance_max_sharpe)
        else:
            dsr_statistic = sharpe_ratio

        # P-value using standard normal distribution
        p_value = 1 - stats.norm.cdf(dsr_statistic)

        # Critical value for significance
        critical_sharpe = expected_max_sharpe + stats.norm.ppf(1 - self.alpha) * np.sqrt(variance_max_sharpe)

        significant = sharpe_ratio >= critical_sharpe

        interpretation = (
            f"Deflated Sharpe Ratio test: Original SR = {sharpe_ratio:.3f}, "
            f"Expected max SR from {n_trials} trials = {expected_max_sharpe:.3f}. "
            f"The strategy {'passes' if significant else 'fails'} the deflation test "
            f"(p-value: {p_value:.3f})"
        )

        return ValidationResults(
            test_name="Deflated Sharpe Ratio",
            statistic=dsr_statistic,
            p_value=p_value,
            critical_value=critical_sharpe,
            significant=significant,
            confidence_level=self.confidence_level,
            interpretation=interpretation,
            additional_stats={
                'original_sharpe': sharpe_ratio,
                'expected_max_sharpe': expected_max_sharpe,
                'n_trials': n_trials,
                'variance_adjustment': var_adjustment
            }
        )

    def probabilistic_sharpe_ratio(self, returns: np.ndarray, benchmark_sharpe: float = 0.0,
                                  min_acceptable_sharpe: float = 0.0) -> ValidationResults:
        """
        Probabilistic Sharpe Ratio (PSR) calculation

        Estimates the probability that the true Sharpe ratio exceeds a benchmark,
        accounting for estimation uncertainty.

        Args:
            returns: Strategy returns
            benchmark_sharpe: Benchmark Sharpe ratio to compare against
            min_acceptable_sharpe: Minimum acceptable Sharpe ratio

        Returns:
            ValidationResults with PSR statistics
        """
        if not SCIPY_AVAILABLE:
            return ValidationResults(
                test_name="Probabilistic Sharpe Ratio",
                statistic=0.0,
                p_value=1.0,
                critical_value=None,
                significant=False,
                confidence_level=self.confidence_level,
                interpretation="SciPy not available - test skipped"
            )

        n_obs = len(returns)
        if n_obs < 30:
            warnings.warn("Insufficient data for reliable PSR calculation (need at least 30 observations)")

        # Calculate observed Sharpe ratio
        mean_return = np.mean(returns)
        std_return = np.std(returns, ddof=1)
        observed_sharpe = mean_return / std_return if std_return > 0 else 0

        # Calculate higher moments for adjustment
        returns_skewness = skew(returns) if SCIPY_AVAILABLE else 0
        returns_kurtosis = kurtosis(returns, fisher=True) if SCIPY_AVAILABLE else 0

        # Standard error of Sharpe ratio with higher moment adjustment
        # Based on Lo (2002) and Bailey & López de Prado (2012)
        se_sharpe_base = np.sqrt((1 + (observed_sharpe**2)/2) / n_obs)

        # Higher moment adjustment
        higher_moment_adjustment = (
            1 + (observed_sharpe * returns_skewness) / 3 -
            ((observed_sharpe**2) * (returns_kurtosis - 1)) / 4
        )

        se_sharpe = se_sharpe_base * np.sqrt(max(higher_moment_adjustment, 0.1))

        # PSR against benchmark
        if se_sharpe > 0:
            z_score = (observed_sharpe - benchmark_sharpe) / se_sharpe
            psr_benchmark = stats.norm.cdf(z_score)
        else:
            psr_benchmark = 0.5

        # PSR against minimum acceptable threshold
        if se_sharpe > 0:
            z_score_min = (observed_sharpe - min_acceptable_sharpe) / se_sharpe
            psr_minimum = stats.norm.cdf(z_score_min)
        else:
            psr_minimum = 0.5

        # Statistical significance test
        significant = psr_benchmark >= (1 - self.alpha)

        interpretation = (
            f"PSR Analysis: Observed Sharpe = {observed_sharpe:.3f}. "
            f"Probability of exceeding benchmark ({benchmark_sharpe:.3f}): {psr_benchmark:.3f}. "
            f"Probability of exceeding minimum threshold ({min_acceptable_sharpe:.3f}): {psr_minimum:.3f}. "
            f"Strategy is {'statistically significant' if significant else 'not statistically significant'}"
        )

        return ValidationResults(
            test_name="Probabilistic Sharpe Ratio",
            statistic=psr_benchmark,
            p_value=1 - psr_benchmark,
            critical_value=1 - self.alpha,
            significant=significant,
            confidence_level=self.confidence_level,
            interpretation=interpretation,
            additional_stats={
                'observed_sharpe': observed_sharpe,
                'psr_vs_benchmark': psr_benchmark,
                'psr_vs_minimum': psr_minimum,
                'sharpe_std_error': se_sharpe,
                'skewness': returns_skewness,
                'kurtosis': returns_kurtosis,
                'sample_size': n_obs
            }
        )

    def monte_carlo_permutation_test(self, strategy_returns: np.ndarray,
                                   benchmark_returns: np.ndarray,
                                   n_permutations: int = 10000,
                                   metric: str = 'sharpe') -> ValidationResults:
        """
        Monte Carlo permutation test for strategy significance

        Tests whether the strategy's performance is statistically different from random
        by permuting the returns and calculating the test statistic.

        Args:
            strategy_returns: Strategy returns
            benchmark_returns: Benchmark returns
            n_permutations: Number of permutation iterations
            metric: Metric to test ('sharpe', 'mean', 'information_ratio')

        Returns:
            ValidationResults with permutation test results
        """
        def calculate_metric(returns, benchmark):
            """Calculate the specified metric"""
            if metric == 'sharpe':
                return np.mean(returns) / np.std(returns, ddof=1) if np.std(returns, ddof=1) > 0 else 0
            elif metric == 'mean':
                return np.mean(returns)
            elif metric == 'information_ratio':
                excess = returns - benchmark
                return np.mean(excess) / np.std(excess, ddof=1) if np.std(excess, ddof=1) > 0 else 0
            else:
                raise ValueError(f"Unknown metric: {metric}")

        # Calculate observed test statistic
        observed_stat = calculate_metric(strategy_returns, benchmark_returns)

        # Generate null distribution via permutations
        null_distribution = []
        combined_returns = np.concatenate([strategy_returns, benchmark_returns])
        n_strategy = len(strategy_returns)
        n_total = len(combined_returns)

        np.random.seed(42)
        for _ in range(n_permutations):
            # Randomly permute and split
            permuted_indices = np.random.permutation(n_total)
            perm_strategy = combined_returns[permuted_indices[:n_strategy]]
            perm_benchmark = combined_returns[permuted_indices[n_strategy:]]

            # Calculate permuted statistic
            perm_stat = calculate_metric(perm_strategy, perm_benchmark)
            null_distribution.append(perm_stat)

        null_distribution = np.array(null_distribution)

        # Two-tailed p-value
        if metric in ['sharpe', 'mean', 'information_ratio']:
            # For metrics where higher is better
            p_value = np.mean(null_distribution >= observed_stat) * 2
        else:
            # Two-tailed test
            p_value = min(
                np.mean(null_distribution >= observed_stat),
                np.mean(null_distribution <= observed_stat)
            ) * 2

        p_value = min(p_value, 1.0)  # Cap at 1.0

        # Critical values
        critical_lower = np.percentile(null_distribution, 100 * self.alpha / 2)
        critical_upper = np.percentile(null_distribution, 100 * (1 - self.alpha / 2))

        significant = (observed_stat <= critical_lower) or (observed_stat >= critical_upper)

        interpretation = (
            f"Permutation test for {metric}: Observed value = {observed_stat:.4f}. "
            f"Probability of observing this value by chance = {p_value:.4f}. "
            f"Strategy performance is {'statistically significant' if significant else 'not statistically significant'}"
        )

        return ValidationResults(
            test_name=f"Monte Carlo Permutation Test ({metric})",
            statistic=observed_stat,
            p_value=p_value,
            critical_value=(critical_lower, critical_upper),
            significant=significant,
            confidence_level=self.confidence_level,
            interpretation=interpretation,
            additional_stats={
                'n_permutations': n_permutations,
                'null_mean': np.mean(null_distribution),
                'null_std': np.std(null_distribution),
                'critical_lower': critical_lower,
                'critical_upper': critical_upper
            }
        )

    def comprehensive_validation_suite(self, strategy_returns: np.ndarray,
                                     benchmark_returns: np.ndarray,
                                     n_strategies_tested: int,
                                     alternative_returns: Optional[List[np.ndarray]] = None) -> Dict[str, ValidationResults]:
        """
        Run a comprehensive suite of statistical validation tests

        Args:
            strategy_returns: Strategy returns
            benchmark_returns: Benchmark returns
            n_strategies_tested: Number of strategies tested in optimization
            alternative_returns: List of alternative strategy returns (optional)

        Returns:
            Dictionary of validation results from all tests
        """
        results = {}

        self.logger.info("Running comprehensive statistical validation suite...")

        # 1. White's Reality Check
        try:
            results['whites_reality_check'] = self.whites_reality_check(
                strategy_returns, benchmark_returns, n_strategies_tested
            )
            self.logger.info("Completed White's Reality Check")
        except Exception as e:
            self.logger.error(f"Error in White's Reality Check: {e}")

        # 2. Hansen's SPA Test (if alternative returns provided)
        if alternative_returns:
            try:
                results['hansens_spa'] = self.hansens_spa_test(
                    strategy_returns, benchmark_returns, alternative_returns
                )
                self.logger.info("Completed Hansen's SPA Test")
            except Exception as e:
                self.logger.error(f"Error in Hansen's SPA Test: {e}")

        # 3. Deflated Sharpe Ratio
        try:
            sharpe_ratio = np.mean(strategy_returns) / np.std(strategy_returns, ddof=1)
            if SCIPY_AVAILABLE:
                strategy_skewness = skew(strategy_returns)
                strategy_kurtosis = kurtosis(strategy_returns, fisher=True)
            else:
                strategy_skewness = strategy_kurtosis = None

            results['deflated_sharpe'] = self.deflated_sharpe_ratio(
                sharpe_ratio, n_strategies_tested, strategy_skewness, strategy_kurtosis
            )
            self.logger.info("Completed Deflated Sharpe Ratio")
        except Exception as e:
            self.logger.error(f"Error in Deflated Sharpe Ratio: {e}")

        # 4. Probabilistic Sharpe Ratio
        try:
            results['probabilistic_sharpe'] = self.probabilistic_sharpe_ratio(strategy_returns)
            self.logger.info("Completed Probabilistic Sharpe Ratio")
        except Exception as e:
            self.logger.error(f"Error in Probabilistic Sharpe Ratio: {e}")

        # 5. Monte Carlo Permutation Tests
        try:
            results['permutation_sharpe'] = self.monte_carlo_permutation_test(
                strategy_returns, benchmark_returns, metric='sharpe'
            )
            results['permutation_mean'] = self.monte_carlo_permutation_test(
                strategy_returns, benchmark_returns, metric='mean'
            )
            self.logger.info("Completed Monte Carlo Permutation Tests")
        except Exception as e:
            self.logger.error(f"Error in Monte Carlo Permutation Tests: {e}")

        # Summary
        significant_tests = sum(1 for result in results.values() if result.significant)
        total_tests = len(results)

        self.logger.info(f"Validation Summary: {significant_tests}/{total_tests} tests show significance")

        return results

    def parameter_stability_analysis(self, parameter_history: List[Dict[str, float]],
                                   performance_history: List[float]) -> Dict[str, Any]:
        """
        Analyze parameter stability across walk-forward periods

        Args:
            parameter_history: List of parameter dictionaries from each walk-forward period
            performance_history: List of performance metrics (e.g., Sharpe ratios)

        Returns:
            Dictionary with stability metrics
        """
        if len(parameter_history) < 3:
            return {'error': 'Insufficient periods for stability analysis (need at least 3)'}

        stability_results = {}

        # Convert to DataFrame for easier analysis
        params_df = pd.DataFrame(parameter_history)

        for param_name in params_df.columns:
            param_values = params_df[param_name].values

            # Calculate stability metrics
            stability_results[param_name] = {
                'mean': float(np.mean(param_values)),
                'std': float(np.std(param_values, ddof=1)),
                'coefficient_of_variation': float(np.std(param_values, ddof=1) / np.mean(param_values)) if np.mean(param_values) != 0 else np.inf,
                'min': float(np.min(param_values)),
                'max': float(np.max(param_values)),
                'drift': float(param_values[-1] - param_values[0]),  # Overall drift
                'trend_correlation': float(np.corrcoef(range(len(param_values)), param_values)[0, 1]) if len(param_values) > 1 else 0,
                'stable': float(np.std(param_values, ddof=1) / np.mean(param_values)) < 0.3 if np.mean(param_values) != 0 else False
            }

        # Overall stability score
        cv_scores = [result['coefficient_of_variation'] for result in stability_results.values()
                    if not np.isinf(result['coefficient_of_variation'])]

        overall_stability = {
            'mean_cv': np.mean(cv_scores) if cv_scores else np.inf,
            'stable_parameters': sum(1 for result in stability_results.values() if result['stable']),
            'total_parameters': len(stability_results),
            'stability_ratio': sum(1 for result in stability_results.values() if result['stable']) / len(stability_results),
            'performance_correlation': {
                param: float(np.corrcoef(params_df[param].values, performance_history)[0, 1])
                for param in params_df.columns
                if len(performance_history) == len(params_df)
            }
        }

        return {
            'parameter_stability': stability_results,
            'overall_stability': overall_stability
        }