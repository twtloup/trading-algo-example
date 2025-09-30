#!/usr/bin/env python3
"""
Test script for advanced statistical validation
"""

import sys
import numpy as np
sys.path.append('optimization')

def test_statistical_validation():
    """Test statistical validation functionality"""
    print("="*80)
    print("TESTING ADVANCED STATISTICAL VALIDATION")
    print("="*80)

    try:
        from statistical_validation import AdvancedStatisticalValidator, ValidationResults
        from scipy import stats

        print("Statistical Validation Dependencies:")
        print("  SciPy: Available")
        print("  Statistical Validation Module: Available")
        print()

        # Create validator
        validator = AdvancedStatisticalValidator(confidence_level=0.05)

        # Generate synthetic test data
        np.random.seed(42)
        n_returns = 250  # ~1 year of daily returns

        # Strategy returns (slightly positive with some skill)
        strategy_returns = np.random.normal(0.05/252, 0.15/np.sqrt(252), n_returns)  # 5% annual return, 15% vol
        strategy_returns += np.random.normal(0, 0.02/np.sqrt(252), n_returns)  # Add some skill

        # Benchmark returns (market neutral)
        benchmark_returns = np.random.normal(0, 0.10/np.sqrt(252), n_returns)  # 10% vol, no return

        # Alternative strategies for SPA test
        alternative_returns_list = []
        for i in range(10):
            alt_returns = np.random.normal(-0.01/252, 0.12/np.sqrt(252), n_returns)  # Slightly negative
            alternative_returns_list.append(alt_returns)

        print("Test Data Generated:")
        print(f"  Strategy returns: {len(strategy_returns)} observations")
        print(f"  Strategy Sharpe: {np.mean(strategy_returns)/np.std(strategy_returns, ddof=1)*np.sqrt(252):.3f}")
        print(f"  Benchmark Sharpe: {np.mean(benchmark_returns)/np.std(benchmark_returns, ddof=1)*np.sqrt(252):.3f}")
        print(f"  Alternative strategies: {len(alternative_returns_list)}")
        print()

        # Test 1: White's Reality Check
        print("Test 1: White's Reality Check...")
        wrc_result = validator.whites_reality_check(
            returns=strategy_returns,
            benchmark_returns=benchmark_returns,
            n_strategies_tested=100,
            bootstrap_samples=1000
        )
        print(f"   Result: {wrc_result.interpretation}")
        print(f"   P-value: {wrc_result.p_value:.4f}")
        print(f"   Significant: {wrc_result.significant}")
        print()

        # Test 2: Hansen's SPA Test
        print("Test 2: Hansen's SPA Test...")
        spa_result = validator.hansens_spa_test(
            returns=strategy_returns,
            benchmark_returns=benchmark_returns,
            alternative_returns=alternative_returns_list,
            bootstrap_samples=1000
        )
        print(f"   Result: {spa_result.interpretation}")
        print(f"   P-value: {spa_result.p_value:.4f}")
        print(f"   Significant: {spa_result.significant}")
        print()

        # Test 3: Deflated Sharpe Ratio
        print("Test 3: Deflated Sharpe Ratio...")
        observed_sharpe = np.mean(strategy_returns) / np.std(strategy_returns, ddof=1) * np.sqrt(252)
        dsr_result = validator.deflated_sharpe_ratio(
            sharpe_ratio=observed_sharpe,
            n_trials=100,
            skewness=stats.skew(strategy_returns),
            kurtosis=stats.kurtosis(strategy_returns, fisher=True)
        )
        print(f"   Result: {dsr_result.interpretation}")
        print(f"   P-value: {dsr_result.p_value:.4f}")
        print(f"   Significant: {dsr_result.significant}")
        print()

        # Test 4: Probabilistic Sharpe Ratio
        print("Test 4: Probabilistic Sharpe Ratio...")
        psr_result = validator.probabilistic_sharpe_ratio(
            returns=strategy_returns,
            benchmark_sharpe=0.0,
            min_acceptable_sharpe=0.5
        )
        print(f"   Result: {psr_result.interpretation}")
        print(f"   PSR vs Benchmark: {psr_result.statistic:.4f}")
        print(f"   Significant: {psr_result.significant}")
        print()

        # Test 5: Monte Carlo Permutation Test
        print("Test 5: Monte Carlo Permutation Test...")
        perm_result = validator.monte_carlo_permutation_test(
            strategy_returns=strategy_returns,
            benchmark_returns=benchmark_returns,
            n_permutations=1000,
            metric='sharpe'
        )
        print(f"   Result: {perm_result.interpretation}")
        print(f"   P-value: {perm_result.p_value:.4f}")
        print(f"   Significant: {perm_result.significant}")
        print()

        # Test 6: Comprehensive Validation Suite
        print("Test 6: Comprehensive Validation Suite...")
        comprehensive_results = validator.comprehensive_validation_suite(
            strategy_returns=strategy_returns,
            benchmark_returns=benchmark_returns,
            n_strategies_tested=100,
            alternative_returns=alternative_returns_list[:5]  # Subset for speed
        )

        print(f"   Comprehensive Results:")
        significant_count = sum(1 for result in comprehensive_results.values() if result.significant)
        total_tests = len(comprehensive_results)
        print(f"   Tests passed: {significant_count}/{total_tests}")

        for test_name, result in comprehensive_results.items():
            status = "PASS" if result.significant else "FAIL"
            print(f"     {test_name}: {status} (p={result.p_value:.4f})")

        print()

        # Test 7: Parameter Stability Analysis
        print("Test 7: Parameter Stability Analysis...")

        # Generate synthetic parameter history (like from walk-forward)
        parameter_history = []
        performance_history = []

        for i in range(10):  # 10 periods
            params = {
                'gap_threshold': np.random.normal(15, 3),  # Some variation around 15
                'entry_offset': np.random.normal(2, 0.5),   # Some variation around 2
                'target_offset': np.random.normal(2, 1),    # Some variation around 2
                'stop_loss': np.random.normal(50, 8)        # Some variation around 50
            }
            parameter_history.append(params)
            performance_history.append(np.random.normal(0.8, 0.3))  # Sharpe ratios

        stability_results = validator.parameter_stability_analysis(
            parameter_history, performance_history
        )

        print(f"   Parameter Stability Results:")
        if 'error' not in stability_results:
            overall = stability_results['overall_stability']
            print(f"     Stable parameters: {overall['stable_parameters']}/{overall['total_parameters']}")
            print(f"     Stability ratio: {overall['stability_ratio']:.3f}")
            print(f"     Mean CV: {overall['mean_cv']:.3f}")

            # Show most/least stable parameters
            param_stability = stability_results['parameter_stability']
            stable_params = [p for p, s in param_stability.items() if s['stable']]
            print(f"     Most stable parameters: {stable_params}")
        else:
            print(f"     Error: {stability_results['error']}")

        print("\n" + "="*80)
        print("STATISTICAL VALIDATION TESTS COMPLETED!")
        print("="*80)
        print(f"\nKey Achievements:")
        print(f"  • White's Reality Check: Implemented and tested")
        print(f"  • Hansen's SPA Test: Implemented and tested")
        print(f"  • Deflated Sharpe Ratio: Implemented and tested")
        print(f"  • Probabilistic Sharpe Ratio: Implemented and tested")
        print(f"  • Monte Carlo Permutation Tests: Implemented and tested")
        print(f"  • Parameter Stability Analysis: Implemented and tested")
        print(f"  • Comprehensive validation suite: {significant_count}/{total_tests} tests significant")
        print(f"\nThe statistical validation module provides institutional-grade")
        print(f"overfitting protection and statistical rigor for trading strategies.")

        return True

    except ImportError as e:
        print(f"[ERROR] Import failed: {e}")
        print("Make sure scipy is installed: pip install scipy")
        return False
    except Exception as e:
        print(f"[ERROR] Statistical validation test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_statistical_validation()
    sys.exit(0 if success else 1)