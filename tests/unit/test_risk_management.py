"""
Unit tests for Advanced Risk Management System
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch

from kraut_gap.risk.advanced_risk_manager import (
    AdvancedRiskManager, RiskLimits, RiskMetrics
)


class TestRiskLimits:
    """Test RiskLimits dataclass"""

    def test_risk_limits_creation(self):
        """Test creation of risk limits"""
        limits = RiskLimits(
            max_position_size=0.2,
            max_kelly_fraction=0.25,
            max_drawdown=0.15,
            max_var_95=0.05,
            risk_budget=0.10
        )

        assert limits.max_position_size == 0.2
        assert limits.max_kelly_fraction == 0.25
        assert limits.max_drawdown == 0.15
        assert limits.max_var_95 == 0.05
        assert limits.risk_budget == 0.10

    def test_risk_limits_validation(self):
        """Test validation of risk limits parameters"""
        # Test that reasonable limits are accepted
        limits = RiskLimits(
            max_position_size=0.1,
            max_kelly_fraction=0.1,
            max_drawdown=0.05,
            max_var_95=0.02,
            risk_budget=0.05
        )
        assert isinstance(limits, RiskLimits)


class TestAdvancedRiskManager:
    """Test AdvancedRiskManager class"""

    def test_risk_manager_initialization(self, sample_risk_limits):
        """Test risk manager initialization"""
        manager = AdvancedRiskManager(
            initial_capital=100000,
            risk_limits=sample_risk_limits
        )

        assert manager.initial_capital == 100000
        assert manager.current_capital == 100000
        assert manager.risk_limits == sample_risk_limits
        assert len(manager.performance_history) == 0

    def test_kelly_criterion_calculation(self, sample_risk_manager):
        """Test Kelly Criterion calculation"""
        # Test with profitable strategy
        np.random.seed(42)
        profitable_returns = np.random.normal(0.001, 0.02, 100)  # Positive expected return

        kelly_fraction, stats = sample_risk_manager.calculate_kelly_criterion(profitable_returns)

        assert isinstance(kelly_fraction, float)
        assert kelly_fraction >= 0  # Kelly should be non-negative for profitable strategy
        assert 'win_rate' in stats
        assert 'avg_win' in stats
        assert 'avg_loss' in stats
        assert 'sharpe_ratio' in stats

        # Test win rate calculation
        assert 0 <= stats['win_rate'] <= 1

    def test_kelly_criterion_poor_strategy(self, sample_risk_manager):
        """Test Kelly Criterion with poor strategy"""
        # Test with losing strategy
        np.random.seed(42)
        poor_returns = np.random.normal(-0.001, 0.02, 100)  # Negative expected return

        kelly_fraction, stats = sample_risk_manager.calculate_kelly_criterion(poor_returns)

        # Kelly fraction should be very small or zero for poor strategies
        assert kelly_fraction <= 0.01  # Should recommend minimal or no position

    def test_var_cvar_calculation(self, sample_risk_manager, sample_returns):
        """Test VaR and CVaR calculations"""
        var_cvar = sample_risk_manager.calculate_var_cvar(sample_returns)

        assert 'var_95' in var_cvar
        assert 'var_99' in var_cvar
        assert 'cvar_95' in var_cvar
        assert 'expected_shortfall' in var_cvar

        # VaR should be negative (representing losses)
        assert var_cvar['var_95'] <= 0
        assert var_cvar['var_99'] <= 0

        # 99% VaR should be worse (more negative) than 95% VaR
        assert var_cvar['var_99'] <= var_cvar['var_95']

        # CVaR should be worse than VaR
        assert var_cvar['cvar_95'] <= var_cvar['var_95']

    def test_dynamic_volatility_calculation(self, sample_risk_manager, sample_returns):
        """Test dynamic volatility estimation methods"""
        # Test EWM volatility
        ewm_vol = sample_risk_manager.calculate_dynamic_volatility(sample_returns, method='ewm')
        assert isinstance(ewm_vol, float)
        assert ewm_vol > 0

        # Test rolling volatility
        rolling_vol = sample_risk_manager.calculate_dynamic_volatility(sample_returns, method='rolling')
        assert isinstance(rolling_vol, float)
        assert rolling_vol > 0

        # Test GARCH volatility (fallback to EWM if arch not available)
        garch_vol = sample_risk_manager.calculate_dynamic_volatility(sample_returns, method='garch')
        assert isinstance(garch_vol, float)
        assert garch_vol > 0

    def test_comprehensive_risk_metrics(self, sample_risk_manager, sample_returns):
        """Test comprehensive risk metrics calculation"""
        metrics = sample_risk_manager.calculate_comprehensive_risk_metrics(sample_returns)

        # Check all required fields are present
        required_fields = [
            'kelly_fraction', 'optimal_position_size', 'current_drawdown',
            'max_drawdown', 'realized_volatility', 'sharpe_ratio',
            'sortino_ratio', 'calmar_ratio', 'var_95', 'cvar_95'
        ]

        for field in required_fields:
            assert hasattr(metrics, field)
            assert isinstance(getattr(metrics, field), (int, float))

        # Validate ranges
        assert 0 <= metrics.optimal_position_size <= 1
        assert metrics.current_drawdown <= 0  # Should be negative or zero
        assert metrics.max_drawdown <= 0  # Should be negative
        assert metrics.realized_volatility > 0

    def test_risk_limit_checking(self, sample_risk_manager, sample_returns):
        """Test risk limit violation detection"""
        # Create metrics that should pass risk checks
        safe_metrics = RiskMetrics(
            kelly_fraction=0.1,
            optimal_position_size=0.1,
            current_drawdown=-0.05,
            max_drawdown=-0.08,
            realized_volatility=0.15,
            sharpe_ratio=1.2,
            sortino_ratio=1.5,
            calmar_ratio=0.8,
            var_95=-0.03,
            cvar_95=-0.04
        )

        violations = sample_risk_manager.check_risk_limits(safe_metrics)
        assert len(violations) == 0

        # Create metrics that violate risk limits
        risky_metrics = RiskMetrics(
            kelly_fraction=0.3,  # Above max_kelly_fraction
            optimal_position_size=0.3,  # Above max_position_size
            current_drawdown=-0.2,  # Below max_drawdown
            max_drawdown=-0.25,
            realized_volatility=0.4,
            sharpe_ratio=0.5,
            sortino_ratio=0.6,
            calmar_ratio=0.2,
            var_95=-0.08,  # Below max_var_95
            cvar_95=-0.1
        )

        violations = sample_risk_manager.check_risk_limits(risky_metrics)
        assert len(violations) > 0  # Should detect multiple violations

    def test_position_size_recommendation(self, sample_risk_manager, sample_returns):
        """Test position size recommendations"""
        # High confidence signal
        high_conf_rec = sample_risk_manager.get_position_size_recommendation(
            signal_strength=1.0,
            returns=sample_returns
        )

        assert 'recommended_position_size' in high_conf_rec
        assert 'position_rationale' in high_conf_rec
        assert isinstance(high_conf_rec['recommended_position_size'], float)
        assert 0 <= high_conf_rec['recommended_position_size'] <= 1

        # Low confidence signal
        low_conf_rec = sample_risk_manager.get_position_size_recommendation(
            signal_strength=0.2,
            returns=sample_returns
        )

        # Low confidence should recommend smaller position
        assert (low_conf_rec['recommended_position_size'] <=
                high_conf_rec['recommended_position_size'])

    def test_performance_tracking(self, sample_risk_manager):
        """Test performance tracking functionality"""
        initial_capital = sample_risk_manager.current_capital

        # Simulate some profitable trades
        for _ in range(10):
            ret = 0.01  # 1% return
            position = 0.1  # 10% position
            sample_risk_manager.update_performance(ret, position)

        # Capital should have increased
        assert sample_risk_manager.current_capital > initial_capital

        # Performance history should be updated
        assert len(sample_risk_manager.performance_history) == 10

    def test_risk_report_generation(self, sample_risk_manager, sample_returns):
        """Test risk report generation"""
        # Add some performance data
        for i, ret in enumerate(sample_returns[:20]):
            sample_risk_manager.update_performance(ret, 0.1)

        report = sample_risk_manager.export_risk_report()

        # Check report structure
        assert 'summary' in report
        assert 'detailed_metrics' in report
        assert 'risk_assessment' in report

        # Check summary fields
        summary = report['summary']
        required_summary_fields = [
            'total_return', 'sharpe_ratio', 'max_drawdown',
            'current_capital', 'risk_violations'
        ]

        for field in required_summary_fields:
            assert field in summary

    def test_edge_cases(self, sample_risk_limits):
        """Test edge cases and error handling"""
        manager = AdvancedRiskManager(100000, sample_risk_limits)

        # Test with empty returns
        with pytest.raises((ValueError, ZeroDivisionError)):
            manager.calculate_kelly_criterion([])

        # Test with constant returns (zero volatility)
        constant_returns = [0.01] * 100
        kelly, stats = manager.calculate_kelly_criterion(constant_returns)
        # Should handle zero volatility gracefully

        # Test with extreme values
        extreme_returns = [-0.9, -0.8, 0.5, 0.4] * 25  # Very volatile
        var_cvar = manager.calculate_var_cvar(extreme_returns)
        assert 'var_95' in var_cvar  # Should not crash


class TestRiskMetrics:
    """Test RiskMetrics dataclass"""

    def test_risk_metrics_creation(self):
        """Test creation of risk metrics"""
        metrics = RiskMetrics(
            kelly_fraction=0.15,
            optimal_position_size=0.12,
            current_drawdown=-0.05,
            max_drawdown=-0.08,
            realized_volatility=0.18,
            sharpe_ratio=1.2,
            sortino_ratio=1.5,
            calmar_ratio=0.9,
            var_95=-0.025,
            cvar_95=-0.035
        )

        assert metrics.kelly_fraction == 0.15
        assert metrics.optimal_position_size == 0.12
        assert metrics.current_drawdown == -0.05
        assert metrics.sharpe_ratio == 1.2

    def test_risk_metrics_validation_ranges(self):
        """Test that risk metrics have reasonable ranges"""
        metrics = RiskMetrics(
            kelly_fraction=0.2,
            optimal_position_size=0.15,
            current_drawdown=0.0,  # No current drawdown
            max_drawdown=-0.1,  # 10% max drawdown
            realized_volatility=0.2,
            sharpe_ratio=1.0,
            sortino_ratio=1.2,
            calmar_ratio=0.8,
            var_95=-0.03,
            cvar_95=-0.04
        )

        # Basic sanity checks
        assert metrics.optimal_position_size >= 0
        assert metrics.current_drawdown <= 0
        assert metrics.max_drawdown <= 0
        assert metrics.realized_volatility > 0
        assert metrics.var_95 <= 0
        assert metrics.cvar_95 <= metrics.var_95  # CVaR should be worse than VaR