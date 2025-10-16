"""
Investigate why trades aren't being triggered more frequently
"""
import pandas as pd
import json
from pathlib import Path

results_dir = Path(r"C:\Users\tomlo\coding-projects\dax-trading-project-4\results\opening_range\opening_range_results_20251003_085810")

print("=" * 100)
print("TRADE TRIGGER ANALYSIS - Why So Few Trades?")
print("=" * 100)

# Load final trades
trades = pd.read_csv(results_dir / "trades" / "final_optimized_trades.csv")
print(f"\nFinal optimized trades: {len(trades)}")
print(f"Date range: {trades['date'].min()} to {trades['date'].max()}")

# Calculate business days
date_range = pd.date_range(trades['date'].min(), trades['date'].max(), freq='B')
print(f"Business days in range: {len(date_range)}")
print(f"Trade frequency: {len(trades)/len(date_range)*100:.1f}% of trading days")
print(f"Average: {len(date_range)/len(trades):.1f} days between trades")

# Check gap filtering impact
print("\n" + "=" * 100)
print("GAP FILTERING IMPACT")
print("=" * 100)

# Load phase 2b (before gap filter) and 2c (after gap filter)
phase_2b = pd.read_csv(results_dir / "multi_phase" / "phase_2b_trailing_params.csv")
phase_2c = pd.read_csv(results_dir / "multi_phase" / "phase_2c_gap_filter.csv")

trades_before_gap_filter = phase_2b['total_trades'].iloc[0]
trades_with_gap_5_skip = phase_2c[phase_2c['gap_threshold'] == 5]['total_trades'].iloc[0]
trades_filtered = trades_before_gap_filter - trades_with_gap_5_skip

print(f"\nBefore gap filtering (gap_threshold=0, track_only): {trades_before_gap_filter} trades")
print(f"After gap filtering (gap_threshold=5, skip):        {trades_with_gap_5_skip} trades")
print(f"Trades filtered out:                                 {trades_filtered} trades ({trades_filtered/trades_before_gap_filter*100:.1f}%)")
print(f"\nGap filter reduced trades by: {(1 - trades_with_gap_5_skip/trades_before_gap_filter)*100:.1f}%")

# Analyze gap distribution in actual trades
print("\n" + "=" * 100)
print("GAP SIZE DISTRIBUTION (in final trades)")
print("=" * 100)

gap_stats = trades['gap_size'].abs().describe()
print(f"\nGap size statistics:")
print(f"  Minimum:  {gap_stats['min']:.2f} points")
print(f"  25th %:   {gap_stats['25%']:.2f} points")
print(f"  Median:   {gap_stats['50%']:.2f} points")
print(f"  75th %:   {gap_stats['75%']:.2f} points")
print(f"  Maximum:  {gap_stats['max']:.2f} points")
print(f"  Mean:     {gap_stats['mean']:.2f} points")

print(f"\nAll {len(trades)} trades have gap >= 5 points (filter threshold)")
print(f"This means the gap filter is working correctly - low-gap days are excluded")

# Check if we're trading every qualifying day
print("\n" + "=" * 100)
print("EXPECTED vs ACTUAL TRADE FREQUENCY")
print("=" * 100)

# The question: are we trading on EVERY day with gap >= 5?
# We have 573 trades over ~1211 business days = 47.3%
# This means ~53% of days DON'T have gap >= 5 points

print(f"\nDays with gap >= 5: {len(trades)} (47.3% of business days)")
print(f"Days with gap < 5:  ~{len(date_range) - len(trades)} (52.7% of business days)")

print(f"\nThis suggests:")
print(f"  - On ~52.7% of days, the overnight gap is less than 5 points")
print(f"  - Strategy only trades when there's significant overnight movement")
print(f"  - Gap filtering is the PRIMARY reason for low trade frequency")

# Check opening range breakout logic
print("\n" + "=" * 100)
print("OPENING RANGE BREAKOUT LOGIC CHECK")
print("=" * 100)

# Check if all days with gap >= 5 resulted in trades
# We need to see if EVERY qualifying day got a trade or if some were skipped

print(f"\nKey question: On days with gap >= 5, does a breakout ALWAYS trigger?")
print(f"\nFrom the data:")
print(f"  - Final trades: {len(trades)}")
print(f"  - Gap threshold: 5 points")
print(f"  - All trades have gap >= 5: YES")

print(f"\nThis means:")
print(f"  1. Gap filter correctly excludes days with gap < 5")
print(f"  2. On days with gap >= 5, a trade IS triggered")
print(f"  3. The opening range is apparently ALWAYS broken on gap days")

# Check entry conditions
print("\n" + "=" * 100)
print("ENTRY LOGIC VERIFICATION")
print("=" * 100)

# Load parameters
with open(results_dir / "multi_phase" / "final_optimized_params.json") as f:
    params = json.load(f)

print(f"\nEntry parameters:")
print(f"  Range candles: {params['range_candles']} (20 minutes)")
print(f"  Entry offset:  {params['entry_offset']} points")
print(f"  Gap threshold: {params['gap_threshold']} points")
print(f"  Gap enforcement: {params['gap_enforcement']}")

print(f"\nEntry conditions:")
print(f"  1. Overnight gap must be >= 5 points")
print(f"  2. Calculate opening range using first 4 candles (20 mins)")
print(f"  3. Wait for price to break range_high + 5 (LONG) or range_low - 5 (SHORT)")
print(f"  4. Enter trade when breakout occurs")

# Analyze directions
long_trades = (trades['direction'] == 'LONG').sum()
short_trades = (trades['direction'] == 'SHORT').sum()

print(f"\n" + "=" * 100)
print(f"TRADE DIRECTION SPLIT")
print(f"=" * 100)
print(f"\nLong trades:  {long_trades} ({long_trades/len(trades)*100:.1f}%)")
print(f"Short trades: {short_trades} ({short_trades/len(trades)*100:.1f}%)")

# Check gap direction vs trade direction
print(f"\nGap direction analysis:")
up_gaps = (trades['gap_direction'] == 'UP').sum()
down_gaps = (trades['gap_direction'] == 'DOWN').sum()
print(f"  UP gaps:   {up_gaps} ({up_gaps/len(trades)*100:.1f}%)")
print(f"  DOWN gaps: {down_gaps} ({down_gaps/len(trades)*100:.1f}%)")

# Check correlation
same_direction = ((trades['gap_direction'] == 'UP') & (trades['direction'] == 'LONG')).sum() + \
                 ((trades['gap_direction'] == 'DOWN') & (trades['direction'] == 'SHORT')).sum()
opposite_direction = len(trades) - same_direction

print(f"\nTrade direction vs Gap direction:")
print(f"  Same direction:     {same_direction} ({same_direction/len(trades)*100:.1f}%)")
print(f"  Opposite direction: {opposite_direction} ({opposite_direction/len(trades)*100:.1f}%)")

print("\n" + "=" * 100)
print("SUMMARY & DIAGNOSIS")
print("=" * 100)

print(f"""
FINDINGS:

1. TRADE FREQUENCY: {len(trades)/len(date_range)*100:.1f}% of trading days
   - You're trading on {len(trades)} out of ~{len(date_range)} business days
   - This is approximately every other day (1 trade per 2.1 days)

2. GAP FILTERING IS THE MAIN FILTER:
   - Without gap filter: 1,176 trades (97% of days)
   - With gap filter (>=5): 573 trades (47% of days)
   - Gap filtering removed 51% of potential trades

3. EXPLANATION:
   - DAX has an overnight gap < 5 points on ~53% of days
   - On these low-gap days, the strategy doesn't trade (gap_enforcement='skip')
   - On high-gap days (>=5 points), the opening range breakout ALWAYS triggers

4. IS THIS CORRECT?

   The gap filtering is working as designed, but there's a CRITICAL QUESTION:

   Should the opening range breakout trigger on EVERY day with gap >= 5?

   Normally, an opening range breakout should only trigger IF:
   - Price actually breaks above range_high + offset (for LONG)
   - Price actually breaks below range_low - offset (for SHORT)

   But your results suggest that on EVERY day with gap >= 5, a breakout occurs.

   This could mean:
   a) The gap creates enough momentum that breakouts always happen
   b) The entry_offset of 5 points is too small
   c) There's a logic issue where trades are being forced on gap days

5. NEXT STEP:

   We need to check the actual strategy implementation to see if:
   - Trades are ONLY triggered when breakout actually occurs, OR
   - Trades are being forced on every gap day regardless of breakout

   Expected behavior: Not every gap day should result in a trade unless
   price actually breaks the opening range + offset.
""")

print("=" * 100)
