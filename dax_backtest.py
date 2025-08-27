#!/usr/bin/env python3
"""
DAX Kraut Gap Trading Strategy Backtest

This script implements the Kraut Gap DAX trading strategy as specified:
- Trades gaps of 15+ points in opposite direction
- Entry: 2 points above/below first 5-min candle high/low
- Exit: 2 points before gap fully closes
- Stop loss: 52 points initially, with 11am GMT rules
- Uses ASK prices for entries, BID prices for exits
- Trading hours: 8AM-4:30PM GMT (9AM-5:30PM local time)
"""

import pandas as pd
import numpy as np
from datetime import datetime, time, timedelta
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

class DaxBacktest:
    def __init__(self, ask_file: str, bid_file: str):
        """Initialize backtest with ASK and BID data files."""
        print("Loading data files...")
        
        # Load ASK and BID data
        self.ask_data = pd.read_csv(ask_file)
        self.bid_data = pd.read_csv(bid_file)
        
        # Parse timestamps (DD.MM.YYYY format)
        self.ask_data['timestamp'] = pd.to_datetime(self.ask_data['Local time'], dayfirst=True)
        self.bid_data['timestamp'] = pd.to_datetime(self.bid_data['Local time'], dayfirst=True)
        
        # Sort by timestamp
        self.ask_data = self.ask_data.sort_values('timestamp').reset_index(drop=True)
        self.bid_data = self.bid_data.sort_values('timestamp').reset_index(drop=True)
        
        print(f"Loaded {len(self.ask_data)} ASK records and {len(self.bid_data)} BID records")
        print(f"Date range: {self.ask_data['timestamp'].min()} to {self.ask_data['timestamp'].max()}")
        
        # Filter for trading hours (8AM-4:30PM GMT, which is 9AM-5:30PM GMT+0100)
        self.ask_data = self._filter_trading_hours(self.ask_data)
        self.bid_data = self._filter_trading_hours(self.bid_data)
        
        print(f"After filtering trading hours: {len(self.ask_data)} ASK records, {len(self.bid_data)} BID records")
        
        # Prepare daily data for gap analysis
        self._prepare_daily_data()
        
        # Track trades
        self.trades = []
        
    def _filter_trading_hours(self, data: pd.DataFrame) -> pd.DataFrame:
        """Filter data to DAX trading hours (8AM-4:30PM GMT = 9AM-5:30PM local time)."""
        data = data.copy()
        data['time'] = data['timestamp'].dt.time
        
        # DAX trading hours: 9:00 AM to 5:30 PM local time (GMT+0100)
        start_time = time(9, 0)
        end_time = time(17, 30)
        
        mask = (data['time'] >= start_time) & (data['time'] <= end_time)
        return data[mask].reset_index(drop=True)
    
    def _prepare_daily_data(self):
        """Prepare daily closing and opening prices for gap analysis."""
        print("Preparing daily data for gap analysis...")
        
        # Group by date
        self.ask_data['date'] = self.ask_data['timestamp'].dt.date
        self.bid_data['date'] = self.bid_data['timestamp'].dt.date
        
        # Get daily open/close for ASK data (for entries)
        ask_daily = self.ask_data.groupby('date').agg({
            'Open': 'first',  # First candle open = daily open
            'Close': 'last'   # Last candle close = daily close
        }).rename(columns={'Open': 'daily_open_ask', 'Close': 'daily_close_ask'})
        
        # Get daily open/close for BID data (for exits)  
        bid_daily = self.bid_data.groupby('date').agg({
            'Open': 'first',
            'Close': 'last'
        }).rename(columns={'Open': 'daily_open_bid', 'Close': 'daily_close_bid'})
        
        # Combine and calculate gaps
        self.daily_data = ask_daily.join(bid_daily, how='inner')
        self.daily_data['prev_close_bid'] = self.daily_data['daily_close_bid'].shift(1)
        self.daily_data['gap'] = self.daily_data['daily_open_ask'] - self.daily_data['prev_close_bid']
        
        # Remove first day (no previous close)
        self.daily_data = self.daily_data.dropna()
        
        print(f"Daily data prepared for {len(self.daily_data)} trading days")
        print(f"Gap statistics:\nMean: {self.daily_data['gap'].mean():.2f}\nStd: {self.daily_data['gap'].std():.2f}")
        print(f"Max gap: {self.daily_data['gap'].max():.2f}\nMin gap: {self.daily_data['gap'].min():.2f}")
    
    def _get_first_candle_of_day(self, date, data_type='ask') -> Optional[pd.Series]:
        """Get the first 5-minute candle of the trading day."""
        data = self.ask_data if data_type == 'ask' else self.bid_data
        day_data = data[data['date'] == date]
        
        if len(day_data) == 0:
            return None
            
        return day_data.iloc[0]
    
    def _is_trading_hours(self, timestamp: datetime) -> bool:
        """Check if timestamp is within DAX trading hours."""
        time_only = timestamp.time()
        return time(9, 0) <= time_only <= time(17, 30)
    
    def _get_price_at_time(self, target_time: datetime, data_type='ask') -> Optional[float]:
        """Get price at specific time (or closest available)."""
        data = self.ask_data if data_type == 'ask' else self.bid_data
        
        # Find closest timestamp
        time_diffs = abs(data['timestamp'] - target_time)
        closest_idx = time_diffs.idxmin()
        closest_time = data.loc[closest_idx, 'timestamp']
        
        # Only accept if within 5 minutes
        if abs((closest_time - target_time).total_seconds()) <= 300:
            return data.loc[closest_idx, 'Close']
        
        return None
    
    def run_backtest(self):
        """Run the complete backtest following Kraut Gap strategy rules."""
        print("\n" + "="*60)
        print("RUNNING DAX KRAUT GAP STRATEGY BACKTEST")
        print("="*60)
        
        # Find tradeable gaps (15+ points)
        tradeable_days = self.daily_data[abs(self.daily_data['gap']) >= 15]
        print(f"\nFound {len(tradeable_days)} days with gaps >= 15 points")
        
        for date, row in tradeable_days.iterrows():
            gap = row['gap']
            prev_close = row['prev_close_bid']
            current_open = row['daily_open_ask']
            
            print(f"\n--- Analyzing {date} (Gap: {gap:.1f}) ---")
            
            # Determine trade direction (opposite to gap)
            is_short = gap > 0  # Gap up -> trade short
            trade_direction = "SHORT" if is_short else "LONG"
            
            # Get first 5-minute candle
            first_candle = self._get_first_candle_of_day(date, 'ask')
            if first_candle is None:
                print("No data for first candle - skipping")
                continue
                
            first_candle_high = first_candle['High']
            first_candle_low = first_candle['Low']
            
            # Calculate entry price (ASK prices)
            if is_short:
                entry_price = first_candle_low - 2  # Short: 2 points below low
            else:
                entry_price = first_candle_high + 2  # Long: 2 points above high
            
            # Calculate target exit (2 points before gap closes)
            if is_short:
                target_exit = prev_close + 2  # Close gap from above
            else:
                target_exit = prev_close - 2  # Close gap from below
            
            # Calculate initial stop loss (52 points from entry)
            if is_short:
                initial_stop = entry_price + 52
            else:
                initial_stop = entry_price - 52
            
            # Simulate the trade
            trade_result = self._simulate_trade(
                date, entry_price, target_exit, initial_stop, 
                is_short, gap, prev_close, current_open,
                first_candle_high, first_candle_low
            )
            
            if trade_result:
                self.trades.append(trade_result)
        
        print(f"\n" + "="*60)
        print(f"BACKTEST COMPLETE - {len(self.trades)} trades executed")
        print("="*60)
    
    def _simulate_trade(self, date, entry_price: float, target_exit: float, 
                       initial_stop: float, is_short: bool, gap: float,
                       prev_close: float, current_open: float,
                       first_candle_high: float, first_candle_low: float) -> Optional[Dict]:
        """Simulate individual trade execution with 11am GMT rules."""
        
        # Get intraday data for this date
        day_ask = self.ask_data[self.ask_data['date'] == date].copy()
        day_bid = self.bid_data[self.bid_data['date'] == date].copy()
        
        if len(day_ask) == 0 or len(day_bid) == 0:
            print("No intraday data available")
            return None
        
        # Initialize trade tracking
        entry_time = None
        exit_time = None
        exit_price = None
        exit_reason = None
        current_stop = initial_stop
        
        # Track 11am GMT status (need to make timezone aware)
        eleven_am_gmt = pd.Timestamp(datetime.combine(date, time(11, 0))).tz_localize('UTC')
        # Convert to local time (GMT+0100)
        eleven_am_local = eleven_am_gmt.tz_convert('Europe/Berlin')
        eleven_am_triggered = False
        
        # Process each candle throughout the day
        for idx, candle in day_ask.iterrows():
            current_time = candle['timestamp']
            current_high = candle['High'] 
            current_low = candle['Low']
            
            # Get corresponding BID data for exits
            bid_candle = day_bid[day_bid['timestamp'] == current_time]
            if len(bid_candle) == 0:
                continue
            bid_high = bid_candle.iloc[0]['High']
            bid_low = bid_candle.iloc[0]['Low']
            bid_close = bid_candle.iloc[0]['Close']
            
            # Check for trade entry (using ASK prices)
            if entry_time is None:
                if is_short and current_low <= entry_price:
                    entry_time = current_time
                elif not is_short and current_high >= entry_price:
                    entry_time = current_time  
            
            # If trade is active, check for exits
            if entry_time is not None and exit_time is None:
                
                # Apply 11am GMT rules if we've passed 11am GMT
                if current_time >= eleven_am_local and not eleven_am_triggered:
                    eleven_am_triggered = True
                    
                    # Calculate current P&L
                    if is_short:
                        current_pnl = entry_price - bid_close
                    else:
                        current_pnl = bid_close - entry_price
                    
                    if current_pnl >= 10:
                        # Rule 2: Tighten stop to 50% of profit
                        new_stop_distance = current_pnl * 0.5
                        if is_short:
                            current_stop = entry_price - new_stop_distance
                        else:
                            current_stop = entry_price + new_stop_distance
                    elif current_pnl >= 0:
                        # Rule 3: Tighten stop from 52 to 22 points
                        if is_short:
                            current_stop = entry_price + 22
                        else:
                            current_stop = entry_price - 22
                    elif current_pnl >= -22:
                        # Rule 4: Tighten stop to 22 points
                        if is_short:
                            current_stop = entry_price + 22
                        else:
                            current_stop = entry_price - 22
                    else:
                        # Rule 5: Tighten stop to first 5min candle after 11am GMT
                        candles_after_11am = day_ask[day_ask['timestamp'] > eleven_am_local]
                        if len(candles_after_11am) > 0:
                            first_after_11am = candles_after_11am.iloc[0]
                            if is_short:
                                current_stop = first_after_11am['High']
                            else:
                                current_stop = first_after_11am['Low']
                
                # Check for stop loss hit (using BID prices for exits)
                stop_hit = False
                if is_short and bid_high >= current_stop:
                    exit_price = current_stop
                    exit_time = current_time
                    exit_reason = "Stop Loss"
                    stop_hit = True
                elif not is_short and bid_low <= current_stop:
                    exit_price = current_stop
                    exit_time = current_time  
                    exit_reason = "Stop Loss"
                    stop_hit = True
                
                # Check for target hit (using BID prices for exits)
                if not stop_hit:
                    if is_short and bid_low <= target_exit:
                        exit_price = target_exit
                        exit_time = current_time
                        exit_reason = "Target"
                    elif not is_short and bid_high >= target_exit:
                        exit_price = target_exit
                        exit_time = current_time
                        exit_reason = "Target"
                
                if exit_time is not None:
                    break
        
        # If trade was never entered
        if entry_time is None:
            print("No entry")
            return None
            
        # If trade was entered but never exited, close at end of day
        if exit_time is None:
            last_bid = day_bid.iloc[-1]
            exit_time = last_bid['timestamp']
            exit_price = last_bid['Close']
            exit_reason = "End of Day"
        
        # Calculate P&L
        if is_short:
            pnl = entry_price - exit_price
        else:
            pnl = exit_price - entry_price
            
        result = "WIN" if pnl > 0 else "LOSS"
        print(f"Result: {result} - P&L: {pnl:.1f} ({exit_reason})")
        
        return {
            'date': date,
            'gap': gap,
            'prev_close': prev_close,
            'current_open': current_open,
            'first_candle_high': first_candle_high,
            'first_candle_low': first_candle_low,
            'direction': 'SHORT' if is_short else 'LONG',
            'entry_price': entry_price,
            'entry_time': entry_time,
            'target_exit': target_exit,
            'initial_stop': initial_stop,
            'exit_price': exit_price,
            'exit_time': exit_time,
            'exit_reason': exit_reason,
            'pnl': pnl,
            'win': pnl > 0
        }
    
    def generate_report(self):
        """Generate comprehensive backtest report."""
        if not self.trades:
            print("No trades to report!")
            return
            
        df = pd.DataFrame(self.trades)
        
        print("\n" + "="*80)
        print("DETAILED TRADE REPORT")
        print("="*80)
        
        # Trade by trade details
        for i, trade in enumerate(df.to_dict('records'), 1):
            print(f"\n--- TRADE {i} ({trade['date']}) ---")
            print(f"Gap: {trade['gap']:.3f} points")
            print(f"Previous Day Close: {trade['prev_close']:.3f}")
            print(f"Current Day Open: {trade['current_open']:.3f}")
            print(f"First Candle High/Low: {trade['first_candle_high']:.3f}/{trade['first_candle_low']:.3f}")
            print(f"Direction: {trade['direction']}")
            print(f"Entry Price: {trade['entry_price']:.3f} at {trade['entry_time']}")
            print(f"Target Exit: {trade['target_exit']:.3f}")
            print(f"Initial Stop: {trade['initial_stop']:.3f}")
            print(f"Actual Exit: {trade['exit_price']:.3f} at {trade['exit_time']}")
            print(f"Exit Reason: {trade['exit_reason']}")
            print(f"P&L: {trade['pnl']:.3f} ({'WIN' if trade['win'] else 'LOSS'})")
        
        # Summary statistics
        total_trades = len(df)
        winning_trades = len(df[df['win']])
        losing_trades = total_trades - winning_trades
        win_rate = winning_trades / total_trades * 100 if total_trades > 0 else 0
        
        total_pnl = df['pnl'].sum()
        avg_win = df[df['win']]['pnl'].mean() if winning_trades > 0 else 0
        avg_loss = df[~df['win']]['pnl'].mean() if losing_trades > 0 else 0
        
        print(f"\n" + "="*80)
        print("SUMMARY STATISTICS")
        print("="*80)
        print(f"Total Trades: {total_trades}")
        print(f"Winning Trades: {winning_trades}")
        print(f"Losing Trades: {losing_trades}")
        print(f"Win Rate: {win_rate:.1f}%")
        print(f"Total P&L: {total_pnl:.3f} points")
        print(f"Average Win: {avg_win:.3f} points") 
        print(f"Average Loss: {avg_loss:.3f} points")
        if losing_trades > 0 and avg_loss != 0:
            print(f"Win/Loss Ratio: {abs(avg_win/avg_loss):.2f}")
        
        # Exit reason breakdown
        print(f"\nExit Reason Breakdown:")
        exit_reasons = df['exit_reason'].value_counts()
        for reason, count in exit_reasons.items():
            print(f"  {reason}: {count} ({count/total_trades*100:.1f}%)")
        
        # Save results to CSV
        csv_filename = 'dax_backtest_results.csv'
        df.to_csv(csv_filename, index=False)
        print(f"\nResults saved to CSV: {csv_filename}")
        
        return df
    
    def create_charts(self, trades_df: pd.DataFrame):
        """Create performance charts."""
        if trades_df.empty:
            print("No trades to chart!")
            return
            
        # Create subplots
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('DAX Kraut Gap Strategy - Final Backtest Results (8AM-4:30PM GMT)', fontsize=16)
        
        # 1. P&L per trade
        axes[0,0].bar(range(len(trades_df)), trades_df['pnl'], 
                      color=['green' if x > 0 else 'red' for x in trades_df['pnl']])
        axes[0,0].set_title('P&L per Trade')
        axes[0,0].set_xlabel('Trade Number')
        axes[0,0].set_ylabel('P&L (Points)')
        axes[0,0].axhline(y=0, color='black', linestyle='-', alpha=0.3)
        
        # 2. Cumulative P&L
        cumulative_pnl = trades_df['pnl'].cumsum()
        axes[0,1].plot(range(len(cumulative_pnl)), cumulative_pnl, marker='o')
        axes[0,1].set_title('Cumulative P&L')
        axes[0,1].set_xlabel('Trade Number')
        axes[0,1].set_ylabel('Cumulative P&L (Points)')
        axes[0,1].grid(True, alpha=0.3)
        
        # 3. Win/Loss distribution
        win_loss_counts = trades_df['win'].value_counts()
        axes[1,0].pie([win_loss_counts.get(True, 0), win_loss_counts.get(False, 0)], 
                      labels=['Wins', 'Losses'], colors=['green', 'red'], autopct='%1.1f%%')
        axes[1,0].set_title('Win/Loss Distribution')
        
        # 4. Gap size vs P&L
        colors = ['green' if x > 0 else 'red' for x in trades_df['pnl']]
        axes[1,1].scatter(trades_df['gap'], trades_df['pnl'], c=colors, alpha=0.6)
        axes[1,1].set_title('Gap Size vs P&L')
        axes[1,1].set_xlabel('Gap Size (Points)')
        axes[1,1].set_ylabel('P&L (Points)')
        axes[1,1].axhline(y=0, color='black', linestyle='-', alpha=0.3)
        axes[1,1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        # Save chart
        chart_file = 'dax_backtest_results_final.png'
        plt.savefig(chart_file, dpi=300, bbox_inches='tight')
        print(f"\nCharts saved to: {chart_file}")
        
        # Don't show plot in console
        plt.close()


def main():
    """Run the DAX Kraut Gap Strategy backtest."""
    
    # File paths
    ask_file = r'dukas_copy\ASK\DEU.IDXEUR_Candlestick_5_M_ASK_01.07.2025-31.07.2025.csv'
    bid_file = r'dukas_copy\BID\DEU.IDXEUR_Candlestick_5_M_BID_01.07.2025-31.07.2025.csv'
    
    # Initialize and run backtest
    backtest = DaxBacktest(ask_file, bid_file)
    backtest.run_backtest()
    
    # Generate report and charts
    trades_df = backtest.generate_report()
    if not trades_df.empty:
        backtest.create_charts(trades_df)
    

if __name__ == "__main__":
    main()