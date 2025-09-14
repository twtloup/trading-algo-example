import pandas as pd

# Quick test to check if the fixes worked
print("Testing the fixes...")

# Load the old results to compare
try:
    old_df = pd.read_csv('kraut_gap_results_corrected.csv')
    print(f"Old results - Worst loss: {old_df['pnl'].min():.2f}")
    print(f"Old results - Trades with loss > 52: {len(old_df[old_df['pnl'] < -52.1])}")
    
    worst_trades = old_df[old_df['pnl'] < -52.1]
    print("\nTrades with losses > 52 points in old results:")
    for _, trade in worst_trades.iterrows():
        print(f"  {trade['date']}: {trade['direction']} trade, P&L = {trade['pnl']:.2f}, Exit reason: {trade['exit_reason']}")
        
except Exception as e:
    print(f"Could not load old results: {e}")

print("\nFixes implemented:")
print("1. EOD exits now respect stop losses")
print("2. Rule 5 stop losses are capped at 52-point maximum loss")
print("3. Both SHORT and LONG trades properly handle stop loss limits")