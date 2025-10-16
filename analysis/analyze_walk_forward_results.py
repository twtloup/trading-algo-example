"""
Analyze Opening Range Walk-Forward Results
"""
import pandas as pd
import json
from pathlib import Path

results_dir = Path(r"C:\Users\tomlo\coding-projects\dax-trading-project-4\results\opening_range\walk_forward_results_20251003_090034")

print("=" * 100)
print("WALK-FORWARD ANALYSIS - OPENING RANGE STRATEGY")
print("=" * 100)

# Load all three test types
summaries = {
    'core_only': results_dir / "walk_forward_core_only_summary.json",
    'with_trailing': results_dir / "walk_forward_with_trailing_summary.json",
    'full_strategy': results_dir / "walk_forward_full_strategy_summary.json"
}

print("\n" + "=" * 100)
print("SUMMARY COMPARISON - All Three Test Types")
print("=" * 100)

summary_data = {}
for test_type, path in summaries.items():
    with open(path) as f:
        summary_data[test_type] = json.load(f)

# Display comparison table
print(f"\n{'Test Type':<20} {'Avg Train Sharpe':<20} {'Avg Test Sharpe':<20} {'Degradation %':<20}")
print("-" * 100)
for test_type, data in summary_data.items():
    print(f"{test_type:<20} {data['avg_train_sharpe']:<20.4f} {data['avg_test_sharpe']:<20.4f} {data['avg_degradation_pct']:<20.1f}")

print("\n" + "=" * 100)
print("WHAT IS WALK-FORWARD TESTING?")
print("=" * 100)
print("""
Walk-Forward Testing simulates real-world trading by:

1. TRAIN on historical data (in-sample period)
2. OPTIMIZE parameters on the training data
3. TEST on future unseen data (out-of-sample period)
4. REPEAT by "walking forward" through time

Your setup used:
  - Train Period: 12 months
  - Test Period:  3 months
  - Window Type:  Expanding (training window grows each iteration)
  - Total Windows: 20

This tests if the strategy can adapt to changing market conditions.
""")

print("\n" + "=" * 100)
print("DETAILED WALK-FORWARD RESULTS - FULL STRATEGY")
print("=" * 100)

# Load detailed results
wf_df = pd.read_csv(results_dir / "walk_forward_full_strategy.csv")

print(f"\nTotal Windows Tested: {len(wf_df)}")
print(f"Date Range: {wf_df['train_start'].min()} to {wf_df['test_end'].max()}")

# Calculate statistics
positive_test_windows = (wf_df['test_sharpe'] > 0).sum()
negative_test_windows = (wf_df['test_sharpe'] < 0).sum()
improved_windows = (wf_df['test_sharpe'] > wf_df['train_sharpe']).sum()
degraded_windows = (wf_df['test_sharpe'] < wf_df['train_sharpe']).sum()

print(f"\nTest Period Performance:")
print(f"  Positive Sharpe windows: {positive_test_windows}/{len(wf_df)} ({positive_test_windows/len(wf_df)*100:.1f}%)")
print(f"  Negative Sharpe windows: {negative_test_windows}/{len(wf_df)} ({negative_test_windows/len(wf_df)*100:.1f}%)")

print(f"\nTrain vs Test Comparison:")
print(f"  Improved in test:  {improved_windows}/{len(wf_df)} ({improved_windows/len(wf_df)*100:.1f}%)")
print(f"  Degraded in test:  {degraded_windows}/{len(wf_df)} ({degraded_windows/len(wf_df)*100:.1f}%)")

# Show best and worst windows
print(f"\nBest Test Window:")
best_idx = wf_df['test_sharpe'].idxmax()
best = wf_df.loc[best_idx]
print(f"  Window {int(best['window_id'])}: {best['test_start']} to {best['test_end']}")
print(f"  Train Sharpe: {best['train_sharpe']:.4f}, Test Sharpe: {best['test_sharpe']:.4f}")
print(f"  Train P&L: EUR {best['train_pnl']:,.2f}, Test P&L: EUR {best['test_pnl']:,.2f}")

print(f"\nWorst Test Window:")
worst_idx = wf_df['test_sharpe'].idxmin()
worst = wf_df.loc[worst_idx]
print(f"  Window {int(worst['window_id'])}: {worst['test_start']} to {worst['test_end']}")
print(f"  Train Sharpe: {worst['train_sharpe']:.4f}, Test Sharpe: {worst['test_sharpe']:.4f}")
print(f"  Train P&L: EUR {worst['train_pnl']:,.2f}, Test P&L: EUR {worst['test_pnl']:,.2f}")

# Performance degradation analysis
print(f"\n" + "=" * 100)
print("DEGRADATION ANALYSIS")
print("=" * 100)

avg_degradation = wf_df['degradation_pct'].mean()
median_degradation = wf_df['degradation_pct'].median()
print(f"\nAverage Degradation: {avg_degradation:.1f}%")
print(f"Median Degradation:  {median_degradation:.1f}%")

print("\nDegradation Distribution:")
degradation_bins = [
    ("Improved (negative deg)", (wf_df['degradation_pct'] < 0).sum()),
    ("Mild degradation (0-50%)", ((wf_df['degradation_pct'] >= 0) & (wf_df['degradation_pct'] < 50)).sum()),
    ("Moderate degradation (50-200%)", ((wf_df['degradation_pct'] >= 50) & (wf_df['degradation_pct'] < 200)).sum()),
    ("Severe degradation (>200%)", (wf_df['degradation_pct'] >= 200).sum())
]

for label, count in degradation_bins:
    pct = count / len(wf_df) * 100
    print(f"  {label:<35} {count:>3}/{len(wf_df)} ({pct:>5.1f}%)")

# Total P&L analysis
print(f"\n" + "=" * 100)
print("CUMULATIVE P&L")
print("=" * 100)

total_train_pnl = wf_df['train_pnl'].sum()
total_test_pnl = wf_df['test_pnl'].sum()
total_train_trades = wf_df['train_trades'].sum()
total_test_trades = wf_df['test_trades'].sum()

print(f"\nTraining Period (In-Sample):")
print(f"  Total P&L:    EUR {total_train_pnl:,.2f}")
print(f"  Total Trades: {int(total_train_trades)}")
print(f"  Avg P&L/Trade: EUR {total_train_pnl/total_train_trades:,.2f}")

print(f"\nTesting Period (Out-of-Sample):")
print(f"  Total P&L:    EUR {total_test_pnl:,.2f}")
print(f"  Total Trades: {int(total_test_trades)}")
print(f"  Avg P&L/Trade: EUR {total_test_pnl/total_test_trades:,.2f}")

print(f"\nCombined:")
print(f"  Total P&L:    EUR {total_train_pnl + total_test_pnl:,.2f}")
print(f"  Total Trades: {int(total_train_trades + total_test_trades)}")

# Window-by-window results
print(f"\n" + "=" * 100)
print("WINDOW-BY-WINDOW RESULTS")
print("=" * 100)

print(f"\n{'Win':<5} {'Test Period':<25} {'Train Sharpe':<15} {'Test Sharpe':<15} {'Degradation %':<15}")
print("-" * 100)
for _, row in wf_df.iterrows():
    test_period = f"{row['test_start']} to {row['test_end']}"
    degradation_marker = "***" if abs(row['degradation_pct']) > 300 else "**" if abs(row['degradation_pct']) > 200 else "*" if abs(row['degradation_pct']) > 100 else ""
    print(f"{int(row['window_id']):<5} {test_period:<25} {row['train_sharpe']:<15.4f} {row['test_sharpe']:<15.4f} {row['degradation_pct']:<15.1f} {degradation_marker}")

print("\n* = >100% degradation, ** = >200%, *** = >300%")

print("\n" + "=" * 100)
print("KEY INSIGHTS & INTERPRETATION")
print("=" * 100)

print(f"""
1. OVERALL PERFORMANCE:
   - Average TRAIN Sharpe: {summary_data['full_strategy']['avg_train_sharpe']:.4f} (NEGATIVE)
   - Average TEST Sharpe:  {summary_data['full_strategy']['avg_test_sharpe']:.4f} (NEGATIVE)
   - The strategy loses money in BOTH training and testing periods

2. OVERFITTING CHECK:
   - Average degradation: {avg_degradation:.1f}%
   - Test performance is {avg_degradation:.1f}% WORSE than training
   - This suggests SEVERE OVERFITTING or the strategy simply doesn't work

3. CONSISTENCY:
   - Only {positive_test_windows}/{len(wf_df)} windows had positive test Sharpe
   - {negative_test_windows}/{len(wf_df)} windows were negative
   - The strategy is NOT consistently profitable

4. WHAT THIS MEANS:

   *** CRITICAL FINDING ***

   Walk-forward analysis confirms what we saw in the single optimization:
   - The strategy loses money across different time periods
   - Parameters that work in training FAIL in testing
   - The {avg_degradation:.1f}% average degradation is EXTREMELY high

   Healthy strategies typically show:
   - Test Sharpe within 20-50% of train Sharpe
   - Consistent profitability across windows
   - Total positive P&L in both train and test

   This strategy shows NONE of these characteristics.

5. RECOMMENDATION:

   DO NOT TRADE THIS STRATEGY with real money. The walk-forward results
   confirm it is not viable. The negative Sharpe ratios and high degradation
   indicate the strategy has no predictive edge.

   Consider:
   - Completely rethinking the strategy logic
   - Testing on different instruments or timeframes
   - Investigating why opening range breakouts fail on DAX
""")

print("=" * 100)
