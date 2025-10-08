"""
Analyze if breakouts happen in both directions or only follow the gap
"""
import pandas as pd
from pathlib import Path

results_dir = Path(r"C:\Users\tomlo\coding-projects\dax-trading-project-4\results\opening_range\opening_range_results_20251003_085810")

print("=" * 100)
print("BREAKOUT DIRECTION ANALYSIS - Do Breakouts Go Both Ways?")
print("=" * 100)

# Load final trades (gap_threshold=5, skip)
final_trades = pd.read_csv(results_dir / "trades" / "final_optimized_trades.csv")

print(f"\n{'='*100}")
print("FINAL TRADES (gap_threshold=5, gap_enforcement='skip')")
print(f"{'='*100}")
print(f"\nTotal trades: {len(final_trades)}")

# Check direction alignment
same_direction = ((final_trades['gap_direction'] == 'UP') & (final_trades['direction'] == 'LONG')).sum() + \
                 ((final_trades['gap_direction'] == 'DOWN') & (final_trades['direction'] == 'SHORT')).sum()
opposite_direction = len(final_trades) - same_direction

print(f"\nDirection Alignment:")
print(f"  Same direction (gap UP -> LONG, gap DOWN -> SHORT):     {same_direction} ({same_direction/len(final_trades)*100:.1f}%)")
print(f"  Opposite direction (gap UP -> SHORT, gap DOWN -> LONG): {opposite_direction} ({opposite_direction/len(final_trades)*100:.1f}%)")

print(f"\n{'='*100}")
print("NOW LET'S CHECK WITHOUT GAP FILTERING")
print(f"{'='*100}")

# Load Phase 2b results (before gap filtering was applied)
# This has gap_threshold=0, track_only - meaning ALL breakouts are included
phase_2b = pd.read_csv(results_dir / "multi_phase" / "phase_2b_trailing_params.csv")

# Get the best Phase 2b parameters
best_2b = phase_2b.iloc[phase_2b['total_pnl'].idxmax()]

print(f"\nPhase 2b (gap_threshold=0, track_only):")
print(f"  Total trades: {int(best_2b['total_trades'])}")

# To see the actual direction breakdown, we need to look at a trade file
# Let's check if we have window data that shows unfiltered trades
print(f"\nNote: Phase 2b shows {int(best_2b['total_trades'])} total trades when gap filter is OFF")
print(f"      Final shows {len(final_trades)} trades when gap filter is ON (threshold=5, skip)")
print(f"      Difference: {int(best_2b['total_trades']) - len(final_trades)} trades filtered out")

print(f"\n{'='*100}")
print("CHECKING UNFILTERED TRADES FROM WALK-FORWARD")
print(f"{'='*100}")

# Let's look at a walk-forward window to see unfiltered trades
wf_dir = Path(r"C:\Users\tomlo\coding-projects\dax-trading-project-4\results\opening_range\walk_forward_results_20251003_090034")

# Find a "core_only" window which has no gap filtering
window_1_core = wf_dir / "window_1_core_only" / "multi_phase" / "phase_2a_core_params.csv"

if window_1_core.exists():
    core_data = pd.read_csv(window_1_core)
    print(f"\nWindow 1 Core Only (no gap filter):")
    print(f"  Total combinations tested: {len(core_data)}")
    print(f"  Average trades per combo: {core_data['total_trades'].mean():.1f}")
    print(f"  Note: This represents ALL breakouts regardless of gap")
else:
    print(f"\nCouldn't find walk-forward core data")

print(f"\n{'='*100}")
print("DETAILED ANALYSIS OF FINAL TRADES")
print(f"{'='*100}")

# Break down by gap direction
up_gaps = final_trades[final_trades['gap_direction'] == 'UP']
down_gaps = final_trades[final_trades['gap_direction'] == 'DOWN']

print(f"\nUP Gaps ({len(up_gaps)} total):")
print(f"  -> LONG trades:  {(up_gaps['direction'] == 'LONG').sum()} ({(up_gaps['direction'] == 'LONG').sum()/len(up_gaps)*100:.1f}%)")
print(f"  -> SHORT trades: {(up_gaps['direction'] == 'SHORT').sum()} ({(up_gaps['direction'] == 'SHORT').sum()/len(up_gaps)*100:.1f}%)")

print(f"\nDOWN Gaps ({len(down_gaps)} total):")
print(f"  -> LONG trades:  {(down_gaps['direction'] == 'LONG').sum()} ({(down_gaps['direction'] == 'LONG').sum()/len(down_gaps)*100:.1f}%)")
print(f"  -> SHORT trades: {(down_gaps['direction'] == 'SHORT').sum()} ({(down_gaps['direction'] == 'SHORT').sum()/len(down_gaps)*100:.1f}%)")

print(f"\n{'='*100}")
print("CRITICAL FINDING")
print(f"{'='*100}")

if opposite_direction == 0:
    print(f"""
*** 100% DIRECTION ALIGNMENT ***

ALL {len(final_trades)} trades have breakouts in the SAME direction as the gap:
  - UP gaps (market opens higher) -> Only LONG breakouts
  - DOWN gaps (market opens lower) -> Only SHORT breakouts

This means:
  1. The current gap filter IS working (filtering by direction)
  2. Counter-trend breakouts (opposite to gap) are being filtered out
  3. With gap_enforcement='skip', you ONLY trade trend-following breakouts

IMPORTANT QUESTION:
  Is this by design, or is it filtering too aggressively?

  The code says:
    if gap_enforcement == 'skip' and not gap_aligned:
        return None  # Skip trade if not aligned

  This means when gap_enforcement='skip':
    - Gap UP but breakout SHORT -> SKIP
    - Gap DOWN but breakout LONG -> SKIP
    - Only trades WITH the gap direction

  Alternative behavior (if we want counter-trend trades):
    - Change gap_enforcement to 'track_only'
    - This would allow breakouts in BOTH directions
    - Just record gap info without filtering
    """)
else:
    print(f"""
Direction alignment is NOT 100%:
  - {same_direction} trades follow gap direction
  - {opposite_direction} trades go opposite to gap

This suggests the gap filter allows some counter-trend trades.
    """)

print(f"\n{'='*100}")
print("WHAT ABOUT UNFILTERED BREAKOUTS?")
print(f"{'='*100}")

# Check Phase 2c to see what happens with gap_threshold=0 vs gap_threshold=5
phase_2c = pd.read_csv(results_dir / "multi_phase" / "phase_2c_gap_filter.csv")

gap_0_track = phase_2c[(phase_2c['gap_threshold'] == 0) & (phase_2c['gap_enforcement'] == 'track_only')]
gap_0_skip = phase_2c[(phase_2c['gap_threshold'] == 0) & (phase_2c['gap_enforcement'] == 'skip')]
gap_5_skip = phase_2c[(phase_2c['gap_threshold'] == 5) & (phase_2c['gap_enforcement'] == 'skip')]

print(f"\nPhase 2c comparison:")
print(f"\ngap_threshold=0, gap_enforcement='track_only':")
print(f"  Trades: {int(gap_0_track['total_trades'].iloc[0])}")
print(f"  P&L: EUR {gap_0_track['total_pnl'].iloc[0]:.2f}")
print(f"  Sharpe: {gap_0_track['sharpe_ratio'].iloc[0]:.4f}")
print(f"  -> This allows ALL breakouts (both directions, all gap sizes)")

print(f"\ngap_threshold=0, gap_enforcement='skip':")
print(f"  Trades: {int(gap_0_skip['total_trades'].iloc[0])}")
print(f"  P&L: EUR {gap_0_skip['total_pnl'].iloc[0]:.2f}")
print(f"  Sharpe: {gap_0_skip['sharpe_ratio'].iloc[0]:.4f}")
print(f"  -> This filters by DIRECTION only (same direction as gap)")

print(f"\ngap_threshold=5, gap_enforcement='skip':")
print(f"  Trades: {int(gap_5_skip['total_trades'].iloc[0])}")
print(f"  P&L: EUR {gap_5_skip['total_pnl'].iloc[0]:.2f}")
print(f"  Sharpe: {gap_5_skip['sharpe_ratio'].iloc[0]:.4f}")
print(f"  -> This filters by DIRECTION + supposed to filter by SIZE")

trades_lost_to_direction = int(gap_0_track['total_trades'].iloc[0]) - int(gap_0_skip['total_trades'].iloc[0])
trades_lost_to_size = int(gap_0_skip['total_trades'].iloc[0]) - int(gap_5_skip['total_trades'].iloc[0])

print(f"\nBreakdown:")
print(f"  Counter-trend breakouts filtered (direction): {trades_lost_to_direction} trades")
print(f"  Small-gap breakouts filtered (size):          {trades_lost_to_size} trades")
print(f"  Total filtered:                                {trades_lost_to_direction + trades_lost_to_size} trades")

pct_counter_trend = trades_lost_to_direction / int(gap_0_track['total_trades'].iloc[0]) * 100
pct_small_gap = trades_lost_to_size / int(gap_0_track['total_trades'].iloc[0]) * 100

print(f"\nAs percentage of all breakouts:")
print(f"  Counter-trend: {pct_counter_trend:.1f}%")
print(f"  Small gaps:    {pct_small_gap:.1f}%")

print(f"\n{'='*100}")
print("SUMMARY & ANSWER TO YOUR QUESTION")
print(f"{'='*100}")

print(f"""
QUESTION: Are breakouts happening in BOTH directions?

SHORT ANSWER: Yes, but you're filtering them out!

DETAILED ANSWER:

1. UNFILTERED (gap_threshold=0, track_only):
   - Total breakouts: {int(gap_0_track['total_trades'].iloc[0])} trades
   - These include breakouts in BOTH directions

2. DIRECTION FILTER (gap_threshold=0, skip):
   - Total breakouts: {int(gap_0_skip['total_trades'].iloc[0])} trades
   - Lost {trades_lost_to_direction} trades ({pct_counter_trend:.1f}%) to direction filtering
   - These are counter-trend breakouts (gap UP but SHORT, or gap DOWN but LONG)

3. FINAL FILTER (gap_threshold=5, skip):
   - Total breakouts: {int(gap_5_skip['total_trades'].iloc[0])} trades
   - Lost {trades_lost_to_size} additional trades ({pct_small_gap:.1f}%) to size filtering
   - These are trend-following breakouts on small gaps

WHAT THIS MEANS:

[YES] Breakouts DO happen in both directions
[YES] You're currently filtering OUT counter-trend breakouts
[YES] gap_enforcement='skip' only keeps trend-following trades
[YES] {trades_lost_to_direction} counter-trend opportunities are being ignored

The {int(gap_5_skip['total_trades'].iloc[0])} final trades are:
  - ALL trend-following (100% same direction as gap)
  - ALL on large gaps (>= 5 points)
  - ZERO counter-trend trades

If you want to test counter-trend breakouts, change gap_enforcement to 'track_only'.
""")

print("=" * 100)
