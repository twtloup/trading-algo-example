#!/usr/bin/env python3
"""
Opening Range Strategy - Comprehensive Results Analysis

This script provides deep analysis of opening range optimization results including:
- Performance metrics and equity curves
- Parameter sensitivity analysis
- Gap impact analysis
- Trade quality metrics
- Statistical validation interpretation
- Interactive visualizations

Usage:
    python analyze_opening_range_detailed.py [--results-dir PATH]
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from datetime import datetime
import json
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

# Set style for visualizations
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (14, 8)
plt.rcParams['font.size'] = 10


class OpeningRangeAnalyzer:
    """Comprehensive analyzer for opening range optimization results"""

    def __init__(self, results_dir: str):
        """
        Initialize analyzer with results directory

        Args:
            results_dir: Path to optimization results folder
        """
        self.results_dir = Path(results_dir)
        self.analysis_dir = self.results_dir / "analysis"
        self.analysis_dir.mkdir(exist_ok=True)

        # Load all data
        print(f"Loading results from: {self.results_dir}")
        self._load_data()
        print(f"Loaded {len(self.trades)} trades")

    def _load_data(self):
        """Load all result files"""
        # Load trades
        trades_file = self.results_dir / "trades" / "final_optimized_trades.csv"
        self.trades = pd.read_csv(trades_file)
        self.trades['date'] = pd.to_datetime(self.trades['date'])

        # Load parameters
        params_file = self.results_dir / "multi_phase" / "final_optimized_params.json"
        with open(params_file, 'r') as f:
            self.params = json.load(f)

        # Load performance metrics
        metrics_file = self.results_dir / "trades" / "final_performance_metrics.csv"
        self.metrics = pd.read_csv(metrics_file).iloc[0].to_dict()

        # Load phase results
        phase_2a_file = self.results_dir / "multi_phase" / "phase_2a_core_params.csv"
        self.phase_2a_results = pd.read_csv(phase_2a_file)

        phase_2b_file = self.results_dir / "multi_phase" / "phase_2b_trailing_params.csv"
        self.phase_2b_results = pd.read_csv(phase_2b_file)

        # Load validation results if available
        validation_file = self.results_dir / "validation" / "permutation_test_results.json"
        if validation_file.exists():
            with open(validation_file, 'r') as f:
                self.validation_results = json.load(f)
        else:
            self.validation_results = None

        # Check if this is a gap-filtered optimization
        gap_filter_comparison_file = self.results_dir / "multi_phase" / "gap_filter_comparison.csv"
        if gap_filter_comparison_file.exists():
            self.gap_filter_comparison = pd.read_csv(gap_filter_comparison_file)
            self.is_gap_filtered = True
        else:
            self.gap_filter_comparison = None
            self.is_gap_filtered = False

    def run_all_analyses(self):
        """Execute all analysis modules"""
        print("\n" + "="*80)
        print("STARTING COMPREHENSIVE ANALYSIS")
        if self.is_gap_filtered:
            print("(GAP-FILTERED OPTIMIZATION DETECTED)")
        print("="*80)

        # 1. Performance deep dive
        print("\n1. Analyzing performance metrics...")
        self.analyze_performance()

        # 2. Parameter sensitivity
        print("\n2. Analyzing parameter sensitivity...")
        self.analyze_parameter_sensitivity()

        # 3. Gap impact
        print("\n3. Analyzing gap impact...")
        self.analyze_gap_impact()

        # 3a. Gap filter comparison (if available)
        if self.is_gap_filtered:
            print("\n3a. Analyzing gap filter effectiveness...")
            self.analyze_gap_filter_comparison()

        # 4. Trade quality
        print("\n4. Analyzing trade quality...")
        self.analyze_trade_quality()

        # 5. Statistical validation
        if self.validation_results:
            print("\n5. Reviewing statistical validation...")
            self.analyze_validation()

        # 6. Generate visualizations
        print("\n6. Creating visualizations...")
        self.create_visualizations()

        # 7. Generate summary report
        print("\n7. Generating summary report...")
        self.generate_summary_report()

        print("\n" + "="*80)
        print(f"ANALYSIS COMPLETE - Results saved to: {self.analysis_dir}")
        print("="*80)

    # =========================================================================
    # 1. PERFORMANCE ANALYSIS
    # =========================================================================

    def analyze_performance(self):
        """Deep dive into performance metrics"""
        trades = self.trades.copy()

        # Add cumulative P&L
        trades['cumulative_pnl'] = trades['pnl'].cumsum()

        # Add running max for drawdown
        trades['running_max'] = trades['cumulative_pnl'].cummax()
        trades['drawdown'] = trades['cumulative_pnl'] - trades['running_max']

        # Time-based analysis
        trades['year'] = trades['date'].dt.year
        trades['month'] = trades['date'].dt.month
        trades['year_month'] = trades['date'].dt.to_period('M')
        trades['weekday_name'] = trades['date'].dt.day_name()

        # Monthly performance
        monthly_perf = trades.groupby('year_month').agg({
            'pnl': ['sum', 'mean', 'count'],
            'cumulative_pnl': 'last'
        }).round(2)
        monthly_perf.columns = ['total_pnl', 'avg_pnl', 'trades', 'cumulative_pnl']
        monthly_perf.to_csv(self.analysis_dir / "monthly_performance.csv")

        # Yearly performance
        yearly_perf = trades.groupby('year').agg({
            'pnl': ['sum', 'mean', 'count'],
        }).round(2)
        yearly_perf.columns = ['total_pnl', 'avg_pnl', 'trades']
        yearly_perf.to_csv(self.analysis_dir / "yearly_performance.csv")

        # Day of week analysis
        dow_perf = trades.groupby('weekday').agg({
            'pnl': ['sum', 'mean', 'count']
        }).round(2)
        dow_perf.columns = ['total_pnl', 'avg_pnl', 'trades']
        dow_perf.to_csv(self.analysis_dir / "day_of_week_performance.csv")

        # Win/loss streaks
        trades['win'] = (trades['pnl'] > 0).astype(int)
        trades['streak'] = (trades['win'] != trades['win'].shift()).cumsum()
        streaks = trades.groupby(['streak', 'win']).size()

        # Direction analysis
        direction_perf = trades.groupby('direction').agg({
            'pnl': ['sum', 'mean', 'count', 'std'],
            'win': 'mean'
        }).round(2)
        direction_perf.columns = ['total_pnl', 'avg_pnl', 'trades', 'std_pnl', 'win_rate']
        direction_perf['win_rate'] = (direction_perf['win_rate'] * 100).round(2)
        direction_perf.to_csv(self.analysis_dir / "direction_performance.csv")

        # Exit reason analysis
        exit_reason_perf = trades.groupby('exit_reason').agg({
            'pnl': ['sum', 'mean', 'count'],
            'win': 'mean'
        }).round(2)
        exit_reason_perf.columns = ['total_pnl', 'avg_pnl', 'trades', 'win_rate']
        exit_reason_perf['win_rate'] = (exit_reason_perf['win_rate'] * 100).round(2)
        exit_reason_perf.to_csv(self.analysis_dir / "exit_reason_performance.csv")

        print(f"   - Monthly performance saved")

        # Direction print (handle missing directions)
        direction_summary = []
        if 'LONG' in direction_perf.index:
            direction_summary.append(f"LONG={int(direction_perf.loc['LONG', 'trades'])} trades")
        if 'SHORT' in direction_perf.index:
            direction_summary.append(f"SHORT={int(direction_perf.loc['SHORT', 'trades'])} trades")
        print(f"   - Direction analysis: {', '.join(direction_summary)}")

        print(f"   - Exit reasons: {exit_reason_perf['trades'].to_dict()}")

    # =========================================================================
    # 2. PARAMETER SENSITIVITY ANALYSIS
    # =========================================================================

    def analyze_parameter_sensitivity(self):
        """Analyze how different parameters affect performance"""

        # Phase 2A: Core parameters
        phase_2a = self.phase_2a_results.copy()

        # Top 20 parameter combinations
        top_20 = phase_2a.nlargest(20, 'sharpe_ratio')[
            ['range_candles', 'entry_offset', 'stop_loss', 'risk_reward_ratio',
             'sharpe_ratio', 'total_pnl', 'win_rate']
        ]
        top_20.to_csv(self.analysis_dir / "top_20_parameter_combinations.csv", index=False)

        # Parameter sensitivity by individual parameter
        param_sensitivity = {}

        for param in ['range_candles', 'entry_offset', 'stop_loss', 'risk_reward_ratio']:
            grouped = phase_2a.groupby(param).agg({
                'sharpe_ratio': ['mean', 'std', 'max'],
                'total_pnl': ['mean', 'std'],
                'win_rate': 'mean',
                'total_trades': 'mean'
            }).round(3)
            grouped.columns = ['sharpe_mean', 'sharpe_std', 'sharpe_max',
                              'pnl_mean', 'pnl_std', 'win_rate', 'avg_trades']
            param_sensitivity[param] = grouped
            grouped.to_csv(self.analysis_dir / f"sensitivity_{param}.csv")

        # Phase 2B: Trailing stop effectiveness
        phase_2b = self.phase_2b_results.copy()
        trailing_comparison = phase_2b.groupby('trailing_type').agg({
            'sharpe_ratio': ['mean', 'std', 'max'],
            'total_pnl': ['mean', 'std'],
            'win_rate': 'mean'
        }).round(3)
        trailing_comparison.columns = ['sharpe_mean', 'sharpe_std', 'sharpe_max',
                                       'pnl_mean', 'pnl_std', 'win_rate']
        trailing_comparison.to_csv(self.analysis_dir / "trailing_type_comparison.csv")

        print(f"   - Top 20 combinations saved")
        print(f"   - Parameter sensitivity analysis complete")
        print(f"   - Best trailing type: {trailing_comparison['sharpe_max'].idxmax()}")

    # =========================================================================
    # 3. GAP IMPACT ANALYSIS
    # =========================================================================

    def analyze_gap_impact(self):
        """Analyze relationship between gaps and performance"""
        trades = self.trades.copy()

        # Add win column
        trades['win'] = (trades['pnl'] > 0).astype(int)

        # Gap size categories
        trades['gap_size_abs'] = trades['gap_size'].abs()
        trades['gap_category'] = pd.cut(
            trades['gap_size_abs'],
            bins=[0, 20, 50, 100, 200, float('inf')],
            labels=['Tiny (0-20)', 'Small (20-50)', 'Medium (50-100)',
                   'Large (100-200)', 'Huge (200+)']
        )

        # Performance by gap direction
        gap_direction_perf = trades.groupby('gap_direction').agg({
            'pnl': ['sum', 'mean', 'count', 'std'],
            'win': 'mean'
        }).round(2)
        gap_direction_perf.columns = ['total_pnl', 'avg_pnl', 'trades', 'std_pnl', 'win_rate']
        gap_direction_perf['win_rate'] = (gap_direction_perf['win_rate'] * 100).round(2)
        gap_direction_perf.to_csv(self.analysis_dir / "gap_direction_performance.csv")

        # Performance by gap size category
        gap_size_perf = trades.groupby('gap_category').agg({
            'pnl': ['sum', 'mean', 'count', 'std'],
            'win': 'mean'
        }).round(2)
        gap_size_perf.columns = ['total_pnl', 'avg_pnl', 'trades', 'std_pnl', 'win_rate']
        gap_size_perf['win_rate'] = (gap_size_perf['win_rate'] * 100).round(2)
        gap_size_perf.to_csv(self.analysis_dir / "gap_size_performance.csv")

        # Gap vs trade direction alignment
        trades['gap_trade_aligned'] = (
            ((trades['gap_direction'] == 'UP') & (trades['direction'] == 'LONG')) |
            ((trades['gap_direction'] == 'DOWN') & (trades['direction'] == 'SHORT'))
        )

        alignment_perf = trades.groupby('gap_trade_aligned').agg({
            'pnl': ['sum', 'mean', 'count'],
            'win': 'mean'
        }).round(2)
        alignment_perf.columns = ['total_pnl', 'avg_pnl', 'trades', 'win_rate']
        alignment_perf['win_rate'] = (alignment_perf['win_rate'] * 100).round(2)
        alignment_perf.index = ['Against Gap', 'With Gap']
        alignment_perf.to_csv(self.analysis_dir / "gap_alignment_performance.csv")

        # Correlation analysis
        correlations = {
            'gap_size_vs_pnl': trades['gap_size'].corr(trades['pnl']),
            'gap_size_abs_vs_pnl': trades['gap_size_abs'].corr(trades['pnl']),
            'range_size_vs_pnl': trades['range_size'].corr(trades['pnl'])
        }
        pd.DataFrame([correlations]).to_csv(self.analysis_dir / "correlations.csv", index=False)

        print(f"   - Gap direction analysis saved")
        print(f"   - Gap alignment: With gap win rate = "
              f"{alignment_perf.loc['With Gap', 'win_rate']:.1f}%, "
              f"Against gap = {alignment_perf.loc['Against Gap', 'win_rate']:.1f}%")

    # =========================================================================
    # 3a. GAP FILTER COMPARISON (FOR GAP-FILTERED OPTIMIZATIONS)
    # =========================================================================

    def analyze_gap_filter_comparison(self):
        """Analyze the effectiveness of gap filtering (only for gap-filtered optimizations)"""
        if not self.is_gap_filtered or self.gap_filter_comparison is None:
            return

        comp = self.gap_filter_comparison.copy()

        # Extract key metrics
        unfiltered = comp[comp['Gap Filter'] == False].iloc[0]
        filtered = comp[comp['Gap Filter'] == True].iloc[0]

        # Calculate changes
        trade_reduction = ((filtered['Total Trades'] - unfiltered['Total Trades']) /
                          unfiltered['Total Trades'] * 100)
        pnl_change = filtered['Total P&L'] - unfiltered['Total P&L']
        pnl_change_pct = (pnl_change / abs(unfiltered['Total P&L']) * 100) if unfiltered['Total P&L'] != 0 else 0
        sharpe_change = filtered['Sharpe Ratio'] - unfiltered['Sharpe Ratio']
        win_rate_change = filtered['Win Rate'] - unfiltered['Win Rate']

        # Create detailed comparison DataFrame
        comparison_detail = pd.DataFrame({
            'Metric': ['Total Trades', 'Total P&L (pts)', 'Sharpe Ratio', 'Win Rate (%)',
                      'Avg P&L per Trade', 'Range Candles (mode)'],
            'Unfiltered': [
                int(unfiltered['Total Trades']),
                f"{unfiltered['Total P&L']:.2f}",
                f"{unfiltered['Sharpe Ratio']:.3f}",
                f"{unfiltered['Win Rate']:.2f}",
                f"{unfiltered['Total P&L'] / unfiltered['Total Trades']:.2f}",
                int(unfiltered['Range Candles'])
            ],
            'Filtered (STRICT)': [
                int(filtered['Total Trades']),
                f"{filtered['Total P&L']:.2f}",
                f"{filtered['Sharpe Ratio']:.3f}",
                f"{filtered['Win Rate']:.2f}",
                f"{filtered['Total P&L'] / filtered['Total Trades']:.2f}",
                int(filtered['Range Candles'])
            ],
            'Change': [
                f"{trade_reduction:+.1f}%",
                f"{pnl_change:+.2f} pts ({pnl_change_pct:+.1f}%)",
                f"{sharpe_change:+.3f}",
                f"{win_rate_change:+.2f}%",
                f"{(filtered['Total P&L'] / filtered['Total Trades']) - (unfiltered['Total P&L'] / unfiltered['Total Trades']):+.2f} pts",
                f"{int(filtered['Range Candles']) - int(unfiltered['Range Candles']):+d} candles"
            ]
        })

        comparison_detail.to_csv(self.analysis_dir / "gap_filter_effectiveness.csv", index=False)

        # Generate interpretation
        interpretation = []
        interpretation.append("GAP FILTER IMPACT ANALYSIS")
        interpretation.append("=" * 60)
        interpretation.append(f"Trade Reduction: {abs(trade_reduction):.1f}% fewer trades with filtering")
        interpretation.append(f"P&L Change: {pnl_change:+.2f} points ({pnl_change_pct:+.1f}%)")
        interpretation.append(f"Sharpe Change: {sharpe_change:+.3f}")
        interpretation.append(f"Win Rate Change: {win_rate_change:+.2f} percentage points")
        interpretation.append("")

        # Interpretation
        if pnl_change > 0 and sharpe_change > 0:
            interpretation.append("ASSESSMENT: Gap filtering IMPROVED performance")
            interpretation.append("- Both P&L and Sharpe ratio increased")
            interpretation.append("- Filtering successfully eliminated low-quality setups")
        elif pnl_change > 0 and sharpe_change < 0:
            interpretation.append("ASSESSMENT: Mixed results - higher P&L but lower risk-adjusted returns")
            interpretation.append("- Total P&L improved but Sharpe ratio decreased")
            interpretation.append("- May indicate increased volatility or fewer consistent wins")
        elif pnl_change < 0 and sharpe_change > 0:
            interpretation.append("ASSESSMENT: Gap filtering improved risk-adjusted returns despite lower absolute P&L")
            interpretation.append("- Sharpe ratio improved (more consistent returns)")
            interpretation.append("- Trade reduction may have eliminated both good and bad setups")
        else:
            interpretation.append("ASSESSMENT: Gap filtering DEGRADED performance")
            interpretation.append("- Both P&L and Sharpe ratio decreased")
            interpretation.append("- Filtering may be too restrictive or eliminating profitable setups")

        interpretation.append("")
        interpretation.append("FILTERING RULES APPLIED:")
        interpretation.append("- LONG trades: Only after UP or FLAT gaps")
        interpretation.append("- SHORT trades: Only after FLAT gaps")
        interpretation.append("- DOWN gaps: All trades rejected")
        interpretation.append("- UP gaps: SHORT trades rejected")

        # Save interpretation
        interpretation_text = '\n'.join(interpretation)
        with open(self.analysis_dir / "gap_filter_interpretation.txt", 'w') as f:
            f.write(interpretation_text)

        print(f"   - Gap filter reduced trades by {abs(trade_reduction):.1f}%")
        print(f"   - P&L change: {pnl_change:+.2f} pts, Sharpe change: {sharpe_change:+.3f}")

    # =========================================================================
    # 4. TRADE QUALITY METRICS
    # =========================================================================

    def analyze_trade_quality(self):
        """Analyze trade entry/exit quality"""
        trades = self.trades.copy()

        # Add win column
        trades['win'] = (trades['pnl'] > 0).astype(int)

        # Trailing stop analysis
        if 'trailing_activated' in trades.columns:
            trailing_trades = trades[trades['trailing_activated'] == True]
            non_trailing_trades = trades[trades['trailing_activated'] == False]

            trailing_comparison = pd.DataFrame({
                'Trailing Activated': [
                    len(trailing_trades),
                    trailing_trades['pnl'].mean(),
                    trailing_trades['pnl'].sum(),
                    (trailing_trades['pnl'] > 0).mean() * 100
                ],
                'No Trailing': [
                    len(non_trailing_trades),
                    non_trailing_trades['pnl'].mean(),
                    non_trailing_trades['pnl'].sum(),
                    (non_trailing_trades['pnl'] > 0).mean() * 100
                ]
            }, index=['Trades', 'Avg P&L', 'Total P&L', 'Win Rate %'])
            trailing_comparison.to_csv(self.analysis_dir / "trailing_stop_comparison.csv")

            print(f"   - Trailing stop activated on {len(trailing_trades)} trades "
                  f"({len(trailing_trades)/len(trades)*100:.1f}%)")

        # Range size analysis
        trades['range_size_category'] = pd.qcut(
            trades['range_size'],
            q=4,
            labels=['Q1 (Small)', 'Q2', 'Q3', 'Q4 (Large)'],
            duplicates='drop'
        )

        range_perf = trades.groupby('range_size_category').agg({
            'pnl': ['sum', 'mean', 'count'],
            'win': 'mean'
        }).round(2)
        range_perf.columns = ['total_pnl', 'avg_pnl', 'trades', 'win_rate']
        range_perf['win_rate'] = (range_perf['win_rate'] * 100).round(2)
        range_perf.to_csv(self.analysis_dir / "range_size_performance.csv")

        # Risk/reward achieved
        trades['rr_achieved'] = trades['pnl'] / self.params['stop_loss']

        winners = trades[trades['pnl'] > 0]
        losers = trades[trades['pnl'] <= 0]

        rr_stats = pd.DataFrame({
            'Winners': [
                len(winners),
                winners['rr_achieved'].mean(),
                winners['rr_achieved'].median(),
                winners['rr_achieved'].std()
            ],
            'Losers': [
                len(losers),
                losers['rr_achieved'].mean(),
                losers['rr_achieved'].median(),
                losers['rr_achieved'].std()
            ],
            'All Trades': [
                len(trades),
                trades['rr_achieved'].mean(),
                trades['rr_achieved'].median(),
                trades['rr_achieved'].std()
            ]
        }, index=['Count', 'Mean R', 'Median R', 'Std R'])
        rr_stats.to_csv(self.analysis_dir / "risk_reward_achieved.csv")

        print(f"   - Trade quality metrics calculated")
        print(f"   - Average R achieved: {trades['rr_achieved'].mean():.2f}")

    # =========================================================================
    # 5. STATISTICAL VALIDATION REVIEW
    # =========================================================================

    def analyze_validation(self):
        """Interpret statistical validation results"""
        if not self.validation_results:
            print("   - No validation results available")
            return

        validation = self.validation_results

        # Extract test results
        tests = []
        for test_key, test_data in validation['all_tests'].items():
            tests.append({
                'Test': test_data['test_name'],
                'Result': test_data.get('significant', test_data.get('stable', 'N/A')),
                'Interpretation': test_data['interpretation']
            })

        tests_df = pd.DataFrame(tests)
        tests_df.to_csv(self.analysis_dir / "validation_tests_summary.csv", index=False)

        # Summary statistics
        summary = validation['summary']
        summary_df = pd.DataFrame([{
            'Significant Tests': summary['significant_tests'],
            'Total Tests': summary['total_tests'],
            'Pass Rate': f"{summary['pass_rate']}%",
            'Validation Status': summary['passes_validation'],
            'Recommendation': summary['recommendation']
        }])
        summary_df.to_csv(self.analysis_dir / "validation_summary.csv", index=False)

        print(f"   - Validation pass rate: {summary['pass_rate']}%")
        print(f"   - Recommendation: {summary['recommendation']}")

    # =========================================================================
    # 6. VISUALIZATIONS
    # =========================================================================

    def create_visualizations(self):
        """Generate comprehensive visualizations"""

        # 1. Equity curve with drawdown
        self._plot_equity_curve()

        # 2. Monthly returns heatmap
        self._plot_monthly_heatmap()

        # 3. Parameter sensitivity heatmaps
        self._plot_parameter_sensitivity()

        # 4. Gap analysis charts
        self._plot_gap_analysis()

        # 5. Exit reason distribution
        self._plot_exit_reasons()

        # 6. Win/loss distribution
        self._plot_pnl_distribution()

        print(f"   - All visualizations created")

    def _plot_equity_curve(self):
        """Plot equity curve with drawdown"""
        trades = self.trades.copy()
        trades['cumulative_pnl'] = trades['pnl'].cumsum()
        trades['running_max'] = trades['cumulative_pnl'].cummax()
        trades['drawdown'] = trades['cumulative_pnl'] - trades['running_max']

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True)

        # Equity curve
        ax1.plot(trades['date'], trades['cumulative_pnl'], linewidth=2, color='steelblue')
        ax1.fill_between(trades['date'], 0, trades['cumulative_pnl'], alpha=0.3, color='steelblue')
        ax1.axhline(y=0, color='black', linestyle='--', linewidth=1)
        ax1.set_ylabel('Cumulative P&L (points)', fontsize=12)
        ax1.set_title(f'Opening Range Strategy - Equity Curve (Sharpe: {self.metrics["sharpe_ratio"]:.2f})',
                     fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3)

        # Drawdown
        ax2.fill_between(trades['date'], 0, trades['drawdown'], color='red', alpha=0.3)
        ax2.plot(trades['date'], trades['drawdown'], color='darkred', linewidth=2)
        ax2.axhline(y=self.metrics['max_drawdown'], color='red', linestyle='--',
                   label=f"Max DD: {self.metrics['max_drawdown']:.1f} pts", linewidth=2)
        ax2.set_ylabel('Drawdown (points)', fontsize=12)
        ax2.set_xlabel('Date', fontsize=12)
        ax2.set_title('Drawdown', fontsize=12, fontweight='bold')
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(self.analysis_dir / "equity_curve_detailed.png", dpi=300, bbox_inches='tight')
        plt.close()

    def _plot_monthly_heatmap(self):
        """Plot monthly returns heatmap"""
        trades = self.trades.copy()
        trades['year'] = trades['date'].dt.year
        trades['month'] = trades['date'].dt.month

        monthly_pnl = trades.groupby(['year', 'month'])['pnl'].sum().unstack(fill_value=0)

        fig, ax = plt.subplots(figsize=(14, 6))
        sns.heatmap(monthly_pnl, annot=True, fmt='.0f', cmap='RdYlGn', center=0,
                   cbar_kws={'label': 'P&L (points)'}, ax=ax, linewidths=0.5)
        ax.set_title('Monthly P&L Heatmap', fontsize=14, fontweight='bold')
        ax.set_xlabel('Month', fontsize=12)
        ax.set_ylabel('Year', fontsize=12)

        plt.tight_layout()
        plt.savefig(self.analysis_dir / "monthly_heatmap.png", dpi=300, bbox_inches='tight')
        plt.close()

    def _plot_parameter_sensitivity(self):
        """Plot parameter sensitivity heatmaps"""
        phase_2a = self.phase_2a_results.copy()

        # Create 2x2 subplot for main parameters
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('Parameter Sensitivity Analysis - Sharpe Ratio', fontsize=16, fontweight='bold')

        params_to_plot = [
            ('range_candles', 'entry_offset', axes[0, 0]),
            ('stop_loss', 'risk_reward_ratio', axes[0, 1]),
            ('range_candles', 'stop_loss', axes[1, 0]),
            ('entry_offset', 'risk_reward_ratio', axes[1, 1])
        ]

        for param1, param2, ax in params_to_plot:
            pivot = phase_2a.pivot_table(
                values='sharpe_ratio',
                index=param1,
                columns=param2,
                aggfunc='mean'
            )
            sns.heatmap(pivot, annot=True, fmt='.2f', cmap='viridis', ax=ax, cbar_kws={'label': 'Sharpe'})
            ax.set_title(f'{param1.replace("_", " ").title()} vs {param2.replace("_", " ").title()}')
            ax.set_xlabel(param2.replace('_', ' ').title())
            ax.set_ylabel(param1.replace('_', ' ').title())

        plt.tight_layout()
        plt.savefig(self.analysis_dir / "parameter_sensitivity_heatmaps.png", dpi=300, bbox_inches='tight')
        plt.close()

    def _plot_gap_analysis(self):
        """Plot gap-related analysis"""
        trades = self.trades.copy()

        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('Gap Analysis', fontsize=16, fontweight='bold')

        # 1. Gap size distribution
        ax = axes[0, 0]
        ax.hist(trades['gap_size'], bins=50, color='steelblue', alpha=0.7, edgecolor='black')
        ax.axvline(x=0, color='red', linestyle='--', linewidth=2)
        ax.set_xlabel('Gap Size (points)')
        ax.set_ylabel('Frequency')
        ax.set_title('Gap Size Distribution')
        ax.grid(True, alpha=0.3)

        # 2. Gap direction performance
        ax = axes[0, 1]
        gap_dir_perf = trades.groupby('gap_direction')['pnl'].sum()
        colors = ['red' if x < 0 else 'green' for x in gap_dir_perf.values]
        gap_dir_perf.plot(kind='bar', ax=ax, color=colors, alpha=0.7, edgecolor='black')
        ax.axhline(y=0, color='black', linestyle='-', linewidth=1)
        ax.set_xlabel('Gap Direction')
        ax.set_ylabel('Total P&L (points)')
        ax.set_title('Performance by Gap Direction')
        ax.set_xticklabels(ax.get_xticklabels(), rotation=0)
        ax.grid(True, alpha=0.3, axis='y')

        # 3. Gap vs Range scatter
        ax = axes[1, 0]
        scatter = ax.scatter(trades['gap_size'], trades['range_size'],
                           c=trades['pnl'], cmap='RdYlGn', alpha=0.6, s=50)
        ax.axvline(x=0, color='black', linestyle='--', linewidth=1, alpha=0.5)
        ax.set_xlabel('Gap Size (points)')
        ax.set_ylabel('Range Size (points)')
        ax.set_title('Gap Size vs Range Size (colored by P&L)')
        plt.colorbar(scatter, ax=ax, label='P&L (points)')
        ax.grid(True, alpha=0.3)

        # 4. Gap alignment performance
        ax = axes[1, 1]
        trades['gap_trade_aligned'] = (
            ((trades['gap_direction'] == 'UP') & (trades['direction'] == 'LONG')) |
            ((trades['gap_direction'] == 'DOWN') & (trades['direction'] == 'SHORT'))
        )
        alignment_pnl = trades.groupby('gap_trade_aligned')['pnl'].sum()
        alignment_pnl.index = ['Against Gap', 'With Gap']
        colors = ['red' if x < 0 else 'green' for x in alignment_pnl.values]
        alignment_pnl.plot(kind='bar', ax=ax, color=colors, alpha=0.7, edgecolor='black')
        ax.axhline(y=0, color='black', linestyle='-', linewidth=1)
        ax.set_xlabel('Trade Alignment')
        ax.set_ylabel('Total P&L (points)')
        ax.set_title('Performance: With Gap vs Against Gap')
        ax.set_xticklabels(ax.get_xticklabels(), rotation=0)
        ax.grid(True, alpha=0.3, axis='y')

        plt.tight_layout()
        plt.savefig(self.analysis_dir / "gap_analysis.png", dpi=300, bbox_inches='tight')
        plt.close()

    def _plot_exit_reasons(self):
        """Plot exit reason distribution"""
        trades = self.trades.copy()

        fig, axes = plt.subplots(1, 2, figsize=(16, 6))
        fig.suptitle('Exit Reason Analysis', fontsize=16, fontweight='bold')

        # Count by exit reason
        ax = axes[0]
        exit_counts = trades['exit_reason'].value_counts()
        colors = ['green' if 'TARGET' in x else 'red' if 'STOP' in x else 'orange'
                 for x in exit_counts.index]
        exit_counts.plot(kind='bar', ax=ax, color=colors, alpha=0.7, edgecolor='black')
        ax.set_xlabel('Exit Reason')
        ax.set_ylabel('Number of Trades')
        ax.set_title('Trade Count by Exit Reason')
        ax.set_xticklabels(ax.get_xticklabels(), rotation=45, ha='right')
        ax.grid(True, alpha=0.3, axis='y')

        # P&L by exit reason
        ax = axes[1]
        exit_pnl = trades.groupby('exit_reason')['pnl'].sum()
        colors = ['green' if x > 0 else 'red' for x in exit_pnl.values]
        exit_pnl.plot(kind='bar', ax=ax, color=colors, alpha=0.7, edgecolor='black')
        ax.axhline(y=0, color='black', linestyle='-', linewidth=1)
        ax.set_xlabel('Exit Reason')
        ax.set_ylabel('Total P&L (points)')
        ax.set_title('P&L by Exit Reason')
        ax.set_xticklabels(ax.get_xticklabels(), rotation=45, ha='right')
        ax.grid(True, alpha=0.3, axis='y')

        plt.tight_layout()
        plt.savefig(self.analysis_dir / "exit_reasons.png", dpi=300, bbox_inches='tight')
        plt.close()

    def _plot_pnl_distribution(self):
        """Plot P&L distribution"""
        trades = self.trades.copy()

        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('P&L Distribution Analysis', fontsize=16, fontweight='bold')

        # 1. P&L histogram
        ax = axes[0, 0]
        ax.hist(trades['pnl'], bins=50, color='steelblue', alpha=0.7, edgecolor='black')
        ax.axvline(x=0, color='red', linestyle='--', linewidth=2, label='Break-even')
        ax.axvline(x=trades['pnl'].mean(), color='green', linestyle='--', linewidth=2,
                  label=f'Mean: {trades["pnl"].mean():.1f}')
        ax.set_xlabel('P&L (points)')
        ax.set_ylabel('Frequency')
        ax.set_title('P&L Distribution')
        ax.legend()
        ax.grid(True, alpha=0.3)

        # 2. Cumulative distribution
        ax = axes[0, 1]
        sorted_pnl = np.sort(trades['pnl'])
        cumulative = np.arange(1, len(sorted_pnl) + 1) / len(sorted_pnl)
        ax.plot(sorted_pnl, cumulative, linewidth=2, color='steelblue')
        ax.axvline(x=0, color='red', linestyle='--', linewidth=2)
        ax.axhline(y=0.5, color='gray', linestyle='--', linewidth=1, alpha=0.5)
        ax.set_xlabel('P&L (points)')
        ax.set_ylabel('Cumulative Probability')
        ax.set_title('Cumulative P&L Distribution')
        ax.grid(True, alpha=0.3)

        # 3. Winners vs Losers
        ax = axes[1, 0]
        winners = trades[trades['pnl'] > 0]['pnl']
        losers = trades[trades['pnl'] <= 0]['pnl']
        ax.hist([winners, losers], bins=30, label=['Winners', 'Losers'],
               color=['green', 'red'], alpha=0.7, edgecolor='black')
        ax.set_xlabel('P&L (points)')
        ax.set_ylabel('Frequency')
        ax.set_title(f'Winners vs Losers (Win Rate: {len(winners)/len(trades)*100:.1f}%)')
        ax.legend()
        ax.grid(True, alpha=0.3)

        # 4. Box plot by direction
        ax = axes[1, 1]
        trades.boxplot(column='pnl', by='direction', ax=ax, patch_artist=True)
        ax.axhline(y=0, color='red', linestyle='--', linewidth=2)
        ax.set_xlabel('Direction')
        ax.set_ylabel('P&L (points)')
        ax.set_title('P&L Distribution by Direction')
        plt.suptitle('')  # Remove default title
        ax.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(self.analysis_dir / "pnl_distribution.png", dpi=300, bbox_inches='tight')
        plt.close()

    # =========================================================================
    # 7. SUMMARY REPORT
    # =========================================================================

    def generate_summary_report(self):
        """Generate comprehensive text summary report"""
        report_lines = []

        report_lines.append("="*80)
        report_lines.append("OPENING RANGE STRATEGY - COMPREHENSIVE ANALYSIS REPORT")
        report_lines.append("="*80)
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"Results Directory: {self.results_dir}")
        report_lines.append("")

        # Optimized Parameters
        report_lines.append("="*80)
        report_lines.append("OPTIMIZED PARAMETERS")
        report_lines.append("="*80)
        for key, value in self.params.items():
            if key not in ['total_trades', 'total_pnl', 'sharpe_ratio', 'win_rate',
                          'profit_factor', 'max_drawdown', 'avg_pnl']:
                report_lines.append(f"  {key:25s}: {value}")
        report_lines.append("")

        # Performance Metrics
        report_lines.append("="*80)
        report_lines.append("PERFORMANCE METRICS")
        report_lines.append("="*80)
        report_lines.append(f"  Total Trades              : {int(self.metrics['total_trades']):,}")
        report_lines.append(f"  Total P&L                 : {self.metrics['total_pnl']:.2f} points")
        report_lines.append(f"  Sharpe Ratio              : {self.metrics['sharpe_ratio']:.3f}")
        report_lines.append(f"  Win Rate                  : {self.metrics['win_rate']:.2f}%")
        report_lines.append(f"  Profit Factor             : {self.metrics['profit_factor']:.3f}")
        report_lines.append(f"  Max Drawdown              : {self.metrics['max_drawdown']:.2f} points")
        report_lines.append(f"  Average P&L per Trade     : {self.metrics['avg_pnl']:.2f} points")
        report_lines.append("")

        # Statistical Validation
        if self.validation_results:
            report_lines.append("="*80)
            report_lines.append("STATISTICAL VALIDATION")
            report_lines.append("="*80)
            summary = self.validation_results['summary']
            report_lines.append(f"  Tests Passed              : {summary['significant_tests']}/{summary['total_tests']}")
            report_lines.append(f"  Pass Rate                 : {summary['pass_rate']}%")
            report_lines.append(f"  Validation Status         : {summary['passes_validation']}")
            report_lines.append(f"  Recommendation            : {summary['recommendation']}")
            report_lines.append("")

            report_lines.append("Test Details:")
            for test_key, test_data in self.validation_results['all_tests'].items():
                report_lines.append(f"  - {test_data['test_name']}: {test_data['interpretation']}")
            report_lines.append("")

        # Key Findings
        report_lines.append("="*80)
        report_lines.append("KEY FINDINGS")
        report_lines.append("="*80)

        # Direction analysis
        dir_perf = self.trades.groupby('direction').agg({'pnl': ['sum', 'mean', 'count']})
        report_lines.append("Direction Performance:")
        if 'LONG' in dir_perf.index:
            report_lines.append(f"  LONG  : {int(dir_perf.loc['LONG', ('pnl', 'count')]):4d} trades, "
                              f"Total: {dir_perf.loc['LONG', ('pnl', 'sum')]:8.2f} pts, "
                              f"Avg: {dir_perf.loc['LONG', ('pnl', 'mean')]:6.2f} pts")
        if 'SHORT' in dir_perf.index:
            report_lines.append(f"  SHORT : {int(dir_perf.loc['SHORT', ('pnl', 'count')]):4d} trades, "
                              f"Total: {dir_perf.loc['SHORT', ('pnl', 'sum')]:8.2f} pts, "
                              f"Avg: {dir_perf.loc['SHORT', ('pnl', 'mean')]:6.2f} pts")
        report_lines.append("")

        # Gap analysis
        gap_dir_perf = self.trades.groupby('gap_direction').agg({'pnl': ['sum', 'count']})
        report_lines.append("Gap Direction Performance:")
        for gap_dir in gap_dir_perf.index:
            report_lines.append(f"  {gap_dir:5s}: {int(gap_dir_perf.loc[gap_dir, ('pnl', 'count')]):4d} trades, "
                              f"Total: {gap_dir_perf.loc[gap_dir, ('pnl', 'sum')]:8.2f} pts")
        report_lines.append("")

        # Exit reasons
        exit_perf = self.trades.groupby('exit_reason').agg({'pnl': ['sum', 'count']})
        report_lines.append("Exit Reason Distribution:")
        for exit_reason in exit_perf.index:
            report_lines.append(f"  {exit_reason:20s}: {int(exit_perf.loc[exit_reason, ('pnl', 'count')]):4d} trades, "
                              f"Total: {exit_perf.loc[exit_reason, ('pnl', 'sum')]:8.2f} pts")
        report_lines.append("")

        # Trailing stop effectiveness
        if 'trailing_activated' in self.trades.columns:
            trailing_rate = (self.trades['trailing_activated'] == True).mean() * 100
            report_lines.append(f"Trailing Stop Activation Rate: {trailing_rate:.1f}%")
            report_lines.append("")

        # Gap filter comparison (if available)
        if self.is_gap_filtered and self.gap_filter_comparison is not None:
            comp = self.gap_filter_comparison.copy()
            unfiltered = comp[comp['Gap Filter'] == False].iloc[0]
            filtered = comp[comp['Gap Filter'] == True].iloc[0]

            trade_reduction = ((filtered['Total Trades'] - unfiltered['Total Trades']) /
                              unfiltered['Total Trades'] * 100)
            pnl_change = filtered['Total P&L'] - unfiltered['Total P&L']
            sharpe_change = filtered['Sharpe Ratio'] - unfiltered['Sharpe Ratio']

            report_lines.append("="*80)
            report_lines.append("GAP FILTER IMPACT")
            report_lines.append("="*80)
            report_lines.append("Comparison between unfiltered and STRICT gap-filtered optimization:")
            report_lines.append(f"  Unfiltered Trades         : {int(unfiltered['Total Trades'])} trades, "
                              f"P&L: {unfiltered['Total P&L']:.2f} pts, Sharpe: {unfiltered['Sharpe Ratio']:.3f}")
            report_lines.append(f"  Filtered (STRICT) Trades  : {int(filtered['Total Trades'])} trades, "
                              f"P&L: {filtered['Total P&L']:.2f} pts, Sharpe: {filtered['Sharpe Ratio']:.3f}")
            report_lines.append(f"  Impact                    : {abs(trade_reduction):.1f}% fewer trades, "
                              f"P&L change: {pnl_change:+.2f} pts, Sharpe change: {sharpe_change:+.3f}")
            report_lines.append("")
            report_lines.append("Filtering Rules Applied:")
            report_lines.append("  - LONG trades: Only after UP or FLAT gaps")
            report_lines.append("  - SHORT trades: Only after FLAT gaps")
            report_lines.append("  - DOWN gaps: All trades rejected")
            report_lines.append("  - UP gaps: SHORT trades rejected")
            report_lines.append("")

        report_lines.append("="*80)
        report_lines.append("RECOMMENDATIONS")
        report_lines.append("="*80)

        # Generate recommendations based on analysis
        recommendations = []

        if self.metrics['sharpe_ratio'] < 0.5:
            recommendations.append("- LOW SHARPE RATIO: Consider parameter re-optimization or strategy revision")
        elif self.metrics['sharpe_ratio'] < 1.0:
            recommendations.append("- MODERATE SHARPE RATIO: Strategy shows promise but may benefit from refinement")
        else:
            recommendations.append("- GOOD SHARPE RATIO: Strategy shows strong risk-adjusted returns")

        if self.validation_results and self.validation_results['summary']['pass_rate'] < 60:
            recommendations.append("- FAILED VALIDATION: Strategy may be overfit. Consider walk-forward testing")

        if self.metrics['win_rate'] < 40:
            recommendations.append("- LOW WIN RATE: Verify risk/reward parameters are appropriate")

        if self.metrics['profit_factor'] < 1.5:
            recommendations.append("- LOW PROFIT FACTOR: Winners not sufficiently larger than losers")

        trailing_rate = (self.trades['trailing_activated'] == True).mean() * 100
        if trailing_rate < 10:
            recommendations.append("- LOW TRAILING ACTIVATION: Consider adjusting trailing parameters")

        if not recommendations:
            recommendations.append("- Strategy parameters appear well-optimized")
            recommendations.append("- Consider forward testing on out-of-sample data")

        for rec in recommendations:
            report_lines.append(rec)

        report_lines.append("")
        report_lines.append("="*80)
        report_lines.append("END OF REPORT")
        report_lines.append("="*80)

        # Save report
        report_path = self.analysis_dir / "comprehensive_analysis_report.txt"
        with open(report_path, 'w') as f:
            f.write('\n'.join(report_lines))

        # Also print key sections to console
        print("\n" + '\n'.join(report_lines[:50]))  # Print first 50 lines
        print(f"\n... (full report saved to {report_path})")


def main():
    """Main execution function"""
    import argparse

    parser = argparse.ArgumentParser(
        description='Comprehensive analysis of opening range optimization results'
    )
    parser.add_argument(
        '--results-dir',
        type=str,
        default=None,
        help='Path to results directory (default: most recent in results/opening_range/)'
    )

    args = parser.parse_args()

    # Find most recent results directory if not specified
    if args.results_dir is None:
        results_base = Path('results/opening_range')
        if not results_base.exists():
            print("ERROR: No results directory found at results/opening_range/")
            return

        result_dirs = sorted([d for d in results_base.iterdir() if d.is_dir()
                            and (d.name.startswith('opening_range_results_') or
                                 d.name.startswith('gap_filtered_results_'))],
                           key=lambda x: x.name, reverse=True)

        if not result_dirs:
            print("ERROR: No optimization results found")
            return

        args.results_dir = str(result_dirs[0])
        print(f"Using most recent results: {result_dirs[0].name}")

    # Run analysis
    analyzer = OpeningRangeAnalyzer(args.results_dir)
    analyzer.run_all_analyses()


if __name__ == "__main__":
    main()
