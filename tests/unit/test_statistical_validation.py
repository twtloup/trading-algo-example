"""
Unit tests for Advanced Statistical Validation System
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch

from kraut_gap.risk.statistical_validator import (
    AdvancedStatisticalValidator, ValidationResults
)


class TestValidationResults:
    """Test ValidationResults dataclass"""

    def test_validation_results_creation(self):
        """Test creation of validation results"""
        results = ValidationResults(
            whites_reality_check_pvalue=0.05,
            spa_test_pvalue=0.03,
            deflated_sharpe_pvalue=0.02,
            multiple_testing_correction=0.01,
            bootstrap_confidence_interval=(0.1, 0.3),
            overfitting_score=0.75,
            recommendation="Strategy shows promise but requires more testing"
        )

        assert results.whites_reality_check_pvalue == 0.05
        assert results.spa_test_pvalue == 0.03
        assert results.deflated_sharpe_pvalue == 0.02
        assert results.overfitting_score == 0.75
        assert len(results.bootstrap_confidence_interval) == 2

    def test_validation_results_ranges(self):
        """Test that validation results have proper ranges"""
        results = ValidationResults(
            whites_reality_check_pvalue=0.01,
            spa_test_pvalue=0.02,
            deflated_sharpe_pvalue=0.03,
            multiple_testing_correction=0.005,
            bootstrap_confidence_interval=(0.05, 0.25),
            overfitting_score=0.8,
            recommendation="Test recommendation"
        )

        # P-values should be between 0 and 1
        assert 0 <= results.whites_reality_check_pvalue <= 1
        assert 0 <= results.spa_test_pvalue <= 1
        assert 0 <= results.deflated_sharpe_pvalue <= 1
        assert 0 <= results.multiple_testing_correction <= 1

        # Overfitting score should be between 0 and 1
        assert 0 <= results.overfitting_score <= 1

        # Confidence interval should be ordered
        assert results.bootstrap_confidence_interval[0] < results.bootstrap_confidence_interval[1]


class TestAdvancedStatisticalValidator:
    """Test AdvancedStatisticalValidator class"""

    def test_validator_initialization(self):
        """Test validator initialization"""
        validator = AdvancedStatisticalValidator(
            significance_level=0.05,
            n_bootstrap_samples=1000
        )

        assert validator.significance_level == 0.05
        assert validator.n_bootstrap_samples == 1000
        assert validator.random_state is not None

    def test_validator_initialization_defaults(self):
        """Test validator with default parameters"""
        validator = AdvancedStatisticalValidator()

        assert validator.significance_level == 0.05
        assert validator.n_bootstrap_samples == 10000
        assert isinstance(validator.random_state, np.random.RandomState)

    def test_sharpe_ratio_calculation(self):
        """Test Sharpe ratio calculation"""
        validator = AdvancedStatisticalValidator()

        # Test with positive returns
        np.random.seed(42)
        returns = np.random.normal(0.001, 0.02, 252)  # ~1 year daily returns

        sharpe = validator._calculate_sharpe_ratio(returns)

        assert isinstance(sharpe, float)
        # Should be reasonable for this return series
        assert -3 <= sharpe <= 3

        # Test with zero volatility (constant returns)
        constant_returns = np.array([0.01] * 100)
        sharpe_constant = validator._calculate_sharpe_ratio(constant_returns)
        # Should handle zero volatility gracefully (return inf or large number)
        assert not np.isnan(sharpe_constant)

        # Test with empty returns
        with pytest.raises((ValueError, ZeroDivisionError)):
            validator._calculate_sharpe_ratio(np.array([]))

    def test_whites_reality_check(self):
        """Test White's Reality Check implementation"""
        validator = AdvancedStatisticalValidator(n_bootstrap_samples=100)  # Small for testing

        # Generate strategy returns
        np.random.seed(42)
        strategy_returns = np.random.normal(0.001, 0.02, 100)

        # Generate benchmark returns (multiple strategies)
        benchmark_returns = []
        for _ in range(10):
            benchmark_returns.append(np.random.normal(0.0005, 0.02, 100))

        p_value = validator._whites_reality_check(strategy_returns, benchmark_returns)

        assert isinstance(p_value, float)
        assert 0 <= p_value <= 1

        # Test with superior strategy
        superior_returns = np.random.normal(0.005, 0.02, 100)  # Much better returns
        p_value_superior = validator._whites_reality_check(superior_returns, benchmark_returns)

        # Superior strategy should have lower p-value (more significant)
        assert p_value_superior <= p_value

    def test_hansen_spa_test(self):
        """Test Hansen's Superior Predictive Ability test"""
        validator = AdvancedStatisticalValidator(n_bootstrap_samples=100)

        np.random.seed(42)
        strategy_returns = np.random.normal(0.001, 0.02, 100)

        # Generate multiple benchmark strategies
        benchmark_returns = []
        for _ in range(5):
            benchmark_returns.append(np.random.normal(0.0003, 0.02, 100))

        p_value = validator._hansen_spa_test(strategy_returns, benchmark_returns)

        assert isinstance(p_value, float)
        assert 0 <= p_value <= 1

    def test_deflated_sharpe_ratio(self):
        """Test Deflated Sharpe Ratio calculation"""
        validator = AdvancedStatisticalValidator()

        np.random.seed(42)
        strategy_returns = np.random.normal(0.001, 0.02, 252)  # 1 year of returns
        n_strategies_tested = 50

        deflated_sr, p_value = validator._deflated_sharpe_ratio(
            strategy_returns, n_strategies_tested
        )

        assert isinstance(deflated_sr, float)
        assert isinstance(p_value, float)
        assert 0 <= p_value <= 1

        # Deflated Sharpe should be different from regular Sharpe when multiple strategies tested
        regular_sr = validator._calculate_sharpe_ratio(strategy_returns)
        assert deflated_sr != regular_sr

    def test_bootstrap_confidence_interval(self):
        """Test bootstrap confidence interval calculation"""
        validator = AdvancedStatisticalValidator(n_bootstrap_samples=100)

        np.random.seed(42)
        returns = np.random.normal(0.001, 0.02, 100)

        ci_lower, ci_upper = validator._bootstrap_confidence_interval(returns)

        assert isinstance(ci_lower, float)
        assert isinstance(ci_upper, float)
        assert ci_lower < ci_upper

        # Test with different confidence levels
        validator_99 = AdvancedStatisticalValidator(significance_level=0.01)
        ci_lower_99, ci_upper_99 = validator_99._bootstrap_confidence_interval(returns)

        # 99% CI should be wider than 95% CI
        assert (ci_upper_99 - ci_lower_99) >= (ci_upper - ci_lower)

    def test_multiple_testing_correction(self):
        """Test multiple testing correction"""
        validator = AdvancedStatisticalValidator()

        # Test Bonferroni correction
        p_values = [0.01, 0.02, 0.03, 0.04, 0.05]
        corrected = validator._multiple_testing_correction(p_values, method='bonferroni')

        assert len(corrected) == len(p_values)
        # Bonferroni should multiply by number of tests
        assert corrected[0] == min(1.0, 0.01 * len(p_values))

        # Test FDR correction
        corrected_fdr = validator._multiple_testing_correction(p_values, method='fdr')
        assert len(corrected_fdr) == len(p_values)
        assert all(0 <= p <= 1 for p in corrected_fdr)

    def test_calculate_overfitting_score(self):
        """Test overfitting score calculation"""
        validator = AdvancedStatisticalValidator()

        # High overfitting scenario (many tests, low p-values)
        validation_results = ValidationResults(
            whites_reality_check_pvalue=0.001,
            spa_test_pvalue=0.002,
            deflated_sharpe_pvalue=0.003,
            multiple_testing_correction=0.0005,
            bootstrap_confidence_interval=(0.1, 0.3),
            overfitting_score=0.0,  # Will be calculated
            recommendation=""
        )

        score = validator._calculate_overfitting_score(validation_results, n_strategies_tested=100)

        assert isinstance(score, float)
        assert 0 <= score <= 1

        # Low overfitting scenario (few tests, high p-values)
        low_overfitting_results = ValidationResults(
            whites_reality_check_pvalue=0.8,
            spa_test_pvalue=0.7,
            deflated_sharpe_pvalue=0.9,
            multiple_testing_correction=0.6,
            bootstrap_confidence_interval=(0.1, 0.3),
            overfitting_score=0.0,
            recommendation=""
        )

        low_score = validator._calculate_overfitting_score(low_overfitting_results, n_strategies_tested=5)

        # Should have lower overfitting score (less concerning)
        assert low_score < score

    def test_generate_recommendation(self):
        """Test recommendation generation"""
        validator = AdvancedStatisticalValidator()

        # Strong results
        strong_results = ValidationResults(
            whites_reality_check_pvalue=0.001,
            spa_test_pvalue=0.002,
            deflated_sharpe_pvalue=0.01,
            multiple_testing_correction=0.005,
            bootstrap_confidence_interval=(0.15, 0.35),
            overfitting_score=0.2,
            recommendation=""
        )

        recommendation = validator._generate_recommendation(strong_results)
        assert isinstance(recommendation, str)
        assert len(recommendation) > 0
        # Should mention positive results
        assert any(word in recommendation.lower() for word in ['strong', 'significant', 'promising'])

        # Weak results
        weak_results = ValidationResults(
            whites_reality_check_pvalue=0.8,
            spa_test_pvalue=0.9,
            deflated_sharpe_pvalue=0.7,
            multiple_testing_correction=0.95,
            bootstrap_confidence_interval=(-0.1, 0.1),
            overfitting_score=0.9,
            recommendation=""
        )

        weak_recommendation = validator._generate_recommendation(weak_results)
        # Should mention concerns
        assert any(word in weak_recommendation.lower() for word in ['caution', 'weak', 'not significant'])

    def test_validate_strategy_comprehensive(self):
        """Test comprehensive strategy validation"""
        validator = AdvancedStatisticalValidator(n_bootstrap_samples=50)  # Small for testing

        np.random.seed(42)

        # Generate strategy returns
        strategy_returns = np.random.normal(0.002, 0.02, 100)  # Good strategy

        # Generate benchmark returns
        benchmark_returns = []
        for _ in range(10):
            benchmark_returns.append(np.random.normal(0.0005, 0.02, 100))

        n_strategies_tested = 25

        results = validator.validate_strategy(
            strategy_returns=strategy_returns,
            benchmark_returns=benchmark_returns,
            n_strategies_tested=n_strategies_tested
        )

        # Check all fields are populated
        assert isinstance(results, ValidationResults)
        assert isinstance(results.whites_reality_check_pvalue, float)
        assert isinstance(results.spa_test_pvalue, float)
        assert isinstance(results.deflated_sharpe_pvalue, float)
        assert isinstance(results.multiple_testing_correction, float)
        assert isinstance(results.bootstrap_confidence_interval, tuple)
        assert isinstance(results.overfitting_score, float)
        assert isinstance(results.recommendation, str)

        # Check ranges
        assert 0 <= results.whites_reality_check_pvalue <= 1
        assert 0 <= results.spa_test_pvalue <= 1
        assert 0 <= results.deflated_sharpe_pvalue <= 1
        assert 0 <= results.overfitting_score <= 1

    def test_edge_cases(self):
        """Test edge cases and error handling"""
        validator = AdvancedStatisticalValidator()

        # Test with empty returns
        with pytest.raises((ValueError, IndexError)):
            validator.validate_strategy(
                strategy_returns=np.array([]),
                benchmark_returns=[np.array([0.01, 0.02])],
                n_strategies_tested=1
            )

        # Test with mismatched lengths
        with pytest.raises((ValueError, IndexError)):
            validator.validate_strategy(
                strategy_returns=np.array([0.01, 0.02]),
                benchmark_returns=[np.array([0.01, 0.02, 0.03])],  # Different length
                n_strategies_tested=1
            )

        # Test with single benchmark
        strategy_returns = np.random.normal(0.001, 0.02, 50)
        single_benchmark = [np.random.normal(0.0005, 0.02, 50)]

        results = validator.validate_strategy(
            strategy_returns=strategy_returns,
            benchmark_returns=single_benchmark,
            n_strategies_tested=1
        )

        assert isinstance(results, ValidationResults)

    def test_reproducibility(self):
        """Test that results are reproducible with same random seed"""
        validator1 = AdvancedStatisticalValidator(random_state=42, n_bootstrap_samples=50)
        validator2 = AdvancedStatisticalValidator(random_state=42, n_bootstrap_samples=50)

        np.random.seed(123)
        strategy_returns = np.random.normal(0.001, 0.02, 50)
        benchmark_returns = [np.random.normal(0.0005, 0.02, 50) for _ in range(3)]

        results1 = validator1.validate_strategy(strategy_returns, benchmark_returns, 10)
        results2 = validator2.validate_strategy(strategy_returns, benchmark_returns, 10)

        # Results should be identical with same random seed
        assert abs(results1.whites_reality_check_pvalue - results2.whites_reality_check_pvalue) < 1e-10
        assert abs(results1.spa_test_pvalue - results2.spa_test_pvalue) < 1e-10

    def test_performance_with_large_data(self):
        """Test performance with larger datasets"""
        validator = AdvancedStatisticalValidator(n_bootstrap_samples=100)  # Reduced for testing

        # Generate larger dataset
        np.random.seed(42)
        strategy_returns = np.random.normal(0.001, 0.02, 1000)  # ~4 years daily returns
        benchmark_returns = [np.random.normal(0.0005, 0.02, 1000) for _ in range(20)]

        import time
        start_time = time.time()

        results = validator.validate_strategy(
            strategy_returns=strategy_returns,
            benchmark_returns=benchmark_returns,
            n_strategies_tested=50
        )

        end_time = time.time()

        # Should complete in reasonable time (adjust threshold as needed)
        assert end_time - start_time < 30  # 30 seconds max

        # Results should still be valid
        assert isinstance(results, ValidationResults)
        assert 0 <= results.overfitting_score <= 1