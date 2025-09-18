import pandas as pd
import numpy as np
from datetime import datetime, timedelta, date
import pytz
import matplotlib.pyplot as plt

def kraut_gap_strategy_no_11am_rules():
    """
    Kraut Gap DAX Trading Strategy - WITHOUT 11AM Rules
    
    This version excludes all 11AM risk management rules to test
    the base strategy performance with fixed 52-point stop losses.
    """
    
    print("="*60)
    print("KRAUT GAP DAX STRATEGY - NO 11AM RULES VERSION")
    print("="*60)
    
    # Define German market holidays for 2022-2025
    # Source: Deutsche Börse Xetra official trading calendar
    GERMAN_MARKET_HOLIDAYS = [
        # 2022
        date(2022, 1, 1), date(2022, 4, 15), date(2022, 4, 18), date(2022, 5, 1),
        date(2022, 12, 24), date(2022, 12, 25), date(2022, 12, 26), date(2022, 12, 31),
        # 2023
        date(2023, 1, 1), date(2023, 4, 7), date(2023, 4, 10), date(2023, 5, 1),
        date(2023, 12, 24), date(2023, 12, 25), date(2023, 12, 26), date(2023, 12, 31),
        # 2024
        date(2024, 1, 1), date(2024, 3, 29), date(2024, 4, 1), date(2024, 5, 1),
        date(2024, 12, 24), date(2024, 12, 25), date(2024, 12, 26), date(2024, 12, 31),
        # 2025
        date(2025, 1, 1), date(2025, 4, 18), date(2025, 4, 21), date(2025, 5, 1),
        date(2025, 12, 24), date(2025, 12, 25), date(2025, 12, 26), date(2025, 12, 31),
    ]
    
    print("\n[INFO] Testing strategy WITHOUT 11AM risk management rules")
    print("[INFO] All trades use fixed 52-point stop losses")
    
    # Load data
    print("\n1. Loading market data...")
    try:
        bid_data = pd.read_csv("dukas_copy/DEU.IDXEUR_Candlestick_5_M_BID_2022-2025.csv")
        ask_data = pd.read_csv("dukas_copy/DEU.IDXEUR_Candlestick_5_M_ASK_2022-2025.csv")
        
        # Parse dates
        bid_data['Gmt time'] = pd.to_datetime(bid_data['Gmt time'])
        ask_data['Gmt time'] = pd.to_datetime(ask_data['Gmt time'])
        
        print(f"[OK] Loaded {len(bid_data)} BID records and {len(ask_data)} ASK records")
        print(f"[OK] Date range: {bid_data['Gmt time'].min().date()} to {bid_data['Gmt time'].max().date()}")
        
    except Exception as e:
        print(f"[ERROR] Error loading data: {e}")
        return
    
    # Convert to UK timezone
    print("\n2. Converting to UK timezone...")
    uk_tz = pytz.timezone('Europe/London')
    
    bid_data['uk_time'] = bid_data['Gmt time'].dt.tz_localize('GMT').dt.tz_convert(uk_tz)
    ask_data['uk_time'] = ask_data['Gmt time'].dt.tz_localize('GMT').dt.tz_convert(uk_tz)
    
    bid_data['date'] = bid_data['uk_time'].dt.date
    ask_data['date'] = ask_data['uk_time'].dt.date
    bid_data['time'] = bid_data['uk_time'].dt.time
    ask_data['time'] = ask_data['uk_time'].dt.time
    
    bid_data['weekday'] = bid_data['uk_time'].dt.dayofweek
    ask_data['weekday'] = ask_data['uk_time'].dt.dayofweek
    
    print("[OK] Timezone conversion complete")
    
    # Filter out weekends and holidays
    print("\n3. Filtering out weekends and German market holidays...")
    bid_data = bid_data[bid_data['weekday'] < 5]
    ask_data = ask_data[ask_data['weekday'] < 5]
    bid_data = bid_data[~bid_data['date'].isin(GERMAN_MARKET_HOLIDAYS)]
    ask_data = ask_data[~ask_data['date'].isin(GERMAN_MARKET_HOLIDAYS)]
    print(f"[OK] Removed weekend data and German market holidays")
    
    # Filter trading hours (08:00-16:30 UK)
    print("\n4. Filtering trading hours (08:00-16:30 UK)...")
    trading_start = pd.Timestamp('08:00:00').time()
    trading_end = pd.Timestamp('16:30:00').time()
    
    bid_trading = bid_data[(bid_data['time'] >= trading_start) & (bid_data['time'] <= trading_end)]
    ask_trading = ask_data[(ask_data['time'] >= trading_start) & (ask_data['time'] <= trading_end)]
    
    print(f"[OK] Filtered to {len(bid_trading)} BID and {len(ask_trading)} ASK trading records")
    
    # Get daily market data
    print("\n5. Extracting daily market data...")
    daily_data = []
    
    unique_dates = sorted(set(bid_trading['date']))
    print(f"[OK] Found {len(unique_dates)} actual trading days")
    
    for i, current_date in enumerate(unique_dates):
        date_pd = pd.to_datetime(current_date)
        
        # Determine GMT times based on BST/GMT
        if date_pd.month >= 4 and date_pd.month <= 9:
            market_open_gmt_time = pd.Timestamp('07:00:00').time()
            market_close_gmt_time = pd.Timestamp('15:25:00').time()
        else:
            market_open_gmt_time = pd.Timestamp('08:00:00').time()
            market_close_gmt_time = pd.Timestamp('16:25:00').time()
        
        # Get market open BID and ASK
        market_open_bid_data = bid_data[
            (bid_data['Gmt time'].dt.date == current_date) & 
            (bid_data['Gmt time'].dt.time == market_open_gmt_time)
        ]
        market_open_ask_data = ask_data[
            (ask_data['Gmt time'].dt.date == current_date) & 
            (ask_data['Gmt time'].dt.time == market_open_gmt_time)
        ]
        
        if market_open_bid_data.empty or market_open_ask_data.empty:
            continue
            
        market_open_bid = market_open_bid_data.iloc[0]['Open']
        market_open_ask = market_open_ask_data.iloc[0]['Open']
        market_open_mid = (market_open_bid + market_open_ask) / 2
        
        # Get market close BID and ASK
        market_close_bid_data = bid_data[
            (bid_data['Gmt time'].dt.date == current_date) & 
            (bid_data['Gmt time'].dt.time == market_close_gmt_time)
        ]
        market_close_ask_data = ask_data[
            (ask_data['Gmt time'].dt.date == current_date) & 
            (ask_data['Gmt time'].dt.time == market_close_gmt_time)
        ]
        
        if market_close_bid_data.empty or market_close_ask_data.empty:
            continue
            
        market_close_bid = market_close_bid_data.iloc[0]['Close']
        market_close_ask = market_close_ask_data.iloc[0]['Close']
        market_close_mid = (market_close_bid + market_close_ask) / 2
        
        # Get first 5-minute candle data (both BID and ASK)
        first_candle_ask_gmt = ask_data[
            (ask_data['Gmt time'].dt.date == current_date) & 
            (ask_data['Gmt time'].dt.time == market_open_gmt_time)
        ]
        first_candle_bid_gmt = bid_data[
            (bid_data['Gmt time'].dt.date == current_date) & 
            (bid_data['Gmt time'].dt.time == market_open_gmt_time)
        ]
        
        if first_candle_ask_gmt.empty or first_candle_bid_gmt.empty:
            first_high_ask = first_low_ask = first_high_bid = first_low_bid = None
        else:
            first_high_ask = first_candle_ask_gmt.iloc[0]['High']
            first_low_ask = first_candle_ask_gmt.iloc[0]['Low']
            first_high_bid = first_candle_bid_gmt.iloc[0]['High']
            first_low_bid = first_candle_bid_gmt.iloc[0]['Low']
        
        # Get previous trading day's close
        prev_close_bid = None
        prev_close_ask = None
        prev_close_mid = None
        prev_trading_date = None
        days_skipped = 0
        
        if i > 0:
            prev_date = unique_dates[i-1]
            prev_date_pd = pd.to_datetime(prev_date)
            days_skipped = (date_pd - prev_date_pd).days - 1
            
            if prev_date_pd.month >= 4 and prev_date_pd.month <= 9:
                prev_close_gmt_time = pd.Timestamp('15:25:00').time()
            else:
                prev_close_gmt_time = pd.Timestamp('16:25:00').time()
            
            prev_close_bid_data = bid_data[
                (bid_data['Gmt time'].dt.date == prev_date) & 
                (bid_data['Gmt time'].dt.time == prev_close_gmt_time)
            ]
            prev_close_ask_data = ask_data[
                (ask_data['Gmt time'].dt.date == prev_date) & 
                (ask_data['Gmt time'].dt.time == prev_close_gmt_time)
            ]
            
            if not prev_close_bid_data.empty and not prev_close_ask_data.empty:
                prev_close_bid = prev_close_bid_data.iloc[0]['Close']
                prev_close_ask = prev_close_ask_data.iloc[0]['Close']
                prev_close_mid = (prev_close_bid + prev_close_ask) / 2
                prev_trading_date = prev_date
        
        daily_data.append({
            'date': current_date,
            'weekday': date_pd.strftime('%A'),
            'market_open_bid': market_open_bid,
            'market_open_ask': market_open_ask,
            'market_open_mid': market_open_mid,
            'market_close_bid': market_close_bid,
            'market_close_ask': market_close_ask,
            'market_close_mid': market_close_mid,
            'first_high_ask': first_high_ask,
            'first_low_ask': first_low_ask,
            'first_high_bid': first_high_bid,
            'first_low_bid': first_low_bid,
            'prev_close_bid': prev_close_bid,
            'prev_close_ask': prev_close_ask,
            'prev_close_mid': prev_close_mid,
            'prev_trading_date': prev_trading_date,
            'days_since_prev': days_skipped + 1
        })
    
    # Strategy Implementation - NO 11AM RULES
    print("\n6. Implementing Kraut Gap Strategy (NO 11AM Rules)...")
    print("\nStrategy Rules:")
    print("- Gap calculation: Using MID prices (BID+ASK)/2 for accuracy")
    print("- Gap threshold: >=15 points (MID price gap)")
    print("- LONG Entry: ASK hits 2pts above first candle high | Exit: BID hits target")
    print("- SHORT Entry: BID hits 2pts below first candle low | Exit: ASK hits target")
    print("- Target: 2 points before gap closure (using MID close)")
    print("- Fixed Stop: 52 points from entry (NO 11AM ADJUSTMENTS)")
    
    trades = []
    
    for day in daily_data:
        if day['prev_close_mid'] is None or day['first_high_ask'] is None or day['first_low_bid'] is None:
            continue
            
        # Calculate gap using MID prices
        gap = day['market_open_mid'] - day['prev_close_mid']
        
        # Check gap threshold
        if abs(gap) >= 15:
            gap_type = "weekend/holiday" if day['days_since_prev'] > 1 else "overnight"
            
            # Check if gap has already closed within the first 5-minute candle
            gap_already_closed = False
            
            if gap > 0:  # Gap up -> Check if SHORT target would have been hit
                target_level = day['prev_close_mid'] + 2
                if day['first_low_ask'] <= target_level:
                    gap_already_closed = True
                    print(f"  [SKIP TRADE] {day['date']}: Gap already closed in first candle (ASK low {day['first_low_ask']:.1f} <= target {target_level:.1f})")
            else:  # Gap down -> Check if LONG target would have been hit
                target_level = day['prev_close_mid'] - 2
                if day['first_high_bid'] >= target_level:
                    gap_already_closed = True
                    print(f"  [SKIP TRADE] {day['date']}: Gap already closed in first candle (BID high {day['first_high_bid']:.1f} >= target {target_level:.1f})")
            
            if gap_already_closed:
                continue
            
            print(f"\n[TRADE OPPORTUNITY] {day['date']} ({day['weekday']}): {gap_type} gap = {gap:.1f} points")
            
            # Determine trade direction and entry points
            if gap > 0:  # Gap up -> SHORT
                direction = "SHORT"
                entry_trigger = day['first_low_bid'] - 2
                target_exit = day['prev_close_mid'] + 2
                stop_loss = entry_trigger + 52  # FIXED 52-point stop
                
                # Simulate trade execution (simplified - assume entry and check for target/stop)
                exit_price = None
                exit_reason = None
                
                # Get all candles for this day
                date_pd = pd.to_datetime(day['date'])
                if date_pd.month >= 4 and date_pd.month <= 9:
                    entry_check_time = pd.Timestamp('07:05:00').time()
                else:
                    entry_check_time = pd.Timestamp('08:05:00').time()
                
                day_bid_candles = bid_data[bid_data['Gmt time'].dt.date == day['date']].sort_values('Gmt time')
                day_ask_candles = ask_data[ask_data['Gmt time'].dt.date == day['date']].sort_values('Gmt time')
                
                day_bid_candles['data_type'] = 'BID'
                day_ask_candles['data_type'] = 'ASK'
                all_candles = pd.concat([day_bid_candles, day_ask_candles]).sort_values('Gmt time')
                
                trade_triggered = False
                
                for _, candle in all_candles.iterrows():
                    candle_time = candle['Gmt time'].time()
                    
                    if candle_time < entry_check_time:
                        continue
                    
                    # Check if entry is triggered (SHORT: BID reaches entry level)
                    if not trade_triggered and candle['data_type'] == 'BID' and candle['Low'] <= entry_trigger:
                        trade_triggered = True
                    
                    if not trade_triggered:
                        continue
                    
                    # Check if target is reached (SHORT: ASK reaches target level)
                    if candle['data_type'] == 'ASK' and candle['Low'] <= target_exit:
                        exit_price = target_exit
                        exit_reason = "TARGET"
                        break
                    
                    # Check if stop loss is hit (SHORT: ASK reaches stop level)
                    if candle['data_type'] == 'ASK' and candle['High'] >= stop_loss:
                        exit_price = stop_loss
                        exit_reason = "STOP"
                        break
                
                # If no exit found, close at end of day
                if exit_price is None and trade_triggered:
                    exit_price = day['market_close_ask']
                    exit_reason = "EOD"
                
            else:  # Gap down -> LONG
                direction = "LONG"
                entry_trigger = day['first_high_ask'] + 2
                target_exit = day['prev_close_mid'] - 2
                stop_loss = entry_trigger - 52  # FIXED 52-point stop
                
                # Simulate trade execution
                exit_price = None
                exit_reason = None
                
                date_pd = pd.to_datetime(day['date'])
                if date_pd.month >= 4 and date_pd.month <= 9:
                    entry_check_time = pd.Timestamp('07:05:00').time()
                else:
                    entry_check_time = pd.Timestamp('08:05:00').time()
                
                day_bid_candles = bid_data[bid_data['Gmt time'].dt.date == day['date']].sort_values('Gmt time')
                day_ask_candles = ask_data[ask_data['Gmt time'].dt.date == day['date']].sort_values('Gmt time')
                
                day_bid_candles['data_type'] = 'BID'
                day_ask_candles['data_type'] = 'ASK'
                all_candles = pd.concat([day_bid_candles, day_ask_candles]).sort_values('Gmt time')
                
                trade_triggered = False
                
                for _, candle in all_candles.iterrows():
                    candle_time = candle['Gmt time'].time()
                    
                    if candle_time < entry_check_time:
                        continue
                    
                    # Check if entry is triggered (LONG: ASK reaches entry level)
                    if not trade_triggered and candle['data_type'] == 'ASK' and candle['High'] >= entry_trigger:
                        trade_triggered = True
                    
                    if not trade_triggered:
                        continue
                    
                    # Check if target is reached (LONG: BID reaches target level)
                    if candle['data_type'] == 'BID' and candle['High'] >= target_exit:
                        exit_price = target_exit
                        exit_reason = "TARGET"
                        break
                    
                    # Check if stop loss is hit (LONG: BID reaches stop level)
                    if candle['data_type'] == 'BID' and candle['Low'] <= stop_loss:
                        exit_price = stop_loss
                        exit_reason = "STOP"
                        break
                
                # If no exit found, close at end of day
                if exit_price is None and trade_triggered:
                    exit_price = day['market_close_bid']
                    exit_reason = "EOD"
            
            # Only record trades that were actually triggered
            if trade_triggered and exit_price is not None:
                # Calculate P&L
                if direction == "SHORT":
                    pnl = entry_trigger - exit_price
                else:  # LONG
                    pnl = exit_price - entry_trigger
                
                trade = {
                    'date': day['date'],
                    'weekday': day['weekday'],
                    'direction': direction,
                    'gap': gap,
                    'gap_type': gap_type,
                    'prev_trading_date': day['prev_trading_date'],
                    'prev_close_bid': day['prev_close_bid'],
                    'prev_close_ask': day['prev_close_ask'],
                    'prev_close_mid': day['prev_close_mid'],
                    'current_open_bid': day['market_open_bid'],
                    'current_open_ask': day['market_open_ask'],
                    'current_open_mid': day['market_open_mid'],
                    'first_high_ask': day['first_high_ask'],
                    'first_low_bid': day['first_low_bid'],
                    'entry_trigger': entry_trigger,
                    'target_exit': target_exit,
                    'initial_stop_loss': stop_loss,
                    'eleven_am_rule': "NO 11AM RULES",
                    'eleven_am_pnl': 0,
                    'eleven_am_new_stop': stop_loss,
                    'final_stop_loss': stop_loss,
                    'exit_price': exit_price,
                    'exit_time': f"{day['date']} (simulated)",
                    'exit_reason': exit_reason,
                    'pnl': pnl
                }
                
                trades.append(trade)
                print(f"  -> Trade executed: {direction}, Entry={entry_trigger:.1f}, Exit={exit_price:.1f}, P&L={pnl:.2f}")
    
    # Results Analysis
    print(f"\n7. Backtest Results (NO 11AM Rules):")
    print(f"[OK] Found {len(trades)} executed trades (gap >=15 points)")
    
    if not trades:
        print("No trades met the criteria.")
        return
    
    # Convert to DataFrame for analysis
    df = pd.DataFrame(trades)
    
    # Key Statistics
    total_pnl = df['pnl'].sum()
    winners = len(df[df['pnl'] > 0])
    losers = len(df[df['pnl'] <= 0])
    win_rate = (winners / len(df)) * 100 if len(df) > 0 else 0
    
    avg_win = df[df['pnl'] > 0]['pnl'].mean() if winners > 0 else 0
    avg_loss = df[df['pnl'] <= 0]['pnl'].mean() if losers > 0 else 0
    
    max_win = df['pnl'].max()
    max_loss = df['pnl'].min()
    
    # Print detailed results
    print(f"\n" + "="*50)
    print("PERFORMANCE SUMMARY (NO 11AM RULES)")
    print("="*50)
    print(f"Total Trades: {len(df)}")
    print(f"Winners: {winners} ({win_rate:.1f}%)")
    print(f"Losers: {losers} ({100-win_rate:.1f}%)")
    print(f"Total P&L: {total_pnl:.2f} points")
    print(f"Average Win: {avg_win:.2f} points")
    print(f"Average Loss: {avg_loss:.2f} points")
    print(f"Best Trade: {max_win:.2f} points")
    print(f"Worst Trade: {max_loss:.2f} points")
    
    if avg_loss != 0 and losers > 0:
        profit_factor = abs((avg_win * winners) / (avg_loss * losers))
        print(f"Profit Factor: {profit_factor:.2f}")
    
    # Calculate Sharpe Ratio
    if len(df) > 1:
        returns = df['pnl'].values
        sharpe = (np.mean(returns) / np.std(returns)) * np.sqrt(252) if np.std(returns) > 0 else 0
        print(f"Sharpe Ratio (annualized): {sharpe:.2f}")
    
    # Analyze gap types
    print(f"\nGap Type Analysis:")
    gap_type_stats = df.groupby('gap_type')['pnl'].agg(['count', 'sum', 'mean'])
    for gap_type, stats in gap_type_stats.iterrows():
        print(f"  {gap_type}: {stats['count']:.0f} trades, Total P&L: {stats['sum']:.2f}, Avg P&L: {stats['mean']:.2f}")
    
    # Save results
    df.to_csv('kraut_gap_NO_11AM_rules_results.csv', index=False)
    print(f"\n[OK] Detailed results saved to 'kraut_gap_NO_11AM_rules_results.csv'")
    
    print(f"\n" + "="*60)
    print("BACKTEST COMPLETE - NO 11AM RULES VERSION")
    print("="*60)
    print("Key characteristics of this version:")
    print("- Gap calculation using MID prices (BID+ASK)/2 for accuracy")
    print("- Gap closure check: Skips trades if gap closes in first 5-min candle")
    print("- Fixed 52-point stop losses (NO dynamic adjustments)")
    print("- All gap types included (overnight + weekend/holiday)")
    print("- Realistic bid/ask execution pricing")

if __name__ == "__main__":
    kraut_gap_strategy_no_11am_rules()