"""
Analyze Opening Range optimization results to show parameter evolution.
"""
import pandas as pd
import os
from pathlib import Path

# Path to results
results_dir = Path(r"C:\Users\tomlo\coding-projects\dax-trading-project-4\results\opening_range\opening_range_results_20251003_085810")

print("=" * 80)
print("OPENING RANGE OPTIMIZATION RESULTS ANALYSIS")
print("=" * 80)

# Load final optimized parameters
final_params_path = results_dir / "multi_phase" / "final_optimized_params.json"
if final_params_path.exists():
    import json
    with open(final_params_path, 'r') as f:
        final_params = json.load(f)

    print("\nFINAL OPTIMIZED PARAMETERS:")
    print("-" * 80)
    print(f"Range Candles:       {final_params['range_candles']}")
    print(f"Entry Offset:        {final_params['entry_offset']}")
    print(f"Stop Loss:           {final_params['stop_loss']}")
    print(f"Risk/Reward Ratio:   {final_params['risk_reward_ratio']}")
    print(f"Trailing Type:       {final_params['trailing_type']}")
    print(f"Trailing Activation: {final_params['trailing_activation']}")
    print(f"Trailing Percentage: {final_params.get('trailing_percentage', 'N/A')}")
    print(f"Gap Threshold:       {final_params['gap_threshold']}")
    print(f"Gap Enforcement:     {final_params['gap_enforcement']}")

    print(f"\nPERFORMANCE METRICS:")
    print("-" * 80)
    print(f"Total Trades:        {final_params['total_trades']}")
    print(f"Total P&L:           €{final_params['total_pnl']:.2f}")
    print(f"Sharpe Ratio:        {final_params['sharpe_ratio']:.4f}")
    print(f"Win Rate:            {final_params['win_rate']:.2f}%")
    print(f"Profit Factor:       {final_params['profit_factor']:.4f}")
    print(f"Max Drawdown:        €{final_params['max_drawdown']:.2f}")
    print(f"Avg P&L per Trade:   €{final_params['avg_pnl']:.2f}")

# Analyze each optimization phase
print("\n" + "=" * 80)
print("MULTI-PHASE OPTIMIZATION PROGRESSION")
print("=" * 80)

phases = [
    ("Phase 2a: Core Parameters", "phase_2a_core_params.csv"),
    ("Phase 2b: Trailing Stop", "phase_2b_trailing_params.csv"),
    ("Phase 2c: Gap Filter", "phase_2c_gap_filter.csv"),
]

for phase_name, filename in phases:
    file_path = results_dir / "multi_phase" / filename

    if not file_path.exists():
        print(f"\nWARNING: {phase_name}: File not found")
        continue

    print(f"\n{phase_name}")
    print("-" * 80)

    df = pd.read_csv(file_path)

    # Show what was being optimized
    print(f"Combinations tested: {len(df)}")

    # Find best and worst
    best_idx = df['total_pnl'].idxmax()
    worst_idx = df['total_pnl'].idxmin()

    best = df.loc[best_idx]
    worst = df.loc[worst_idx]

    print(f"\nBest performance:  €{best['total_pnl']:,.2f} (Sharpe: {best['sharpe_ratio']:.3f}, Win Rate: {best['win_rate']:.1f}%)")
    print(f"Worst performance: €{worst['total_pnl']:,.2f} (Sharpe: {worst['sharpe_ratio']:.3f}, Win Rate: {worst['win_rate']:.1f}%)")

    # Show key parameter values for best result
    if "Phase 2a" in phase_name:
        print(f"\nBest params: range_candles={best['range_candles']}, entry_offset={best['entry_offset']}, "
              f"stop_loss={best['stop_loss']}, RR={best['risk_reward_ratio']}")
    elif "Phase 2b" in phase_name:
        print(f"\nBest params: trailing_type={best['trailing_type']}, "
              f"activation={best.get('trailing_activation', 'N/A')}, "
              f"percentage={best.get('trailing_percentage', 'N/A')}")
    elif "Phase 2c" in phase_name:
        print(f"\nBest params: gap_threshold={best['gap_threshold']}, "
              f"gap_enforcement={best['gap_enforcement']}")

    # Show parameter ranges tested
    print(f"\nParameter ranges tested:")
    for col in df.columns:
        if col not in ['total_trades', 'total_pnl', 'sharpe_ratio', 'win_rate',
                       'profit_factor', 'max_drawdown', 'avg_pnl', 'trailing_distance']:
            unique_vals = df[col].unique()
            if len(unique_vals) <= 10:
                print(f"  {col}: {sorted([v for v in unique_vals if pd.notna(v)])}")

# Check if there's validation data
print("\n" + "=" * 80)
print("VALIDATION RESULTS")
print("=" * 80)

validation_path = results_dir / "validation" / "permutation_test_results.json"
if validation_path.exists():
    with open(validation_path, 'r') as f:
        validation = json.load(f)

    print(f"\nPermutation Test Results:")
    print(f"  Actual Sharpe Ratio:     {validation.get('actual_sharpe', 'N/A')}")
    print(f"  Mean Random Sharpe:      {validation.get('mean_random_sharpe', 'N/A')}")
    print(f"  P-value:                 {validation.get('p_value', 'N/A')}")
    print(f"  Statistically Significant: {validation.get('is_significant', 'N/A')}")
else:
    print("\nWARNING: No permutation test results found")

print("\n" + "=" * 80)
print("KEY INSIGHTS")
print("=" * 80)

print("""
*** STRATEGY PERFORMANCE WARNING ***

The optimization results show NEGATIVE P&L across all tested parameters:
- Final P&L: €-2,671.58 (negative)
- Sharpe Ratio: -0.86 (negative)
- Profit Factor: 0.88 (below 1.0 = losing more than winning)
- Win Rate: 32.8% (less than 1 in 3 trades profitable)

This suggests the Opening Range strategy, as currently configured, is NOT
profitable on the test data. The optimizer found the "best" losing parameters,
but all parameter combinations resulted in losses.

Recommendations:
1. Review the strategy logic - there may be a fundamental issue
2. Check if gap filtering is appropriate for this strategy
3. Consider different parameter ranges or strategy variations
4. Analyze the trade log to understand why trades are losing
5. Consider if the market regime during the test period was unsuitable
""")

print("=" * 80)
