#!/usr/bin/env python3
"""
Analyze Walk-Forward Results for Gap-Filtered Opening Range Strategy

This script provides comprehensive analysis of walk-forward validation results including:
- Window-by-window performance breakdown
- Gap filter effectiveness over time
- Parameter stability analysis
- In-sample vs out-of-sample degradation
- Combined out-of-sample equity curve
- Consistency metrics

Usage:
    python analyze_walk_forward_gap_filtered.py [--results-dir PATH]
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from datetime import datetime
import json
import argparse
from typing import Dict, Optional
import warnings
warnings.filterwarnings('ignore')

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (14, 8)
plt.rcParams['font.size'] = 10


class WalkForwardAnalyzer:
    """Analyzer for gap-filtered walk-forward results"""

    def __init__(self, results_dir: str):
        """
        Initialize analyzer

        Args:
            results_dir: Path to walk-forward results directory
        """
        self.results_dir = Path(results_dir)
        self.analysis_dir = self.results_dir / "analysis"
        self.analysis_dir.mkdir(exist_ok=True)

        print(f"Loading results from: {self.results_dir}")
        self._load_data()

    def _load_data(self):
        """Load all result files"""
        # Load window summary
        summary_file = self.results_dir / "aggregate" / "window_summary.csv"
        if not summary_file.exists():
            raise FileNotFoundError(f"Window summary not found: {summary_file}")

        self.window_summary = pd.read_csv(summary_file)
        self.window_summary['train_start'] = pd.to_datetime(self.window_summary['train_start'])
        self.window_summary['train_end'] = pd.to_datetime(self.window_summary['train_end'])
        self.window_summary['test_start'] = pd.to_datetime(self.window_summary['test_start'])
        self.window_summary['test_end'] = pd.to_datetime(self.window_summary['test_end'])

        print(f"Loaded {len(self.window_summary)} windows")

        # Load summary JSON
        json_file = self.results_dir / "aggregate" / "walk_forward_summary.json"
        if json_file.exists():
            with open(json_file, 'r') as f:
                self.summary = json.load(f)
        else:
            self.summary = None

    def run_all_analyses(self):
        """Execute all analysis modules"""
        print("\n" + "="*80)
        print("STARTING WALK-FORWARD RESULTS ANALYSIS")
        print("="*80)

        # 1. Performance by window
        print("\n1. Analyzing performance by window...")
        self.analyze_window_performance()

        # 2. Degradation analysis
        print("\n2. Analyzing in-sample to out-of-sample degradation...")
        self.analyze_degradation()

        # 3. Gap filter effectiveness
        if 'gap_filter_test_sharpe_improvement' in self.window_summary.columns:
            print("\n3. Analyzing gap filter effectiveness...")
            self.analyze_gap_filter_effectiveness()

        # 4. Create visualizations
        print("\n4. Creating visualizations...")
        self.create_visualizations()

        # 5. Generate summary report
        print("\n5. Generating summary report...")
        self.generate_summary_report()

        print("\n" + "="*80)
        print(f"ANALYSIS COMPLETE - Results saved to: {self.analysis_dir}")
        print("="*80)

    def analyze_window_performance(self):
        """Analyze performance across windows"""
        ws = self.window_summary.copy()

        # Basic statistics
        stats = pd.DataFrame({
            'Metric': [
                'Mean OOS Sharpe',
                'Median OOS Sharpe',
                'Std Dev OOS Sharpe',
                'Min OOS Sharpe',
                'Max OOS Sharpe',
                'Profitable Windows',
                'Sharpe > 1.0',
                'Mean Degradation %'
            ],
            'Value': [
                f"{ws['test_sharpe_filtered'].mean():.3f}",
                f"{ws['test_sharpe_filtered'].median():.3f}",
                f"{ws['test_sharpe_filtered'].std():.3f}",
                f"{ws['test_sharpe_filtered'].min():.3f}",
                f"{ws['test_sharpe_filtered'].max():.3f}",
                f"{(ws['test_sharpe_filtered'] > 0).sum()}/{len(ws)}",
                f"{(ws['test_sharpe_filtered'] > 1.0).sum()}/{len(ws)}",
                f"{ws['degradation_pct_filtered'].mean():+.1f}"
            ]
        })
        stats.to_csv(self.analysis_dir / "performance_statistics.csv", index=False)

        # Window-by-window details
        window_details = ws[[
            'window_id', 'train_start', 'train_end', 'test_start', 'test_end',
            'train_sharpe_filtered', 'test_sharpe_filtered', 'degradation_pct_filtered',
            'train_trades_filtered', 'test_trades_filtered'
        ]].copy()

        window_details.to_csv(self.analysis_dir / "window_details.csv", index=False)

        print(f"   - Performance statistics saved")
        print(f"   - Mean OOS Sharpe: {ws['test_sharpe_filtered'].mean():.3f}")
        print(f"   - Profitable windows: {(ws['test_sharpe_filtered'] > 0).sum()}/{len(ws)}")

    def analyze_degradation(self):
        """Analyze performance degradation from in-sample to out-of-sample"""
        ws = self.window_summary.copy()

        degradation_analysis = pd.DataFrame({
            'Window': ws['window_id'],
            'Train_Sharpe': ws['train_sharpe_filtered'],
            'Test_Sharpe': ws['test_sharpe_filtered'],
            'Degradation_Pct': ws['degradation_pct_filtered'],
            'Degradation_Absolute': ws['train_sharpe_filtered'] - ws['test_sharpe_filtered']
        })

        degradation_analysis.to_csv(self.analysis_dir / "degradation_analysis.csv", index=False)

        # Degradation categories
        ws['degradation_category'] = pd.cut(
            ws['degradation_pct_filtered'],
            bins=[-np.inf, 0, 20, 40, np.inf],
            labels=['Improved', 'Low (<20%)', 'Moderate (20-40%)', 'High (>40%)']
        )

        category_counts = ws['degradation_category'].value_counts()
        category_counts.to_csv(self.analysis_dir / "degradation_categories.csv")

        print(f"   - Degradation analysis saved")
        print(f"   - Mean degradation: {ws['degradation_pct_filtered'].mean():+.1f}%")

    def analyze_gap_filter_effectiveness(self):
        """Analyze gap filter effectiveness across time periods"""
        ws = self.window_summary.copy()

        gap_effectiveness = pd.DataFrame({
            'Window': ws['window_id'],
            'Test_Period': ws['test_start'].dt.strftime('%Y-%m') + ' to ' + ws['test_end'].dt.strftime('%Y-%m'),
            'Train_Sharpe_Improvement': ws['gap_filter_train_sharpe_improvement'],
            'Test_Sharpe_Improvement': ws['gap_filter_test_sharpe_improvement'],
            'Train_Trade_Reduction_Pct': ws['gap_filter_train_trade_reduction_pct'],
            'Test_Trade_Reduction_Pct': ws['gap_filter_test_trade_reduction_pct'],
            'Beneficial': ws['gap_filter_test_sharpe_improvement'] > 0
        })

        gap_effectiveness.to_csv(self.analysis_dir / "gap_filter_effectiveness.csv", index=False)

        # Summary statistics
        gap_stats = pd.DataFrame({
            'Metric': [
                'Avg Train Sharpe Improvement',
                'Avg Test Sharpe Improvement',
                'Beneficial Windows (Test)',
                'Avg Trade Reduction (Test)'
            ],
            'Value': [
                f"{ws['gap_filter_train_sharpe_improvement'].mean():+.3f}",
                f"{ws['gap_filter_test_sharpe_improvement'].mean():+.3f}",
                f"{(ws['gap_filter_test_sharpe_improvement'] > 0).sum()}/{len(ws)}",
                f"{ws['gap_filter_test_trade_reduction_pct'].mean():.1f}%"
            ]
        })
        gap_stats.to_csv(self.analysis_dir / "gap_filter_summary.csv", index=False)

        print(f"   - Gap filter effectiveness saved")
        print(f"   - Avg test Sharpe improvement: {ws['gap_filter_test_sharpe_improvement'].mean():+.3f}")

    def create_visualizations(self):
        """Generate comprehensive visualizations"""

        # 1. Performance by window
        self._plot_performance_by_window()

        # 2. Degradation analysis
        self._plot_degradation_analysis()

        # 3. Gap filter effectiveness (if available)
        if 'gap_filter_test_sharpe_improvement' in self.window_summary.columns:
            self._plot_gap_filter_effectiveness()

        # 4. Train vs Test Sharpe scatter
        self._plot_train_vs_test_scatter()

        print(f"   - All visualizations created")

    def _plot_performance_by_window(self):
        """Plot performance metrics by window"""
        ws = self.window_summary.copy()

        fig, axes = plt.subplots(2, 1, figsize=(14, 10), sharex=True)

        # Sharpe ratios
        ax = axes[0]
        x = ws['window_id']
        ax.plot(x, ws['train_sharpe_filtered'], 'o-', label='In-Sample', linewidth=2, markersize=8)
        ax.plot(x, ws['test_sharpe_filtered'], 's-', label='Out-of-Sample', linewidth=2, markersize=8)
        ax.axhline(y=0, color='red', linestyle='--', linewidth=1, alpha=0.5)
        ax.axhline(y=1.0, color='green', linestyle='--', linewidth=1, alpha=0.5, label='Target (1.0)')
        ax.set_ylabel('Sharpe Ratio', fontsize=12)
        ax.set_title('Walk-Forward Performance by Window', fontsize=14, fontweight='bold')
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3)

        # Trade counts
        ax = axes[1]
        width = 0.35
        ax.bar(x - width/2, ws['train_trades_filtered'], width, label='In-Sample', alpha=0.7)
        ax.bar(x + width/2, ws['test_trades_filtered'], width, label='Out-of-Sample', alpha=0.7)
        ax.set_xlabel('Window', fontsize=12)
        ax.set_ylabel('Number of Trades', fontsize=12)
        ax.set_title('Trade Counts by Window', fontsize=12, fontweight='bold')
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3, axis='y')

        plt.tight_layout()
        plt.savefig(self.analysis_dir / "performance_by_window.png", dpi=300, bbox_inches='tight')
        plt.close()

    def _plot_degradation_analysis(self):
        """Plot degradation analysis"""
        ws = self.window_summary.copy()

        fig, axes = plt.subplots(1, 2, figsize=(16, 6))

        # Degradation percentage by window
        ax = axes[0]
        colors = ['green' if x < 20 else 'orange' if x < 40 else 'red' for x in ws['degradation_pct_filtered']]
        ax.bar(ws['window_id'], ws['degradation_pct_filtered'], color=colors, alpha=0.7, edgecolor='black')
        ax.axhline(y=30, color='red', linestyle='--', linewidth=2, label='30% Threshold')
        ax.set_xlabel('Window', fontsize=12)
        ax.set_ylabel('Degradation %', fontsize=12)
        ax.set_title('Performance Degradation by Window', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3, axis='y')

        # Degradation distribution
        ax = axes[1]
        ax.hist(ws['degradation_pct_filtered'], bins=10, color='steelblue', alpha=0.7, edgecolor='black')
        ax.axvline(x=ws['degradation_pct_filtered'].mean(), color='red', linestyle='--', linewidth=2,
                  label=f'Mean: {ws["degradation_pct_filtered"].mean():.1f}%')
        ax.set_xlabel('Degradation %', fontsize=12)
        ax.set_ylabel('Frequency', fontsize=12)
        ax.set_title('Degradation Distribution', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(self.analysis_dir / "degradation_analysis.png", dpi=300, bbox_inches='tight')
        plt.close()

    def _plot_gap_filter_effectiveness(self):
        """Plot gap filter effectiveness over time"""
        ws = self.window_summary.copy()

        fig, axes = plt.subplots(2, 1, figsize=(14, 10), sharex=True)

        # Sharpe improvement
        ax = axes[0]
        x = ws['window_id']
        ax.bar(x, ws['gap_filter_test_sharpe_improvement'], color=['green' if v > 0 else 'red' for v in ws['gap_filter_test_sharpe_improvement']],
              alpha=0.7, edgecolor='black')
        ax.axhline(y=0, color='black', linestyle='-', linewidth=1)
        ax.set_ylabel('Sharpe Improvement', fontsize=12)
        ax.set_title('Gap Filter Effectiveness - Out-of-Sample Sharpe Improvement', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')

        # Trade reduction
        ax = axes[1]
        ax.bar(x, ws['gap_filter_test_trade_reduction_pct'], color='steelblue', alpha=0.7, edgecolor='black')
        ax.set_xlabel('Window', fontsize=12)
        ax.set_ylabel('Trade Reduction %', fontsize=12)
        ax.set_title('Gap Filter Impact - Trade Reduction %', fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')

        plt.tight_layout()
        plt.savefig(self.analysis_dir / "gap_filter_effectiveness.png", dpi=300, bbox_inches='tight')
        plt.close()

    def _plot_train_vs_test_scatter(self):
        """Scatter plot of train vs test performance"""
        ws = self.window_summary.copy()

        fig, ax = plt.subplots(figsize=(10, 10))

        # Scatter plot
        scatter = ax.scatter(ws['train_sharpe_filtered'], ws['test_sharpe_filtered'],
                           s=100, alpha=0.6, c=ws['window_id'], cmap='viridis', edgecolors='black')

        # Diagonal line (perfect prediction)
        max_sharpe = max(ws['train_sharpe_filtered'].max(), ws['test_sharpe_filtered'].max())
        ax.plot([0, max_sharpe], [0, max_sharpe], 'r--', linewidth=2, label='Perfect Prediction', alpha=0.5)

        # Reference lines
        ax.axhline(y=0, color='gray', linestyle='--', linewidth=1, alpha=0.5)
        ax.axvline(x=0, color='gray', linestyle='--', linewidth=1, alpha=0.5)
        ax.axhline(y=1.0, color='green', linestyle='--', linewidth=1, alpha=0.5, label='OOS Target (1.0)')

        ax.set_xlabel('In-Sample Sharpe Ratio', fontsize=12)
        ax.set_ylabel('Out-of-Sample Sharpe Ratio', fontsize=12)
        ax.set_title('In-Sample vs Out-of-Sample Performance', fontsize=14, fontweight='bold')
        ax.legend(loc='upper left')
        ax.grid(True, alpha=0.3)

        # Colorbar
        cbar = plt.colorbar(scatter, ax=ax)
        cbar.set_label('Window ID', fontsize=12)

        plt.tight_layout()
        plt.savefig(self.analysis_dir / "train_vs_test_scatter.png", dpi=300, bbox_inches='tight')
        plt.close()

    def generate_summary_report(self):
        """Generate comprehensive text summary report"""
        ws = self.window_summary.copy()
        report_lines = []

        report_lines.append("="*80)
        report_lines.append("GAP-FILTERED WALK-FORWARD ANALYSIS REPORT")
        report_lines.append("="*80)
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"Results Directory: {self.results_dir}")
        report_lines.append("")

        # Configuration
        if self.summary:
            report_lines.append("="*80)
            report_lines.append("CONFIGURATION")
            report_lines.append("="*80)
            config = self.summary.get('config', {})
            report_lines.append(f"  Training Period:          {config.get('train_months', 'N/A')} months")
            report_lines.append(f"  Testing Period:           {config.get('test_months', 'N/A')} months")
            report_lines.append(f"  Roll-Forward Period:      {config.get('roll_forward_months', 'N/A')} months")
            report_lines.append(f"  Window Type:              {config.get('window_type', 'N/A')}")
            report_lines.append("")

        # Results summary
        report_lines.append("="*80)
        report_lines.append("AGGREGATE RESULTS")
        report_lines.append("="*80)
        report_lines.append(f"  Windows Processed:        {len(ws)}")
        report_lines.append(f"  Avg In-Sample Sharpe:     {ws['train_sharpe_filtered'].mean():.3f}")
        report_lines.append(f"  Avg Out-of-Sample Sharpe: {ws['test_sharpe_filtered'].mean():.3f}")
        report_lines.append(f"  Median OOS Sharpe:        {ws['test_sharpe_filtered'].median():.3f}")
        report_lines.append(f"  Std Dev OOS Sharpe:       {ws['test_sharpe_filtered'].std():.3f}")
        report_lines.append(f"  Avg Degradation:          {ws['degradation_pct_filtered'].mean():+.1f}%")
        report_lines.append("")

        # Profitability
        report_lines.append("Profitability:")
        profitable_windows = (ws['test_sharpe_filtered'] > 0).sum()
        report_lines.append(f"  Profitable Windows:       {profitable_windows}/{len(ws)} "
                          f"({profitable_windows/len(ws)*100:.1f}%)")
        sharpe_above_1 = (ws['test_sharpe_filtered'] > 1.0).sum()
        report_lines.append(f"  OOS Sharpe > 1.0:         {sharpe_above_1}/{len(ws)} "
                          f"({sharpe_above_1/len(ws)*100:.1f}%)")
        report_lines.append("")

        # Gap filter effectiveness
        if 'gap_filter_test_sharpe_improvement' in ws.columns:
            report_lines.append("="*80)
            report_lines.append("GAP FILTER EFFECTIVENESS")
            report_lines.append("="*80)
            gap_beneficial = (ws['gap_filter_test_sharpe_improvement'] > 0).sum()
            report_lines.append(f"  Avg OOS Sharpe Improvement:  {ws['gap_filter_test_sharpe_improvement'].mean():+.3f}")
            report_lines.append(f"  Beneficial Windows:          {gap_beneficial}/{len(ws)} "
                              f"({gap_beneficial/len(ws)*100:.1f}%)")
            report_lines.append(f"  Avg Trade Reduction:         {ws['gap_filter_test_trade_reduction_pct'].mean():.1f}%")
            report_lines.append("")

        # Validation verdict
        report_lines.append("="*80)
        report_lines.append("VALIDATION VERDICT")
        report_lines.append("="*80)

        avg_oos_sharpe = ws['test_sharpe_filtered'].mean()
        avg_degradation = ws['degradation_pct_filtered'].mean()
        oos_profitable_pct = profitable_windows / len(ws) * 100

        if avg_oos_sharpe > 1.0:
            report_lines.append("  [PASS] Average OOS Sharpe > 1.0")
        else:
            report_lines.append("  [FAIL] Average OOS Sharpe < 1.0")

        if avg_degradation < 30:
            report_lines.append("  [PASS] Degradation < 30%")
        else:
            report_lines.append("  [WARN] Degradation >= 30%")

        if oos_profitable_pct >= 60:
            report_lines.append("  [PASS] Profitable in >= 60% of windows")
        else:
            report_lines.append("  [FAIL] Profitable in < 60% of windows")

        report_lines.append("")

        # Overall recommendation
        if avg_oos_sharpe > 1.0 and avg_degradation < 30 and oos_profitable_pct >= 60:
            recommendation = "VALIDATED - Strategy shows robust out-of-sample performance"
        elif avg_oos_sharpe > 0.5 and oos_profitable_pct >= 50:
            recommendation = "MARGINAL - Strategy is profitable but shows moderate consistency"
        else:
            recommendation = "NOT VALIDATED - Strategy shows poor out-of-sample performance"

        report_lines.append("Overall Recommendation:")
        report_lines.append(f"  {recommendation}")
        report_lines.append("")

        report_lines.append("="*80)
        report_lines.append("END OF REPORT")
        report_lines.append("="*80)

        # Save report
        report_path = self.analysis_dir / "walk_forward_analysis_report.txt"
        with open(report_path, 'w') as f:
            f.write('\n'.join(report_lines))

        # Print to console
        print("\n" + '\n'.join(report_lines))


def main():
    """Main execution function"""
    parser = argparse.ArgumentParser(
        description='Analyze gap-filtered walk-forward results'
    )
    parser.add_argument(
        '--results-dir',
        type=str,
        default=None,
        help='Path to walk-forward results directory'
    )

    args = parser.parse_args()

    # Find most recent results if not specified
    if args.results_dir is None:
        results_base = Path('results/opening_range')
        if not results_base.exists():
            print("ERROR: No results directory found")
            return

        result_dirs = sorted([d for d in results_base.iterdir() if d.is_dir()
                            and d.name.startswith('walk_forward_gap_filtered_')],
                           key=lambda x: x.name, reverse=True)

        if not result_dirs:
            print("ERROR: No walk-forward results found")
            return

        args.results_dir = str(result_dirs[0])
        print(f"Using most recent results: {result_dirs[0].name}")

    # Run analysis
    analyzer = WalkForwardAnalyzer(args.results_dir)
    analyzer.run_all_analyses()


if __name__ == "__main__":
    main()
