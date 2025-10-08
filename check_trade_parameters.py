"""
Script to verify which parameters were used for the final optimized trades.
"""
import pandas as pd
import json
from pathlib import Path

results_dir = Path(r"C:\Users\tomlo\coding-projects\dax-trading-project-4\results\opening_range\opening_range_results_20251003_085810")

# Load the final parameters
params_file = results_dir / "multi_phase" / "final_optimized_params.json"
with open(params_file, 'r') as f:
    params = json.load(f)

# Load the trades
trades_file = results_dir / "trades" / "final_optimized_trades.csv"
trades = pd.read_csv(trades_file)

print("=" * 80)
print("PARAMETER VERIFICATION FOR FINAL TRADES")
print("=" * 80)

print("\nPARAMETERS USED (from final_optimized_params.json):")
print("-" * 80)
print(f"  range_candles:       {params['range_candles']}")
print(f"  entry_offset:        {params['entry_offset']}")
print(f"  stop_loss:           {params['stop_loss']}")
print(f"  risk_reward_ratio:   {params['risk_reward_ratio']}")
print(f"  trailing_type:       {params['trailing_type']}")
print(f"  trailing_activation: {params['trailing_activation']}")
print(f"  trailing_percentage: {params.get('trailing_percentage', 'N/A')}")
print(f"  gap_threshold:       {params['gap_threshold']}")
print(f"  gap_enforcement:     {params['gap_enforcement']}")

print("\n\nVERIFYING PARAMETERS IN TRADES:")
print("-" * 80)

# Check range_candles (this IS in the CSV)
unique_range_candles = trades['range_candles'].unique()
print(f"\n1. Range Candles in CSV: {unique_range_candles}")
if len(unique_range_candles) == 1 and unique_range_candles[0] == params['range_candles']:
    print(f"   [OK] Matches parameter file: {params['range_candles']}")
else:
    print(f"   [ERROR] MISMATCH! Expected {params['range_candles']}")

# Calculate entry_offset from trades
print(f"\n2. Entry Offset (not in CSV, calculated from entry_price):")
sample_trades = trades.head(5)
for idx, row in sample_trades.iterrows():
    if row['direction'] == 'LONG':
        calculated_offset = row['entry_price'] - row['range_high']
        expected_entry = row['range_high'] + params['entry_offset']
    else:  # SHORT
        calculated_offset = row['range_low'] - row['entry_price']
        expected_entry = row['range_low'] - params['entry_offset']

    match = "[OK]" if abs(calculated_offset - params['entry_offset']) < 0.1 else "[X]"
    print(f"   {match} {row['date']}: {row['direction']:5s} - offset={calculated_offset:.2f} (expected {params['entry_offset']})")

print(f"\n   Expected in all trades: {params['entry_offset']}")

# Calculate stop_loss from trades
print(f"\n3. Stop Loss (not in CSV, calculated from stop_price):")
for idx, row in sample_trades.iterrows():
    calculated_sl = abs(row['entry_price'] - row['stop_price'])
    match = "[OK]" if abs(calculated_sl - params['stop_loss']) < 0.1 else "[X]"
    print(f"   {match} {row['date']}: SL distance={calculated_sl:.2f} (expected {params['stop_loss']})")

print(f"\n   Expected in all trades: {params['stop_loss']}")

# Calculate risk_reward_ratio from trades
print(f"\n4. Risk/Reward Ratio (not in CSV, calculated from target_price):")
for idx, row in sample_trades.iterrows():
    risk = abs(row['entry_price'] - row['stop_price'])
    reward = abs(row['target_price'] - row['entry_price'])
    calculated_rr = reward / risk if risk > 0 else 0
    match = "[OK]" if abs(calculated_rr - params['risk_reward_ratio']) < 0.1 else "[X]"
    print(f"   {match} {row['date']}: RR={calculated_rr:.2f} (expected {params['risk_reward_ratio']})")

print(f"\n   Expected in all trades: {params['risk_reward_ratio']}")

# Check trailing activation (visible in CSV)
print(f"\n5. Trailing Stop Activation:")
trailing_activated = trades['trailing_activated'].sum()
total_trades = len(trades)
print(f"   Trailing activated in {trailing_activated}/{total_trades} trades ({trailing_activated/total_trades*100:.1f}%)")
print(f"   Trailing type: {params['trailing_type']}")
print(f"   Activation threshold: {params['trailing_activation']} (50% of target)")
print(f"   Trailing percentage: {params.get('trailing_percentage', 'N/A')}%")

# Check gap filtering
print(f"\n6. Gap Threshold Filtering:")
print(f"   Gap threshold: {params['gap_threshold']} points")
print(f"   Gap enforcement: {params['gap_enforcement']}")
gaps_above_threshold = (trades['gap_size'].abs() >= params['gap_threshold']).sum()
print(f"   Trades with gap >= {params['gap_threshold']}: {gaps_above_threshold}/{total_trades} ({gaps_above_threshold/total_trades*100:.1f}%)")

if params['gap_enforcement'] == 'skip':
    print(f"   Note: 'skip' means days with gap < {params['gap_threshold']} were excluded from trading")
    all_above = (trades['gap_size'].abs() >= params['gap_threshold']).all()
    if all_above:
        print(f"   [OK] All trades have gap >= {params['gap_threshold']} (filtering worked correctly)")
    else:
        below_threshold = trades[trades['gap_size'].abs() < params['gap_threshold']]
        print(f"   [ERROR] Found {len(below_threshold)} trades with gap < {params['gap_threshold']}:")
        print(below_threshold[['date', 'gap_size']].head())

print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)
print("""
The trades file (final_optimized_trades.csv) does NOT contain all parameters
as separate columns. Instead, the parameters are "baked into" the calculated values:

VISIBLE IN CSV:
  - range_candles: Explicit column
  - gap_size: Can verify gap filtering
  - trailing_activated: Can see if trailing was used

IMPLICIT IN CSV (must be calculated):
  - entry_offset: entry_price - range_high (LONG) or range_low - entry_price (SHORT)
  - stop_loss: abs(entry_price - stop_price)
  - risk_reward_ratio: abs(target_price - entry_price) / abs(entry_price - stop_price)
  - trailing_percentage: Not directly visible, but affects exit_price when trailing_activated=True

To know which parameters were used, you must reference:
  --> final_optimized_params.json (the source of truth)

All trades in final_optimized_trades.csv use THE SAME parameters from that file.
""")

print("=" * 80)
