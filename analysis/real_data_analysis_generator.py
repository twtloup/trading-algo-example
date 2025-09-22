#!/usr/bin/env python3
"""
Real Data Analysis Generator

Creates comprehensive analysis using ONLY the real market data optimization results.
No artificial probability models - only actual 5-minute DAX data.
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

from optimized_real_data_trader import run_optimized_optimization

def generate_real_data_analysis():
    """
    Generate comprehensive analysis using real market data optimization
    """
    print("=== REAL MARKET DATA ANALYSIS GENERATOR ===")
    print("Using ONLY actual 5-minute DAX data - NO artificial models")

    # Run the real market data optimization
    print("Running real market data optimization...")
    results = run_optimized_optimization()

    if not results:
        print("ERROR: No real market data results available")
        return

    # Create analysis directory
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    analysis_dir = f"real_data_analysis_{timestamp}"
    Path(analysis_dir).mkdir(exist_ok=True)
    print(f"Creating real data analysis in: {analysis_dir}")

    # Sort results by Sharpe ratio
    sorted_results = sorted(results, key=lambda x: x['sharpe_ratio'], reverse=True)
    best_result = sorted_results[0]

    print(f"\nReal market data results:")
    print(f"  Best Sharpe ratio: {best_result['sharpe_ratio']:.3f}")
    print(f"  Total combinations: {len(results)}")
    print(f"  Profitable combinations: {sum(1 for r in results if r['total_pnl'] > 0)}")

    # 1. Parameter Performance Summary
    create_real_parameter_performance_csv(results, analysis_dir)

    # 2. Individual Trade Results (Best Strategy)
    create_real_individual_trades_csv(best_result, analysis_dir)

    # 3. Performance Metrics Summary
    create_real_performance_metrics_csv(results, analysis_dir)

    # 4. Risk Analysis
    create_real_risk_analysis_csv(results, analysis_dir)

    # 5. Parameter Sensitivity Analysis
    create_real_parameter_sensitivity_csv(results, analysis_dir)

    # 6. Visualizations
    create_real_visualizations(results, analysis_dir)

    print(f"\n=== REAL DATA ANALYSIS COMPLETE ===")
    print(f"Analysis saved to: {analysis_dir}/")
    print(f"Files created:")
    print(f"  - real_parameter_performance_summary.csv")
    print(f"  - real_individual_trades_best_strategy.csv")
    print(f"  - real_performance_metrics_summary.csv")
    print(f"  - real_risk_analysis_complete.csv")
    print(f"  - real_parameter_sensitivity_analysis.csv")
    print(f"  - real_sharpe_ratio_distribution.png")
    print(f"  - real_parameter_performance_heatmap.png")
    print(f"  - real_pnl_distribution.png")

    return analysis_dir

def create_real_parameter_performance_csv(results, analysis_dir):
    """Create parameter performance CSV using real data results"""
    print("Creating real parameter performance CSV...")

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
            'win_rate': calculate_win_rate(result['trades']),
            'max_drawdown': calculate_max_drawdown(result['trades']),
            'profit_factor': calculate_profit_factor(result['trades'])
        })

    df = pd.DataFrame(performance_data)
    df = df.sort_values('sharpe_ratio', ascending=False)
    df.to_csv(f"{analysis_dir}/real_parameter_performance_summary.csv", index=False)
    print(f"  Saved real parameter performance for {len(df)} combinations")

def create_real_individual_trades_csv(best_result, analysis_dir):
    """Create individual trades CSV for best strategy"""
    print("Creating real individual trades CSV...")

    all_trades = []
    for trade in best_result['trades']:
        all_trades.append({
            'date': trade['date'],
            'direction': trade['direction'],
            'gap_size': trade['gap_size'],
            'entry_trigger': trade['entry_trigger'],
            'entry_price': trade['entry_price'],
            'target_exit': trade['target_exit'],
            'stop_loss': trade['stop_loss'],
            'exit_price': trade['exit_price'],
            'exit_reason': trade['exit_reason'],
            'pnl': trade['pnl'],
            'pnl_percentage': (trade['pnl'] / trade['entry_price']) * 100 if trade['entry_price'] != 0 else 0,
            'eleven_am_applied': trade.get('eleven_am_applied', False)
        })

    df = pd.DataFrame(all_trades)
    if not df.empty:
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        df.to_csv(f"{analysis_dir}/real_individual_trades_best_strategy.csv", index=False)
        print(f"  Saved {len(df)} real individual trades from best strategy")

def create_real_performance_metrics_csv(results, analysis_dir):
    """Create performance metrics summary using real data"""
    print("Creating real performance metrics CSV...")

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
            'Positive PnL Rate (%)',
            'Average Trades per Combination',
            'Max Trades in Combination',
            'Min Trades in Combination',
            'Data Source'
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
            min(num_trades_list),
            'REAL_5MIN_DAX_DATA_ONLY'
        ]
    }

    df = pd.DataFrame(metrics)
    df.to_csv(f"{analysis_dir}/real_performance_metrics_summary.csv", index=False)
    print(f"  Saved real performance metrics summary")

def create_real_risk_analysis_csv(results, analysis_dir):
    """Create risk analysis using real data"""
    print("Creating real risk analysis CSV...")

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
                'max_drawdown': calculate_max_drawdown(trades),
                'var_95': np.percentile(pnls, 5) if len(pnls) > 0 else 0,
                'var_99': np.percentile(pnls, 1) if len(pnls) > 0 else 0,
                'worst_trade': min(pnls) if len(pnls) > 0 else 0,
                'best_trade': max(pnls) if len(pnls) > 0 else 0,
                'volatility': np.std(pnls) if len(pnls) > 0 else 0,
                'win_rate': calculate_win_rate(trades),
                'profit_factor': calculate_profit_factor(trades)
            })

    risk_df = pd.DataFrame(risk_data)
    risk_df = risk_df.sort_values('sharpe_ratio', ascending=False)
    risk_df.to_csv(f"{analysis_dir}/real_risk_analysis_complete.csv", index=False)
    print(f"  Saved real risk analysis for {len(risk_df)} combinations")

def create_real_parameter_sensitivity_csv(results, analysis_dir):
    """Create parameter sensitivity analysis using real data"""
    print("Creating real parameter sensitivity CSV...")

    df = pd.DataFrame([{**r['parameters'], 'sharpe_ratio': r['sharpe_ratio'], 'total_pnl': r['total_pnl']} for r in results])

    sensitivity_data = []

    for param in ['gap_threshold', 'entry_offset', 'target_offset', 'initial_stop_loss']:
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
    sensitivity_df.to_csv(f"{analysis_dir}/real_parameter_sensitivity_analysis.csv", index=False)
    print(f"  Saved real parameter sensitivity analysis")

def create_real_visualizations(results, analysis_dir):
    """Create visualization charts using real data"""
    print("Creating real data visualizations...")

    plt.style.use('default')
    sns.set_palette("husl")

    # 1. Sharpe Ratio Distribution
    plt.figure(figsize=(10, 6))
    sharpe_ratios = [r['sharpe_ratio'] for r in results]
    plt.hist(sharpe_ratios, bins=30, alpha=0.7, edgecolor='black')
    plt.xlabel('Sharpe Ratio')
    plt.ylabel('Frequency')
    plt.title('REAL DATA: Sharpe Ratio Distribution Across All Parameter Combinations')
    plt.axvline(x=np.mean(sharpe_ratios), color='red', linestyle='--', label=f'Mean ({np.mean(sharpe_ratios):.3f})')
    plt.axvline(x=0, color='green', linestyle='--', label='Break-even')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.savefig(f"{analysis_dir}/real_sharpe_ratio_distribution.png", dpi=300, bbox_inches='tight')
    plt.close()

    # 2. Parameter Performance Heatmap
    df = pd.DataFrame([{**r['parameters'], 'sharpe_ratio': r['sharpe_ratio']} for r in results])
    plt.figure(figsize=(14, 10))

    pivot_data = df.groupby(['gap_threshold', 'initial_stop_loss'])['sharpe_ratio'].mean().unstack()
    sns.heatmap(pivot_data, annot=True, fmt='.3f', cmap='RdYlGn', center=0)
    plt.title('REAL DATA: Sharpe Ratio by Gap Threshold vs Stop Loss')
    plt.xlabel('Initial Stop Loss')
    plt.ylabel('Gap Threshold')
    plt.savefig(f"{analysis_dir}/real_parameter_performance_heatmap.png", dpi=300, bbox_inches='tight')
    plt.close()

    # 3. PnL Distribution
    plt.figure(figsize=(10, 6))
    total_pnls = [r['total_pnl'] for r in results]
    plt.hist(total_pnls, bins=30, alpha=0.7, edgecolor='black')
    plt.xlabel('Total PnL')
    plt.ylabel('Frequency')
    plt.title('REAL DATA: Total PnL Distribution Across All Parameter Combinations')
    plt.axvline(x=np.mean(total_pnls), color='red', linestyle='--', label=f'Mean ({np.mean(total_pnls):.2f})')
    plt.axvline(x=0, color='green', linestyle='--', label='Break-even')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.savefig(f"{analysis_dir}/real_pnl_distribution.png", dpi=300, bbox_inches='tight')
    plt.close()

    print(f"  Saved 3 real data visualization charts")

def calculate_win_rate(trades):
    """Calculate win rate from trades"""
    if not trades:
        return 0
    winning_trades = sum(1 for t in trades if t['pnl'] > 0)
    return (winning_trades / len(trades)) * 100

def calculate_max_drawdown(trades):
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

def calculate_profit_factor(trades):
    """Calculate profit factor"""
    if not trades:
        return 0

    gross_profit = sum(t['pnl'] for t in trades if t['pnl'] > 0)
    gross_loss = abs(sum(t['pnl'] for t in trades if t['pnl'] < 0))

    return gross_profit / gross_loss if gross_loss > 0 else float('inf')

if __name__ == "__main__":
    generate_real_data_analysis()