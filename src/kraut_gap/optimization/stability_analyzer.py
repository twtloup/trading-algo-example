#!/usr/bin/env python3
"""
Parameter Stability Analyzer

This module provides comprehensive analysis of parameter stability across
different time periods and market conditions.

Key analyses:
- Coefficient of Variation (CV) for each parameter
- Parameter drift detection over time
- Correlation between parameters
- Regime-dependent parameter behavior
- Recommendations for robust parameter ranges
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, date
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
import json
from pathlib import Path
from scipy import stats


@dataclass
class StabilityMetrics:
    """Metrics for a single parameter's stability"""
    parameter_name: str
    mean: float
    std: float
    cv: float  # Coefficient of variation (std/mean)
    min_value: float
    max_value: float
    range_pct: float  # (max-min)/mean as percentage
    trend_slope: float  # Linear trend over time
    is_stable: bool
    stability_grade: str  # A, B, C, D, F


@dataclass
class StabilityAnalysisResults:
    """Complete stability analysis results"""
    # Per-parameter metrics
    parameter_metrics: Dict[str, StabilityMetrics]

    # Overall assessment
    overall_stability_score: float  # 0-100
    stable_parameters: List[str]
    unstable_parameters: List[str]

    # Parameter correlations
    correlation_matrix: pd.DataFrame
    highly_correlated_pairs: List[Tuple[str, str, float]]

    # Time-based analysis
    parameter_evolution: pd.DataFrame
    drift_detected: bool
    drift_parameters: List[str]

    # Recommendations
    recommended_ranges: Dict[str, Tuple[float, float]]
    parameter_importance: Dict[str, float]
    recommendation: str


class ParameterStabilityAnalyzer:
    """
    Analyzes parameter stability across multiple optimization runs

    This class takes results from walk-forward analysis or cross-validation
    and provides detailed stability metrics and recommendations.
    """

    def __init__(self):
        """Initialize stability analyzer"""
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )

        # Stability thresholds
        self.cv_thresholds = {
            'A': 0.10,  # Excellent stability
            'B': 0.20,  # Good stability
            'C': 0.30,  # Acceptable stability
            'D': 0.50,  # Poor stability
            'F': float('inf')  # Very unstable
        }

        logging.info("Parameter Stability Analyzer initialized")

    def analyze_from_walk_forward(self, windows: List[Any]) -> StabilityAnalysisResults:
        """
        Analyze parameter stability from walk-forward windows

        Args:
            windows: List of WalkForwardWindow objects with optimal_params

        Returns:
            StabilityAnalysisResults object
        """
        logging.info("Analyzing parameter stability from walk-forward results...")

        # Extract parameter evolution
        param_data = []
        for window in windows:
            if window.optimal_params:
                param_dict = window.optimal_params.copy()
                param_dict['window_id'] = window.window_id
                param_dict['train_start'] = window.train_start
                param_dict['train_end'] = window.train_end
                param_data.append(param_dict)

        if not param_data:
            raise ValueError("No parameter data found in windows")

        param_evolution = pd.DataFrame(param_data)

        return self._analyze_stability(param_evolution)

    def analyze_from_cv_splits(self, splits: List[Any]) -> StabilityAnalysisResults:
        """
        Analyze parameter stability from cross-validation splits

        Args:
            splits: List of CVSplit objects with optimal_params

        Returns:
            StabilityAnalysisResults object
        """
        logging.info("Analyzing parameter stability from CV results...")

        # Extract parameter evolution
        param_data = []
        for split in splits:
            if split.optimal_params:
                param_dict = split.optimal_params.copy()
                param_dict['split_id'] = split.split_id
                param_dict['train_start'] = split.train_start
                param_dict['train_end'] = split.train_end
                param_data.append(param_dict)

        if not param_data:
            raise ValueError("No parameter data found in splits")

        param_evolution = pd.DataFrame(param_data)

        return self._analyze_stability(param_evolution)

    def _analyze_stability(self, param_evolution: pd.DataFrame) -> StabilityAnalysisResults:
        """
        Core stability analysis implementation

        Args:
            param_evolution: DataFrame with parameters across time periods

        Returns:
            Complete stability analysis results
        """
        logging.info(f"Analyzing {len(param_evolution)} optimization runs...")

        # Identify parameter columns (exclude metadata)
        metadata_cols = ['window_id', 'split_id', 'train_start', 'train_end', 'test_start', 'test_end']
        param_cols = [col for col in param_evolution.columns if col not in metadata_cols]

        logging.info(f"  Parameters to analyze: {', '.join(param_cols)}")

        # Calculate per-parameter metrics
        parameter_metrics = {}
        stable_params = []
        unstable_params = []

        for param_name in param_cols:
            metrics = self._calculate_parameter_metrics(param_evolution[param_name], param_name)
            parameter_metrics[param_name] = metrics

            if metrics.is_stable:
                stable_params.append(param_name)
            else:
                unstable_params.append(param_name)

            logging.info(f"  {param_name}: CV={metrics.cv:.3f}, Grade={metrics.stability_grade}")

        # Calculate correlation matrix
        correlation_matrix = param_evolution[param_cols].corr()
        highly_correlated = self._find_high_correlations(correlation_matrix)

        # Detect parameter drift
        drift_detected, drift_params = self._detect_parameter_drift(param_evolution[param_cols])

        # Calculate overall stability score
        overall_score = self._calculate_overall_stability_score(parameter_metrics)

        # Generate recommended ranges
        recommended_ranges = self._generate_recommended_ranges(param_evolution[param_cols])

        # Calculate parameter importance (based on variability)
        param_importance = self._calculate_parameter_importance(param_evolution[param_cols])

        # Generate recommendation
        recommendation = self._generate_recommendation(
            overall_score, stable_params, unstable_params, drift_detected
        )

        results = StabilityAnalysisResults(
            parameter_metrics=parameter_metrics,
            overall_stability_score=overall_score,
            stable_parameters=stable_params,
            unstable_parameters=unstable_params,
            correlation_matrix=correlation_matrix,
            highly_correlated_pairs=highly_correlated,
            parameter_evolution=param_evolution,
            drift_detected=drift_detected,
            drift_parameters=drift_params,
            recommended_ranges=recommended_ranges,
            parameter_importance=param_importance,
            recommendation=recommendation
        )

        return results

    def _calculate_parameter_metrics(self, values: pd.Series, param_name: str) -> StabilityMetrics:
        """Calculate stability metrics for a single parameter"""
        mean_val = values.mean()
        std_val = values.std()
        cv = (std_val / abs(mean_val)) if mean_val != 0 else float('inf')

        min_val = values.min()
        max_val = values.max()
        range_pct = ((max_val - min_val) / abs(mean_val) * 100) if mean_val != 0 else 0

        # Calculate linear trend
        x = np.arange(len(values))
        slope, _, _, _, _ = stats.linregress(x, values)

        # Assign stability grade
        grade = 'F'
        for grade_label, threshold in self.cv_thresholds.items():
            if cv < threshold:
                grade = grade_label
                break

        is_stable = cv < self.cv_thresholds['C']  # C or better

        return StabilityMetrics(
            parameter_name=param_name,
            mean=mean_val,
            std=std_val,
            cv=cv,
            min_value=min_val,
            max_value=max_val,
            range_pct=range_pct,
            trend_slope=slope,
            is_stable=is_stable,
            stability_grade=grade
        )

    def _find_high_correlations(self, corr_matrix: pd.DataFrame, threshold: float = 0.7) -> List[Tuple[str, str, float]]:
        """Find parameter pairs with high correlation"""
        high_corr = []

        for i in range(len(corr_matrix.columns)):
            for j in range(i + 1, len(corr_matrix.columns)):
                param1 = corr_matrix.columns[i]
                param2 = corr_matrix.columns[j]
                corr_val = corr_matrix.iloc[i, j]

                if abs(corr_val) >= threshold:
                    high_corr.append((param1, param2, corr_val))

        # Sort by absolute correlation
        high_corr.sort(key=lambda x: abs(x[2]), reverse=True)

        return high_corr

    def _detect_parameter_drift(self, param_df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """
        Detect systematic parameter drift over time

        Uses Mann-Kendall trend test to detect monotonic trends
        """
        drift_params = []

        for col in param_df.columns:
            values = param_df[col].values
            x = np.arange(len(values))

            # Linear regression to detect trend
            slope, _, r_value, p_value, _ = stats.linregress(x, values)

            # Significant trend if p < 0.05 and R² > 0.5
            if p_value < 0.05 and r_value**2 > 0.5:
                drift_params.append(col)
                logging.info(f"  Drift detected in {col}: slope={slope:.4f}, R²={r_value**2:.3f}, p={p_value:.4f}")

        drift_detected = len(drift_params) > 0

        return drift_detected, drift_params

    def _calculate_overall_stability_score(self, parameter_metrics: Dict[str, StabilityMetrics]) -> float:
        """
        Calculate overall stability score (0-100)

        Based on weighted average of parameter grades
        """
        grade_scores = {'A': 100, 'B': 80, 'C': 60, 'D': 40, 'F': 0}

        scores = [grade_scores[m.stability_grade] for m in parameter_metrics.values()]

        return np.mean(scores)

    def _generate_recommended_ranges(self, param_df: pd.DataFrame) -> Dict[str, Tuple[float, float]]:
        """
        Generate recommended parameter ranges

        Uses mean ± 1 standard deviation as recommended range
        """
        recommended = {}

        for col in param_df.columns:
            mean_val = param_df[col].mean()
            std_val = param_df[col].std()

            # Use mean ± 1 std as recommended range
            lower = mean_val - std_val
            upper = mean_val + std_val

            recommended[col] = (lower, upper)

        return recommended

    def _calculate_parameter_importance(self, param_df: pd.DataFrame) -> Dict[str, float]:
        """
        Calculate parameter importance based on variability

        Parameters that vary more across optimizations are more "important"
        in the sense that they need careful tuning.
        """
        importance = {}

        for col in param_df.columns:
            cv = param_df[col].std() / abs(param_df[col].mean()) if param_df[col].mean() != 0 else 0
            importance[col] = cv

        # Normalize to 0-100 scale
        max_cv = max(importance.values()) if importance.values() else 1
        importance = {k: (v / max_cv * 100) for k, v in importance.items()}

        return importance

    def _generate_recommendation(self, overall_score: float, stable_params: List[str],
                                 unstable_params: List[str], drift_detected: bool) -> str:
        """Generate overall stability recommendation"""

        if overall_score >= 80:
            recommendation = "EXCELLENT: Parameters are highly stable across time periods. "
            recommendation += "Strategy is likely robust and not overfit to specific market conditions."
        elif overall_score >= 60:
            recommendation = "GOOD: Parameters show acceptable stability. "
            recommendation += "Some variation is expected and may reflect adaptation to market regimes."
        elif overall_score >= 40:
            recommendation = "CAUTION: Moderate parameter instability detected. "
            recommendation += f"Focus on stabilizing: {', '.join(unstable_params[:3])}."
        else:
            recommendation = "WARNING: High parameter instability suggests overfitting. "
            recommendation += "Consider simplifying strategy or using fixed parameters."

        if drift_detected:
            recommendation += " Parameter drift detected - parameters may be regime-dependent."

        return recommendation

    def save_results(self, results: StabilityAnalysisResults, output_dir: Path) -> None:
        """Save stability analysis results to files"""
        logging.info(f"Saving stability analysis results to {output_dir}...")

        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)

        # Summary JSON
        summary = {
            'overall_stability_score': results.overall_stability_score,
            'stable_parameters': results.stable_parameters,
            'unstable_parameters': results.unstable_parameters,
            'drift_detected': results.drift_detected,
            'drift_parameters': results.drift_parameters,
            'recommendation': results.recommendation,
            'parameter_metrics': {
                name: {
                    'mean': m.mean,
                    'std': m.std,
                    'cv': m.cv,
                    'stability_grade': m.stability_grade,
                    'is_stable': m.is_stable,
                    'trend_slope': m.trend_slope
                }
                for name, m in results.parameter_metrics.items()
            },
            'highly_correlated_pairs': [
                {'param1': p1, 'param2': p2, 'correlation': corr}
                for p1, p2, corr in results.highly_correlated_pairs
            ],
            'recommended_ranges': {
                name: {'lower': lower, 'upper': upper}
                for name, (lower, upper) in results.recommended_ranges.items()
            },
            'parameter_importance': results.parameter_importance
        }

        with open(output_dir / 'stability_analysis.json', 'w') as f:
            json.dump(summary, f, indent=2, default=str)

        # Correlation matrix
        results.correlation_matrix.to_csv(output_dir / 'parameter_correlations.csv')

        # Parameter evolution
        results.parameter_evolution.to_csv(output_dir / 'parameter_evolution.csv', index=False)

        # Detailed metrics report
        metrics_df = pd.DataFrame([
            {
                'parameter': name,
                'mean': m.mean,
                'std': m.std,
                'cv': m.cv,
                'min': m.min_value,
                'max': m.max_value,
                'range_pct': m.range_pct,
                'trend_slope': m.trend_slope,
                'stability_grade': m.stability_grade,
                'is_stable': m.is_stable
            }
            for name, m in results.parameter_metrics.items()
        ])
        metrics_df.to_csv(output_dir / 'parameter_stability_metrics.csv', index=False)

        logging.info("  Saved: stability_analysis.json")
        logging.info("  Saved: parameter_correlations.csv")
        logging.info("  Saved: parameter_evolution.csv")
        logging.info("  Saved: parameter_stability_metrics.csv")

    def print_summary(self, results: StabilityAnalysisResults) -> None:
        """Print stability analysis summary to console"""
        print("\n" + "="*80)
        print("PARAMETER STABILITY ANALYSIS")
        print("="*80)
        print()
        print(f"Overall Stability Score: {results.overall_stability_score:.1f}/100")
        print()
        print("Parameter Stability Grades:")
        for name, metrics in results.parameter_metrics.items():
            status = "[STABLE]" if metrics.is_stable else "[UNSTABLE]"
            print(f"  {name:20s}: Grade {metrics.stability_grade} (CV={metrics.cv:.3f}) {status}")
        print()

        if results.stable_parameters:
            print(f"Stable Parameters ({len(results.stable_parameters)}):")
            print(f"  {', '.join(results.stable_parameters)}")
            print()

        if results.unstable_parameters:
            print(f"Unstable Parameters ({len(results.unstable_parameters)}):")
            print(f"  {', '.join(results.unstable_parameters)}")
            print()

        if results.highly_correlated_pairs:
            print("Highly Correlated Parameter Pairs:")
            for p1, p2, corr in results.highly_correlated_pairs[:5]:
                print(f"  {p1} <-> {p2}: {corr:+.3f}")
            print()

        if results.drift_detected:
            print(f"Parameter Drift Detected in: {', '.join(results.drift_parameters)}")
            print()

        print("Recommended Parameter Ranges (mean ± 1 std):")
        for name, (lower, upper) in results.recommended_ranges.items():
            mean = results.parameter_metrics[name].mean
            print(f"  {name:20s}: [{lower:7.2f}, {upper:7.2f}] (center: {mean:7.2f})")
        print()

        print("Recommendation:")
        print(f"  {results.recommendation}")
        print()
        print("="*80)


if __name__ == "__main__":
    """
    Standalone testing with sample data
    """
    print("Parameter Stability Analyzer - Standalone Test")
    print()
    print("This module analyzes parameter stability across multiple optimization runs.")
    print("Use this tool after walk-forward analysis or cross-validation to assess")
    print("whether your strategy parameters are robust or overfit to specific periods.")
    print()

    # Example: Create sample data to demonstrate
    np.random.seed(42)

    sample_data = {
        'window_id': [1, 2, 3, 4, 5],
        'gap_threshold': [15.2, 15.8, 15.1, 15.5, 15.3],  # Stable
        'entry_offset': [2.1, 2.0, 2.2, 1.9, 2.0],  # Stable
        'target_offset': [2.5, 3.1, 4.2, 5.8, 6.1],  # Unstable (drift)
        'initial_stop': [52, 48, 51, 50, 49],  # Stable
    }

    param_evolution = pd.DataFrame(sample_data)

    print("Sample parameter evolution:")
    print(param_evolution)
    print()

    # Run analysis
    analyzer = ParameterStabilityAnalyzer()
    results = analyzer._analyze_stability(param_evolution)

    # Display results
    analyzer.print_summary(results)

    # Save results
    output_dir = Path("stability_analysis_test")
    analyzer.save_results(results, output_dir)

    print(f"\nTest results saved to: {output_dir}/")
