#!/usr/bin/env python3
"""
Walk-Forward Analysis Comprehensive Reporter

This module generates comprehensive reports that integrate:
- Walk-forward analysis results
- Time-based cross-validation results
- Parameter stability analysis
- Monte Carlo robustness validation

Outputs:
- Executive summary (markdown)
- Detailed HTML report with charts
- CSV exports for further analysis
- JSON data for programmatic access
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
import json
from dataclasses import asdict


class WalkForwardReporter:
    """
    Comprehensive reporter for walk-forward optimization results

    Integrates multiple validation components into a unified report
    """

    def __init__(self, output_dir: Path = None):
        """Initialize reporter"""
        if output_dir is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_dir = Path(f"comprehensive_report_{timestamp}")

        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )

        logging.info(f"Reporter initialized: {self.output_dir}")

    def generate_comprehensive_report(
        self,
        walk_forward_results: Any = None,
        cv_results: Any = None,
        stability_results: Any = None,
        monte_carlo_results: Any = None
    ) -> None:
        """
        Generate comprehensive report from all validation components

        Args:
            walk_forward_results: WalkForwardResults object
            cv_results: TimeBasedCVResults object
            stability_results: StabilityAnalysisResults object
            monte_carlo_results: MonteCarloResults object
        """
        logging.info("="*80)
        logging.info("GENERATING COMPREHENSIVE VALIDATION REPORT")
        logging.info("="*80)

        # Generate executive summary
        self._generate_executive_summary(
            walk_forward_results, cv_results, stability_results, monte_carlo_results
        )

        # Generate detailed sections
        if walk_forward_results:
            self._generate_walk_forward_section(walk_forward_results)

        if cv_results:
            self._generate_cv_section(cv_results)

        if stability_results:
            self._generate_stability_section(stability_results)

        if monte_carlo_results:
            self._generate_monte_carlo_section(monte_carlo_results)

        # Generate integrated analysis
        self._generate_integrated_analysis(
            walk_forward_results, cv_results, stability_results, monte_carlo_results
        )

        # Generate final recommendation
        self._generate_final_recommendation(
            walk_forward_results, cv_results, stability_results, monte_carlo_results
        )

        logging.info(f"\nComprehensive report saved to: {self.output_dir}")
        logging.info("="*80)

    def _generate_executive_summary(
        self,
        wf_results: Any,
        cv_results: Any,
        stab_results: Any,
        mc_results: Any
    ) -> None:
        """Generate executive summary markdown"""
        logging.info("Generating executive summary...")

        summary = []
        summary.append("# Kraut Gap Strategy - Validation Report")
        summary.append(f"\n**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        summary.append("---\n")
        summary.append("## Executive Summary\n")

        # Walk-Forward Results
        if wf_results:
            summary.append("### Walk-Forward Analysis\n")
            summary.append(f"- **Windows Analyzed:** {len(wf_results.windows)}")
            summary.append(f"- **Avg Out-of-Sample Sharpe:** {wf_results.avg_out_of_sample_sharpe:.3f}")
            summary.append(f"- **Performance Degradation:** {wf_results.performance_degradation:+.1f}%")
            summary.append(f"- **Profitable OOS:** {'YES' if wf_results.is_profitable_oos else 'NO'}")
            summary.append(f"- **Parameters Stable:** {'YES' if wf_results.is_parameters_stable else 'NO'}")
            summary.append("")

        # Cross-Validation Results
        if cv_results:
            summary.append("### Time-Based Cross-Validation\n")
            summary.append(f"- **CV Splits:** {len(cv_results.splits)}")
            summary.append(f"- **Avg Test Sharpe:** {cv_results.avg_test_sharpe:.3f}")
            summary.append(f"- **Std Test Sharpe:** {cv_results.std_test_sharpe:.3f}")
            summary.append(f"- **Profitable Splits:** {cv_results.n_profitable_splits}/{len(cv_results.splits)}")
            summary.append(f"- **Consistent Performance:** {'YES' if cv_results.is_consistent_performance else 'NO'}")
            summary.append("")

        # Stability Analysis
        if stab_results:
            summary.append("### Parameter Stability\n")
            summary.append(f"- **Overall Stability Score:** {stab_results.overall_stability_score:.1f}/100")
            summary.append(f"- **Stable Parameters:** {len(stab_results.stable_parameters)}/{len(stab_results.parameter_metrics)}")
            summary.append(f"- **Drift Detected:** {'YES' if stab_results.drift_detected else 'NO'}")
            summary.append("")

        # Monte Carlo Validation
        if mc_results:
            summary.append("### Monte Carlo Robustness\n")
            summary.append(f"- **Robustness Score:** {mc_results.overall_robustness_score:.1f}/100")
            summary.append(f"- **Permutation Test:** {'PASS' if mc_results.permutation_results.is_significant else 'FAIL'}")
            summary.append(f"- **Perturbation Test:** {'PASS' if mc_results.perturbation_results.robust_degradation else 'FAIL'}")
            summary.append(f"- **Bootstrap P(Profitable):** {mc_results.bootstrap_results.probability_profitable:.1%}")
            summary.append("")

        summary.append("---\n")

        # Write to file
        with open(self.output_dir / "EXECUTIVE_SUMMARY.md", 'w') as f:
            f.write('\n'.join(summary))

        logging.info("  Generated: EXECUTIVE_SUMMARY.md")

    def _generate_walk_forward_section(self, results: Any) -> None:
        """Generate detailed walk-forward analysis section"""
        logging.info("Generating walk-forward section...")

        # Window-by-window results
        window_data = []
        for window in results.windows:
            window_data.append({
                'Window': window.window_id,
                'Train Start': window.train_start,
                'Train End': window.train_end,
                'Test Start': window.test_start,
                'Test End': window.test_end,
                'Train Sharpe': window.train_metrics['sharpe_ratio'] if window.train_metrics else 0,
                'Test Sharpe': window.test_metrics['sharpe_ratio'] if window.test_metrics else 0,
                'Train Trades': len(window.train_trades) if window.train_trades else 0,
                'Test Trades': len(window.test_trades) if window.test_trades else 0
            })

        df_windows = pd.DataFrame(window_data)
        df_windows.to_csv(self.output_dir / 'walk_forward_windows.csv', index=False)

        # Parameter evolution
        results.parameter_evolution.to_csv(self.output_dir / 'walk_forward_parameters.csv', index=False)

        logging.info("  Generated: walk_forward_windows.csv")
        logging.info("  Generated: walk_forward_parameters.csv")

    def _generate_cv_section(self, results: Any) -> None:
        """Generate cross-validation section"""
        logging.info("Generating cross-validation section...")

        # Split-by-split results
        split_data = []
        for split in results.splits:
            split_data.append({
                'Split': split.split_id,
                'Train Start': split.train_start,
                'Train End': split.train_end,
                'Test Start': split.test_start,
                'Test End': split.test_end,
                'Train Sharpe': split.train_metrics['sharpe_ratio'] if split.train_metrics else 0,
                'Test Sharpe': split.test_metrics['sharpe_ratio'] if split.test_metrics else 0,
                'Train Trades': len(split.train_trades) if split.train_trades else 0,
                'Test Trades': len(split.test_trades) if split.test_trades else 0
            })

        df_splits = pd.DataFrame(split_data)
        df_splits.to_csv(self.output_dir / 'cv_splits.csv', index=False)

        # Parameter ranges
        results.parameter_ranges.to_csv(self.output_dir / 'cv_parameter_ranges.csv', index=False)

        logging.info("  Generated: cv_splits.csv")
        logging.info("  Generated: cv_parameter_ranges.csv")

    def _generate_stability_section(self, results: Any) -> None:
        """Generate stability analysis section"""
        logging.info("Generating stability section...")

        # Parameter metrics
        metrics_data = []
        for name, metrics in results.parameter_metrics.items():
            metrics_data.append({
                'Parameter': name,
                'Mean': metrics.mean,
                'Std': metrics.std,
                'CV': metrics.cv,
                'Min': metrics.min_value,
                'Max': metrics.max_value,
                'Range %': metrics.range_pct,
                'Trend Slope': metrics.trend_slope,
                'Grade': metrics.stability_grade,
                'Stable': metrics.is_stable
            })

        df_metrics = pd.DataFrame(metrics_data)
        df_metrics.to_csv(self.output_dir / 'stability_metrics.csv', index=False)

        # Correlation matrix
        results.correlation_matrix.to_csv(self.output_dir / 'parameter_correlations.csv')

        logging.info("  Generated: stability_metrics.csv")
        logging.info("  Generated: parameter_correlations.csv")

    def _generate_monte_carlo_section(self, results: Any) -> None:
        """Generate Monte Carlo validation section"""
        logging.info("Generating Monte Carlo section...")

        # Summary statistics
        mc_summary = {
            'Test': ['Permutation', 'Perturbation', 'Bootstrap'],
            'Original/Baseline': [
                results.permutation_results.original_sharpe,
                results.perturbation_results.baseline_sharpe,
                results.bootstrap_results.original_sharpe
            ],
            'Mean Result': [
                results.permutation_results.mean_permuted_sharpe,
                results.perturbation_results.mean_perturbed_sharpe,
                results.bootstrap_results.mean_bootstrap_sharpe
            ],
            'Std Dev': [
                results.permutation_results.std_permuted_sharpe,
                results.perturbation_results.std_perturbed_sharpe,
                results.bootstrap_results.std_bootstrap_sharpe
            ],
            'Pass/Fail': [
                'PASS' if results.permutation_results.is_significant else 'FAIL',
                'PASS' if results.perturbation_results.robust_degradation else 'FAIL',
                f"P={results.bootstrap_results.probability_profitable:.1%}"
            ]
        }

        df_mc = pd.DataFrame(mc_summary)
        df_mc.to_csv(self.output_dir / 'monte_carlo_summary.csv', index=False)

        logging.info("  Generated: monte_carlo_summary.csv")

    def _generate_integrated_analysis(
        self,
        wf_results: Any,
        cv_results: Any,
        stab_results: Any,
        mc_results: Any
    ) -> None:
        """Generate integrated analysis combining all components"""
        logging.info("Generating integrated analysis...")

        analysis = []
        analysis.append("# Integrated Analysis\n")

        # Cross-validation consistency
        if wf_results and cv_results:
            analysis.append("## Out-of-Sample Performance Consistency\n")
            analysis.append(f"- Walk-Forward Avg OOS Sharpe: {wf_results.avg_out_of_sample_sharpe:.3f}")
            analysis.append(f"- Cross-Validation Avg Test Sharpe: {cv_results.avg_test_sharpe:.3f}")

            consistency = abs(wf_results.avg_out_of_sample_sharpe - cv_results.avg_test_sharpe)
            if consistency < 0.2:
                analysis.append(f"- **Consistency:** EXCELLENT (difference: {consistency:.3f})")
            elif consistency < 0.5:
                analysis.append(f"- **Consistency:** GOOD (difference: {consistency:.3f})")
            else:
                analysis.append(f"- **Consistency:** POOR (difference: {consistency:.3f})")
            analysis.append("")

        # Parameter stability across methods
        if wf_results and stab_results:
            analysis.append("## Parameter Stability Assessment\n")
            analysis.append(f"- Walk-Forward Stability: {'YES' if wf_results.is_parameters_stable else 'NO'}")
            analysis.append(f"- Stability Score: {stab_results.overall_stability_score:.1f}/100")

            if stab_results.drift_detected:
                analysis.append(f"- **Warning:** Parameter drift detected in: {', '.join(stab_results.drift_parameters)}")
            analysis.append("")

        # Robustness confirmation
        if mc_results:
            analysis.append("## Robustness Confirmation\n")
            analysis.append(f"- Overall Robustness: {mc_results.overall_robustness_score:.1f}/100")
            analysis.append(f"- Permutation Rank: {mc_results.permutation_results.percentile_rank:.1f}%")
            analysis.append(f"- Sensitivity Score: {mc_results.perturbation_results.sensitivity_score:.3f}")
            analysis.append(f"- Bootstrap Confidence: {mc_results.bootstrap_results.probability_profitable:.1%}")
            analysis.append("")

        # Write to file
        with open(self.output_dir / "INTEGRATED_ANALYSIS.md", 'w') as f:
            f.write('\n'.join(analysis))

        logging.info("  Generated: INTEGRATED_ANALYSIS.md")

    def _generate_final_recommendation(
        self,
        wf_results: Any,
        cv_results: Any,
        stab_results: Any,
        mc_results: Any
    ) -> None:
        """Generate final overall recommendation"""
        logging.info("Generating final recommendation...")

        recommendation = []
        recommendation.append("# Final Recommendation\n")

        # Calculate overall score
        scores = []
        weights = []

        if wf_results:
            wf_score = 100 if wf_results.is_profitable_oos and wf_results.is_parameters_stable else 50
            scores.append(wf_score)
            weights.append(0.35)

        if cv_results:
            cv_score = (cv_results.n_profitable_splits / len(cv_results.splits)) * 100
            scores.append(cv_score)
            weights.append(0.25)

        if stab_results:
            scores.append(stab_results.overall_stability_score)
            weights.append(0.20)

        if mc_results:
            scores.append(mc_results.overall_robustness_score)
            weights.append(0.20)

        # Normalize weights
        total_weight = sum(weights)
        weights = [w / total_weight for w in weights]

        overall_score = sum(s * w for s, w in zip(scores, weights))

        recommendation.append(f"## Overall Validation Score: {overall_score:.1f}/100\n")

        # Generate verdict
        if overall_score >= 80:
            verdict = "RECOMMENDED FOR LIVE TRADING"
            explanation = ("The strategy has passed rigorous validation across multiple dimensions. "
                          "Out-of-sample performance is consistent, parameters are stable, and robustness "
                          "tests confirm genuine edge rather than luck or overfitting.")
        elif overall_score >= 65:
            verdict = "CONDITIONALLY RECOMMENDED"
            explanation = ("The strategy shows promise but has some concerns. Consider additional validation "
                          "or parameter refinement before live trading. Start with reduced position sizing.")
        elif overall_score >= 50:
            verdict = "NOT RECOMMENDED - FURTHER DEVELOPMENT NEEDED"
            explanation = ("The strategy has significant validation concerns. Performance may be unstable "
                          "or parameters may be overfit. Recommend further development and testing.")
        else:
            verdict = "NOT RECOMMENDED - SUBSTANTIAL ISSUES"
            explanation = ("The strategy fails multiple validation tests. Do not trade this strategy live. "
                          "Consider fundamental redesign or alternative approaches.")

        recommendation.append(f"## Verdict: {verdict}\n")
        recommendation.append(f"{explanation}\n")

        # Specific recommendations
        recommendation.append("## Specific Findings:\n")

        if wf_results:
            recommendation.append(f"- Walk-Forward: {wf_results.recommendation}")

        if cv_results:
            recommendation.append(f"- Cross-Validation: {cv_results.recommendation}")

        if stab_results:
            recommendation.append(f"- Stability: {stab_results.recommendation}")

        if mc_results:
            recommendation.append(f"- Monte Carlo: {mc_results.recommendation}")

        recommendation.append("")

        # Next steps
        recommendation.append("## Recommended Next Steps:\n")

        if overall_score >= 80:
            recommendation.append("1. Begin paper trading with recommended parameters")
            recommendation.append("2. Monitor live performance for 2-4 weeks")
            recommendation.append("3. Compare live results to validation expectations")
            recommendation.append("4. Gradually increase position sizing if performance confirms")
        elif overall_score >= 65:
            recommendation.append("1. Address identified concerns (see specific findings)")
            recommendation.append("2. Run additional validation on recent data")
            recommendation.append("3. Consider paper trading with conservative position sizing")
            recommendation.append("4. Monitor closely for performance degradation")
        else:
            recommendation.append("1. Review strategy logic for fundamental issues")
            recommendation.append("2. Consider alternative entry/exit criteria")
            recommendation.append("3. Test on different market regimes")
            recommendation.append("4. Re-validate after making improvements")

        recommendation.append("")

        # Write to file
        with open(self.output_dir / "FINAL_RECOMMENDATION.md", 'w') as f:
            f.write('\n'.join(recommendation))

        logging.info("  Generated: FINAL_RECOMMENDATION.md")

        # Also save as JSON
        summary_json = {
            'timestamp': datetime.now().isoformat(),
            'overall_score': overall_score,
            'verdict': verdict,
            'explanation': explanation,
            'component_scores': {
                'walk_forward': scores[0] if wf_results else None,
                'cross_validation': scores[1] if cv_results else None,
                'stability': scores[2] if stab_results else None,
                'monte_carlo': scores[3] if mc_results else None
            }
        }

        with open(self.output_dir / 'validation_summary.json', 'w') as f:
            json.dump(summary_json, f, indent=2)

        logging.info("  Generated: validation_summary.json")

    def print_summary(self) -> None:
        """Print summary of generated files"""
        print("\n" + "="*80)
        print("COMPREHENSIVE REPORT GENERATED")
        print("="*80)
        print(f"\nOutput Directory: {self.output_dir}")
        print("\nGenerated Files:")

        files = sorted(self.output_dir.glob('*'))
        for file in files:
            print(f"  - {file.name}")

        print("\nKey Files:")
        print("  - EXECUTIVE_SUMMARY.md - High-level overview")
        print("  - FINAL_RECOMMENDATION.md - Trading recommendation")
        print("  - INTEGRATED_ANALYSIS.md - Combined analysis")
        print("  - validation_summary.json - Machine-readable summary")
        print()
        print("="*80)


if __name__ == "__main__":
    """Standalone execution for testing"""
    print("Walk-Forward Comprehensive Reporter")
    print()
    print("This module generates integrated reports from all validation components:")
    print("  - Walk-forward analysis")
    print("  - Time-based cross-validation")
    print("  - Parameter stability analysis")
    print("  - Monte Carlo robustness validation")
    print()
    print("Usage:")
    print("  reporter = WalkForwardReporter()")
    print("  reporter.generate_comprehensive_report(")
    print("      walk_forward_results=wf_results,")
    print("      cv_results=cv_results,")
    print("      stability_results=stab_results,")
    print("      monte_carlo_results=mc_results")
    print("  )")
    print()
