#!/usr/bin/env python3
"""
Visualization Module for Opening Range Strategy

Generates comprehensive charts and analysis visualizations:
- Parameter optimization heatmaps
- Phase comparison charts
- Trailing stop effectiveness analysis
- Equity curves and drawdown
- Permutation test results
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Dict, List, Optional
import logging


class OpeningRangeVisualizer:
    """
    Visualization generator for Opening Range optimization results
    """

    def __init__(self, results_dir: Path):
        """
        Initialize visualizer

        Args:
            results_dir: Directory containing optimization results
        """
        self.results_dir = Path(results_dir)
        self.viz_dir = self.results_dir / "visualizations"
        self.viz_dir.mkdir(exist_ok=True)

        # Set style
        sns.set_style("darkgrid")
        plt.rcParams['figure.figsize'] = (12, 8)

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )

    def plot_phase_comparison(self):
        """Compare performance across optimization phases"""
        logging.info("Generating phase comparison chart...")

        try:
            # Load phase results
            phase_2a = pd.read_csv(self.results_dir / "multi_phase" / "phase_2a_core_params.csv")
            phase_2b = pd.read_csv(self.results_dir / "multi_phase" / "phase_2b_trailing_params.csv")
            phase_2c = pd.read_csv(self.results_dir / "multi_phase" / "phase_2c_gap_filter.csv")

            fig, axes = plt.subplots(2, 2, figsize=(14, 10))

            # Phase 2A: Core params
            axes[0, 0].hist(phase_2a['sharpe_ratio'], bins=30, edgecolor='black', alpha=0.7)
            axes[0, 0].set_title('Phase 2A: Core Parameters')
            axes[0, 0].set_xlabel('Sharpe Ratio')
            axes[0, 0].set_ylabel('Frequency')
            axes[0, 0].axvline(phase_2a['sharpe_ratio'].max(), color='red', linestyle='--', label='Best')
            axes[0, 0].legend()

            # Phase 2B: Trailing stops
            axes[0, 1].hist(phase_2b['sharpe_ratio'], bins=30, edgecolor='black', alpha=0.7, color='green')
            axes[0, 1].set_title('Phase 2B: Trailing Stop Parameters')
            axes[0, 1].set_xlabel('Sharpe Ratio')
            axes[0, 1].set_ylabel('Frequency')
            axes[0, 1].axvline(phase_2b['sharpe_ratio'].max(), color='red', linestyle='--', label='Best')
            axes[0, 1].legend()

            # Phase 2C: Gap filter
            axes[1, 0].bar(range(len(phase_2c)), phase_2c['sharpe_ratio'])
            axes[1, 0].set_title('Phase 2C: Gap Filter Comparison')
            axes[1, 0].set_xlabel('Configuration')
            axes[1, 0].set_ylabel('Sharpe Ratio')

            # Overall comparison
            phase_data = {
                'Phase 2A\n(Core)': phase_2a['sharpe_ratio'].max(),
                'Phase 2B\n(+Trailing)': phase_2b['sharpe_ratio'].max(),
                'Phase 2C\n(+Gap Filter)': phase_2c['sharpe_ratio'].max()
            }
            axes[1, 1].bar(phase_data.keys(), phase_data.values(), color=['blue', 'green', 'orange'])
            axes[1, 1].set_title('Best Sharpe Ratio by Phase')
            axes[1, 1].set_ylabel('Sharpe Ratio')
            axes[1, 1].axhline(0, color='red', linestyle='--', alpha=0.5)

            plt.tight_layout()
            plt.savefig(self.viz_dir / "phase_comparison.png", dpi=300, bbox_inches='tight')
            plt.close()

            logging.info(f"  Saved: phase_comparison.png")

        except Exception as e:
            logging.warning(f"Could not generate phase comparison: {e}")

    def plot_equity_curve(self, trades_df: pd.DataFrame):
        """Plot equity curve and drawdown"""
        logging.info("Generating equity curve...")

        try:
            fig, axes = plt.subplots(2, 1, figsize=(14, 10), sharex=True)

            # Sort by date
            trades_df = trades_df.sort_values('date')
            trades_df['cumulative_pnl'] = trades_df['pnl'].cumsum()

            # Equity curve
            axes[0].plot(trades_df['date'], trades_df['cumulative_pnl'], linewidth=2)
            axes[0].set_title('Equity Curve', fontsize=14, fontweight='bold')
            axes[0].set_ylabel('Cumulative P&L (points)')
            axes[0].grid(True, alpha=0.3)
            axes[0].axhline(0, color='red', linestyle='--', alpha=0.5)

            # Drawdown
            running_max = trades_df['cumulative_pnl'].cummax()
            drawdown = trades_df['cumulative_pnl'] - running_max
            axes[1].fill_between(trades_df['date'], 0, drawdown, color='red', alpha=0.3)
            axes[1].set_title('Drawdown', fontsize=14, fontweight='bold')
            axes[1].set_xlabel('Date')
            axes[1].set_ylabel('Drawdown (points)')
            axes[1].grid(True, alpha=0.3)

            plt.tight_layout()
            plt.savefig(self.viz_dir / "equity_curve_and_drawdown.png", dpi=300, bbox_inches='tight')
            plt.close()

            logging.info(f"  Saved: equity_curve_and_drawdown.png")

        except Exception as e:
            logging.warning(f"Could not generate equity curve: {e}")

    def plot_trailing_stop_analysis(self, trades_df: pd.DataFrame):
        """Analyze trailing stop effectiveness"""
        logging.info("Generating trailing stop analysis...")

        try:
            if 'trailing_activated' not in trades_df.columns:
                logging.warning("No trailing stop data found")
                return

            fig, axes = plt.subplots(2, 2, figsize=(14, 10))

            # Trailing activated vs not
            trailing_counts = trades_df['trailing_activated'].value_counts()
            axes[0, 0].pie(trailing_counts, labels=['Not Activated', 'Activated'], autopct='%1.1f%%')
            axes[0, 0].set_title('Trailing Stop Activation Rate')

            # P&L comparison
            pnl_by_trailing = trades_df.groupby('trailing_activated')['pnl'].agg(['mean', 'sum'])
            axes[0, 1].bar(['Not Activated', 'Activated'], pnl_by_trailing['mean'])
            axes[0, 1].set_title('Average P&L by Trailing Status')
            axes[0, 1].set_ylabel('Average P&L (points)')
            axes[0, 1].axhline(0, color='red', linestyle='--')

            # Exit reason distribution
            if 'exit_reason' in trades_df.columns:
                exit_counts = trades_df['exit_reason'].value_counts()
                axes[1, 0].bar(exit_counts.index, exit_counts.values)
                axes[1, 0].set_title('Exit Reason Distribution')
                axes[1, 0].set_xlabel('Exit Reason')
                axes[1, 0].set_ylabel('Count')
                axes[1, 0].tick_params(axis='x', rotation=45)

            # Trailing stop P&L distribution
            if trades_df['trailing_activated'].sum() > 0:
                trailing_trades = trades_df[trades_df['trailing_activated'] == True]
                axes[1, 1].hist(trailing_trades['pnl'], bins=20, edgecolor='black', alpha=0.7)
                axes[1, 1].set_title('P&L Distribution (Trailing Activated Trades)')
                axes[1, 1].set_xlabel('P&L (points)')
                axes[1, 1].set_ylabel('Frequency')
                axes[1, 1].axvline(0, color='red', linestyle='--')

            plt.tight_layout()
            plt.savefig(self.viz_dir / "trailing_stop_analysis.png", dpi=300, bbox_inches='tight')
            plt.close()

            logging.info(f"  Saved: trailing_stop_analysis.png")

        except Exception as e:
            logging.warning(f"Could not generate trailing stop analysis: {e}")

    def plot_monthly_returns(self, trades_df: pd.DataFrame):
        """Plot monthly returns heatmap"""
        logging.info("Generating monthly returns heatmap...")

        try:
            trades_df['date'] = pd.to_datetime(trades_df['date'])
            trades_df['year'] = trades_df['date'].dt.year
            trades_df['month'] = trades_df['date'].dt.month

            monthly_pnl = trades_df.groupby(['year', 'month'])['pnl'].sum().unstack(fill_value=0)

            plt.figure(figsize=(14, 6))
            sns.heatmap(monthly_pnl, annot=True, fmt='.0f', cmap='RdYlGn', center=0, cbar_kws={'label': 'P&L (points)'})
            plt.title('Monthly Returns Heatmap', fontsize=14, fontweight='bold')
            plt.xlabel('Month')
            plt.ylabel('Year')
            plt.tight_layout()
            plt.savefig(self.viz_dir / "monthly_returns_heatmap.png", dpi=300, bbox_inches='tight')
            plt.close()

            logging.info(f"  Saved: monthly_returns_heatmap.png")

        except Exception as e:
            logging.warning(f"Could not generate monthly returns: {e}")

    def generate_all_visualizations(self, trades_df: Optional[pd.DataFrame] = None):
        """Generate all visualizations"""
        logging.info("="*80)
        logging.info("GENERATING VISUALIZATIONS")
        logging.info("="*80)

        # Phase comparison
        self.plot_phase_comparison()

        # If trades provided, generate trade-based visualizations
        if trades_df is not None and len(trades_df) > 0:
            self.plot_equity_curve(trades_df)
            self.plot_trailing_stop_analysis(trades_df)
            self.plot_monthly_returns(trades_df)

        logging.info("="*80)
        logging.info(f"VISUALIZATIONS COMPLETE - Saved to: {self.viz_dir}")
        logging.info("="*80)


if __name__ == "__main__":
    """Test visualization module"""
    import sys

    if len(sys.argv) > 1:
        results_dir = Path(sys.argv[1])
    else:
        # Use latest results directory
        results_base = Path("results/opening_range")
        if results_base.exists():
            results_dirs = sorted(results_base.glob("opening_range_results_*"))
            if results_dirs:
                results_dir = results_dirs[-1]
            else:
                print("No results directories found")
                sys.exit(1)
        else:
            print("Results directory not found")
            sys.exit(1)

    # Create visualizer
    visualizer = OpeningRangeVisualizer(results_dir)

    # Load trades if available
    trades_file = results_dir / "trades" / "final_optimized_trades.csv"
    if trades_file.exists():
        trades_df = pd.read_csv(trades_file)
        visualizer.generate_all_visualizations(trades_df)
    else:
        visualizer.generate_all_visualizations()

    print("Visualization generation complete!")
