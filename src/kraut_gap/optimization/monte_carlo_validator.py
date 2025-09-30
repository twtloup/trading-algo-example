#!/usr/bin/env python3
"""
Monte Carlo Robustness Validator

This module implements Monte Carlo simulations to test strategy robustness:

1. Trade Sequence Permutation
   - Randomize trade order while preserving individual outcomes
   - Test if performance is due to strategy logic or lucky sequencing
   - Calculate confidence intervals for performance metrics

2. Parameter Perturbation Testing
   - Test sensitivity to small parameter changes
   - Identify which parameters require precise tuning vs robust
   - Assess graceful degradation vs catastrophic failure

3. Bootstrap Resampling
   - Resample trades with replacement
   - Estimate distribution of performance metrics
   - Calculate probabilistic confidence in profitability
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed

# Import the enhanced optimizer
try:
    from .enhanced_optimizer import EnhancedKrautGapOptimizer, OptimizationConfig, PreprocessedDayData
except ImportError:
    from enhanced_optimizer import EnhancedKrautGapOptimizer, OptimizationConfig, PreprocessedDayData


@dataclass
class MonteCarloConfig:
    """Configuration for Monte Carlo validation"""
    # Simulation settings
    n_permutations: int = 1000  # Trade sequence permutations
    n_perturbations: int = 100  # Parameter perturbation tests
    n_bootstrap: int = 500  # Bootstrap resampling iterations

    # Perturbation settings
    perturbation_pct: float = 5.0  # Percentage to perturb parameters (±5%)

    # Confidence levels
    confidence_level: float = 0.95  # 95% confidence intervals

    # Resource management
    max_workers: Optional[int] = 4
    enable_progress_tracking: bool = True


@dataclass
class PermutationResults:
    """Results from trade sequence permutation testing"""
    original_sharpe: float
    permuted_sharpes: List[float]
    mean_permuted_sharpe: float
    std_permuted_sharpe: float
    percentile_rank: float  # Where original falls in distribution
    p_value: float  # Probability of observing original by chance
    confidence_interval: Tuple[float, float]
    is_significant: bool  # True if original is in top 5%


@dataclass
class PerturbationResults:
    """Results from parameter perturbation testing"""
    baseline_sharpe: float
    perturbed_sharpes: List[float]
    mean_perturbed_sharpe: float
    std_perturbed_sharpe: float
    sensitivity_score: float  # Higher = more sensitive to perturbations
    robust_degradation: bool  # True if degrades gracefully
    parameter_sensitivities: Dict[str, float]  # Per-parameter sensitivity


@dataclass
class BootstrapResults:
    """Results from bootstrap resampling"""
    original_sharpe: float
    bootstrap_sharpes: List[float]
    mean_bootstrap_sharpe: float
    std_bootstrap_sharpe: float
    confidence_interval: Tuple[float, float]
    probability_profitable: float  # P(Sharpe > 0)


@dataclass
class MonteCarloResults:
    """Complete Monte Carlo validation results"""
    permutation_results: PermutationResults
    perturbation_results: PerturbationResults
    bootstrap_results: BootstrapResults

    # Overall assessment
    overall_robustness_score: float  # 0-100
    is_robust: bool
    recommendation: str


class MonteCarloValidator:
    """
    Monte Carlo Validator for strategy robustness testing

    This class implements various Monte Carlo techniques to assess
    whether strategy performance is robust or due to luck/overfitting.
    """

    def __init__(self, config: MonteCarloConfig = None):
        """Initialize Monte Carlo validator"""
        self.config = config or MonteCarloConfig()

        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )

        # Create results directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.results_dir = Path(f"monte_carlo_results_{timestamp}")
        self.results_dir.mkdir(exist_ok=True)

        logging.info("Monte Carlo Validator initialized")
        logging.info(f"  Permutations: {self.config.n_permutations}")
        logging.info(f"  Perturbations: {self.config.n_perturbations}")
        logging.info(f"  Bootstrap iterations: {self.config.n_bootstrap}")

    def validate_strategy(self, preprocessed_data: List[PreprocessedDayData],
                         optimal_params: Dict[str, float]) -> MonteCarloResults:
        """
        Run complete Monte Carlo validation

        Args:
            preprocessed_data: List of preprocessed trading days
            optimal_params: Optimal parameters to test

        Returns:
            Complete Monte Carlo validation results
        """
        logging.info("="*80)
        logging.info("STARTING MONTE CARLO VALIDATION")
        logging.info("="*80)

        # First, get baseline results
        logging.info("\nRunning baseline backtest...")
        baseline_trades, baseline_metrics = self._run_backtest(preprocessed_data, optimal_params)
        baseline_sharpe = baseline_metrics['sharpe_ratio']
        logging.info(f"  Baseline Sharpe: {baseline_sharpe:.3f}")
        logging.info(f"  Baseline trades: {len(baseline_trades)}")

        if len(baseline_trades) < 10:
            raise ValueError(f"Insufficient trades ({len(baseline_trades)}) for Monte Carlo validation")

        # Test 1: Trade Sequence Permutation
        logging.info("\n" + "="*80)
        logging.info("TEST 1: TRADE SEQUENCE PERMUTATION")
        logging.info("="*80)
        permutation_results = self._test_trade_permutation(baseline_trades, baseline_sharpe)

        # Test 2: Parameter Perturbation
        logging.info("\n" + "="*80)
        logging.info("TEST 2: PARAMETER PERTURBATION")
        logging.info("="*80)
        perturbation_results = self._test_parameter_perturbation(
            preprocessed_data, optimal_params, baseline_sharpe
        )

        # Test 3: Bootstrap Resampling
        logging.info("\n" + "="*80)
        logging.info("TEST 3: BOOTSTRAP RESAMPLING")
        logging.info("="*80)
        bootstrap_results = self._test_bootstrap(baseline_trades, baseline_sharpe)

        # Calculate overall robustness
        overall_score, is_robust, recommendation = self._calculate_overall_robustness(
            permutation_results, perturbation_results, bootstrap_results
        )

        results = MonteCarloResults(
            permutation_results=permutation_results,
            perturbation_results=perturbation_results,
            bootstrap_results=bootstrap_results,
            overall_robustness_score=overall_score,
            is_robust=is_robust,
            recommendation=recommendation
        )

        # Save results
        self._save_results(results)

        logging.info("\n" + "="*80)
        logging.info("MONTE CARLO VALIDATION COMPLETE")
        logging.info("="*80)
        logging.info(f"Results saved to: {self.results_dir}")

        return results

    def _run_backtest(self, preprocessed_data: List[PreprocessedDayData],
                      params: Dict[str, float]) -> Tuple[List[Dict], Dict[str, float]]:
        """Run backtest with given parameters"""
        opt_config = OptimizationConfig(
            sample_mode=False,
            enable_progress_tracking=False,
            create_results_dir=False
        )

        optimizer = EnhancedKrautGapOptimizer(opt_config)
        optimizer.preprocessed_data = preprocessed_data

        trades = optimizer.backtest_strategy_vectorized(params)
        metrics = optimizer.calculate_comprehensive_metrics_optimized(trades)

        return trades, metrics

    def _test_trade_permutation(self, baseline_trades: List[Dict],
                                baseline_sharpe: float) -> PermutationResults:
        """
        Test trade sequence permutation

        Randomizes trade order while preserving individual trade outcomes.
        If the original sequence performs significantly better than random
        permutations, it suggests the strategy has timing skill beyond
        just identifying winning trades.
        """
        logging.info(f"Running {self.config.n_permutations} trade permutations...")

        # Extract trade returns
        trade_returns = np.array([t['pnl'] for t in baseline_trades])

        # Run permutations
        permuted_sharpes = []
        for i in range(self.config.n_permutations):
            # Randomly permute trade order
            permuted_returns = np.random.permutation(trade_returns)

            # Calculate Sharpe for this permutation
            if len(permuted_returns) > 0 and np.std(permuted_returns) > 0:
                sharpe = np.mean(permuted_returns) / np.std(permuted_returns) * np.sqrt(252)
            else:
                sharpe = 0.0

            permuted_sharpes.append(sharpe)

            if self.config.enable_progress_tracking and (i + 1) % 100 == 0:
                logging.info(f"  Completed {i + 1}/{self.config.n_permutations} permutations")

        permuted_sharpes = np.array(permuted_sharpes)

        # Calculate statistics
        mean_permuted = np.mean(permuted_sharpes)
        std_permuted = np.std(permuted_sharpes)

        # Percentile rank of original
        percentile_rank = (np.sum(permuted_sharpes < baseline_sharpe) / len(permuted_sharpes)) * 100

        # P-value: probability of observing original or better by chance
        p_value = (np.sum(permuted_sharpes >= baseline_sharpe) + 1) / (len(permuted_sharpes) + 1)

        # Confidence interval
        alpha = 1 - self.config.confidence_level
        ci_lower = np.percentile(permuted_sharpes, alpha/2 * 100)
        ci_upper = np.percentile(permuted_sharpes, (1 - alpha/2) * 100)

        # Significance test (top 5%)
        is_significant = percentile_rank >= 95.0

        logging.info(f"\nPermutation Test Results:")
        logging.info(f"  Original Sharpe: {baseline_sharpe:.3f}")
        logging.info(f"  Mean Permuted Sharpe: {mean_permuted:.3f}")
        logging.info(f"  Percentile Rank: {percentile_rank:.1f}%")
        logging.info(f"  P-value: {p_value:.4f}")
        logging.info(f"  Significant: {'YES' if is_significant else 'NO'}")

        return PermutationResults(
            original_sharpe=baseline_sharpe,
            permuted_sharpes=permuted_sharpes.tolist(),
            mean_permuted_sharpe=mean_permuted,
            std_permuted_sharpe=std_permuted,
            percentile_rank=percentile_rank,
            p_value=p_value,
            confidence_interval=(ci_lower, ci_upper),
            is_significant=is_significant
        )

    def _test_parameter_perturbation(self, preprocessed_data: List[PreprocessedDayData],
                                     optimal_params: Dict[str, float],
                                     baseline_sharpe: float) -> PerturbationResults:
        """
        Test parameter perturbation sensitivity

        Perturbs each parameter by ±X% and measures impact on performance.
        Robust strategies should degrade gracefully, not catastrophically.
        """
        logging.info(f"Running {self.config.n_perturbations} parameter perturbations...")
        logging.info(f"  Perturbation: ±{self.config.perturbation_pct}%")

        perturbed_sharpes = []
        param_sensitivities = {param: [] for param in optimal_params.keys()}

        for i in range(self.config.n_perturbations):
            # Perturb all parameters randomly
            perturbed_params = {}
            for param, value in optimal_params.items():
                # Random perturbation ±X%
                perturbation = np.random.uniform(
                    -self.config.perturbation_pct / 100,
                    self.config.perturbation_pct / 100
                )
                perturbed_value = value * (1 + perturbation)
                perturbed_params[param] = perturbed_value

                # Track this parameter's perturbation
                param_sensitivities[param].append(perturbation)

            # Run backtest with perturbed parameters
            try:
                _, metrics = self._run_backtest(preprocessed_data, perturbed_params)
                perturbed_sharpe = metrics['sharpe_ratio']
                perturbed_sharpes.append(perturbed_sharpe)
            except Exception as e:
                logging.warning(f"  Perturbation {i+1} failed: {e}")
                perturbed_sharpes.append(0.0)

            if self.config.enable_progress_tracking and (i + 1) % 20 == 0:
                logging.info(f"  Completed {i + 1}/{self.config.n_perturbations} perturbations")

        perturbed_sharpes = np.array(perturbed_sharpes)

        # Calculate statistics
        mean_perturbed = np.mean(perturbed_sharpes)
        std_perturbed = np.std(perturbed_sharpes)

        # Sensitivity score: coefficient of variation
        sensitivity_score = (std_perturbed / abs(mean_perturbed)) if mean_perturbed != 0 else float('inf')

        # Robust degradation: mean performance doesn't drop below 50% of baseline
        robust_degradation = mean_perturbed >= baseline_sharpe * 0.5

        # Calculate per-parameter sensitivity
        param_sensitivity_scores = {}
        for param in optimal_params.keys():
            # Correlation between this parameter's perturbation and Sharpe change
            perturbations = np.array(param_sensitivities[param])
            sharpe_changes = perturbed_sharpes - baseline_sharpe

            if len(perturbations) > 1 and np.std(perturbations) > 0:
                correlation = np.corrcoef(perturbations, sharpe_changes)[0, 1]
                param_sensitivity_scores[param] = abs(correlation)
            else:
                param_sensitivity_scores[param] = 0.0

        logging.info(f"\nPerturbation Test Results:")
        logging.info(f"  Baseline Sharpe: {baseline_sharpe:.3f}")
        logging.info(f"  Mean Perturbed Sharpe: {mean_perturbed:.3f}")
        logging.info(f"  Sensitivity Score: {sensitivity_score:.3f}")
        logging.info(f"  Robust Degradation: {'YES' if robust_degradation else 'NO'}")
        logging.info(f"\nParameter Sensitivities:")
        for param, sens in sorted(param_sensitivity_scores.items(), key=lambda x: x[1], reverse=True):
            logging.info(f"    {param}: {sens:.3f}")

        return PerturbationResults(
            baseline_sharpe=baseline_sharpe,
            perturbed_sharpes=perturbed_sharpes.tolist(),
            mean_perturbed_sharpe=mean_perturbed,
            std_perturbed_sharpe=std_perturbed,
            sensitivity_score=sensitivity_score,
            robust_degradation=robust_degradation,
            parameter_sensitivities=param_sensitivity_scores
        )

    def _test_bootstrap(self, baseline_trades: List[Dict],
                        baseline_sharpe: float) -> BootstrapResults:
        """
        Bootstrap resampling to estimate confidence in profitability

        Resamples trades with replacement to estimate the distribution
        of possible Sharpe ratios given the observed trades.
        """
        logging.info(f"Running {self.config.n_bootstrap} bootstrap iterations...")

        # Extract trade returns
        trade_returns = np.array([t['pnl'] for t in baseline_trades])

        # Run bootstrap
        bootstrap_sharpes = []
        for i in range(self.config.n_bootstrap):
            # Resample with replacement
            resampled_returns = np.random.choice(trade_returns, size=len(trade_returns), replace=True)

            # Calculate Sharpe
            if len(resampled_returns) > 0 and np.std(resampled_returns) > 0:
                sharpe = np.mean(resampled_returns) / np.std(resampled_returns) * np.sqrt(252)
            else:
                sharpe = 0.0

            bootstrap_sharpes.append(sharpe)

            if self.config.enable_progress_tracking and (i + 1) % 100 == 0:
                logging.info(f"  Completed {i + 1}/{self.config.n_bootstrap} iterations")

        bootstrap_sharpes = np.array(bootstrap_sharpes)

        # Calculate statistics
        mean_bootstrap = np.mean(bootstrap_sharpes)
        std_bootstrap = np.std(bootstrap_sharpes)

        # Confidence interval
        alpha = 1 - self.config.confidence_level
        ci_lower = np.percentile(bootstrap_sharpes, alpha/2 * 100)
        ci_upper = np.percentile(bootstrap_sharpes, (1 - alpha/2) * 100)

        # Probability of profitability (Sharpe > 0)
        prob_profitable = np.sum(bootstrap_sharpes > 0) / len(bootstrap_sharpes)

        logging.info(f"\nBootstrap Test Results:")
        logging.info(f"  Original Sharpe: {baseline_sharpe:.3f}")
        logging.info(f"  Mean Bootstrap Sharpe: {mean_bootstrap:.3f}")
        logging.info(f"  95% CI: [{ci_lower:.3f}, {ci_upper:.3f}]")
        logging.info(f"  P(Sharpe > 0): {prob_profitable:.1%}")

        return BootstrapResults(
            original_sharpe=baseline_sharpe,
            bootstrap_sharpes=bootstrap_sharpes.tolist(),
            mean_bootstrap_sharpe=mean_bootstrap,
            std_bootstrap_sharpe=std_bootstrap,
            confidence_interval=(ci_lower, ci_upper),
            probability_profitable=prob_profitable
        )

    def _calculate_overall_robustness(self, permutation: PermutationResults,
                                      perturbation: PerturbationResults,
                                      bootstrap: BootstrapResults) -> Tuple[float, bool, str]:
        """Calculate overall robustness score and recommendation"""

        # Score components (0-100 each)
        scores = []

        # 1. Permutation significance (40% weight)
        if permutation.is_significant:
            perm_score = 100
        else:
            perm_score = permutation.percentile_rank

        scores.append(perm_score * 0.4)

        # 2. Perturbation robustness (30% weight)
        if perturbation.robust_degradation and perturbation.sensitivity_score < 0.5:
            pert_score = 100
        elif perturbation.robust_degradation:
            pert_score = 70
        elif perturbation.sensitivity_score < 0.5:
            pert_score = 50
        else:
            pert_score = 30

        scores.append(pert_score * 0.3)

        # 3. Bootstrap confidence (30% weight)
        if bootstrap.probability_profitable >= 0.95:
            boot_score = 100
        elif bootstrap.probability_profitable >= 0.90:
            boot_score = 80
        elif bootstrap.probability_profitable >= 0.80:
            boot_score = 60
        else:
            boot_score = bootstrap.probability_profitable * 100

        scores.append(boot_score * 0.3)

        overall_score = sum(scores)
        is_robust = overall_score >= 70

        # Generate recommendation
        if overall_score >= 85:
            recommendation = "EXCELLENT: Strategy passes all robustness tests with high confidence."
        elif overall_score >= 70:
            recommendation = "GOOD: Strategy shows robust performance across most tests."
        elif overall_score >= 50:
            recommendation = "CAUTION: Moderate robustness. Some concerns about parameter sensitivity."
        else:
            recommendation = "WARNING: Low robustness. Results may be due to luck or overfitting."

        return overall_score, is_robust, recommendation

    def _save_results(self, results: MonteCarloResults) -> None:
        """Save Monte Carlo validation results"""
        logging.info("Saving Monte Carlo results...")

        # Summary JSON
        summary = {
            'overall_robustness_score': results.overall_robustness_score,
            'is_robust': results.is_robust,
            'recommendation': results.recommendation,
            'permutation_test': {
                'original_sharpe': results.permutation_results.original_sharpe,
                'mean_permuted_sharpe': results.permutation_results.mean_permuted_sharpe,
                'percentile_rank': results.permutation_results.percentile_rank,
                'p_value': results.permutation_results.p_value,
                'is_significant': results.permutation_results.is_significant,
                'confidence_interval': results.permutation_results.confidence_interval
            },
            'perturbation_test': {
                'baseline_sharpe': results.perturbation_results.baseline_sharpe,
                'mean_perturbed_sharpe': results.perturbation_results.mean_perturbed_sharpe,
                'sensitivity_score': results.perturbation_results.sensitivity_score,
                'robust_degradation': results.perturbation_results.robust_degradation,
                'parameter_sensitivities': results.perturbation_results.parameter_sensitivities
            },
            'bootstrap_test': {
                'original_sharpe': results.bootstrap_results.original_sharpe,
                'mean_bootstrap_sharpe': results.bootstrap_results.mean_bootstrap_sharpe,
                'confidence_interval': results.bootstrap_results.confidence_interval,
                'probability_profitable': results.bootstrap_results.probability_profitable
            }
        }

        with open(self.results_dir / 'monte_carlo_summary.json', 'w') as f:
            json.dump(summary, f, indent=2)

        # Save distributions for plotting
        distributions = {
            'permuted_sharpes': results.permutation_results.permuted_sharpes,
            'perturbed_sharpes': results.perturbation_results.perturbed_sharpes,
            'bootstrap_sharpes': results.bootstrap_results.bootstrap_sharpes
        }

        pd.DataFrame(distributions).to_csv(self.results_dir / 'mc_distributions.csv', index=False)

        logging.info(f"  Saved: monte_carlo_summary.json")
        logging.info(f"  Saved: mc_distributions.csv")

    def print_summary(self, results: MonteCarloResults) -> None:
        """Print Monte Carlo summary to console"""
        print("\n" + "="*80)
        print("MONTE CARLO ROBUSTNESS VALIDATION")
        print("="*80)
        print()
        print(f"Overall Robustness Score: {results.overall_robustness_score:.1f}/100")
        print(f"Robust: {'YES' if results.is_robust else 'NO'}")
        print()
        print("Test 1: Trade Sequence Permutation")
        print(f"  Original Sharpe: {results.permutation_results.original_sharpe:.3f}")
        print(f"  Mean Permuted: {results.permutation_results.mean_permuted_sharpe:.3f}")
        print(f"  Percentile Rank: {results.permutation_results.percentile_rank:.1f}%")
        print(f"  P-value: {results.permutation_results.p_value:.4f}")
        print(f"  Significant: {'YES' if results.permutation_results.is_significant else 'NO'}")
        print()
        print("Test 2: Parameter Perturbation")
        print(f"  Baseline Sharpe: {results.perturbation_results.baseline_sharpe:.3f}")
        print(f"  Mean Perturbed: {results.perturbation_results.mean_perturbed_sharpe:.3f}")
        print(f"  Sensitivity Score: {results.perturbation_results.sensitivity_score:.3f}")
        print(f"  Robust Degradation: {'YES' if results.perturbation_results.robust_degradation else 'NO'}")
        print()
        print("Test 3: Bootstrap Resampling")
        print(f"  Mean Bootstrap Sharpe: {results.bootstrap_results.mean_bootstrap_sharpe:.3f}")
        print(f"  95% CI: [{results.bootstrap_results.confidence_interval[0]:.3f}, "
              f"{results.bootstrap_results.confidence_interval[1]:.3f}]")
        print(f"  P(Profitable): {results.bootstrap_results.probability_profitable:.1%}")
        print()
        print("Recommendation:")
        print(f"  {results.recommendation}")
        print()
        print("="*80)


if __name__ == "__main__":
    """Standalone execution for testing"""
    print("Monte Carlo Robustness Validator - Standalone Mode")
    print()
    print("This module requires actual backtest data to run.")
    print("Use this validator after walk-forward analysis to assess robustness.")
    print()
    print("Tests performed:")
    print("  1. Trade Sequence Permutation - Tests if timing skill exists")
    print("  2. Parameter Perturbation - Tests sensitivity to parameter changes")
    print("  3. Bootstrap Resampling - Estimates confidence in profitability")
    print()
