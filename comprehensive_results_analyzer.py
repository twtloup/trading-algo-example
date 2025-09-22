#!/usr/bin/env python3
"""
Comprehensive Results Analyzer

Creates detailed analysis files for Excel and visualization:
- Individual trade results CSV
- Parameter performance summary CSV
- Gap analysis CSV
- Performance metrics CSV
- Charts and visualizations
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import json
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

class ComprehensiveResultsAnalyzer:
    """
    Generate comprehensive analysis files for institutional results
    """

    def __init__(self, results_dir=None):
        if results_dir is None:
            # Find the most recent results directory
            result_dirs = list(Path(".").glob("final_institutional_results_*"))
            if result_dirs:
                self.results_dir = max(result_dirs, key=lambda x: x.stat().st_mtime)
            else:
                print("No results directory found")
                return
        else:
            self.results_dir = Path(results_dir)

        print(f"Analyzing results from: {self.results_dir}")

    def load_optimization_results(self):
        """Load the optimization results for analysis"""
        # We need to re-run a quick optimization to get detailed results
        # since the original only saved best parameters
        print("Re-running optimization to capture detailed results...")

        from final_institutional_optimizer import FinalInstitutionalOptimizer
        optimizer = FinalInstitutionalOptimizer()

        # Load the corrected data
        daily_data, raw_data = optimizer.load_and_process_corrected_data()

        # Initialize professional optimizer
        from professional_optimizer_corrected import ProfessionalHighPerformanceOptimizerCorrected
        prof_optimizer = ProfessionalHighPerformanceOptimizerCorrected(
            daily_data=daily_data,
            bid_data=raw_data['bid_data'],
            ask_data=raw_data['ask_data']
        )

        # Run optimization with detailed capture
        print("Running detailed optimization for analysis...")
        results = prof_optimizer.parallel_parameter_optimization(
            param_ranges=optimizer.parameter_ranges,
            chunk_size=100
        )

        return results, daily_data

    def create_comprehensive_analysis(self):
        """Create comprehensive analysis files"""
        print("\n=== COMPREHENSIVE RESULTS ANALYSIS ===")

        # Load detailed results
        optimization_results, daily_data = self.load_optimization_results()

        if not optimization_results:
            print("ERROR: No optimization results available")
            return

        # Create analysis directory
        analysis_dir = f"comprehensive_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        Path(analysis_dir).mkdir(exist_ok=True)
        print(f"Creating analysis in: {analysis_dir}")

        # 1. Parameter Performance Summary
        self.create_parameter_performance_csv(optimization_results, analysis_dir)

        # 2. Individual Trade Results
        self.create_individual_trades_csv(optimization_results, analysis_dir)

        # 3. Gap Analysis
        self.create_gap_analysis_csv(daily_data, analysis_dir)

        # 4. Performance Metrics Summary
        self.create_performance_metrics_csv(optimization_results, analysis_dir)

        # 5. Parameter Sensitivity Analysis
        self.create_parameter_sensitivity_csv(optimization_results, analysis_dir)

        # 6. Risk Analysis
        self.create_risk_analysis_csv(optimization_results, analysis_dir)

        # 7. Visualizations
        self.create_visualizations(optimization_results, daily_data, analysis_dir)

        print(f"\nAnalysis complete! Files created in: {analysis_dir}/")
        return analysis_dir

    def create_parameter_performance_csv(self, results, analysis_dir):
        """Create detailed parameter performance CSV"""
        print("Creating parameter performance CSV...")

        performance_data = []
        for result in results:
            params = result['parameters']
            performance_data.append({
                'gap_threshold': params['gap_threshold'],
                'entry_offset': params['entry_offset'],
                'target_offset': params['target_offset'],
                'initial_stop_loss': params['initial_stop_loss'],
                'total_pnl': result['total_pnl'],
                'num_trades': result['num_trades'],
                'sharpe_ratio': result['sharpe_ratio'],
                'avg_pnl_per_trade': result['total_pnl'] / result['num_trades'] if result['num_trades'] > 0 else 0,
                'win_rate': self._calculate_win_rate(result['trades']),
                'max_drawdown': self._calculate_max_drawdown(result['trades']),
                'profit_factor': self._calculate_profit_factor(result['trades'])
            })

        df = pd.DataFrame(performance_data)
        df = df.sort_values('sharpe_ratio', ascending=False)
        df.to_csv(f"{analysis_dir}/parameter_performance_summary.csv", index=False)
        print(f"  Saved parameter performance for {len(df)} combinations")

    def create_individual_trades_csv(self, results, analysis_dir):
        """Create CSV with all individual trades"""
        print("Creating individual trades CSV...")

        all_trades = []

        # Get best result for detailed trade analysis
        best_result = max(results, key=lambda x: x['sharpe_ratio'])

        for trade in best_result['trades']:
            all_trades.append({
                'date': trade['date'],
                'direction': trade['direction'],
                'gap_size': trade['gap_size'],
                'entry_trigger': trade['entry_trigger'],
                'target_exit': trade['target_exit'],
                'stop_loss': trade['stop_loss'],
                'exit_price': trade['exit_price'],
                'exit_reason': trade['exit_reason'],
                'pnl': trade['pnl'],
                'pnl_percentage': (trade['pnl'] / trade['entry_trigger']) * 100,
                'risk_reward_ratio': abs(trade['target_exit'] - trade['entry_trigger']) / abs(trade['stop_loss'] - trade['entry_trigger'])
            })

        df = pd.DataFrame(all_trades)
        if not df.empty:
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date')
            df.to_csv(f"{analysis_dir}/individual_trades_best_strategy.csv", index=False)
            print(f"  Saved {len(df)} individual trades from best strategy")

    def create_gap_analysis_csv(self, daily_data, analysis_dir):
        """Create gap analysis CSV"""
        print("Creating gap analysis CSV...")

        gap_analysis = []
        for day in daily_data:
            gap_analysis.append({
                'date': day['date'],
                'prev_trading_date': day['prev_trading_date'],
                'current_open': day['market_open_mid'],
                'prev_close': day['prev_close_mid'],
                'gap_size': day['gap_size'],
                'gap_percentage': (day['gap_size'] / day['prev_close_mid']) * 100,
                'gap_direction': 'UP' if day['gap_size'] > 0 else 'DOWN',
                'gap_magnitude': 'LARGE' if abs(day['gap_size']) >= 50 else 'MEDIUM' if abs(day['gap_size']) >= 15 else 'SMALL',
                'days_since_prev': day['days_since_prev'],
                'first_high_ask': day['first_high_ask'],
                'first_low_ask': day['first_low_ask'],
                'first_high_bid': day['first_high_bid'],
                'first_low_bid': day['first_low_bid'],
                'first_candle_range': day['first_high_ask'] - day['first_low_bid']
            })

        df = pd.DataFrame(gap_analysis)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        df.to_csv(f"{analysis_dir}/gap_analysis_complete.csv", index=False)
        print(f"  Saved gap analysis for {len(df)} trading days")

    def create_performance_metrics_csv(self, results, analysis_dir):
        """Create performance metrics summary"""
        print("Creating performance metrics CSV...")

        # Overall statistics
        sharpe_ratios = [r['sharpe_ratio'] for r in results]
        total_pnls = [r['total_pnl'] for r in results]
        num_trades_list = [r['num_trades'] for r in results]

        metrics = {
            'metric': [
                'Total Combinations Tested',
                'Best Sharpe Ratio',
                'Worst Sharpe Ratio',
                'Average Sharpe Ratio',
                'Median Sharpe Ratio',
                'Sharpe Ratio Std Dev',
                'Best Total PnL',
                'Worst Total PnL',
                'Average Total PnL',
                'Positive PnL Combinations',
                'Positive PnL Rate',
                'Average Trades per Combination',
                'Max Trades in Combination',
                'Min Trades in Combination'
            ],
            'value': [
                len(results),
                max(sharpe_ratios),
                min(sharpe_ratios),
                np.mean(sharpe_ratios),
                np.median(sharpe_ratios),
                np.std(sharpe_ratios),
                max(total_pnls),
                min(total_pnls),
                np.mean(total_pnls),
                sum(1 for pnl in total_pnls if pnl > 0),
                (sum(1 for pnl in total_pnls if pnl > 0) / len(total_pnls)) * 100,
                np.mean(num_trades_list),
                max(num_trades_list),
                min(num_trades_list)
            ]
        }

        df = pd.DataFrame(metrics)
        df.to_csv(f"{analysis_dir}/performance_metrics_summary.csv", index=False)
        print(f"  Saved performance metrics summary")

    def create_parameter_sensitivity_csv(self, results, analysis_dir):
        """Create parameter sensitivity analysis"""
        print("Creating parameter sensitivity CSV...")

        df = pd.DataFrame([{**r['parameters'], 'sharpe_ratio': r['sharpe_ratio'], 'total_pnl': r['total_pnl']} for r in results])

        sensitivity_data = []

        for param in ['gap_threshold', 'entry_offset', 'target_offset', 'initial_stop_loss']:
            param_analysis = df.groupby(param).agg({
                'sharpe_ratio': ['mean', 'std', 'min', 'max', 'count'],
                'total_pnl': ['mean', 'std', 'min', 'max']
            }).round(4)

            for value in df[param].unique():
                subset = df[df[param] == value]
                sensitivity_data.append({
                    'parameter': param,
                    'value': value,
                    'avg_sharpe': subset['sharpe_ratio'].mean(),
                    'std_sharpe': subset['sharpe_ratio'].std(),
                    'min_sharpe': subset['sharpe_ratio'].min(),
                    'max_sharpe': subset['sharpe_ratio'].max(),
                    'count': len(subset),
                    'avg_pnl': subset['total_pnl'].mean(),
                    'std_pnl': subset['total_pnl'].std()
                })

        sensitivity_df = pd.DataFrame(sensitivity_data)
        sensitivity_df.to_csv(f"{analysis_dir}/parameter_sensitivity_analysis.csv", index=False)
        print(f"  Saved parameter sensitivity analysis")

    def create_risk_analysis_csv(self, results, analysis_dir):
        """Create risk analysis CSV"""
        print("Creating risk analysis CSV...")

        risk_data = []
        for result in results:
            trades = result['trades']
            if trades:
                pnls = [t['pnl'] for t in trades]
                risk_data.append({
                    'gap_threshold': result['parameters']['gap_threshold'],
                    'entry_offset': result['parameters']['entry_offset'],
                    'target_offset': result['parameters']['target_offset'],
                    'initial_stop_loss': result['parameters']['initial_stop_loss'],
                    'total_pnl': result['total_pnl'],
                    'sharpe_ratio': result['sharpe_ratio'],
                    'max_drawdown': self._calculate_max_drawdown(trades),
                    'var_95': np.percentile(pnls, 5),
                    'var_99': np.percentile(pnls, 1),
                    'worst_trade': min(pnls),
                    'best_trade': max(pnls),
                    'volatility': np.std(pnls),
                    'skewness': self._calculate_skewness(pnls),
                    'win_rate': self._calculate_win_rate(trades),
                    'profit_factor': self._calculate_profit_factor(trades)
                })

        risk_df = pd.DataFrame(risk_data)
        risk_df = risk_df.sort_values('sharpe_ratio', ascending=False)
        risk_df.to_csv(f"{analysis_dir}/risk_analysis_complete.csv", index=False)
        print(f"  Saved risk analysis for {len(risk_df)} combinations")

    def create_visualizations(self, results, daily_data, analysis_dir):
        """Create visualization charts"""
        print("Creating visualizations...")

        # Set style
        plt.style.use('default')
        sns.set_palette("husl")

        # 1. Gap Size Distribution
        plt.figure(figsize=(12, 8))
        gaps = [abs(d['gap_size']) for d in daily_data]
        plt.hist(gaps, bins=50, alpha=0.7, edgecolor='black')
        plt.xlabel('Gap Size (Points)')
        plt.ylabel('Frequency')
        plt.title('DAX Gap Size Distribution (Corrected Calculation)')
        plt.axvline(x=15, color='red', linestyle='--', label='Strategy Threshold (15 points)')
        plt.axvline(x=np.mean(gaps), color='green', linestyle='--', label=f'Mean ({np.mean(gaps):.1f} points)')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.savefig(f"{analysis_dir}/gap_size_distribution.png", dpi=300, bbox_inches='tight')
        plt.close()

        # 2. Parameter Performance Heatmap
        df = pd.DataFrame([{**r['parameters'], 'sharpe_ratio': r['sharpe_ratio']} for r in results])
        plt.figure(figsize=(14, 10))

        # Create pivot table for heatmap
        pivot_data = df.groupby(['gap_threshold', 'initial_stop_loss'])['sharpe_ratio'].mean().unstack()
        sns.heatmap(pivot_data, annot=True, fmt='.2f', cmap='RdYlGn', center=0)
        plt.title('Sharpe Ratio by Gap Threshold vs Stop Loss')
        plt.xlabel('Initial Stop Loss')
        plt.ylabel('Gap Threshold')
        plt.savefig(f"{analysis_dir}/parameter_performance_heatmap.png", dpi=300, bbox_inches='tight')
        plt.close()

        # 3. Sharpe Ratio Distribution
        plt.figure(figsize=(10, 6))
        sharpe_ratios = [r['sharpe_ratio'] for r in results]
        plt.hist(sharpe_ratios, bins=30, alpha=0.7, edgecolor='black')
        plt.xlabel('Sharpe Ratio')
        plt.ylabel('Frequency')
        plt.title('Sharpe Ratio Distribution Across All Parameter Combinations')
        plt.axvline(x=np.mean(sharpe_ratios), color='red', linestyle='--', label=f'Mean ({np.mean(sharpe_ratios):.2f})')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.savefig(f"{analysis_dir}/sharpe_ratio_distribution.png", dpi=300, bbox_inches='tight')
        plt.close()

        print(f"  Saved 3 visualization charts")

    def _calculate_win_rate(self, trades):
        """Calculate win rate from trades"""
        if not trades:
            return 0
        winning_trades = sum(1 for t in trades if t['pnl'] > 0)
        return (winning_trades / len(trades)) * 100

    def _calculate_max_drawdown(self, trades):
        """Calculate maximum drawdown"""
        if not trades:
            return 0

        cumulative_pnl = 0
        peak = 0
        max_dd = 0

        for trade in trades:
            cumulative_pnl += trade['pnl']
            if cumulative_pnl > peak:
                peak = cumulative_pnl
            drawdown = peak - cumulative_pnl
            if drawdown > max_dd:
                max_dd = drawdown

        return max_dd

    def _calculate_profit_factor(self, trades):
        """Calculate profit factor"""
        if not trades:
            return 0

        gross_profit = sum(t['pnl'] for t in trades if t['pnl'] > 0)
        gross_loss = abs(sum(t['pnl'] for t in trades if t['pnl'] < 0))

        return gross_profit / gross_loss if gross_loss > 0 else float('inf')

    def _calculate_skewness(self, data):
        """Calculate skewness"""
        if len(data) < 3:
            return 0

        mean = np.mean(data)
        std = np.std(data)

        if std == 0:
            return 0

        skew = np.mean([((x - mean) / std) ** 3 for x in data])
        return skew

def main():
    analyzer = ComprehensiveResultsAnalyzer()
    analysis_dir = analyzer.create_comprehensive_analysis()

    print(f"\n=== COMPREHENSIVE ANALYSIS COMPLETE ===")
    print(f"Analysis saved to: {analysis_dir}/")
    print(f"\nFiles created:")
    print(f"  - parameter_performance_summary.csv")
    print(f"  - individual_trades_best_strategy.csv")
    print(f"  - gap_analysis_complete.csv")
    print(f"  - performance_metrics_summary.csv")
    print(f"  - parameter_sensitivity_analysis.csv")
    print(f"  - risk_analysis_complete.csv")
    print(f"  - gap_size_distribution.png")
    print(f"  - parameter_performance_heatmap.png")
    print(f"  - sharpe_ratio_distribution.png")

    return analysis_dir

if __name__ == "__main__":
    main()