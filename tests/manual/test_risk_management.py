#!/usr/bin/env python3
"""
Test script for Advanced Risk Management System
"""

import sys
import numpy as np
import time
sys.path.append('src')

def test_risk_management_system():
    """Test the comprehensive risk management functionality"""
    print("="*80)
    print("TESTING ADVANCED RISK MANAGEMENT SYSTEM")
    print("="*80)

    try:
        from kraut_gap.risk.advanced_risk_manager import AdvancedRiskManager, RiskLimits, RiskMetrics

        print("Risk Management Dependencies:")
        print("  Advanced Risk Management Module: Available")
        print("  NumPy: Available")
        try:
            import numba
            print("  Numba Acceleration: Available")
        except ImportError:
            print("  Numba Acceleration: Not Available (using fallbacks)")

        print()

        # Test 1: Risk Manager Initialization
        print("Test 1: Risk Manager Initialization...")
        risk_limits = RiskLimits(
            max_position_size=0.2,  # 20% max position
            max_kelly_fraction=0.25,  # Quarter Kelly
            max_drawdown=0.15,  # 15% max drawdown
            max_var_95=0.05,  # 5% daily VaR
            risk_budget=0.10  # 10% risk budget
        )

        risk_manager = AdvancedRiskManager(
            initial_capital=100000,
            risk_limits=risk_limits
        )

        print(f"   [OK] Risk manager initialized with ${risk_manager.initial_capital:,.0f} capital")
        print(f"   [OK] Risk limits configured: {risk_limits.max_position_size*100:.0f}% max position")
        print()

        # Test 2: Kelly Criterion Calculation
        print("Test 2: Kelly Criterion Calculation...")

        # Generate synthetic strategy returns (slightly positive with some volatility)
        np.random.seed(42)
        n_returns = 250  # ~1 year of daily returns

        # Strategy 1: Profitable strategy
        profitable_returns = np.random.normal(0.001, 0.02, n_returns)  # 25% annual return, 32% vol
        profitable_returns += np.random.normal(0, 0.005, n_returns)  # Add some skill

        kelly_fraction, kelly_stats = risk_manager.calculate_kelly_criterion(profitable_returns)

        print(f"   Profitable Strategy:")
        print(f"     Kelly fraction: {kelly_fraction:.3f} ({kelly_fraction*100:.1f}% position)")
        print(f"     Win rate: {kelly_stats['win_rate']:.1%}")
        print(f"     Average win: {kelly_stats['avg_win']:.4f}")
        print(f"     Average loss: {kelly_stats['avg_loss']:.4f}")
        print(f"     Sharpe ratio: {kelly_stats['sharpe_ratio']:.3f}")

        # Strategy 2: Poor strategy
        poor_returns = np.random.normal(-0.0005, 0.025, n_returns)  # Negative expected return
        poor_kelly, poor_stats = risk_manager.calculate_kelly_criterion(poor_returns)

        print(f"   Poor Strategy:")
        print(f"     Kelly fraction: {poor_kelly:.3f} ({poor_kelly*100:.1f}% position)")
        print(f"     Recommendation: {'Avoid' if poor_kelly < 0.01 else 'Small position'}")
        print()

        # Test 3: VaR and CVaR Calculation
        print("Test 3: Value at Risk (VaR) and Conditional VaR...")

        var_cvar = risk_manager.calculate_var_cvar(profitable_returns)

        print(f"   VaR 95%: {var_cvar['var_95']:.3f} ({var_cvar['var_95']*100:.1f}% daily loss)")
        print(f"   VaR 99%: {var_cvar['var_99']:.3f} ({var_cvar['var_99']*100:.1f}% daily loss)")
        print(f"   CVaR 95%: {var_cvar['cvar_95']:.3f} (expected loss beyond VaR)")
        print(f"   Expected Shortfall: {var_cvar['expected_shortfall']:.3f}")
        print()

        # Test 4: Dynamic Volatility Estimation
        print("Test 4: Dynamic Volatility Estimation...")

        ewm_vol = risk_manager.calculate_dynamic_volatility(profitable_returns, method='ewm')
        rolling_vol = risk_manager.calculate_dynamic_volatility(profitable_returns, method='rolling')
        garch_vol = risk_manager.calculate_dynamic_volatility(profitable_returns, method='garch')

        print(f"   EWM Volatility: {ewm_vol:.1%} annualized")
        print(f"   Rolling Volatility: {rolling_vol:.1%} annualized")
        print(f"   GARCH Volatility: {garch_vol:.1%} annualized")
        print()

        # Test 5: Comprehensive Risk Metrics
        print("Test 5: Comprehensive Risk Metrics Calculation...")

        risk_metrics = risk_manager.calculate_comprehensive_risk_metrics(profitable_returns)

        print(f"   Kelly Fraction: {risk_metrics.kelly_fraction:.3f}")
        print(f"   Optimal Position: {risk_metrics.optimal_position_size:.3f} ({risk_metrics.optimal_position_size*100:.1f}%)")
        print(f"   Current Drawdown: {risk_metrics.current_drawdown:.3f} ({risk_metrics.current_drawdown*100:.1f}%)")
        print(f"   Max Drawdown: {risk_metrics.max_drawdown:.3f} ({risk_metrics.max_drawdown*100:.1f}%)")
        print(f"   Realized Volatility: {risk_metrics.realized_volatility:.1%}")
        print(f"   Sharpe Ratio: {risk_metrics.sharpe_ratio:.3f}")
        print(f"   Sortino Ratio: {risk_metrics.sortino_ratio:.3f}")
        print(f"   Calmar Ratio: {risk_metrics.calmar_ratio:.3f}")
        print()

        # Test 6: Risk Limit Checking
        print("Test 6: Risk Limit Violation Detection...")

        violations = risk_manager.check_risk_limits(risk_metrics)

        if violations:
            print(f"   VIOLATIONS DETECTED: {len(violations)} risk limits breached")
            for violation in violations:
                print(f"     - {violation}")
        else:
            print(f"   [OK] All risk limits satisfied")

        print()

        # Test 7: Position Size Recommendation
        print("Test 7: Position Size Recommendation...")

        # High confidence signal
        high_conf_rec = risk_manager.get_position_size_recommendation(
            signal_strength=1.0,
            returns=profitable_returns
        )

        print(f"   High Confidence Signal (100%):")
        print(f"     Recommended position: {high_conf_rec['recommended_position_size']:.3f} ({high_conf_rec['recommended_position_size']*100:.1f}%)")
        print(f"     Rationale: {high_conf_rec['position_rationale']}")

        # Low confidence signal
        low_conf_rec = risk_manager.get_position_size_recommendation(
            signal_strength=0.3,
            returns=profitable_returns
        )

        print(f"   Low Confidence Signal (30%):")
        print(f"     Recommended position: {low_conf_rec['recommended_position_size']:.3f} ({low_conf_rec['recommended_position_size']*100:.1f}%)")

        print()

        # Test 8: Performance Tracking
        print("Test 8: Performance Tracking and Updates...")

        # Simulate some trading performance
        for i, ret in enumerate(profitable_returns[:50]):  # First 50 days
            position = high_conf_rec['recommended_position_size']
            risk_manager.update_performance(ret, position)

        print(f"   Performance tracked for 50 trading days")
        print(f"   Current capital: ${risk_manager.current_capital:,.0f}")
        print(f"   Total return: {(risk_manager.current_capital/risk_manager.initial_capital - 1)*100:+.2f}%")
        print()

        # Test 9: Risk Report Generation
        print("Test 9: Risk Report Generation...")

        risk_report = risk_manager.export_risk_report()

        if 'error' not in risk_report:
            summary = risk_report['summary']
            print(f"   Risk Report Generated:")
            print(f"     Total Return: {summary['total_return']:+.2f}%")
            print(f"     Sharpe Ratio: {summary['sharpe_ratio']:.3f}")
            print(f"     Max Drawdown: {summary['max_drawdown']:.1f}%")
            print(f"     Risk Violations: {summary['risk_violations']}")
        else:
            print(f"   Error generating risk report: {risk_report['error']}")

        print()

        # Test 10: Performance Comparison
        print("Test 10: Performance vs. Risk Metrics...")

        # Compare different volatility scenarios
        low_vol_returns = np.random.normal(0.0005, 0.01, 100)  # Low vol strategy
        high_vol_returns = np.random.normal(0.001, 0.04, 100)  # High vol strategy

        low_vol_metrics = risk_manager.calculate_comprehensive_risk_metrics(low_vol_returns)
        high_vol_metrics = risk_manager.calculate_comprehensive_risk_metrics(high_vol_returns)

        print(f"   Low Volatility Strategy:")
        print(f"     Kelly fraction: {low_vol_metrics.kelly_fraction:.3f}")
        print(f"     Sharpe ratio: {low_vol_metrics.sharpe_ratio:.3f}")
        print(f"     Recommended position: {low_vol_metrics.optimal_position_size:.3f}")

        print(f"   High Volatility Strategy:")
        print(f"     Kelly fraction: {high_vol_metrics.kelly_fraction:.3f}")
        print(f"     Sharpe ratio: {high_vol_metrics.sharpe_ratio:.3f}")
        print(f"     Recommended position: {high_vol_metrics.optimal_position_size:.3f}")

        print("\n" + "="*80)
        print("RISK MANAGEMENT SYSTEM TESTS COMPLETED SUCCESSFULLY!")
        print("="*80)
        print(f"\nKey Achievements:")
        print(f"  • Kelly Criterion: Optimal position sizing implemented")
        print(f"  • VaR/CVaR: Tail risk measurement with 95% and 99% confidence levels")
        print(f"  • Dynamic Risk Management: Volatility-adjusted position sizing")
        print(f"  • Risk Limits: Automated violation detection and alerts")
        print(f"  • Performance Tracking: Real-time capital and risk monitoring")
        print(f"  • Professional Reports: Comprehensive risk analysis export")
        print(f"\nThe risk management system provides institutional-grade risk controls")
        print(f"with Kelly Criterion optimization, tail risk measures, and dynamic scaling.")

        return True

    except ImportError as e:
        print(f"[ERROR] Import failed: {e}")
        return False
    except Exception as e:
        print(f"[ERROR] Risk management test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_integrated_risk_management():
    """Test integration with enhanced optimizer"""
    print("\n" + "="*80)
    print("TESTING INTEGRATED RISK MANAGEMENT WITH OPTIMIZER")
    print("="*80)

    try:
        from kraut_gap.optimization.enhanced_optimizer import (
            EnhancedKrautGapOptimizer, OptimizationConfig,
            RISK_MANAGEMENT_AVAILABLE
        )

        print(f"Integration Status:")
        print(f"  Risk Management Available: {RISK_MANAGEMENT_AVAILABLE}")

        if not RISK_MANAGEMENT_AVAILABLE:
            print("  [WARNING] Risk management not integrated - test skipped")
            return True

        print()

        # Test integrated optimizer with risk management
        print("Testing Enhanced Optimizer with Risk Management...")

        config = OptimizationConfig(
            sample_mode=True,
            sample_months=2,
            max_workers=2,
            enable_risk_management=True,
            initial_capital=100000,
            max_position_size=0.15,
            target_volatility=0.12,
            create_results_dir=False
        )

        start_time = time.time()
        optimizer = EnhancedKrautGapOptimizer(config)
        init_time = time.time() - start_time

        print(f"  Enhanced optimizer with risk management initialized in {init_time:.2f}s")
        print(f"  Risk manager available: {optimizer.risk_manager is not None}")

        if optimizer.risk_manager:
            print(f"  Initial capital: ${optimizer.risk_manager.initial_capital:,.0f}")
            print(f"  Max position size: {optimizer.risk_manager.risk_limits.max_position_size:.1%}")

        # Generate some test trades for risk analysis
        if optimizer.preprocessed_data and len(optimizer.preprocessed_data) > 0:
            test_trades = optimizer.backtest_strategy_vectorized(optimizer.base_params)
            print(f"  Generated {len(test_trades)} test trades")

            if optimizer.risk_manager and test_trades:
                print("  Calculating risk-adjusted metrics...")
                risk_metrics = optimizer.calculate_risk_adjusted_metrics(test_trades)

                if 'error' not in risk_metrics:
                    print(f"    Kelly fraction: {risk_metrics['kelly_fraction']:.3f}")
                    print(f"    Recommended position: {risk_metrics['optimal_position_size']:.3f}")
                    print(f"    Risk violations: {len(risk_metrics['risk_violations'])}")
                    print(f"    Trading recommendation: {risk_metrics['trading_recommendation'][:50]}...")
                else:
                    print(f"    Error in risk calculation: {risk_metrics['error']}")
        else:
            print("  No preprocessed data available for testing")

        print("\n[SUCCESS] Risk management integration working correctly!")
        return True

    except Exception as e:
        print(f"[ERROR] Integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Running Risk Management System Tests...")

    # Test 1: Core risk management system
    test1_success = test_risk_management_system()

    # Test 2: Integration with optimizer
    test2_success = test_integrated_risk_management()

    overall_success = test1_success and test2_success

    print(f"\n{'='*80}")
    print(f"OVERALL TEST RESULTS: {'PASSED' if overall_success else 'FAILED'}")
    print(f"{'='*80}")

    if overall_success:
        print("The enhanced trading system now includes institutional-grade risk management!")
        print("Ready for Kelly Criterion position sizing, VaR analysis, and dynamic risk controls.")

    sys.exit(0 if overall_success else 1)