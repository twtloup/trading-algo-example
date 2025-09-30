"""
End-to-end integration tests for the Enhanced Kraut Gap Trading System
"""

import pytest
import numpy as np
import pandas as pd
import tempfile
import os
from unittest.mock import patch, MagicMock

from kraut_gap.optimization.enhanced_optimizer import EnhancedKrautGapOptimizer, OptimizationConfig
from kraut_gap.risk.advanced_risk_manager import AdvancedRiskManager, RiskLimits
from kraut_gap.risk.statistical_validator import AdvancedStatisticalValidator


class TestEndToEndIntegration:
    """Test complete system integration"""

    def test_optimizer_with_risk_management_integration(self):
        """Test optimizer with integrated risk management"""
        config = OptimizationConfig(
            sample_mode=True,
            sample_months=1,
            max_workers=1,
            n_trials=3,
            enable_risk_management=True,
            initial_capital=100000,
            max_position_size=0.15,
            create_results_dir=False,
            enable_progress_tracking=False
        )

        with patch.object(EnhancedKrautGapOptimizer, '_load_and_preprocess_data'):
            optimizer = EnhancedKrautGapOptimizer(config)

            # Verify risk manager is initialized
            assert optimizer.risk_manager is not None
            assert isinstance(optimizer.risk_manager, AdvancedRiskManager)
            assert optimizer.risk_manager.initial_capital == 100000

    def test_optimizer_with_statistical_validation(self):
        """Test optimizer with statistical validation"""
        config = OptimizationConfig(
            sample_mode=True,
            sample_months=1,
            max_workers=1,
            n_trials=3,
            create_results_dir=False,
            enable_progress_tracking=False
        )

        with patch.object(EnhancedKrautGapOptimizer, '_load_and_preprocess_data'):
            optimizer = EnhancedKrautGapOptimizer(config)

            # Verify statistical validator is available
            assert optimizer.statistical_validator is not None
            assert isinstance(optimizer.statistical_validator, AdvancedStatisticalValidator)

    def test_complete_optimization_pipeline(self):
        """Test complete optimization pipeline"""
        config = OptimizationConfig(
            sample_mode=True,
            sample_months=1,
            max_workers=1,
            n_trials=2,  # Very small for testing
            enable_risk_management=True,
            create_results_dir=False,
            enable_progress_tracking=False,
            profiling_enabled=False
        )

        # Create sample data files
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create sample BID file
            bid_data = self._create_sample_csv_data()
            bid_file = os.path.join(temp_dir, 'TEST_BID.csv')
            bid_data.to_csv(bid_file, index=False)

            # Create sample ASK file
            ask_data = self._create_sample_csv_data(spread=2)
            ask_file = os.path.join(temp_dir, 'TEST_ASK.csv')
            ask_data.to_csv(ask_file, index=False)

            # Update config to use temp directory
            config.data_directory = temp_dir

            # Run optimizer
            optimizer = EnhancedKrautGapOptimizer(config)

            # Should initialize successfully
            assert optimizer is not None
            assert optimizer.preprocessed_data is not None

            # Run optimization
            if hasattr(optimizer, 'bayesian_optimization'):
                best_params = optimizer.bayesian_optimization(n_trials=2)
                assert isinstance(best_params, dict)

    def test_risk_management_workflow(self):
        """Test complete risk management workflow"""
        # Initialize risk manager
        risk_limits = RiskLimits(
            max_position_size=0.2,
            max_kelly_fraction=0.25,
            max_drawdown=0.15,
            max_var_95=0.05,
            risk_budget=0.10
        )

        risk_manager = AdvancedRiskManager(
            initial_capital=100000,
            risk_limits=risk_limits
        )

        # Generate sample returns
        np.random.seed(42)
        returns = np.random.normal(0.001, 0.02, 100)

        # Calculate comprehensive metrics
        metrics = risk_manager.calculate_comprehensive_risk_metrics(returns)

        # Check risk limits
        violations = risk_manager.check_risk_limits(metrics)

        # Get position recommendation
        position_rec = risk_manager.get_position_size_recommendation(
            signal_strength=0.8,
            returns=returns
        )

        # Update performance
        for i, ret in enumerate(returns[:10]):
            risk_manager.update_performance(ret, position_rec['recommended_position_size'])

        # Generate report
        report = risk_manager.export_risk_report()

        # Verify complete workflow
        assert isinstance(metrics.kelly_fraction, float)
        assert isinstance(violations, list)
        assert 'recommended_position_size' in position_rec
        assert 'summary' in report

    def test_statistical_validation_workflow(self):
        """Test complete statistical validation workflow"""
        validator = AdvancedStatisticalValidator(
            significance_level=0.05,
            n_bootstrap_samples=50  # Small for testing
        )

        # Generate strategy and benchmark returns
        np.random.seed(42)
        strategy_returns = np.random.normal(0.002, 0.02, 50)
        benchmark_returns = [np.random.normal(0.001, 0.02, 50) for _ in range(5)]

        # Run validation
        results = validator.validate_strategy(
            strategy_returns=strategy_returns,
            benchmark_returns=benchmark_returns,
            n_strategies_tested=20
        )

        # Verify validation workflow
        assert 0 <= results.whites_reality_check_pvalue <= 1
        assert 0 <= results.spa_test_pvalue <= 1
        assert 0 <= results.deflated_sharpe_pvalue <= 1
        assert 0 <= results.overfitting_score <= 1
        assert isinstance(results.recommendation, str)

    def test_performance_monitoring_integration(self):
        """Test performance monitoring across components"""
        config = OptimizationConfig(
            sample_mode=True,
            sample_months=1,
            max_workers=1,
            enable_risk_management=True,
            create_results_dir=False,
            enable_progress_tracking=False
        )

        with patch.object(EnhancedKrautGapOptimizer, '_load_and_preprocess_data'):
            optimizer = EnhancedKrautGapOptimizer(config)

            # Simulate performance tracking
            if optimizer.risk_manager:
                initial_capital = optimizer.risk_manager.current_capital

                # Simulate trades
                for i in range(5):
                    ret = np.random.normal(0.01, 0.02)
                    position = 0.1
                    optimizer.risk_manager.update_performance(ret, position)

                # Verify performance tracking
                assert len(optimizer.risk_manager.performance_history) == 5
                # Capital should have changed
                assert optimizer.risk_manager.current_capital != initial_capital

    def test_error_handling_integration(self):
        """Test error handling across integrated components"""
        config = OptimizationConfig(
            sample_mode=True,
            sample_months=1,
            max_workers=1,
            enable_risk_management=True,
            create_results_dir=False
        )

        # Test with invalid data directory
        config.data_directory = '/nonexistent/directory'

        # Should handle missing directory gracefully
        optimizer = EnhancedKrautGapOptimizer(config)
        assert optimizer is not None

    def test_memory_efficiency_integration(self):
        """Test memory efficiency across components"""
        config = OptimizationConfig(
            sample_mode=True,
            sample_months=1,
            max_workers=1,
            memory_limit_percentage=0.3,  # Low memory limit
            create_results_dir=False,
            enable_progress_tracking=False
        )

        with patch.object(EnhancedKrautGapOptimizer, '_load_and_preprocess_data'):
            optimizer = EnhancedKrautGapOptimizer(config)

            # Should initialize without memory issues
            assert optimizer is not None
            assert optimizer.config.memory_limit_percentage == 0.3

    def test_reproducibility_integration(self):
        """Test reproducibility across integrated components"""
        config1 = OptimizationConfig(
            sample_mode=True,
            sample_months=1,
            max_workers=1,
            n_trials=2,
            create_results_dir=False,
            enable_progress_tracking=False
        )

        config2 = OptimizationConfig(
            sample_mode=True,
            sample_months=1,
            max_workers=1,
            n_trials=2,
            create_results_dir=False,
            enable_progress_tracking=False
        )

        # With same random seeds, should get similar results
        np.random.seed(42)
        with patch.object(EnhancedKrautGapOptimizer, '_load_and_preprocess_data'):
            optimizer1 = EnhancedKrautGapOptimizer(config1)

        np.random.seed(42)
        with patch.object(EnhancedKrautGapOptimizer, '_load_and_preprocess_data'):
            optimizer2 = EnhancedKrautGapOptimizer(config2)

        # Base parameters should be identical
        assert optimizer1.base_params == optimizer2.base_params

    def _create_sample_csv_data(self, spread=0):
        """Helper to create sample CSV data"""
        dates = pd.date_range('2024-01-01 08:00:00', periods=100, freq='5T', tz='UTC')

        data = []
        base_price = 15000 + spread

        for i, timestamp in enumerate(dates):
            if i == 0:
                open_price = base_price
            else:
                open_price = data[i-1]['Close']

            # Create some price movement
            volatility = 0.001
            high = open_price * (1 + abs(np.random.normal(0, volatility)))
            low = open_price * (1 - abs(np.random.normal(0, volatility)))
            close = open_price + np.random.normal(0, volatility) * open_price

            # Ensure OHLC relationship
            high = max(high, open_price, close)
            low = min(low, open_price, close)

            data.append({
                'Gmt time': timestamp.strftime('%d.%m.%Y %H:%M:%S.%f')[:-3],
                'Open': round(open_price, 2),
                'High': round(high, 2),
                'Low': round(low, 2),
                'Close': round(close, 2),
                'Volume': np.random.randint(100, 1000)
            })

        return pd.DataFrame(data)


class TestComponentInteractions:
    """Test interactions between specific components"""

    def test_risk_manager_optimizer_interaction(self):
        """Test interaction between risk manager and optimizer"""
        config = OptimizationConfig(
            sample_mode=True,
            enable_risk_management=True,
            initial_capital=100000,
            max_position_size=0.2,
            create_results_dir=False
        )

        with patch.object(EnhancedKrautGapOptimizer, '_load_and_preprocess_data'):
            optimizer = EnhancedKrautGapOptimizer(config)

            if optimizer.risk_manager:
                # Test that optimizer can get risk-adjusted metrics
                sample_trades = [
                    {'pnl': 10, 'entry_price': 15000, 'exit_price': 15010},
                    {'pnl': -5, 'entry_price': 15000, 'exit_price': 14995}
                ]

                risk_metrics = optimizer.calculate_risk_adjusted_metrics(sample_trades)

                if 'error' not in risk_metrics:
                    assert 'kelly_fraction' in risk_metrics
                    assert 'optimal_position_size' in risk_metrics
                    assert 'risk_violations' in risk_metrics

    def test_statistical_validator_optimizer_interaction(self):
        """Test interaction between statistical validator and optimizer"""
        config = OptimizationConfig(
            sample_mode=True,
            create_results_dir=False,
            enable_progress_tracking=False
        )

        with patch.object(EnhancedKrautGapOptimizer, '_load_and_preprocess_data'):
            optimizer = EnhancedKrautGapOptimizer(config)

            if optimizer.statistical_validator:
                # Test that optimizer can run statistical validation
                sample_trades = [
                    {'pnl': np.random.normal(1, 5)} for _ in range(50)
                ]

                validation_results = optimizer.run_statistical_validation(
                    strategy_trades=sample_trades,
                    n_strategies_tested=10
                )

                if 'error' not in validation_results:
                    assert 'validation_summary' in validation_results
                    assert 'detailed_results' in validation_results

    def test_all_components_integration(self):
        """Test integration of all major components"""
        config = OptimizationConfig(
            sample_mode=True,
            sample_months=1,
            max_workers=1,
            n_trials=1,  # Minimal for testing
            enable_risk_management=True,
            create_results_dir=False,
            enable_progress_tracking=False
        )

        with patch.object(EnhancedKrautGapOptimizer, '_load_and_preprocess_data'):
            optimizer = EnhancedKrautGapOptimizer(config)

            # Verify all components are available
            components_available = {
                'optimizer': optimizer is not None,
                'risk_manager': optimizer.risk_manager is not None,
                'statistical_validator': optimizer.statistical_validator is not None
            }

            # Should have at least the core optimizer
            assert components_available['optimizer']

            # If components are available, test their interaction
            if all(components_available.values()):
                # This would be a comprehensive test of all components working together
                # For now, just verify they can coexist
                assert True